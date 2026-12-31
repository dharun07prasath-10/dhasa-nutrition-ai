import base64
import io
import json
import re
from typing import List, Optional, Tuple
import requests
from PIL import Image
from sqlalchemy import or_
from sqlalchemy.orm import Session
from ..config import settings
from ..models import FoodItem, FoodAlias
from ml.camera_pipeline import (
    validate_image_quality,
    detect_non_food_subject,
    is_non_food_label,
    evaluate_prediction_uncertainty,
    UNCERTAINTY_MESSAGE,
)

FOOD_NAME_SYNONYMS = {
    "idli": "Steamed Idli",
    "இட்லி": "Steamed Idli",
    "masala dosa": "Masala Dosa",
    "egg dosa": "High-Protein Egg Dosa",
    "muttai dosa": "High-Protein Egg Dosa",
    "dosa": "Plain Rice & Urad Dal Dosa",
    "தோசை": "Plain Rice & Urad Dal Dosa",
    "sambar": "South Indian Toor Dal Sambar",
    "சாம்பார்": "South Indian Toor Dal Sambar",
    "pongal": "Ven Pongal",
    "பொங்கல்": "Ven Pongal",
    "curd rice": "Curd Rice",
    "thayir sadam": "Curd Rice",
    "egg": "Whole Chicken Egg (Boiled Large)",
    "boiled egg": "Whole Chicken Egg (Boiled Large)",
    "முட்டை": "Whole Chicken Egg (Boiled Large)",
    "muttai": "Whole Chicken Egg (Boiled Large)",
    "omelette": "Two-Egg Masala Omelette",
    "omelet": "Two-Egg Masala Omelette",
    "chicken biryani": "Chicken Biryani",
    "biryani": "Chicken Biryani",
    "பிரியாணி": "Chicken Biryani",
    "chicken": "Spiced Grilled Chicken Breast",
    "kozhi": "Spiced Grilled Chicken Breast",
    "fish": "Pan-Fried Sardines",
    "meen": "Pan-Fried Sardines",
    "மீன்": "Pan-Fried Sardines",
    "salmon": "Baked Atlantic Salmon Fillet",
    "sushi": "Salmon Nigiri Sushi",
    "ramen": "Chicken Ramen Noodle Soup",
    "noodles": "Vegetable Hakka Noodles",
    "hakka noodles": "Vegetable Hakka Noodles",
    "momos": "Steamed Chicken Dumplings / Momos",
    "dumplings": "Steamed Chicken Dumplings / Momos",
    "dal": "Homestyle Cooked Tadka Toor Dal",
    "paruppu": "Homestyle Cooked Tadka Toor Dal",
    "பருப்பு": "Homestyle Cooked Tadka Toor Dal",
    "lentil": "Homestyle Cooked Tadka Toor Dal",
    "soup": "Kollu Rasam",
    "rasam": "Kollu Rasam",
    "paneer": "Paneer Bhurji with 2 Phulkas",
    "palak paneer": "Palak Paneer",
    "பனீர்": "Paneer Bhurji with 2 Phulkas",
    "rajma": "Homestyle Cooked Rajma Masala",
    "chickpea": "Boiled Kala Chana Chaat",
    "chana": "Boiled Kala Chana Chaat",
    "kollu": "Kollu Sundal",
    "கொள்ளு": "Kollu Sundal",
    "brown rice": "Cooked Brown Rice",
    "white rice": "Steamed White Rice",
    "steamed rice": "Steamed White Rice",
    "rice": "Steamed White Rice",
    "சாதம்": "Steamed White Rice",
    "khichdi": "High-Protein Moong Dal & Rice Khichdi",
    "pancake": "Moong Dal Chilla with Mint Chutney",
    "tofu": "Pan-Seared Spiced Tofu Cubes",
    "soya": "Soya Chunks Poriyal",
    "சோயா": "Soya Chunks Poriyal",
    "yogurt": "Fresh Homemade Curd",
    "curd": "Fresh Homemade Curd",
    "தயிர்": "Fresh Homemade Curd",
    "thayir": "Fresh Homemade Curd",
    "peanut": "Dry Roasted Peanuts",
    "verkadalai": "Dry Roasted Peanuts",
    "வேர்க்கடலை": "Dry Roasted Peanuts",
    "almonds": "Raw Almonds",
    "almond": "Raw Almonds",
    "badam": "Raw Almonds",
    "பாதாம்": "Raw Almonds",
    "dates": "Medjool Dates",
    "raisins": "Seedless Raisins",
    "oats": "Rolled Oats",
    "porridge": "Ragi Koozh",
    "bread": "Whole Wheat Sandwich Bread",
    "chapati": "Whole Wheat Chapati",
    "roti": "Whole Wheat Chapati",
    "சப்பாத்தி": "Whole Wheat Chapati",
    "pasta": "Whole Wheat Pasta",
    "pizza": "Margherita Pizza",
    "burger": "Classic Vegetable Burger",
    "fries": "French Fries",
    "salad": "Mediterranean Greek Salad",
    "avocado": "Avocado Whole-Wheat Toast",
    "smoothie": "Peanut Butter Banana Milk Smoothie",
    "coffee": "South Indian Filter Coffee",
    "tea": "Unsweetened Brewed Green Tea",
    "coconut water": "Fresh Tender Coconut Water",
    "banana": "Fresh Banana",
    "apple": "Fresh Apple",
    "broccoli": "Steamed Broccoli Florets",
    "spinach": "Cooked Spinach",
    "keerai": "Cooked Spinach",
    "jollof": "West African Jollof Rice",
    "couscous": "Moroccan Couscous",
    "injera": "Ethiopian Injera",
    "bibimbap": "Korean Bibimbap",
    "kimchi": "Kimchi",
    "poha": "Poha",
    "upma": "Rava Upma",
    "ragi": "Ragi Koozh",
    "makhana": "Roasted Makhana",
    "cornflakes": "Unsweetened Cornflakes Cereal",
}


