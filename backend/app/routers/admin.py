import base64
import io
import json
from collections import Counter
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from PIL import Image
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
    now = datetime.utcnow()
    day_ago = now - timedelta(days=1)
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)

    return {
        "total_users": db.query(User).count(),
        "active_users": db.query(User).filter(User.account_status == "active").count(),
        "suspended_users": db.query(User).filter(User.account_status == "suspended").count(),
        "total_foods": db.query(FoodItem).count(),
        "verified_foods": db.query(FoodItem).filter(FoodItem.is_verified == True).count(),
        "total_scans": db.query(ScanHistory).count(),
        "daily_scans": db.query(ScanHistory).filter(ScanHistory.scanned_at >= day_ago).count(),
        "weekly_scans": db.query(ScanHistory).filter(ScanHistory.scanned_at >= week_ago).count(),
        "monthly_scans": db.query(ScanHistory).filter(ScanHistory.scanned_at >= month_ago).count(),
        "total_diet_charts": db.query(DietChart).count(),
    }


@router.get("/analytics")
def get_admin_analytics(
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Return real database-driven scanner analytics, trends, and category metrics."""
    now = datetime.utcnow()
    scans = db.query(ScanHistory).order_by(ScanHistory.scanned_at.desc()).all()
    users_by_id = {u.id: u for u in db.query(User).all()}

    successful_scans = sum(1 for s in scans if (s.scan_status or "success") == "success")
    uncertain_scans = sum(1 for s in scans if s.scan_status == "uncertain")
    failed_scans = sum(1 for s in scans if s.scan_status == "failed")

    confs = [float(s.confidence or 0.0) for s in scans if s.scan_status != "failed"]
    avg_confidence_pct = round((sum(confs) / len(confs)) * 100.0, 1) if confs else 0.0

    # Last 7 days daily scan series
    daily_counts = {}
    for offset in range(6, -1, -1):
        day_str = (now - timedelta(days=offset)).strftime("%Y-%m-%d")
        daily_counts[day_str] = 0
    for s in scans:
        if s.scanned_at:
            d_str = s.scanned_at.strftime("%Y-%m-%d")
            if d_str in daily_counts:
                daily_counts[d_str] += 1
    daily_scan_series = [{"date": d[-5:], "scans": c} for d, c in daily_counts.items()]

    # Frequently scanned foods
    food_counter = Counter(s.identified_food for s in scans if s.scan_status != "failed")
    frequently_scanned_foods = [
        {"name": name, "count": count} for name, count in food_counter.most_common(6)
    ]

    # Popular categories from scans (fallback to food DB category distribution if no scans yet)
    cat_counter = Counter(s.food_category or "General" for s in scans if s.food_category)
    if not cat_counter:
        cat_counter = Counter(f.category for f in db.query(FoodItem).all())
    popular_categories = [
        {"category": cat, "count": cnt} for cat, cnt in cat_counter.most_common(6)
    ]

    recent_scans = [
        {
            "id": s.id,
            "user_name": users_by_id[s.user_id].full_name if s.user_id in users_by_id else f"User #{s.user_id}",
            "user_email": users_by_id[s.user_id].email if s.user_id in users_by_id else "",
            "identified_food": s.identified_food,
            "food_category": s.food_category or "General",
            "scan_status": s.scan_status or "success",
            "scan_mode": s.scan_mode or "upload",
            "confidence": round((s.confidence or 0.0) * 100, 0),
            "calories": s.calories,
            "protein": s.protein,
            "scanned_at": s.scanned_at.isoformat() if s.scanned_at else "",
        }
        for s in scans[:15]
    ]

    return {
        "successful_scans": successful_scans,
        "uncertain_scans": uncertain_scans,
        "failed_scans": failed_scans,
        "avg_confidence_pct": avg_confidence_pct,
        "daily_scan_series": daily_scan_series,
        "frequently_scanned_foods": frequently_scanned_foods,
        "popular_categories": popular_categories,
        "recent_scans": recent_scans,
    }


@router.get("/users", response_model=List[AdminUserOut])
def list_users(
    search: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    role: Optional[str] = Query(None),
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
    if status and status != "all":
        query = query.filter(User.account_status == status)
    if role and role != "all":
        query = query.filter(User.role == role)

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


@router.get("/users/{user_id}/activity")
def get_user_activity(
    user_id: int,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found.")

    scans = (
        db.query(ScanHistory)
        .filter(ScanHistory.user_id == u.id)
        .order_by(ScanHistory.scanned_at.desc())
        .limit(20)
        .all()
    )
    charts = (
        db.query(DietChart)
        .filter(DietChart.user_id == u.id)
        .order_by(DietChart.created_at.desc())
        .limit(10)
        .all()
    )
    return {
        "user": {
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "role": u.role,
            "account_status": u.account_status,
            "created_at": u.created_at.isoformat() if u.created_at else None,
            "last_login": u.last_login.isoformat() if u.last_login else None,
            "dietary_preference": u.dietary_preference,
            "preferred_cuisine": u.preferred_cuisine,
        },
        "scans": [
            {
                "id": s.id,
                "identified_food": s.identified_food,
                "calories": s.calories,
                "protein": s.protein,
                "scan_status": s.scan_status or "success",
                "confidence": s.confidence,
                "scanned_at": s.scanned_at.isoformat() if s.scanned_at else "",
            }
            for s in scans
        ],
        "diet_charts": [
            {
                "id": c.id,
                "title": c.title,
                "created_at": c.created_at.isoformat() if c.created_at else "",
            }
            for c in charts
        ],
    }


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


@router.post("/upload-image")
async def admin_upload_food_image(
    file: UploadFile = File(...),
    admin: User = Depends(get_current_admin),
):
    """Compress uploaded food image into a persistent JPEG data URL for FoodItem.image_url."""
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Empty image uploaded.")
    try:
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        img.thumbnail((480, 360))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=82)
        b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        return {"image_url": f"data:image/jpeg;base64,{b64}"}
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image file.")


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
        magnesium_mg=req.magnesium_mg,
        zinc_mg=req.zinc_mg,
        vitamin_a_mcg=req.vitamin_a_mcg,
        vitamin_b_mg=req.vitamin_b_mg,
        vitamin_b12_mcg=req.vitamin_b12_mcg,
        vitamin_c_mg=req.vitamin_c_mg,
        vitamin_d_iu=req.vitamin_d_iu,
        vitamin_e_mg=req.vitamin_e_mg,
        vitamin_k_mcg=req.vitamin_k_mcg,
        water_g=req.water_g,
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
