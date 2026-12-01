import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session
from ..auth import get_current_admin
from ..database import get_db
from ..global_foods import extract_aliases_for_food
from ..models import User, FoodItem, FoodAlias, ScanHistory, DietChart
from ..schemas import (
    AdminUserOut,
    AdminUserUpdate,
    FoodItemOut,
    FoodItemCreate,
    FoodItemUpdate,
)

router = APIRouter(prefix="/admin", tags=["Admin Management"])


def _sync_food_aliases(food: FoodItem, db: Session) -> None:
    db.query(FoodAlias).filter(FoodAlias.food_item_id == food.id).delete()
    food_dict = {
        "name": food.name,
        "tamil_name": food.tamil_name,
        "alternative_names": food.alternative_names,
        "regional_names": food.regional_names,
    }
    for alias_name, lang in extract_aliases_for_food(food_dict):
        db.add(FoodAlias(food_item_id=food.id, alias_name=alias_name, language=lang))


@router.get("/stats")
def get_admin_stats(
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    return {
        "total_users": db.query(User).count(),
        "active_users": db.query(User).filter(User.account_status == "active").count(),
        "suspended_users": db.query(User).filter(User.account_status == "suspended").count(),
        "total_foods": db.query(FoodItem).count(),
        "verified_foods": db.query(FoodItem).filter(FoodItem.is_verified == True).count(),
        "total_scans": db.query(ScanHistory).count(),
        "total_diet_charts": db.query(DietChart).count(),
    }


@router.get("/users", response_model=List[AdminUserOut])
def list_users(
    search: Optional[str] = Query(None),
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    query = db.query(User)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                User.full_name.ilike(term),
                User.email.ilike(term),
                User.username.ilike(term),
            )
        )
    users = query.order_by(User.created_at.desc()).all()

    result = []
    for u in users:
        scan_count = db.query(ScanHistory).filter(ScanHistory.user_id == u.id).count()
        chart_count = db.query(DietChart).filter(DietChart.user_id == u.id).count()
        result.append(
            AdminUserOut(
                id=u.id,
                username=u.username,
                email=u.email,
                full_name=u.full_name,
                role=u.role,
                account_status=u.account_status,
                created_at=u.created_at,
                last_login=u.last_login,
                dietary_preference=u.dietary_preference,
                preferred_cuisine=u.preferred_cuisine,
                scan_count=scan_count,
                diet_chart_count=chart_count,
            )
        )
    return result