def food_model_to_dict(food: FoodItem) -> dict:
    return {
        "id": food.id,
        "name": food.name,
        "tamil_name": food.tamil_name or "",
        "alternative_names": food.alternative_names or "[]",
        "regional_names": food.regional_names or "[]",
        "region_origin": food.region_origin or "India",
        "category": food.category,
        "is_recipe": food.is_recipe,
        "serving_size": food.serving_size,
        "serving_weight_g": food.serving_weight_g,
        "measurement_unit": food.measurement_unit or "g",
        "weight_status": food.weight_status,
        "dietary_type": food.dietary_type,
        "calories": food.calories,
        "protein": food.protein,
        "carbs": food.carbs,
        "fats": food.fats,
        "fiber": food.fiber,
        "sugar": food.sugar,
        "added_sugar": food.added_sugar,
        "mufa": food.mufa,
        "pufa": food.pufa,
        "omega3": food.omega3,
        "omega6": food.omega6,
        "saturated_fat": food.saturated_fat,
        "trans_fat": food.trans_fat,
        "cholesterol_mg": food.cholesterol_mg,
        "sodium_mg": food.sodium_mg,
        "potassium_mg": food.potassium_mg,
        "calcium_mg": food.calcium_mg,
        "iron_mg": food.iron_mg,
        "magnesium_mg": food.magnesium_mg,
        "zinc_mg": food.zinc_mg,
        "vitamin_a_mcg": food.vitamin_a_mcg,
        "vitamin_b_mg": food.vitamin_b_mg,
        "vitamin_b12_mcg": food.vitamin_b12_mcg,
        "vitamin_c_mg": food.vitamin_c_mg,
        "vitamin_d_iu": food.vitamin_d_iu,
        "vitamin_e_mg": food.vitamin_e_mg,
        "vitamin_k_mcg": food.vitamin_k_mcg,
        "water_g": food.water_g,
        "cost_per_serving_inr": food.cost_per_serving_inr,
        "cost_per_100g_inr": food.cost_per_100g_inr,
        "cost_per_10g_protein_inr": food.cost_per_10g_protein_inr,
        "prep_time_minutes": food.prep_time_minutes,
        "cooking_time_minutes": food.cooking_time_minutes,
        "difficulty": food.difficulty,
        "cuisine": food.cuisine,
        "main_ingredients": food.main_ingredients,
        "recipe_instructions": food.recipe_instructions,
        "budget_substitutions": food.budget_substitutions,
        "cooking_tips": food.cooking_tips,
        "nutrition_source": food.nutrition_source,
        "is_verified": bool(food.is_verified),
        "missing_nutrients_note": food.missing_nutrients_note or "",
        "confidence_score": food.confidence_score,
        "image_url": food.image_url or "",
    }


