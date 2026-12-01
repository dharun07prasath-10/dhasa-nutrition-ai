import json
import random
from typing import List, Optional
from sqlalchemy.orm import Session
from ..models import FoodItem
from ..schemas import (
    DietChartGenerateRequest,
    DietChartResponse,
    DietChartSlot,
    DietChartReplaceMealRequest,
)


def _filter_by_diet(items: List[FoodItem], pref: str, allergies: List[str]) -> List[FoodItem]:
    pref_l = (pref or "all").lower()
    algs = [a.lower().strip() for a in (allergies or []) if a.strip()]
    filtered = []
    for item in items:
        diet = (item.dietary_type or "").lower()
        if pref_l == "vegan" and diet != "vegan":
            continue
        elif pref_l == "vegetarian" and diet in ("non-vegetarian", "egg-based"):
            continue
        elif pref_l == "egg-based" and diet == "non-vegetarian":
            continue

        name_l = item.name.lower()
        blocked = False
        for alg in algs:
            if alg in name_l or alg in (item.main_ingredients or "").lower():
                blocked = True
                break
        if not blocked:
            filtered.append(item)
    return filtered or items


def _slot_candidates(items: List[FoodItem], slot_name: str, region_style: str, budget_tier: str) -> List[FoodItem]:
    slot_keywords = {
        "Breakfast": ["idli", "dosa", "chilla", "oats", "oatmeal", "paratha", "omelette", "upma", "poha", "avocado", "smoothie", "pongal", "adai", "appam", "puttu", "ragi"],
        "Lunch": ["dal", "sambar", "khichdi", "pulao", "curry", "rajma", "rice", "biryani", "pasta", "quinoa", "burrito", "jollof", "couscous", "injera", "palak", "chicken", "fish", "salmon"],
        "Evening Snacks": ["sundal", "chaat", "peanuts", "roasted", "buttermilk", "sattu", "rasam", "yogurt", "curd", "fruit", "banana", "apple", "almonds", "edamame", "smoothie", "sprout"],
        "Dinner": ["poriyal", "bhurji", "wrap", "sukka", "tofu", "roti", "chapati", "salad", "soup", "ramen", "fish", "mackerel", "sardine", "paneer", "chana", "adai", "dal"],
    }
    kws = slot_keywords.get(slot_name, [])
    region_l = (region_style or "").lower()

    scored = []
    for item in items:
        name_l = item.name.lower()
        cuisine_l = (item.cuisine or "").lower()
        origin_l = (item.region_origin or "").lower()
        score = 0.0
        if any(k in name_l for k in kws):
            score += 4.0
        if region_l and (
            region_l in cuisine_l
            or region_l in origin_l
            or ("tamil" in region_l and ("tamil" in origin_l or "south" in origin_l))
            or ("global" in region_l)
        ):
            score += 2.5
        if budget_tier == "affordable" and item.cost_per_serving_inr <= 30.0:
            score += 2.0
        if item.protein >= 10.0:
            score += 1.5
        if item.fiber >= 3.0:
            score += 0.8
        scored.append((score + random.uniform(0, 1.2), item))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [pair[1] for pair in scored]


def _to_diet_slot(slot_name: str, item: FoodItem) -> DietChartSlot:
    try:
        subs = json.loads(item.budget_substitutions or "[]")
        if not isinstance(subs, list):
            subs = [str(subs)]
    except Exception:
        subs = []
    if not subs:
        subs = [f"Swap with Soya Chunks, Eggs, or Kala Chana for similar nutrition."]

    return DietChartSlot(
        slot=slot_name,
        food_id=item.id,
        name=item.name,
        tamil_name=item.tamil_name or "",
        portion=item.serving_size,
        image_url=item.image_url or "",
        dietary_type=item.dietary_type,
        calories=round(item.calories, 1),
        protein=round(item.protein, 1),
        carbs=round(item.carbs, 1),
        fats=round(item.fats, 1),
        fiber=round(item.fiber, 1),
        cost_inr=round(item.cost_per_serving_inr, 1),
        data_source=item.nutrition_source,
        substitutions=[str(s) for s in subs[:3]],
    )


def generate_balanced_diet_chart(req: DietChartGenerateRequest, db: Session) -> DietChartResponse:
    all_foods = db.query(FoodItem).all()
    safe_calories = max(1400.0, float(req.target_calories or 2000.0))
    safe_protein = max(45.0, float(req.target_protein or 90.0))
    eligible = _filter_by_diet(all_foods, req.dietary_preference, req.allergies or [])

    used_ids = set()
    meals: List[DietChartSlot] = []
    for slot_name in ("Breakfast", "Lunch", "Evening Snacks", "Dinner"):
        candidates = _slot_candidates(eligible, slot_name, req.region_style, req.budget_tier)
        chosen = next((c for c in candidates if c.id not in used_ids), candidates[0])
        used_ids.add(chosen.id)
        meals.append(_to_diet_slot(slot_name, chosen))

    tot_cal = round(sum(m.calories for m in meals), 1)
    tot_pro = round(sum(m.protein for m in meals), 1)
    tot_carb = round(sum(m.carbs for m in meals), 1)
    tot_fat = round(sum(m.fats for m in meals), 1)
    tot_fib = round(sum(m.fiber for m in meals), 1)
    tot_cost = round(sum(m.cost_inr for m in meals), 1)

    notes = [
        f"Balanced daily target ~{safe_calories:.0f} kcal and ~{safe_protein:.0f}g protein using whole foods from our verified database.",
        "Adjust portion sizes or add steamed vegetables/fruits to align comfortably with your appetite and energy needs.",
        "Hydrate with 2–3 liters of water across the day and vary protein sources (pulses, dairy/soya, eggs, or fish).",
    ]
    safety_note = (
        "DHASA AI promotes balanced, sustainable nutrition and avoids extreme calorie restriction. "
        "Consult a registered dietitian or physician for medical dietary conditions."
    )

    return DietChartResponse(
        title=f"{req.region_style} Balanced Diet Chart ({req.dietary_preference.title()})",
        dietary_preference=req.dietary_preference,
        region_style=req.region_style,
        budget_tier=req.budget_tier,
        meals=meals,
        total_calories=tot_cal,
        total_protein=tot_pro,
        total_carbs=tot_carb,
        total_fats=tot_fat,
        total_fiber=tot_fib,
        total_cost_inr=tot_cost,
        guidance_notes=notes,
        safety_note=safety_note,
    )


def replace_single_diet_slot(req: DietChartReplaceMealRequest, db: Session) -> DietChartSlot:
    all_foods = db.query(FoodItem).all()
    eligible = _filter_by_diet(all_foods, req.dietary_preference, [])
    excluded = {n.strip().lower() for n in (req.exclude_names or []) if n}
    excluded.add(req.current_food_name.strip().lower())

    candidates = _slot_candidates(eligible, req.slot, req.region_style, req.budget_tier)
    fresh = [c for c in candidates if c.name.strip().lower() not in excluded]
    chosen = fresh[0] if fresh else candidates[0]
    return _to_diet_slot(req.slot, chosen)
