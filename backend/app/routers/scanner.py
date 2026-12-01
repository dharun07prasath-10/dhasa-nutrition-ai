import json
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User, ScanHistory
from ..auth import get_current_user
from ..schemas import (
    ScannerResult,
    PortionOption,
    RecognizedPlateItem,
    MultiScanConfirmRequest,
)
from ..services.hf_vision import (
    identify_foods_from_image,
    find_food_in_db,
    generate_health_report,
    get_high_protein_alternatives,
    get_recommended_recipes_for_food,
)

router = APIRouter(prefix="/scanner", tags=["AI Food Scanner"])

SUMMED_FIELDS = [
    "calories", "protein", "carbs", "fats", "fiber", "sugar", "added_sugar",
    "mufa", "pufa", "omega3", "omega6", "saturated_fat", "trans_fat",
    "cholesterol_mg", "sodium_mg", "potassium_mg", "calcium_mg", "iron_mg",
    "vitamin_a_mcg", "vitamin_c_mg", "vitamin_d_iu", "vitamin_b12_mcg", "magnesium_mg",
]


def _build_scanner_result(
    detected_items: List[dict],
    db: Session,
    user: User,
    scan_mode: str = "upload",
    needs_confirmation: bool = False,
    save_history: bool = True,
    existing_scan_id: Optional[int] = None,
    is_corrected: bool = False,
) -> ScannerResult:
    totals = {k: 0.0 for k in SUMMED_FIELDS}
    total_weight_g = 0.0
    recognized_plate_items: List[RecognizedPlateItem] = []
    sources = []
    missing_notes = []

    for entry in detected_items:
        f = entry["food"]
        mult = max(0.1, float(entry.get("multiplier", 1.0)))
        conf = float(entry.get("confidence", 0.85))
        weight_g = round(float(f.get("serving_weight_g", 100.0)) * mult, 1)
        total_weight_g += weight_g

        for field in SUMMED_FIELDS:
            totals[field] += float(f.get(field, 0.0)) * mult

        if f.get("nutrition_source") and f["nutrition_source"] not in sources:
            sources.append(f["nutrition_source"])
        if f.get("missing_nutrients_note") and f["missing_nutrients_note"] not in missing_notes:
            missing_notes.append(f["missing_nutrients_note"])

        mufa_v = round(float(f.get("mufa", 0.0)) * mult, 2)
        pufa_v = round(float(f.get("pufa", 0.0)) * mult, 2)
        recognized_plate_items.append(
            RecognizedPlateItem(
                food_id=f.get("id"),
                name=f["name"],
                tamil_name=f.get("tamil_name", ""),
                image_url=f.get("image_url", ""),
                confidence=round(conf, 2),
                portion_multiplier=round(mult, 2),
                estimated_weight_g=weight_g,
                serving_label=f"{weight_g:.0f}{f.get('measurement_unit', 'g')} ({f.get('weight_status', 'cooked')})",
                calories=round(float(f.get("calories", 0.0)) * mult, 1),
                protein=round(float(f.get("protein", 0.0)) * mult, 1),
                carbs=round(float(f.get("carbs", 0.0)) * mult, 1),
                fats=round(float(f.get("fats", 0.0)) * mult, 1),
                fiber=round(float(f.get("fiber", 0.0)) * mult, 1),
                saturated_fat=round(float(f.get("saturated_fat", 0.0)) * mult, 2),
                unsaturated_fat=round(mufa_v + pufa_v, 2),
                sugar=round(float(f.get("sugar", 0.0)) * mult, 1),
                sodium_mg=round(float(f.get("sodium_mg", 0.0)) * mult, 0),
                data_source=f.get("nutrition_source", ""),
                is_verified=bool(f.get("is_verified", True)),
            )
        )

    primary = detected_items[0]["food"]
    is_multi = len(detected_items) > 1
    combined_name = (
        " + ".join(item.name for item in recognized_plate_items)
        if is_multi
        else primary["name"]
    )
    avg_conf = sum(item.confidence for item in recognized_plate_items) / max(len(recognized_plate_items), 1)
    primary_mult = float(detected_items[0].get("multiplier", 1.0))

    # Build combined nutrition dict for health report
    combined_food_dict = dict(primary)
    combined_food_dict["name"] = combined_name
    for field in SUMMED_FIELDS:
        combined_food_dict[field] = totals[field]

    health_assessment = generate_health_report(combined_food_dict, 1.0)
    alternatives = get_high_protein_alternatives(primary, db)
    recipes = get_recommended_recipes_for_food(primary, db)

    base_weight = max(float(primary.get("serving_weight_g", 100.0)), 1.0)
    portion_options = [
        PortionOption(label="Half Portion (0.5x)", multiplier=0.5, weight_g=round(base_weight * 0.5, 0)),
        PortionOption(label="Standard Serving (1x)", multiplier=1.0, weight_g=round(base_weight, 0)),
        PortionOption(label="Medium Portion (1.5x)", multiplier=1.5, weight_g=round(base_weight * 1.5, 0)),
        PortionOption(label="Large Portion (2x)", multiplier=2.0, weight_g=round(base_weight * 2.0, 0)),
    ]

    serving_label = (
        f"{total_weight_g:.0f}g total ({len(recognized_plate_items)} items)"
        if is_multi
        else f"{total_weight_g:.0f}{primary.get('measurement_unit', 'g')} ({primary.get('weight_status', 'cooked')})"
    )

    uncertainty_note = (
        "Recognition confidence is moderate/uncertain — please confirm or correct the food item(s) and serving size before relying on these values."
        if needs_confirmation
        else "Portion weights from photos are visual estimates; actual calories, oil, and sodium vary by preparation. Edit the serving size or food name below if needed."
    )

    scan_id = existing_scan_id
    if save_history:
        items_payload = json.dumps([item.model_dump() for item in recognized_plate_items])
        if existing_scan_id:
            scan_log = db.query(ScanHistory).filter(
                ScanHistory.id == existing_scan_id,
                ScanHistory.user_id == user.id,
            ).first()
        else:
            scan_log = None

        if scan_log:
            scan_log.food_item_id = primary.get("id")
            scan_log.identified_food = combined_name[:150]
            scan_log.confidence = round(avg_conf, 2)
            scan_log.portion_weight_g = round(total_weight_g, 1)
            scan_log.serving_size_label = serving_label[:100]
            scan_log.recognized_items_json = items_payload
            scan_log.is_corrected = is_corrected
            scan_log.calories = round(totals["calories"], 1)
            scan_log.protein = round(totals["protein"], 1)
            scan_log.carbs = round(totals["carbs"], 1)
            scan_log.fats = round(totals["fats"], 1)
            scan_log.fiber = round(totals["fiber"], 1)
            scan_log.sugar = round(totals["sugar"], 1)
            scan_log.saturated_fat = round(totals["saturated_fat"], 2)
            scan_log.mufa = round(totals["mufa"], 2)
            scan_log.pufa = round(totals["pufa"], 2)
            scan_log.sodium_mg = round(totals["sodium_mg"], 0)
            scan_log.uncertainty_note = uncertainty_note
        else:
            scan_log = ScanHistory(
                user_id=user.id,
                food_item_id=primary.get("id"),
                identified_food=combined_name[:150],
                confidence=round(avg_conf, 2),
                portion_weight_g=round(total_weight_g, 1),
                serving_size_label=serving_label[:100],
                scan_mode=scan_mode,
                recognized_items_json=items_payload,
                is_corrected=is_corrected,
                calories=round(totals["calories"], 1),
                protein=round(totals["protein"], 1),
                carbs=round(totals["carbs"], 1),
                fats=round(totals["fats"], 1),
                fiber=round(totals["fiber"], 1),
                sugar=round(totals["sugar"], 1),
                saturated_fat=round(totals["saturated_fat"], 2),
                mufa=round(totals["mufa"], 2),
                pufa=round(totals["pufa"], 2),
                sodium_mg=round(totals["sodium_mg"], 0),
                uncertainty_note=uncertainty_note,
            )
            db.add(scan_log)
        db.commit()
        db.refresh(scan_log)
        scan_id = scan_log.id

    cals_per_100g = round((totals["calories"] / max(total_weight_g, 1.0)) * 100.0, 1)

    return ScannerResult(
        scan_id=scan_id,
        food_id=primary.get("id"),
        identified_food=combined_name,
        tamil_name="" if is_multi else primary.get("tamil_name", ""),
        food_image_url=primary.get("image_url", ""),
        confidence=round(avg_conf, 2),
        needs_confirmation=needs_confirmation,
        is_multi_food_plate=is_multi,
        recognized_items=recognized_plate_items,
        serving_size=serving_label,
        serving_weight_g=round(total_weight_g, 1),
        calories=round(totals["calories"], 1),
        calories_per_100g=cals_per_100g,
        protein=round(totals["protein"], 1),
        carbs=round(totals["carbs"], 1),
        fats=round(totals["fats"], 1),
        fiber=round(totals["fiber"], 1),
        sugar=round(totals["sugar"], 1),
        added_sugar=round(totals["added_sugar"], 1),
        good_fats_mufa=round(totals["mufa"], 2),
        good_fats_pufa=round(totals["pufa"], 2),
        unsaturated_fat=round(totals["mufa"] + totals["pufa"], 2),
        omega3=round(totals["omega3"], 2),
        omega6=round(totals["omega6"], 2),
        saturated_fat=round(totals["saturated_fat"], 2),
        trans_fat=round(totals["trans_fat"], 2),
        cholesterol_mg=round(totals["cholesterol_mg"], 1),
        sodium_mg=round(totals["sodium_mg"], 0),
        potassium_mg=round(totals["potassium_mg"], 0),
        calcium_mg=round(totals["calcium_mg"], 0),
        iron_mg=round(totals["iron_mg"], 1),
        vitamin_a_mcg=round(totals["vitamin_a_mcg"], 0),
        vitamin_c_mg=round(totals["vitamin_c_mg"], 1),
        vitamin_d_iu=round(totals["vitamin_d_iu"], 0),
        vitamin_b12_mcg=round(totals["vitamin_b12_mcg"], 1),
        magnesium_mg=round(totals["magnesium_mg"], 0),
        health_assessment=health_assessment,
        portion_options=portion_options,
        uncertainty_note=uncertainty_note,
        data_source=" | ".join(sources) if sources else primary.get("nutrition_source", ""),
        missing_nutrients_note=" ".join(missing_notes),
        high_protein_alternatives=alternatives,
        recommended_recipes=recipes,
    )


