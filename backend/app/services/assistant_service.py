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
    "சப்பாத்தி": "chapati",
    "பொங்கல்": "pongal",
    "சாம்பார்": "sambar",
    "பிரியாணி": "biryani",
    "ஓட்ஸ்": "oats",
    "பால்": "milk",
    "பாதாம்": "almonds",
    "வாழைப்பழம்": "banana",
    "ஆப்பிள்": "apple",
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
    "vazhaipazham": "banana",
    "sarkaraivalli": "sweet potato",
}


def detect_language_style(text: str) -> str:
    """Detect whether the user is writing in Tamil script ('ta'), Tanglish ('tanglish'), or English ('en')."""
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

    # Extract meaningful English/Tanglish tokens
    stop_words = {
        "how", "much", "what", "which", "this", "that", "food", "there", "have", "with", "from",
        "about", "tell", "give", "best", "good", "high", "protein", "calories", "calorie", "carb",
        "carbs", "fat", "fats", "fiber", "budget", "cheap", "alternative", "alternatives", "replace",
        "intha", "inda", "enna", "evlo", "irukku", "iruku", "epdi", "sollunga", "konjam", "nalla",
        "saapadu", "compare", "better", "healthy", "please", "should", "need", "want", "daily",
        "chart", "meal", "plan", "lunch", "dinner", "breakfast", "snack", "snacks", "than",
    }
    raw_tokens = re.findall(r"[a-zA-Z]{3,}", msg_lower)
    for tok in raw_tokens:
        if tok not in stop_words and tok not in terms:
            terms.append(tok)

    return terms[:8]


def retrieve_matching_foods(message: str, db: Session, limit: int = 5) -> List[FoodItem]:
    """Retrieve matching food items from the database using English, Tamil, and Tanglish aliases."""
    terms = _extract_search_terms(message)
    found: List[FoodItem] = []
    seen_ids = set()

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


def _format_food_fact_line(f: FoodItem) -> str:
    tamil = f" ({f.tamil_name})" if f.tamil_name else ""
    return (
        f"- {f.name}{tamil} [{f.region_origin} | {f.dietary_type}] — "
        f"Serving: {f.serving_size} | Calories: {f.calories} kcal, Protein: {f.protein}g, "
        f"Carbs: {f.carbs}g, Fat: {f.fats}g (Sat: {f.saturated_fat}g, MUFA+PUFA: {round(f.mufa + f.pufa, 1)}g), "
        f"Fiber: {f.fiber}g, Cost: ₹{f.cost_per_serving_inr} | Source: {f.nutrition_source}"
    )