def find_food_in_db(
    food_query: str,
    db: Session,
    preparation_style: Optional[str] = None,
) -> Tuple[Optional[dict], bool]:
    """Find best matching food in DB, optionally preferring raw/cooked/fried/processed variations."""
    q = (food_query or "").strip()
    if not q:
        first = db.query(FoodItem).order_by(FoodItem.id.asc()).first()
        return (food_model_to_dict(first), False) if first else (None, False)

    q_lower = q.lower()
    canonical_hint = None
    for syn_k, syn_v in sorted(FOOD_NAME_SYNONYMS.items(), key=lambda x: len(x[0]), reverse=True):
        if syn_k == q_lower or syn_k in q_lower:
            canonical_hint = syn_v
            break

    search_terms = [q]
    if canonical_hint and canonical_hint.lower() != q_lower:
        search_terms.append(canonical_hint)

    candidates: List[FoodItem] = []
    for term in search_terms:
        exact = db.query(FoodItem).filter(FoodItem.name.ilike(term)).all()
        if exact:
            candidates.extend(exact)
            break

    if not candidates:
        for term in search_terms:
            like_term = f"%{term}%"
            alias_ids = [
                row[0]
                for row in db.query(FoodAlias.food_item_id)
                .filter(FoodAlias.alias_name.ilike(like_term))
                .limit(6)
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
            matches = db.query(FoodItem).filter(or_(*filters)).limit(6).all()
            if matches:
                candidates.extend(matches)
                break

    if not candidates:
        tokens = [t for t in re.split(r"[\s,;+/]+", q_lower) if len(t) >= 3]
        for tok in tokens:
            like_tok = f"%{tok}%"
            matches = db.query(FoodItem).filter(
                or_(
                    FoodItem.name.ilike(like_tok),
                    FoodItem.alternative_names.ilike(like_tok),
                    FoodItem.tamil_name.ilike(like_tok),
                )
            ).limit(6).all()
            if matches:
                candidates.extend(matches)
                break

    if candidates:
        if preparation_style:
            prep_l = preparation_style.strip().lower()
            prep_match = next(
                (c for c in candidates if (c.weight_status or "").lower() == prep_l or prep_l in c.name.lower()),
                None,
            )
            if prep_match:
                return food_model_to_dict(prep_match), True
        return food_model_to_dict(candidates[0]), True

    fallback = db.query(FoodItem).order_by(FoodItem.id.asc()).first()
    return (food_model_to_dict(fallback), False) if fallback else (None, False)


def _call_hf_vlm_plate_detector(image_bytes: bytes) -> Optional[List[dict]]:
    if not settings.HUGGINGFACE_API_KEY:
        return None
    try:
        b64 = base64.b64encode(image_bytes).decode("utf-8")
        prompt = (
            "Identify all visible food items on this plate/image. "
            "Reply ONLY with valid JSON array, e.g. "
            '[{"name": "Steamed Idli", "portion_multiplier": 1.0, "confidence": 0.9}]. '
            "Be concise and use common dish names."
        )
        resp = requests.post(
            "https://router.huggingface.co/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.HUGGINGFACE_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.HF_VLM_MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                        ],
                    }
                ],
                "max_tokens": 220,
                "temperature": 0.1,
            },
            timeout=15,
        )
        if resp.status_code == 200:
            content = resp.json()["choices"][0]["message"]["content"]
            match = re.search(r"\[[\s\S]*\]", content)
            if match:
                parsed = json.loads(match.group(0))
                if isinstance(parsed, list) and parsed:
                    return parsed
    except Exception as exc:
        print(f"HF VLM notice: {exc}")
    return None