@router.get("/users/{user_id}", response_model=AdminUserOut)
def get_user_detail(
    user_id: int,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found.")
    return AdminUserOut(
        id=u.id,
        username=u.username,
        email=u.email,
        full_name=u.full_name,
        role=u.role,
        account_status=u.account_status,
        created_at=u.created_at,
        last_login=u.last_login,
        dietary_preference=u.dietary_preference,
        preferred_cuisine=u.preferred_cuisine,
        scan_count=db.query(ScanHistory).filter(ScanHistory.user_id == u.id).count(),
        diet_chart_count=db.query(DietChart).filter(DietChart.user_id == u.id).count(),
    )


@router.patch("/users/{user_id}", response_model=AdminUserOut)
def update_user_account(
    user_id: int,
    updates: AdminUserUpdate,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found.")

    if updates.account_status is not None:
        if updates.account_status not in ("active", "suspended"):
            raise HTTPException(status_code=400, detail="account_status must be 'active' or 'suspended'.")
        if u.id == admin.id and updates.account_status != "active":
            raise HTTPException(status_code=400, detail="Administrators cannot suspend their own account.")
        u.account_status = updates.account_status

    if updates.role is not None:
        if updates.role not in ("user", "admin"):
            raise HTTPException(status_code=400, detail="role must be 'user' or 'admin'.")
        if u.id == admin.id and updates.role != "admin":
            raise HTTPException(status_code=400, detail="Administrators cannot remove their own admin role.")
        u.role = updates.role

    if updates.full_name is not None and updates.full_name.strip():
        u.full_name = updates.full_name.strip()

    db.commit()
    db.refresh(u)
    return AdminUserOut(
        id=u.id,
        username=u.username,
        email=u.email,
        full_name=u.full_name,
        role=u.role,
        account_status=u.account_status,
        created_at=u.created_at,
        last_login=u.last_login,
        dietary_preference=u.dietary_preference,
        preferred_cuisine=u.preferred_cuisine,
        scan_count=db.query(ScanHistory).filter(ScanHistory.user_id == u.id).count(),
        diet_chart_count=db.query(DietChart).filter(DietChart.user_id == u.id).count(),
    )


@router.post("/foods", response_model=FoodItemOut)
def admin_create_food(
    req: FoodItemCreate,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    clean_name = req.name.strip()
    if db.query(FoodItem).filter(FoodItem.name.ilike(clean_name)).first():
        raise HTTPException(status_code=400, detail="A food item with this name already exists.")

    weight = max(1.0, float(req.serving_weight_g or 100.0))
    cost = max(0.5, float(req.cost_per_serving_inr or 20.0))
    cost_100g = round((cost / weight) * 100.0, 2)
    cost_10g_p = round((cost / max(req.protein, 0.5)) * 10.0, 2) if req.protein > 0 else 99.0

    new_food = FoodItem(
        name=clean_name,
        tamil_name=(req.tamil_name or "").strip(),
        alternative_names=json.dumps(req.alternative_names or [], ensure_ascii=False),
        regional_names=json.dumps(req.regional_names or [], ensure_ascii=False),
        region_origin=req.region_origin or "Global",
        category=req.category,
        is_recipe=req.is_recipe,
        serving_size=req.serving_size,
        serving_weight_g=weight,
        measurement_unit=req.measurement_unit or "g",
        weight_status=req.weight_status,
        dietary_type=req.dietary_type.lower(),
        calories=req.calories,
        protein=req.protein,
        carbs=req.carbs,
        fats=req.fats,
        fiber=req.fiber,
        sugar=req.sugar,
        added_sugar=req.added_sugar,
        mufa=req.mufa,
        pufa=req.pufa,
        omega3=req.omega3,
        omega6=req.omega6,
        saturated_fat=req.saturated_fat,
        trans_fat=req.trans_fat,
        cholesterol_mg=req.cholesterol_mg,
        sodium_mg=req.sodium_mg,
        potassium_mg=req.potassium_mg,
        calcium_mg=req.calcium_mg,
        iron_mg=req.iron_mg,
        vitamin_a_mcg=req.vitamin_a_mcg,
        vitamin_c_mg=req.vitamin_c_mg,
        vitamin_d_iu=req.vitamin_d_iu,
        vitamin_b12_mcg=req.vitamin_b12_mcg,
        magnesium_mg=req.magnesium_mg,
        cost_per_serving_inr=cost,
        cost_per_100g_inr=cost_100g,
        cost_per_10g_protein_inr=cost_10g_p,
        cuisine=req.cuisine,
        nutrition_source=req.nutrition_source,
        is_verified=req.is_verified,
        missing_nutrients_note=req.missing_nutrients_note or "",
        image_url=req.image_url or "",
        cooking_tips=req.cooking_tips or "",
    )
    db.add(new_food)
    db.commit()
    db.refresh(new_food)
    _sync_food_aliases(new_food, db)
    db.commit()
    return new_food


@router.put("/foods/{food_id}", response_model=FoodItemOut)
def admin_update_food(
    food_id: int,
    updates: FoodItemUpdate,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    food = db.query(FoodItem).filter(FoodItem.id == food_id).first()
    if not food:
        raise HTTPException(status_code=404, detail="Food item not found.")

    data = updates.model_dump(exclude_unset=True)
    for key in ("alternative_names", "regional_names"):
        if key in data and data[key] is not None:
            data[key] = json.dumps(data[key], ensure_ascii=False)

    for k, v in data.items():
        setattr(food, k, v)

    if food.serving_weight_g > 0:
        food.cost_per_100g_inr = round((food.cost_per_serving_inr / food.serving_weight_g) * 100.0, 2)
    if food.protein > 0:
        food.cost_per_10g_protein_inr = round((food.cost_per_serving_inr / food.protein) * 10.0, 2)

    _sync_food_aliases(food, db)
    db.commit()
    db.refresh(food)
    return food


@router.delete("/foods/{food_id}")
def admin_delete_food(
    food_id: int,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    food = db.query(FoodItem).filter(FoodItem.id == food_id).first()
    if not food:
        raise HTTPException(status_code=404, detail="Food item not found.")
    db.delete(food)
    db.commit()
    return {"message": f"Deleted '{food.name}'.", "deleted": True}
