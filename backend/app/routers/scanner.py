import json
from typing import Dict, List, Optional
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

REQUIRED_SUM_FIELDS = [
    "calories", "protein", "carbs", "fats", "fiber", "sugar", "added_sugar",
    "mufa", "pufa", "omega3", "omega6", "saturated_fat", "trans_fat",
    "cholesterol_mg", "sodium_mg", "potassium_mg", "calcium_mg", "iron_mg",
    "magnesium_mg", "vitamin_a_mcg", "vitamin_c_mg", "vitamin_d_iu", "vitamin_b12_mcg",
]

NULLABLE_SUM_FIELDS = ["zinc_mg", "vitamin_b_mg", "vitamin_e_mg", "vitamin_k_mcg", "water_g"]


def _build_scanner_result(
    detected_items: List[dict],
    db: Session,
    user: User,
    scan_mode: str = "upload",
    preparation_style: Optional[str] = None,
    needs_confirmation: bool = False,
    save_history: bool = True,
    existing_scan_id: Optional[int] = None,
    is_corrected: bool = False,
) -> ScannerResult:
    totals: Dict[str, float] = {k: 0.0 for k in REQUIRED_SUM_FIELDS}
    nullable_totals: Dict[str, Optional[float]] = {k: None for k in NULLABLE_SUM_FIELDS}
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

        for field in REQUIRED_SUM_FIELDS:
            totals[field] += float(f.get(field) or 0.0) * mult

        for nfield in NULLABLE_SUM_FIELDS:
            val = f.get(nfield)
            if val is not None:
                nullable_totals[nfield] = (nullable_totals[nfield] or 0.0) + float(val) * mult

        if f.get("nutrition_source") and f["nutrition_source"] not in sources:
            sources.append(f["nutrition_source"])
        if f.get("missing_nutrients_note") and f["missing_nutrients_note"] not in missing_notes:
            missing_notes.append(f["missing_nutrients_note"])

        mufa_v = round(float(f.get("mufa") or 0.0) * mult, 2)
        pufa_v = round(float(f.get("pufa") or 0.0) * mult, 2)
        prep_label = preparation_style or f.get("weight_status", "cooked")

        recognized_plate_items.append(
            RecognizedPlateItem(
                food_id=f.get("id"),
                name=f["name"],
                tamil_name=f.get("tamil_name", ""),
                category=f.get("category", "General"),
                image_url=f.get("image_url", ""),
                confidence=round(conf, 2),
                portion_multiplier=round(mult, 2),
                estimated_weight_g=weight_g,
                serving_label=f"{weight_g:.0f}{f.get('measurement_unit', 'g')} ({prep_label})",
                preparation_style=prep_label,
                calories=round(float(f.get("calories") or 0.0) * mult, 1),
                protein=round(float(f.get("protein") or 0.0) * mult, 1),
                carbs=round(float(f.get("carbs") or 0.0) * mult, 1),
                fats=round(float(f.get("fats") or 0.0) * mult, 1),
                fiber=round(float(f.get("fiber") or 0.0) * mult, 1),
                saturated_fat=round(float(f.get("saturated_fat") or 0.0) * mult, 2),
                unsaturated_fat=round(mufa_v + pufa_v, 2),
                sugar=round(float(f.get("sugar") or 0.0) * mult, 1),
                sodium_mg=round(float(f.get("sodium_mg") or 0.0) * mult, 0),
                data_source=f.get("nutrition_source", ""),
                is_verified=bool(f.get("is_verified", True)),
            )
        )

    primary = detected_items[0]["food"]
    is_multi = len(detected_items) > 1
    combined_name = " + ".join(item.name for item in recognized_plate_items) if is_multi else primary["name"]
    avg_conf = sum(item.confidence for item in recognized_plate_items) / max(len(recognized_plate_items), 1)
    effective_prep = preparation_style or primary.get("weight_status", "cooked")

    # Compute accurate Per-100g dictionary without inventing unmeasured nutrients
    scale_100g = 100.0 / max(total_weight_g, 1.0)
    per_100g: Dict[str, Optional[float]] = {
        "calories": round(totals["calories"] * scale_100g, 1),
        "protein": round(totals["protein"] * scale_100g, 1),
        "carbs": round(totals["carbs"] * scale_100g, 1),
        "fiber": round(totals["fiber"] * scale_100g, 1),
        "sugar": round(totals["sugar"] * scale_100g, 1),
        "fats": round(totals["fats"] * scale_100g, 1),
        "saturated_fat": round(totals["saturated_fat"] * scale_100g, 2),
        "trans_fat": round(totals["trans_fat"] * scale_100g, 2),
        "mufa": round(totals["mufa"] * scale_100g, 2),
        "pufa": round(totals["pufa"] * scale_100g, 2),
        "cholesterol_mg": round(totals["cholesterol_mg"] * scale_100g, 1),
        "sodium_mg": round(totals["sodium_mg"] * scale_100g, 1),
        "potassium_mg": round(totals["potassium_mg"] * scale_100g, 1),
        "calcium_mg": round(totals["calcium_mg"] * scale_100g, 1),
        "iron_mg": round(totals["iron_mg"] * scale_100g, 2),
        "magnesium_mg": round(totals["magnesium_mg"] * scale_100g, 1),
        "zinc_mg": round(nullable_totals["zinc_mg"] * scale_100g, 2) if nullable_totals["zinc_mg"] is not None else None,
        "vitamin_a_mcg": round(totals["vitamin_a_mcg"] * scale_100g, 1),
        "vitamin_b_mg": round(nullable_totals["vitamin_b_mg"] * scale_100g, 2) if nullable_totals["vitamin_b_mg"] is not None else None,
        "vitamin_b12_mcg": round(totals["vitamin_b12_mcg"] * scale_100g, 2),
        "vitamin_c_mg": round(totals["vitamin_c_mg"] * scale_100g, 1),
        "vitamin_d_iu": round(totals["vitamin_d_iu"] * scale_100g, 1),
        "vitamin_e_mg": round(nullable_totals["vitamin_e_mg"] * scale_100g, 2) if nullable_totals["vitamin_e_mg"] is not None else None,
        "vitamin_k_mcg": round(nullable_totals["vitamin_k_mcg"] * scale_100g, 1) if nullable_totals["vitamin_k_mcg"] is not None else None,
        "water_g": round(nullable_totals["water_g"] * scale_100g, 1) if nullable_totals["water_g"] is not None else None,
    }

    combined_food_dict = dict(primary)
    combined_food_dict["name"] = combined_name
    for field in REQUIRED_SUM_FIELDS:
        combined_food_dict[field] = totals[field]

    health_assessment = generate_health_report(combined_food_dict, 1.0)
    alternatives = get_high_protein_alternatives(primary, db)
    recipes = get_recommended_recipes_for_food(primary, db)

    base_weight = max(float(primary.get("serving_weight_g", 100.0)), 1.0)
    portion_options = [
        PortionOption(label="Half (0.5x)", multiplier=0.5, weight_g=round(base_weight * 0.5, 0)),
        PortionOption(label="Standard (1x)", multiplier=1.0, weight_g=round(base_weight, 0)),
        PortionOption(label="Medium (1.5x)", multiplier=1.5, weight_g=round(base_weight * 1.5, 0)),
        PortionOption(label="Large (2x)", multiplier=2.0, weight_g=round(base_weight * 2.0, 0)),
    ]

    serving_label = (
        f"{total_weight_g:.0f}g total ({len(recognized_plate_items)} items)"
        if is_multi
        else f"{total_weight_g:.0f}{primary.get('measurement_unit', 'g')} ({effective_prep})"
    )

    prep_note = ""
    if preparation_style and preparation_style.lower() != (primary.get("weight_status") or "").lower():
        prep_note = f" Selected '{preparation_style}' variation; base reference is '{primary.get('weight_status')}' (oil/moisture may vary)."

    uncertainty_note = (
        "Recognition confidence is low/uncertain — please confirm or correct the food name below rather than relying on an automatic guess."
        if needs_confirmation
        else f"Portion weights from images are visual estimates; oil, salt, and moisture vary by preparation.{prep_note}"
    )

    scan_status = "uncertain" if needs_confirmation else "success"
    scan_id = existing_scan_id

    if save_history:
        items_payload = json.dumps([item.model_dump() for item in recognized_plate_items])
        scan_log = (
            db.query(ScanHistory)
            .filter(ScanHistory.id == existing_scan_id, ScanHistory.user_id == user.id)
            .first()
            if existing_scan_id
            else None
        )

        if scan_log:
            scan_log.food_item_id = primary.get("id")
            scan_log.identified_food = combined_name[:150]
            scan_log.food_category = primary.get("category", "General")
            scan_log.confidence = round(avg_conf, 2)
            scan_log.portion_weight_g = round(total_weight_g, 1)
            scan_log.serving_size_label = serving_label[:100]
            scan_log.scan_status = "success" if is_corrected else scan_status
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
                food_category=primary.get("category", "General"),
                confidence=round(avg_conf, 2),
                portion_weight_g=round(total_weight_g, 1),
                serving_size_label=serving_label[:100],
                scan_mode=scan_mode,
                scan_status=scan_status,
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
        food_category=primary.get("category", "General"),
        food_image_url=primary.get("image_url", ""),
        preparation_style=effective_prep,
        is_verified=bool(primary.get("is_verified", True)) and not is_multi,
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
        magnesium_mg=round(totals["magnesium_mg"], 0),
        zinc_mg=round(nullable_totals["zinc_mg"], 2) if nullable_totals["zinc_mg"] is not None else None,
        vitamin_a_mcg=round(totals["vitamin_a_mcg"], 0),
        vitamin_b_mg=round(nullable_totals["vitamin_b_mg"], 2) if nullable_totals["vitamin_b_mg"] is not None else None,
        vitamin_b12_mcg=round(totals["vitamin_b12_mcg"], 1),
        vitamin_c_mg=round(totals["vitamin_c_mg"], 1),
        vitamin_d_iu=round(totals["vitamin_d_iu"], 0),
        vitamin_e_mg=round(nullable_totals["vitamin_e_mg"], 2) if nullable_totals["vitamin_e_mg"] is not None else None,
        vitamin_k_mcg=round(nullable_totals["vitamin_k_mcg"], 1) if nullable_totals["vitamin_k_mcg"] is not None else None,
        water_g=round(nullable_totals["water_g"], 1) if nullable_totals["water_g"] is not None else None,
        per_100g=per_100g,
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
    preparation_style: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Scan food photo (camera or upload), detect single or multiple foods, and log scan history."""
    try:
        contents = await file.read()
        if not contents:
            db.add(ScanHistory(
                user_id=current_user.id,
                identified_food="Empty Image Upload",
                food_category="Unknown",
                confidence=0.0,
                portion_weight_g=0.0,
                scan_mode=scan_mode or "upload",
                scan_status="failed",
                uncertainty_note="Uploaded image was empty.",
            ))
            db.commit()
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Failed to read uploaded image file.")

    detected_items, needs_confirmation = identify_foods_from_image(
        contents,
        db=db,
        custom_hint=custom_hint,
        filename=file.filename,
        preparation_style=preparation_style,
    )
    mult = max(0.1, float(portion_multiplier or 1.0))
    for item in detected_items:
        item["multiplier"] = round(item.get("multiplier", 1.0) * mult, 2)

    return _build_scanner_result(
        detected_items=detected_items,
        db=db,
        user=current_user,
        scan_mode=scan_mode or "upload",
        preparation_style=preparation_style,
        needs_confirmation=needs_confirmation,
        save_history=True,
    )


@router.post("/scan-text", response_model=ScannerResult)
def scan_food_by_text(
    food_name: str = Form(...),
    portion_multiplier: Optional[float] = Form(1.0),
    preparation_style: Optional[str] = Form(None),
    save_to_history: Optional[bool] = Form(True),
    scan_id: Optional[int] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Analyze single or comma-separated multi-food plate by name (English, Tamil, Tanglish)."""
    parts = [p.strip() for p in food_name.split(",") if p.strip()] or [food_name.strip()]
    mult = max(0.1, float(portion_multiplier or 1.0))
    detected_items = []
    any_uncertain = False

    for p in parts[:6]:
        food_rec, matched = find_food_in_db(p, db, preparation_style=preparation_style)
        if food_rec:
            detected_items.append({
                "food": food_rec,
                "confidence": 0.98 if matched else 0.45,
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
        preparation_style=preparation_style,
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
    """Correct recognized foods or edit individual portion multipliers and preparation style."""
    if not req.items:
        raise HTTPException(status_code=400, detail="Please include at least one food item.")

    detected_items = []
    any_uncertain = False
    prep_style = req.items[0].preparation_style if req.items else None

    for entry in req.items[:8]:
        food_rec, matched = find_food_in_db(entry.food_name, db, preparation_style=entry.preparation_style)
        if food_rec:
            detected_items.append({
                "food": food_rec,
                "confidence": 0.99 if matched else 0.50,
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
        preparation_style=prep_style,
        needs_confirmation=any_uncertain,
        save_history=True,
        existing_scan_id=req.scan_id,
        is_corrected=True,
    )


@router.get("/history")
def get_scan_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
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
            "food_category": log.food_category or "General",
            "confidence": log.confidence,
            "portion_weight_g": log.portion_weight_g,
            "serving_size_label": log.serving_size_label or f"{log.portion_weight_g:.0f}g",
            "scan_mode": log.scan_mode or "upload",
            "scan_status": log.scan_status or "success",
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
