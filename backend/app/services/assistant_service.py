import json
import re
from typing import List, Optional, Tuple
import requests
from sqlalchemy import or_
from sqlalchemy.orm import Session
from ..config import settings
from ..models import User, FoodItem, FoodAlias, ScanHistory, ChatMessage

TANGLISH_MARKERS = {
    "intha", "inda", "enna", "evlo", "evalo", "irukku", "iruku", "iruka", "epdi", "eppadi",
    "sollunga", "sollu", "konjam", "nalla", "nallathu", "thevai", "udambu", "kuraika",
    "saapadu", "sapadu", "saapda", "sapda", "panna", "pannalam", "vanakkam", "illa",
    "illai", "romba", "adhigam", "kammi", "muttai", "paruppu", "saatham", "sadam",
    "thayir", "kollu", "verkadalai", "meen", "kozhi", "dosai", "idli", "sambar",
    "badhila", "pathila", "athukku", "ithula", "edhu", "ethu", "ungal",
}

TAMIL_FOOD_TRANS = {
    "உணவு": "",
    "உணவுகள்": "",
    "புரதம்": "protein",
    "கலோரி": "calories",
    "இட்லி": "idli",
    "தோசை": "dosa",
    "சோயா": "soya",
    "முட்டை": "egg",
    "பருப்பு": "dal",
    "சாதம்": "rice",
    "தயிர்": "curd",
    "பனீர்": "paneer",
    "மீன்": "fish",
    "கோழி": "chicken",
    "சிக்கன்": "chicken",
    "கொள்ளு": "kollu",
    "ராகி": "ragi",
    "வேர்க்கடலை": "peanut",
    "பாதாம்": "almonds",
    "சப்பாத்தி": "chapati",
    "பொங்கல்": "pongal",
    "சாம்பார்": "sambar",
    "பிரியாணி": "biryani",
    "ஓட்ஸ்": "oats",
    "பால்": "milk",
    "வாழைப்பழம்": "banana",
    "ஆப்பிள்": "apple",
    "கீரை": "spinach",
}

TANGLISH_FOOD_MAP = {
    "muttai": "egg",
    "mutta": "egg",
    "paruppu": "dal",
    "saatham": "rice",
    "sadam": "rice",
    "thayir": "curd",
    "kozhi": "chicken",
    "kozhikari": "chicken",
    "meen": "fish",
    "verkadalai": "peanut",
    "nilakadalai": "peanut",
    "pottukadalai": "pottukadalai",
    "kelvaragu": "ragi",
    "kambu": "bajra",
    "dosai": "dosa",
    "paal": "milk",
    "vadai": "vada",
    "aval": "poha",
    "keerai": "spinach",
    "badam": "almonds",
    "almond": "almonds",
    "vazhaipazham": "banana",
    "sarkaraivalli": "sweet potato",
}


def detect_language_style(text: str) -> str:
    if re.search(r"[\u0B80-\u0BFF]", text):
        return "ta"
    words = set(re.findall(r"[a-zA-Z]+", text.lower()))
    if words & TANGLISH_MARKERS or re.search(r"\b\w+-(ku|la|oda|nu|na)\b", text.lower()):
        return "tanglish"
    if re.search(r"\b(la|ku|nu|da)\b", text.lower()) and any(
        w in text.lower() for w in ("food", "protein", "calorie", "calories", "soya", "egg", "rice", "dosa", "idli")
    ):
        return "tanglish"
    return "en"


def _extract_requested_grams(message: str) -> Optional[float]:
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:g|grams|gram)\b", message.lower())
    if m:
        val = float(m.group(1))
        if 1.0 <= val <= 2000.0:
            return val
    return None