def call_huggingface_vision_api(image_bytes: bytes) -> list:
    if not settings.HUGGINGFACE_API_KEY:
        return []
    endpoints = [
        f"https://router.huggingface.co/hf-inference/models/{settings.HF_VISION_MODEL}",
        f"https://api-inference.huggingface.co/models/{settings.HF_VISION_MODEL}",
    ]
    headers = {"Authorization": f"Bearer {settings.HUGGINGFACE_API_KEY}", "Content-Type": "image/jpeg"}
    for api_url in endpoints:
        try:
            response = requests.post(api_url, headers=headers, data=image_bytes, timeout=12)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and data:
                    return data
        except Exception as exc:
            print(f"HF Vision endpoint notice ({api_url}): {exc}")
    return []


def _parse_multi_food_hint(hint: str) -> List[str]:
    parts = [p.strip() for p in re.split(r"[,+&]+|\band\b", hint, flags=re.IGNORECASE) if p.strip()]
    return parts[:6] if parts else [hint.strip()]


def identify_foods_from_image(
    image_bytes: bytes,
    db: Session,
    custom_hint: Optional[str] = None,
    filename: Optional[str] = None,
    preparation_style: Optional[str] = None,
) -> Tuple[List[dict], bool]:
    if not (custom_hint and custom_hint.strip()):
        quality = validate_image_quality(image_bytes)
        if not quality["ok"]:
            raise ValueError(quality["reason"])
        non_food_reason = detect_non_food_subject(image_bytes)
        if non_food_reason:
            raise ValueError(non_food_reason)

    if custom_hint and custom_hint.strip():
        parts = _parse_multi_food_hint(custom_hint.strip())
        detected = []
        any_unmatched = False
        for p in parts:
            food_rec, matched = find_food_in_db(p, db, preparation_style=preparation_style)
            if food_rec:
                detected.append({
                    "food": food_rec,
                    "confidence": 0.94 if matched else 0.45,
                    "multiplier": 1.0,
                })
                if not matched:
                    any_unmatched = True
        if detected:
            return detected, any_unmatched

    vlm_items = _call_hf_vlm_plate_detector(image_bytes)
    if vlm_items:
        detected = []
        any_uncertain = False
        for item in vlm_items[:5]:
            raw_name = str(item.get("name", "")).strip()
            if not raw_name:
                continue
            food_rec, matched = find_food_in_db(raw_name, db, preparation_style=preparation_style)
            conf = float(item.get("confidence", 0.82))
            mult = max(0.25, min(5.0, float(item.get("portion_multiplier", 1.0))))
            if food_rec:
                detected.append({
                    "food": food_rec,
                    "confidence": conf if matched else min(conf, 0.58),
                    "multiplier": mult,
                })
                if not matched or conf < 0.75:
                    any_uncertain = True
        if detected:
            return detected, any_uncertain

    vit_results = call_huggingface_vision_api(image_bytes)
    if isinstance(vit_results, list) and len(vit_results) > 0 and isinstance(vit_results[0], dict):
        top_label = vit_results[0].get("label", "").lower()
        confidence = float(vit_results[0].get("score", 0.80))
        food_rec, matched = find_food_in_db(top_label, db, preparation_style=preparation_style)
        if food_rec and matched:
            return [{"food": food_rec, "confidence": confidence, "multiplier": 1.0}], confidence < 0.75

    if filename:
        stem = re.sub(r"\.[a-zA-Z0-9]+$", "", filename).replace("_", " ").replace("-", " ").strip()
        if stem and not any(g in stem.lower() for g in ("camera", "capture", "image", "img", "photo", "screenshot", "plate")):
            food_rec, matched = find_food_in_db(stem, db, preparation_style=preparation_style)
            if food_rec and matched:
                return [{"food": food_rec, "confidence": 0.70, "multiplier": 1.0}], True

    guessed_name = "Homestyle Cooked Tadka Toor Dal"
    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        image.thumbnail((100, 100))
        pixels = list(image.getdata())
        avg_r = sum(p[0] for p in pixels) / len(pixels)
        avg_g = sum(p[1] for p in pixels) / len(pixels)
        avg_b = sum(p[2] for p in pixels) / len(pixels)
        if avg_r > 185 and avg_g > 185 and avg_b > 175:
            guessed_name = "Steamed Idli (2 Medium Pieces)"
        elif avg_r > 160 and avg_g > 130 and avg_b < 100:
            guessed_name = "Plain Rice & Urad Dal Dosa (1 Crispy Crepe)"
        elif avg_g > avg_r and avg_g > avg_b:
            guessed_name = "Moong Dal Chilla with Mint Chutney"
        elif avg_r > 120 and avg_g < 100 and avg_b < 80:
            guessed_name = "Soya Chunks Poriyal (Tamil Spiced Soya Dry Fry)"
    except Exception:
        pass

    food_rec, _ = find_food_in_db(guessed_name, db, preparation_style=preparation_style)
    return [{"food": food_rec, "confidence": 0.48, "multiplier": 1.0}], True


