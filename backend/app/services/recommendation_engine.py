import json
from sqlalchemy.orm import Session
from ..models import FoodItem
from ..schemas import RecommendationRequest, RecommendationResponse, RecommendedMealItem

TAMIL_CUISINE_HIGHLIGHTS = [
    "Kollu (Horse Gram) Sundal & Rasam: Traditional Tamil fiber & calcium powerhouse.",
    "Muttai Dosa (Egg Dosa): Adds complete animal protein to crispy dosa with minimal prep.",
    "Soya Chunks Poriyal: Chettinad-spiced plant protein giving ~25g protein at ~₹11/serving.",
    "Adai & Avial: Multi-lentil crepe delivering 3x the protein of plain white-rice dosa.",
    "Neer Mor & Sprouted Moong: Probiotic gut support + light plant protein.",
]

BUDGET_FRIENDLY_TIPS = [
    "Affordable everyday proteins: Eggs, Soya Chunks, Lentils (Toor/Moong/Masoor Dal), Kala Chana, Rajma, Paneer, Curd, Peanuts & Sprouted Moong.",
    "Pair grains (idli, dosa, rice, chapati) with dals, sundal, or eggs for complete amino acid balance.",
    "Choose whole eggs rather than discarding yolks to retain fat-soluble vitamins and choline.",
    "Avoid extreme crash diets — combine steady protein, high fiber, and colorful vegetables.",
]


def generate_ai_recommendations(req: RecommendationRequest, db: Session) -> RecommendationResponse:
    """Generate practical, balanced food recommendations directly from the live food database."""
    all_items = db.query(FoodItem).all()
    matched_meals = []

    pref = (req.dietary_preference or "all").lower()
    user_allergies = [a.lower().strip() for a in (req.allergies or []) if a]
    available_ingrs = [ing.lower().strip() for ing in (req.available_ingredients or []) if ing]
    cuisine_pref = (req.preferred_cuisine or "").lower()
    max_time = req.available_cooking_time or 60

    min_prot = 10.0
    if any(t in (req.preferred_protein_range or "") for t in ("20g", "25g", "30g")):
        min_prot = 14.0

    for r in all_items:
        diet = (r.dietary_type or "").lower()
        if pref == "vegan" and diet != "vegan":
            continue
        elif pref == "vegetarian" and diet in ("non-vegetarian", "egg-based"):
            continue
        elif pref == "egg-based" and diet == "non-vegetarian":
            continue

        r_name = r.name.lower()
        r_ings = (r.main_ingredients or "").lower()
        if any(alg in r_name or alg in r_ings for alg in user_allergies):
            continue

        total_time = (r.prep_time_minutes or 5) + (r.cooking_time_minutes or 10)
        if r.is_recipe and total_time > max_time + 15:
            continue

        score = 0.0
        reason_parts = []
        if r.is_recipe:
            score += 1.5
        if cuisine_pref and (cuisine_pref in (r.cuisine or "").lower() or cuisine_pref in (r.region_origin or "").lower()):
            score += 2.5
            reason_parts.append(f"Matches {r.cuisine} style")
        if r.protein >= min_prot:
            score += 2.5
            reason_parts.append(f"High protein ({r.protein:.1f}g)")
        if r.fiber >= 4.0:
            score += 1.5
            reason_parts.append(f"Fiber-rich ({r.fiber:.1f}g)")
        if r.cost_per_serving_inr <= 30.0:
            score += 2.0
            reason_parts.append(f"Affordable (₹{r.cost_per_serving_inr:.0f}/serving)")

        for ing in available_ingrs:
            if ing in r_name or ing in r_ings:
                score += 3.0
                reason_parts.append(f"Uses '{ing}'")

        try:
            subs = json.loads(r.budget_substitutions or "[]")
        except Exception:
            subs = ["Pair with dal, curd, peanuts, or eggs for balanced nutrition."]
        try:
            ings_list = json.loads(r.main_ingredients or "[]")
        except Exception:
            ings_list = [r.name]

        matched_meals.append({
            "meal": RecommendedMealItem(
                id=r.id,
                name=r.name,
                tamil_name=r.tamil_name or "",
                category=r.category,
                dietary_type=r.dietary_type,
                region_origin=r.region_origin or "India",
                calories=r.calories,
                protein=r.protein,
                carbs=r.carbs,
                fats=r.fats,
                fiber=r.fiber,
                cost_inr=r.cost_per_serving_inr,
                prep_time=total_time,
                image_url=r.image_url or "",
                match_reason="; ".join(reason_parts) or "Balanced protein and fiber option.",
                budget_substitutions=subs if isinstance(subs, list) else [str(subs)],
                ingredients=ings_list if isinstance(ings_list, list) else [str(ings_list)],
            ),
            "score": score,
        })

    matched_meals.sort(key=lambda x: x["score"], reverse=True)
    selected_meals = [m["meal"] for m in matched_meals[:8]]

    total_cost = sum(m.cost_inr for m in selected_meals[:3])
    total_protein = sum(m.protein for m in selected_meals[:3])
    utilization_pct = min(100.0, (total_cost / max(req.daily_budget_inr, 1.0)) * 100.0)

    return RecommendationResponse(
        recommended_meals=selected_meals,
        daily_budget_utilization=round(utilization_pct, 1),
        protein_total_est=round(total_protein, 1),
        budget_friendly_tips=BUDGET_FRIENDLY_TIPS,
        tamil_cuisine_highlights=TAMIL_CUISINE_HIGHLIGHTS,
    )