def _extract_search_terms(message: str) -> List[str]:
    terms = []
    msg_lower = message.lower()

    for ta_word, en_word in TAMIL_FOOD_TRANS.items():
        if ta_word in message:
            terms.append(ta_word)
            if en_word:
                terms.append(en_word)

    for tg_word, en_word in TANGLISH_FOOD_MAP.items():
        if re.search(rf"\b{re.escape(tg_word)}\b", msg_lower):
            terms.append(tg_word)
            terms.append(en_word)

    stop_words = {
        "how", "much", "what", "which", "this", "that", "food", "foods", "there", "have", "with", "from",
        "about", "tell", "give", "best", "good", "high", "protein", "calories", "calorie", "carb",
        "carbs", "fat", "fats", "fiber", "budget", "cheap", "alternative", "alternatives", "replace",
        "intha", "inda", "enna", "evlo", "irukku", "iruku", "epdi", "sollunga", "konjam", "nalla",
        "saapadu", "compare", "better", "healthy", "please", "should", "need", "want", "daily",
        "chart", "meal", "plan", "lunch", "dinner", "breakfast", "snack", "snacks", "than",
        "nutrients", "nutrient", "nutrition", "details", "benefits", "explain", "contain", "contains",
        "available", "traditional", "grams", "gram", "many", "does",
    }
    raw_tokens = re.findall(r"[a-zA-Z]{3,}", msg_lower)
    for tok in raw_tokens:
        if tok not in stop_words and tok not in terms:
            terms.append(tok)

    return terms[:8]


def retrieve_matching_foods(message: str, db: Session, limit: int = 5) -> List[FoodItem]:
    msg_l = message.lower()

    # Special handling for traditional Tamil foods overview
    if any(k in msg_l or k in message for k in ("traditional tamil", "tamil food", "tamil foods", "தமிழ் உணவு")):
        tamil_foods = (
            db.query(FoodItem)
            .filter(
                or_(
                    FoodItem.region_origin.ilike("%Tamil%"),
                    FoodItem.cuisine.ilike("%Tamil%"),
                )
            )
            .limit(6)
            .all()
        )
        if tamil_foods:
            return tamil_foods

    terms = _extract_search_terms(message)
    found: List[FoodItem] = []
    seen_ids = set()

    # Exact/strong matches first (e.g. "soya chunks" -> dry soya chunks when grams asked)
    if "soya" in msg_l and "chunk" in msg_l:
        soya = db.query(FoodItem).filter(FoodItem.name.ilike("%Soya Chunks (Dry Raw%")).first()
        if soya:
            found.append(soya)
            seen_ids.add(soya.id)

    for term in terms:
        like_term = f"%{term}%"
        alias_ids = [
            row[0]
            for row in db.query(FoodAlias.food_item_id)
            .filter(FoodAlias.alias_name.ilike(like_term))
            .limit(4)
            .all()
        ]
        filters = [
            FoodItem.name.ilike(like_term),
            FoodItem.tamil_name.ilike(like_term),
            FoodItem.alternative_names.ilike(like_term),
            FoodItem.regional_names.ilike(like_term),
        ]
        if alias_ids:
            filters.append(FoodItem.id.in_(alias_ids))

        matches = db.query(FoodItem).filter(or_(*filters)).limit(3).all()
        for m in matches:
            if m.id not in seen_ids:
                seen_ids.add(m.id)
                found.append(m)
                if len(found) >= limit:
                    return found
    return found


def _get_recent_scan_context(user: User, db: Session, scan_context_id: Optional[int]) -> Optional[ScanHistory]:
    if scan_context_id:
        scan = db.query(ScanHistory).filter(
            ScanHistory.id == scan_context_id, ScanHistory.user_id == user.id
        ).first()
        if scan:
            return scan
    return (
        db.query(ScanHistory)
        .filter(ScanHistory.user_id == user.id)
        .order_by(ScanHistory.scanned_at.desc())
        .first()
    )


def _fmt_opt(val: Optional[float], unit: str, factor: float = 1.0, decimals: int = 1) -> str:
    if val is None:
        return "Data unavailable"
    scaled = round(val * factor, decimals)
    return f"{scaled}{unit}"