@router.post("/scan-image", response_model=ScannerResult)
async def scan_food_image(
    file: UploadFile = File(...),
    custom_hint: Optional[str] = Form(None),
    portion_multiplier: Optional[float] = Form(1.0),
    scan_mode: Optional[str] = Form("upload"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Scan food photo (camera or gallery upload), detect single or multiple foods, and persist scan history."""
    try:
        contents = await file.read()
        if not contents:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Failed to read uploaded image file.")

    detected_items, needs_confirmation = identify_foods_from_image(
        contents, db=db, custom_hint=custom_hint, filename=file.filename
    )
    mult = max(0.1, float(portion_multiplier or 1.0))
    for item in detected_items:
        item["multiplier"] = round(item.get("multiplier", 1.0) * mult, 2)

    return _build_scanner_result(
        detected_items=detected_items,
        db=db,
        user=current_user,
        scan_mode=scan_mode or "upload",
        needs_confirmation=needs_confirmation,
        save_history=True,
    )


@router.post("/scan-text", response_model=ScannerResult)
def scan_food_by_text(
    food_name: str = Form(...),
    portion_multiplier: Optional[float] = Form(1.0),
    save_to_history: Optional[bool] = Form(True),
    scan_id: Optional[int] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Analyze single or comma-separated multi-food plate by name (supports English, Tamil, Tanglish)."""
    parts = [p.strip() for p in food_name.split(",") if p.strip()] or [food_name.strip()]
    mult = max(0.1, float(portion_multiplier or 1.0))
    detected_items = []
    any_uncertain = False

    for p in parts[:6]:
        food_rec, matched = find_food_in_db(p, db)
        if food_rec:
            detected_items.append({
                "food": food_rec,
                "confidence": 0.98 if matched else 0.50,
                "multiplier": mult,
            })
            if not matched:
                any_uncertain = True

    if not detected_items:
        raise HTTPException(status_code=404, detail="No matching food found in database.")

    return _build_scanner_result(
        detected_items=detected_items,
        db=db,
        user=current_user,
        scan_mode="manual",
        needs_confirmation=any_uncertain,
        save_history=bool(save_to_history),
        existing_scan_id=scan_id,
        is_corrected=bool(scan_id),
    )


@router.post("/confirm-plate", response_model=ScannerResult)
def confirm_or_correct_plate(
    req: MultiScanConfirmRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Correct recognized foods or edit individual portion multipliers on a plate and update scan history."""
    if not req.items:
        raise HTTPException(status_code=400, detail="Please include at least one food item.")

    detected_items = []
    any_uncertain = False
    for entry in req.items[:8]:
        food_rec, matched = find_food_in_db(entry.food_name, db)
        if food_rec:
            detected_items.append({
                "food": food_rec,
                "confidence": 0.99 if matched else 0.55,
                "multiplier": max(0.1, float(entry.portion_multiplier or 1.0)),
            })
            if not matched:
                any_uncertain = True

    if not detected_items:
        raise HTTPException(status_code=404, detail="Could not match the selected foods in database.")

    return _build_scanner_result(
        detected_items=detected_items,
        db=db,
        user=current_user,
        scan_mode=req.scan_mode or "correction",
        needs_confirmation=any_uncertain,
        save_history=True,
        existing_scan_id=req.scan_id,
        is_corrected=True,
    )


@router.get("/history")
def get_scan_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Retrieve user's saved food scan history."""
    logs = (
        db.query(ScanHistory)
        .filter(ScanHistory.user_id == current_user.id)
        .order_by(ScanHistory.scanned_at.desc())
        .limit(50)
        .all()
    )
    results = []
    for log in logs:
        try:
            items = json.loads(log.recognized_items_json or "[]")
        except Exception:
            items = []
        results.append({
            "id": log.id,
            "food_item_id": log.food_item_id,
            "identified_food": log.identified_food,
            "confidence": log.confidence,
            "portion_weight_g": log.portion_weight_g,
            "serving_size_label": log.serving_size_label or f"{log.portion_weight_g:.0f}g",
            "scan_mode": log.scan_mode or "upload",
            "is_corrected": bool(log.is_corrected),
            "recognized_items": items,
            "calories": log.calories,
            "protein": log.protein,
            "carbs": log.carbs,
            "fats": log.fats,
            "fiber": log.fiber,
            "sugar": log.sugar or 0.0,
            "saturated_fat": log.saturated_fat or 0.0,
            "mufa": log.mufa or 0.0,
            "pufa": log.pufa or 0.0,
            "sodium_mg": log.sodium_mg or 0.0,
            "uncertainty_note": log.uncertainty_note,
            "scanned_at": log.scanned_at.isoformat() if log.scanned_at else "",
        })
    return results


@router.delete("/history/{scan_id}")
def delete_scan_history(
    scan_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(ScanHistory).filter(
        ScanHistory.id == scan_id,
        ScanHistory.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="Scan history entry not found.")
    db.delete(item)
    db.commit()
    return {"message": "Scan history deleted.", "deleted": True}