def generate_health_report(food_data: dict, portion_multiplier: float = 1.0) -> dict:
    protein = (food_data.get("protein") or 0) * portion_multiplier
    sodium = (food_data.get("sodium_mg") or 0) * portion_multiplier
    sat_fat = (food_data.get("saturated_fat") or 0) * portion_multiplier
    sugar = (food_data.get("sugar") or 0) * portion_multiplier
    fiber = (food_data.get("fiber") or 0) * portion_multiplier
    omega3 = (food_data.get("omega3") or 0) * portion_multiplier

    benefits = []
    concerns = []
    status = "GREEN"
    highlight = "Nutritious & Balanced"

    if protein >= 15.0:
        benefits.append(f"High Protein ({protein:.1f}g): Supports muscle repair and satiety.")
        highlight = "High Protein Choice"
    elif protein >= 8.0:
        benefits.append(f"Moderate Protein ({protein:.1f}g): Contributes steadily to daily protein goals.")

    if fiber >= 5.0:
        benefits.append(f"Rich in Fiber ({fiber:.1f}g): Supports digestive health and steady energy release.")

    if omega3 >= 0.4:
        benefits.append(f"Good Omega-3 ({omega3:.2f}g): Supports heart and joint health.")

    if sodium > 650.0:
        status = "RED"
        highlight = "High Sodium Content"
        concerns.append(f"High Sodium ({sodium:.0f}mg): Keep daily sodium under 2000mg and stay hydrated.")
    elif sodium > 380.0:
        status = "YELLOW"
        highlight = "Moderate Sodium"
        concerns.append(f"Moderate Sodium ({sodium:.0f}mg): Balance with low-sodium vegetables or fruits.")

    if sat_fat > 8.0:
        if status != "RED":
            status = "YELLOW"
            highlight = "Elevated Saturated Fat"
        concerns.append(f"Saturated Fat ({sat_fat:.1f}g): Enjoy within balanced daily fat limits.")

    if sugar > 16.0:
        if status != "RED":
            status = "YELLOW"
            highlight = "Notable Sugar Content"
        concerns.append(f"Sugars ({sugar:.1f}g): Note contribution to daily sugar intake.")

    allergens = []
    name_lower = (food_data.get("name") or "").lower()
    if any(k in name_lower for k in ("soya", "tofu", "soy", "edamame")):
        allergens.append("Soy")
    if any(k in name_lower for k in ("milk", "paneer", "curd", "yogurt", "feta", "pizza", "pongal")):
        allergens.append("Dairy (Lactose / Milk Protein)")
    if "egg" in name_lower:
        allergens.append("Egg")
    if any(k in name_lower for k in ("peanut", "almond")):
        allergens.append("Nuts / Peanuts")
    if any(k in name_lower for k in ("fish", "sardine", "mackerel", "nethili", "salmon", "sushi", "rohu")):
        allergens.append("Fish & Seafood")
    if any(k in name_lower for k in ("wheat", "dalia", "atta", "pasta", "pizza", "chapati", "roti", "ramen", "couscous", "bread")):
        allergens.append("Gluten (Wheat)")

    explanation = (
        f"This serving provides {protein:.1f}g protein and {fiber:.1f}g fiber. "
        + ("Contains beneficial unsaturated fats (MUFA/PUFA). " if ((food_data.get("mufa") or 0) + (food_data.get("pufa") or 0)) > 2.0 else "")
        + "Nutrition values come from verified food composition databases or ingredient estimates."
    )

    return {
        "status": status,
        "nutrient_highlight": highlight,
        "explanation": explanation,
        "benefits": benefits or ["Balanced whole-food energy contribution."],
        "concerns": concerns or ["No notable nutrient concerns within typical daily limits."],
        "allergens": allergens or ["None identified from primary ingredient profile."],
    }