def _format_food_fact_line(f: FoodItem, requested_g: Optional[float] = None) -> str:
    tamil = f" ({f.tamil_name})" if f.tamil_name else ""
    factor = (requested_g / max(f.serving_weight_g, 1.0)) if requested_g else 1.0
    serving_desc = f"{requested_g:.0f}g (scaled from {f.serving_size})" if requested_g else f.serving_size
    return (
        f"- {f.name}{tamil} [{f.region_origin} | {f.category}] — "
        f"Serving: {serving_desc} | Calories: {round(f.calories*factor,1)} kcal, Protein: {round(f.protein*factor,1)}g, "
        f"Carbs: {round(f.carbs*factor,1)}g, Fiber: {round(f.fiber*factor,1)}g, Sugar: {round(f.sugar*factor,1)}g, "
        f"Fat: {round(f.fats*factor,1)}g (Sat: {round(f.saturated_fat*factor,1)}g, MUFA: {round(f.mufa*factor,1)}g, PUFA: {round(f.pufa*factor,1)}g, Trans: {round(f.trans_fat*factor,2)}g), "
        f"Sodium: {round(f.sodium_mg*factor,0)}mg, Potassium: {round(f.potassium_mg*factor,0)}mg, Calcium: {round(f.calcium_mg*factor,0)}mg, "
        f"Iron: {round(f.iron_mg*factor,1)}mg, Magnesium: {round(f.magnesium_mg*factor,0)}mg, "
        f"Zinc: {_fmt_opt(f.zinc_mg, 'mg', factor)}, Vit A: {round(f.vitamin_a_mcg*factor,0)}mcg, "
        f"Vit B: {_fmt_opt(f.vitamin_b_mg, 'mg', factor)}, Vit C: {round(f.vitamin_c_mg*factor,1)}mg, "
        f"Vit D: {round(f.vitamin_d_iu*factor,0)}IU, Vit E: {_fmt_opt(f.vitamin_e_mg, 'mg', factor)}, "
        f"Vit K: {_fmt_opt(f.vitamin_k_mcg, 'mcg', factor)}, Water: {_fmt_opt(f.water_g, 'g', factor)} | Source: {f.nutrition_source}"
    )


def _call_hf_llm(
    message: str,
    lang: str,
    user: User,
    rag_foods: List[FoodItem],
    recent_scan: Optional[ScanHistory],
    history_rows: List[ChatMessage],
    requested_g: Optional[float] = None,
) -> Optional[str]:
    if not settings.HUGGINGFACE_API_KEY:
        return None

    lang_instruction = {
        "ta": "Respond naturally in Tamil script (தமிழ்) mixed with clear nutrition numbers/units (g, kcal, mg). Match the user's Tamil style.",
        "tanglish": "Respond in natural, friendly Tanglish (Tamil written in English letters) with clear nutrition numbers.",
        "en": "Respond in clear, concise, practical English.",
    }.get(lang, "Respond clearly.")

    db_context_lines = [_format_food_fact_line(f, requested_g) for f in rag_foods]
    if recent_scan:
        db_context_lines.append(
            f"- [User's Latest Scanned Food]: {recent_scan.identified_food} ({recent_scan.serving_size_label}) — "
            f"{recent_scan.calories} kcal, Protein: {recent_scan.protein}g, Carbs: {recent_scan.carbs}g, "
            f"Fat: {recent_scan.fats}g, Fiber: {recent_scan.fiber}g (Confidence: {int((recent_scan.confidence or 0)*100)}%)"
        )

    context_block = "\n".join(db_context_lines) if db_context_lines else "No specific database match was retrieved for this query."

    system_prompt = (
        "You are DHASA AI, a specialized global & Tamil/Indian food and nutrition assistant. "
        f"{lang_instruction} "
        f"User profile: Name={user.full_name}, Dietary preference={user.dietary_preference}. "
        "STRICT RULES:\n"
        "1. NEVER fabricate or guess nutrition numbers. Use ONLY the verified database context below.\n"
        "2. For any nutrient marked 'Data unavailable', explicitly say 'Data unavailable'.\n"
        "3. Do NOT claim any fine-tuning or custom model training.\n"
        "4. Never return unrelated answers to food-related questions.\n\n"
        f"VERIFIED DATABASE CONTEXT:\n{context_block}"
    )

    messages = [{"role": "system", "content": system_prompt}]
    for h in history_rows[-6:]:
        messages.append({"role": h.role, "content": h.content})
    messages.append({"role": "user", "content": message})

    try:
        resp = requests.post(
            "https://router.huggingface.co/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.HUGGINGFACE_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.HF_CHAT_MODEL,
                "messages": messages,
                "max_tokens": 450,
                "temperature": 0.25,
            },
            timeout=15,
        )
        if resp.status_code == 200:
            data = resp.json()
            reply = data["choices"][0]["message"]["content"].strip()
            if reply:
                return reply
    except Exception as exc:
        print(f"HF Assistant LLM notice: {exc}")
    return None