def _call_hf_llm(
    message: str,
    lang: str,
    user: User,
    rag_foods: List[FoodItem],
    recent_scan: Optional[ScanHistory],
    history_rows: List[ChatMessage],
) -> Optional[str]:
    if not settings.HUGGINGFACE_API_KEY:
        return None

    lang_instruction = {
        "ta": "Respond naturally in Tamil script (தமிழ்) mixed with clear nutrition numbers/units (g, kcal, mg). Match the user's Tamil style.",
        "tanglish": "Respond in natural, friendly Tanglish (Tamil written in English letters, e.g., 'Intha food-la ... irukku') with clear nutrition numbers.",
        "en": "Respond in clear, concise, practical English.",
    }.get(lang, "Respond clearly.")

    db_context_lines = [_format_food_fact_line(f) for f in rag_foods]
    if recent_scan:
        db_context_lines.append(
            f"- [User's Latest Scanned Food]: {recent_scan.identified_food} ({recent_scan.serving_size_label}) — "
            f"{recent_scan.calories} kcal, Protein: {recent_scan.protein}g, Carbs: {recent_scan.carbs}g, "
            f"Fat: {recent_scan.fats}g, Fiber: {recent_scan.fiber}g (Confidence: {int((recent_scan.confidence or 0)*100)}%)"
        )

    context_block = "\n".join(db_context_lines) if db_context_lines else "No specific database match was retrieved for this query."

    system_prompt = (
        "You are DHASA AI, a helpful, evidence-based global & Tamil/Indian nutrition assistant. "
        f"{lang_instruction} "
        f"User profile: Name={user.full_name}, Dietary preference={user.dietary_preference}, "
        f"Target={user.daily_protein_target}g protein & {user.daily_calorie_target} kcal/day, Budget=₹{user.daily_budget_inr}/day. "
        "STRICT RULES:\n"
        "1. NEVER fabricate or guess exact nutrition numbers. Use ONLY the verified database context below.\n"
        "2. If a food is not in the provided database context, clearly state that exact values are not in the verified database right now and ask the user to search/add it or clarify the dish.\n"
        "3. Do NOT claim any fine-tuning or custom model training.\n"
        "4. Avoid extreme crash diets or unsafe restrictions; promote balanced, affordable whole foods.\n\n"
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
                "max_tokens": 420,
                "temperature": 0.3,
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
) -> Tuple[str, str]:
    """Deterministic multilingual RAG responder backed strictly by database records."""
    msg_l = message.lower()

    # Check if user is asking about "this food" / "intha food" / "இந்த உணவு" / follow-up
    refers_to_scan = any(
        k in msg_l or k in message
        for k in ("this food", "scanned", "my scan", "intha food", "ithula", "இந்த உணவு", "இந்த சாப்பாடு")
    )

    # Check if asking for affordable alternatives / substitutions
    asks_alternative = any(
        k in msg_l or k in message
        for k in ("alternative", "substitute", "swap", "replace", "instead", "badhila", "மாற்று", "பதிலாக")
    )

    # Check if asking for protein/fiber recommendations generally
    asks_recommendations = any(
        k in msg_l or k in message
        for k in ("protein", "புரதம்", "fiber", "budget", "cheap", "recommend", "suggest", "சொல்லுங்க", "sollunga", "veg")
    )

    # Follow-up lookup if no food matched directly in this turn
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

    # 1. User asked about scanned food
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
                f"Ithoda quantity change panna Scanner page-la serving slider-a adjust pannalam. *(Photo estimation exact measurement illa — cooking oil poruthu konjam maaralam.)*"
            )
        else:
            reply = (
                f"**Your Latest Scanned Food: {recent_scan.identified_food}** ({recent_scan.serving_size_label})\n\n"
                f"• **Calories**: {recent_scan.calories} kcal\n"
                f"• **Protein**: {recent_scan.protein}g\n"
                f"• **Carbohydrates**: {recent_scan.carbs}g | **Fiber**: {recent_scan.fiber}g\n"
                f"• **Total Fat**: {recent_scan.fats}g (Saturated: {recent_scan.saturated_fat or 0}g)\n\n"
                f"*Note: Photo-based portion weights are visual estimates and depend on cooking oil/preparation.*"
            )
        return reply, "Verified from your saved Scan History."

    # 2. Food alternatives requested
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
                f"**{target.name}** ({target.protein}g protein, ₹{target.cost_per_serving_inr}) உணவுக்கு சிறந்த மாற்று உணவுகள்:\n\n{alt_lines}\n\n"
                f"மூலம்: {target.nutrition_source}",
                "Database-verified food comparison.",
            )
        if lang == "tanglish":
            return (
                f"**{target.name}** ({target.protein}g protein, ₹{target.cost_per_serving_inr})-ku nalla budget alternatives:\n\n{alt_lines}\n\n"
                f"Ungal dietary preference ({user.dietary_preference})-ku etha maari ithula ethavathu choose pannalam!",
                "Database-verified food comparison.",
            )
        return (
            f"Great balanced alternatives for **{target.name}** ({target.protein}g protein, {target.calories} kcal, ₹{target.cost_per_serving_inr}):\n\n{alt_lines}\n\n"
            f"*Source: {target.nutrition_source}*",
            "Database-verified food comparison.",
        )

    # 3. Specific database foods matched (single or comparison)
    if rag_foods:
        lines = []
        for f in rag_foods[:3]:
            ta_label = f" ({f.tamil_name})" if f.tamil_name else ""
            unsat = round(f.mufa + f.pufa, 1)
            lines.append(
                f"**{f.name}{ta_label}** — *{f.serving_size}* ({f.region_origin})\n"
                f"• Calories: **{f.calories} kcal** | Protein: **{f.protein}g** | Carbs: **{f.carbs}g** | Fiber: **{f.fiber}g**\n"
                f"• Fats: **{f.fats}g** (Unsaturated: {unsat}g, Saturated: {f.saturated_fat}g) | Est. Cost: **₹{f.cost_per_serving_inr}**\n"
                f"• Source: {f.nutrition_source}"
            )
        joined = "\n\n".join(lines)
        if lang == "ta":
            return (
                f"இதோ உங்கள் உணவின் ஊட்டச்சத்து விவரங்கள் (DHASA தரவுத்தளத்திலிருந்து):\n\n{joined}\n\n"
                f"இதற்கு மாற்று உணவுகள் அல்லது சமையல் குறிப்புகள் வேண்டுமா?",
                "Retrieved from verified food nutrition database.",
            )
        if lang == "tanglish":
            return (
                f"Intha food nutrition details DHASA database-la irunthu:\n\n{joined}\n\n"
                f"Ithukku alternative venuma, illa unga daily diet chart-la add pannalama?",
                "Retrieved from verified food nutrition database.",
            )
        return (
            f"Here are the verified nutrition details from the DHASA database:\n\n{joined}\n\n"
            f"Ask me if you'd like to compare this with another food or find affordable protein swaps!",
            "Retrieved from verified food nutrition database.",
        )

    # 4. General protein / budget / fiber query
    if asks_recommendations:
        top_affordable = (
            db.query(FoodItem)
            .filter(FoodItem.protein >= 10.0)
            .order_by(FoodItem.cost_per_10g_protein_inr.asc())
            .limit(5)
            .all()
        )
        list_str = "\n".join(
            f"• **{f.name}**{f' ({f.tamil_name})' if f.tamil_name else ''}: {f.protein}g protein | {f.calories} kcal | {f.fiber}g fiber | ₹{f.cost_per_serving_inr}"
            for f in top_affordable
        )
        if lang == "ta":
            return (
                f"குறைந்த செலவில் அதிக புரதம் தரும் சிறந்த உணவுகள் (உங்கள் இலக்கு: {user.daily_protein_target:.0f}g/நாள்):\n\n{list_str}",
                "Retrieved from verified food nutrition database.",
            )
        if lang == "tanglish":
            return (
                f"Budget-la high protein kidaikura best foods (unga daily target: {user.daily_protein_target:.0f}g protein):\n\n{list_str}\n\n"
                f"Veg, Egg, Non-Veg ethu venumo sollunga, athukku etha maari suggest panren!",
                "Retrieved from verified food nutrition database.",
            )
        return (
            f"Top affordable high-protein options from our database (aligned with your {user.daily_protein_target:.0f}g protein target):\n\n{list_str}",
            "Retrieved from verified food nutrition database.",
        )

    # 5. Friendly multilingual guidance when food wasn't recognized
    if lang == "ta":
        return (
            f"வணக்கம் {user.full_name}! நான் உங்கள் DHASA AI ஊட்டச்சத்து உதவியாளர். நீங்கள் கேட்ட உணவின் சரியான பெயரை (உதா: இட்லி, தோசை, சோயா, முட்டை, கொள்ளு, சாதம், சிக்கன்) குறிப்பிட்டால் அதன் சரியான கலோரி, புரதம் மற்றும் மாற்று உணவுகளை உடனே தருகிறேன்.",
            "No exact food match found; please specify the food name.",
        )
    if lang == "tanglish":
        return (
            f"Vanakkam {user.full_name}! Naan unga DHASA AI nutrition assistant. Specific-a oru food name (example: Idli, Dosa, Soya Chunks, Muttai, Kollu, Paneer, Salmon, Chicken Biryani) kettinganna exact calories, protein, fiber matrum budget alternatives solluren!",
            "No exact food match found; please specify the food name.",
        )
    return (
        f"Hello {user.full_name}! I'm DHASA AI, connected to our global & Tamil/Indian nutrition database. "
        "I couldn't match a specific food name in that message — try naming any dish in English, Tamil, or Tanglish "
        "(for example: *Idli*, *இட்லி*, *Soya Chunks*, *Muttai Dosa*, *Greek Salad*, or *ask about your scanned food*).",
        "No exact food match found; please specify the food name.",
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
    rag_foods = retrieve_matching_foods(clean_msg, db, limit=5)
    recent_scan = _get_recent_scan_context(user, db, scan_context_id)

    history_rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == user.id, ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )

    llm_reply = _call_hf_llm(clean_msg, lang, user, rag_foods, recent_scan, history_rows)
    if llm_reply:
        reply = llm_reply
        ai_mode = "hf_llm_rag"
        uncertainty_note = "AI response grounded in verified DHASA database records."
    else:
        reply, uncertainty_note = _synthesize_rag_reply(
            clean_msg, lang, user, rag_foods, recent_scan, history_rows, db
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

    db.add(
        ChatMessage(
            user_id=user.id,
            session_id=session_id,
            role="user",
            content=clean_msg,
            language_detected=lang,
            referenced_foods_json=json.dumps(ref_payload, ensure_ascii=False),
        )
    )
    db.add(
        ChatMessage(
            user_id=user.id,
            session_id=session_id,
            role="assistant",
            content=reply,
            language_detected=lang,
            referenced_foods_json=json.dumps(ref_payload, ensure_ascii=False),
        )
    )
    db.commit()

    return {
        "reply": reply,
        "language_detected": lang,
        "referenced_foods": ref_payload,
        "ai_mode": ai_mode,
        "uncertainty_note": uncertainty_note,
    }