def get_high_protein_alternatives(current_food: dict, db: Session) -> list:
    curr_prot = current_food.get("protein", 10.0)
    curr_id = current_food.get("id")
    candidates = (
        db.query(FoodItem)
        .filter(FoodItem.protein > 0)
        .order_by(FoodItem.cost_per_10g_protein_inr.asc())
        .limit(30)
        .all()
    )
    alternatives = []
    for c in candidates:
        if c.id != curr_id and c.protein >= curr_prot:
            alternatives.append({
                "name": c.name,
                "protein": c.protein,
                "cost_per_serving": c.cost_per_serving_inr,
                "saving_tip": f"₹{c.cost_per_10g_protein_inr:.2f} per 10g protein • {c.protein:.1f}g protein/serving.",
            })
            if len(alternatives) >= 3:
                break
    return alternatives


def get_recommended_recipes_for_food(food_item: dict, db: Session) -> list:
    food_name = (food_item.get("name") or "").lower()
    all_recipes = db.query(FoodItem).filter(FoodItem.is_recipe == True).all()
    keywords = ["soya", "egg", "dal", "chana", "paneer", "kollu", "fish", "chicken", "oats", "sattu", "dosa", "idli", "tofu"]
    matched_kw = next((kw for kw in keywords if kw in food_name), None)

    recipes = []
    seen_ids = set()
    for r in all_recipes:
        if matched_kw and (matched_kw in r.name.lower() or matched_kw in (r.main_ingredients or "").lower()):
            seen_ids.add(r.id)
            recipes.append({
                "id": r.id,
                "name": r.name,
                "protein": r.protein,
                "cost_inr": r.cost_per_serving_inr,
                "prep_time": r.prep_time_minutes + r.cooking_time_minutes,
                "cuisine": r.cuisine,
                "difficulty": r.difficulty,
            })
            if len(recipes) >= 4:
                return recipes

    for r in sorted(all_recipes, key=lambda x: x.protein, reverse=True):
        if r.id not in seen_ids:
            recipes.append({
                "id": r.id,
                "name": r.name,
                "protein": r.protein,
                "cost_inr": r.cost_per_serving_inr,
                "prep_time": r.prep_time_minutes + r.cooking_time_minutes,
                "cuisine": r.cuisine,
                "difficulty": r.difficulty,
            })
            if len(recipes) >= 4:
                break
    return recipes