def _synthesize_rag_reply(
    message: str,
    lang: str,
    user: User,
    rag_foods: List[FoodItem],
    recent_scan: Optional[ScanHistory],
    history_rows: List[ChatMessage],
    db: Session,
    requested_g: Optional[float] = None,
) -> Tuple[str, str]:
    msg_l = message.lower()

    refers_to_scan = any(
        k in msg_l or k in message
        for k in ("this food", "scanned", "my scan", "intha food", "ithula", "இந்த உணவு", "இந்த சாப்பாடு")
    )
    asks_alternative = any(
        k in msg_l or k in message
        for k in ("alternative", "substitute", "swap", "replace", "instead", "badhila", "மாற்று", "பதிலாக")
    )
    asks_recommendations = any(
        k in msg_l or k in message
        for k in ("protein", "புரதம்", "fiber", "budget", "cheap", "recommend", "suggest", "சொல்லுங்க", "sollunga", "veg")
    )

    if not rag_foods and not refers_to_scan and history_rows:
        for prev in reversed(history_rows):
            try:
                ref_ids = json.loads(prev.referenced_foods_json or "[]")
            except Exception:
                ref_ids = []
            if ref_ids:
                ids = [r["id"] for r in ref_ids if isinstance(r, dict) and r.get("id")]
                if ids:
                    rag_foods = db.query(FoodItem).filter(FoodItem.id.in_(ids)).all()
                    break

    if refers_to_scan and recent_scan:
        if lang == "ta":
            reply = (
                f"**நீங்கள் ஸ்கேன் செய்த உணவு: {recent_scan.identified_food}** ({recent_scan.serving_size_label})\n\n"
                f"• **கலோரி (Calories)**: {recent_scan.calories} kcal\n"
                f"• **புரதம் (Protein)**: {recent_scan.protein}g\n"
                f"• **கார்போஹைட்ரேட் (Carbs)**: {recent_scan.carbs}g | **நார்ச்சத்து (Fiber)**: {recent_scan.fiber}g\n"
                f"• **கொழுப்பு (Total Fat)**: {recent_scan.fats}g (Saturated: {recent_scan.saturated_fat or 0}g)\n\n"
                f"*(குறிப்பு: புகைப்பட அளவுகள் மதிப்பீடுகள் மட்டுமே; துல்லியத்திற்கு எடையை சரிபார்க்கவும்.)*"
            )
        elif lang == "tanglish":
            reply = (
                f"**Neenga last-a scan panna food: {recent_scan.identified_food}** ({recent_scan.serving_size_label})\n\n"
                f"• **Calories**: {recent_scan.calories} kcal\n"
                f"• **Protein**: {recent_scan.protein}g\n"
                f"• **Carbs**: {recent_scan.carbs}g | **Fiber**: {recent_scan.fiber}g\n"
                f"• **Total Fat**: {recent_scan.fats}g (Saturated: {recent_scan.saturated_fat or 0}g)\n\n"
                f"*(Photo estimation exact measurement illa — cooking oil poruthu konjam maaralam.)*"
            )
        else:
            reply = (
                f"**Your Latest Scanned Food: {recent_scan.identified_food}** ({recent_scan.serving_size_label})\n\n"
                f"• **Calories**: {recent_scan.calories} kcal\n"
                f"• **Protein**: {recent_scan.protein}g\n"
                f"• **Carbohydrates**: {recent_scan.carbs}g | **Fiber**: {recent_scan.fiber}g\n"
                f"• **Total Fat**: {recent_scan.fats}g (Saturated: {recent_scan.saturated_fat or 0}g)"
            )
        return reply, "Verified from your saved Scan History."

    if asks_alternative and rag_foods:
        target = rag_foods[0]
        alts = (
            db.query(FoodItem)
            .filter(FoodItem.id != target.id, FoodItem.protein >= max(target.protein * 0.7, 8.0))
            .order_by(FoodItem.cost_per_10g_protein_inr.asc())
            .limit(4)
            .all()
        )
        alt_lines = "\n".join(
            f"• **{a.name}**{f' ({a.tamil_name})' if a.tamil_name else ''}: {a.protein}g protein, {a.calories} kcal — ₹{a.cost_per_serving_inr}/serving"
            for a in alts
        )
        if lang == "ta":
            return (
                f"**{target.name}** ({target.protein}g protein) உணவுக்கு சிறந்த மாற்று உணவுகள்:\n\n{alt_lines}\n\nமூலம்: {target.nutrition_source}",
                "Database-verified food comparison.",
            )
        if lang == "tanglish":
            return (
                f"**{target.name}** ({target.protein}g protein)-ku nalla budget alternatives:\n\n{alt_lines}",
                "Database-verified food comparison.",
            )
        return (
            f"Balanced alternatives for **{target.name}** ({target.protein}g protein, {target.calories} kcal):\n\n{alt_lines}\n\n*Source: {target.nutrition_source}*",
            "Database-verified food comparison.",
        )

    if rag_foods:
        lines = []
        for f in rag_foods[:4]:
            ta_label = f" ({f.tamil_name})" if f.tamil_name else ""
            factor = (requested_g / max(f.serving_weight_g, 1.0)) if requested_g else 1.0
            srv = f"{requested_g:.0f}g (scaled from {f.serving_size})" if requested_g else f.serving_size
            lines.append(
                f"**{f.name}{ta_label}** — *{srv}* ({f.region_origin} | {f.category})\n"
                f"• **Calories**: {round(f.calories*factor,1)} kcal | **Protein**: {round(f.protein*factor,1)}g | **Carbs**: {round(f.carbs*factor,1)}g | **Fiber**: {round(f.fiber*factor,1)}g | **Sugar**: {round(f.sugar*factor,1)}g\n"
                f"• **Fats**: {round(f.fats*factor,1)}g (Sat: {round(f.saturated_fat*factor,1)}g, MUFA: {round(f.mufa*factor,1)}g, PUFA: {round(f.pufa*factor,1)}g, Trans: {round(f.trans_fat*factor,2)}g)\n"
                f"• **Minerals**: Na {round(f.sodium_mg*factor,0)}mg, K {round(f.potassium_mg*factor,0)}mg, Ca {round(f.calcium_mg*factor,0)}mg, Fe {round(f.iron_mg*factor,1)}mg, Mg {round(f.magnesium_mg*factor,0)}mg, Zn {_fmt_opt(f.zinc_mg, 'mg', factor)}\n"
                f"• **Vitamins & Water**: Vit A {round(f.vitamin_a_mcg*factor,0)}mcg, Vit B {_fmt_opt(f.vitamin_b_mg, 'mg', factor)}, Vit C {round(f.vitamin_c_mg*factor,1)}mg, Vit D {round(f.vitamin_d_iu*factor,0)}IU, Vit E {_fmt_opt(f.vitamin_e_mg, 'mg', factor)}, Vit K {_fmt_opt(f.vitamin_k_mcg, 'mcg', factor)}, Water {_fmt_opt(f.water_g, 'g', factor)}\n"
                f"• **Source**: {f.nutrition_source} ({'Verified' if f.is_verified else 'Estimated'})"
            )
        joined = "\n\n".join(lines)
        if lang == "ta":
            return (
                f"இதோ உங்கள் உணவின் முழு ஊட்டச்சத்து விவரங்கள்:\n\n{joined}",
                "Retrieved from verified DHASA global food database.",
            )
        if lang == "tanglish":
            return (
                f"Intha food oda complete nutrition details DHASA database-la irunthu:\n\n{joined}",
                "Retrieved from verified DHASA global food database.",
            )
        return (
            f"Here are the verified nutrition details from the DHASA global food database:\n\n{joined}",
            "Retrieved from verified DHASA global food database.",
        )

    if asks_recommendations:
        top_affordable = (
            db.query(FoodItem)
            .filter(FoodItem.protein >= 10.0)
            .order_by(FoodItem.cost_per_10g_protein_inr.asc())
            .limit(5)
            .all()
        )
        list_str = "\n".join(
            f"• **{f.name}**{f' ({f.tamil_name})' if f.tamil_name else ''}: {f.protein}g protein | {f.calories} kcal | {f.fiber}g fiber"
            for f in top_affordable
        )
        if lang == "ta":
            return f"குறைந்த செலவில் அதிக புரதம் தரும் உணவுகள்:\n\n{list_str}", "Retrieved from verified food database."
        if lang == "tanglish":
            return f"Budget-la high protein kidaikura foods:\n\n{list_str}", "Retrieved from verified food database."
        return f"Top affordable high-protein options from our database:\n\n{list_str}", "Retrieved from verified food database."

    if lang == "ta":
        return (
            f"வணக்கம் {user.full_name}! நீங்கள் கேட்ட உணவு தற்போது தரவுத்தளத்தில் சரியாகக் கிடைக்கவில்லை. தயவுசெய்து உணவின் பெயரை (உதா: பாதாம், கீரை, இட்லி, தோசை, சோயா, முட்டை, ஆப்பிள், சிக்கன்) தெளிவாகக் குறிப்பிடவும்.",
            "Food item not found in database; no values fabricated.",
        )
    if lang == "tanglish":
        return (
            f"Vanakkam {user.full_name}! Neenga ketta food name database-la match aagala. Specific food name (e.g. Almonds, Spinach, Idli, Dosa, Soya Chunks, Muttai, Apple, Chicken) sollunga, exact verified nutrition solluren!",
            "Food item not found in database; no values fabricated.",
        )
    return (
        f"Hello {user.full_name}! I couldn't find an exact match for that item in our verified database, and I never invent nutrition numbers. "
        "Please ask about any food in English, Tamil, or Tanglish (for example: *Almonds*, *100g Soya Chunks*, *Spinach*, *Dosa*, *Apple*, *Chicken*, or *Traditional Tamil foods*).",
        "Food item not found in database; no values fabricated.",
    )


def process_assistant_message(
    message: str,
    user: User,
    db: Session,
    session_id: str = "default",
    scan_context_id: Optional[int] = None,
) -> dict:
    clean_msg = message.strip()
    lang = detect_language_style(clean_msg)
    requested_g = _extract_requested_grams(clean_msg)
    rag_foods = retrieve_matching_foods(clean_msg, db, limit=5)
    recent_scan = _get_recent_scan_context(user, db, scan_context_id)

    history_rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == user.id, ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )

    llm_reply = _call_hf_llm(clean_msg, lang, user, rag_foods, recent_scan, history_rows, requested_g)
    if llm_reply:
        reply = llm_reply
        ai_mode = "hf_llm_rag"
        uncertainty_note = "AI response grounded in verified DHASA database records."
    else:
        reply, uncertainty_note = _synthesize_rag_reply(
            clean_msg, lang, user, rag_foods, recent_scan, history_rows, db, requested_g
        )
        ai_mode = "verified_db_rag"

    ref_payload = [
        {
            "id": f.id,
            "name": f.name,
            "tamil_name": f.tamil_name or "",
            "calories": f.calories,
            "protein": f.protein,
            "carbs": f.carbs,
            "fats": f.fats,
            "fiber": f.fiber,
            "data_source": f.nutrition_source,
        }
        for f in rag_foods
    ]

    db.add(ChatMessage(
        user_id=user.id,
        session_id=session_id,
        role="user",
        content=clean_msg,
        language_detected=lang,
        referenced_foods_json=json.dumps(ref_payload, ensure_ascii=False),
    ))
    db.add(ChatMessage(
        user_id=user.id,
        session_id=session_id,
        role="assistant",
        content=reply,
        language_detected=lang,
        referenced_foods_json=json.dumps(ref_payload, ensure_ascii=False),
    ))
    db.commit()

    return {
        "reply": reply,
        "language_detected": lang,
        "referenced_foods": ref_payload,
        "ai_mode": ai_mode,
        "uncertainty_note": uncertainty_note,
    }
