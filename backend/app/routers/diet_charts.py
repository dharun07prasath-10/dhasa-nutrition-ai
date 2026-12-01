import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..auth import get_current_user
from ..database import get_db
from ..models import User, DietChart
from ..schemas import (
    DietChartGenerateRequest,
    DietChartResponse,
    DietChartReplaceMealRequest,
    DietChartSlot,
    DietChartSaveRequest,
)
from ..services.diet_chart_service import generate_balanced_diet_chart, replace_single_diet_slot

router = APIRouter(prefix="/diet-charts", tags=["AI Diet Chart Generator"])


@router.post("/generate", response_model=DietChartResponse)
def generate_diet_chart(
    req: DietChartGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate a balanced 4-slot daily diet chart connected to the verified food database."""
    return generate_balanced_diet_chart(req, db)


@router.post("/replace-meal", response_model=DietChartSlot)
def replace_diet_chart_meal(
    req: DietChartReplaceMealRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Replace an individual meal slot in a diet chart with another balanced option."""
    return replace_single_diet_slot(req, db)


@router.post("")
def save_diet_chart(
    req: DietChartSaveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    chart = DietChart(
        user_id=current_user.id,
        title=req.title.strip() or "Balanced Diet Chart",
        dietary_preference=req.dietary_preference,
        region_style=req.region_style,
        budget_tier=req.budget_tier,
        target_calories=max(1200.0, float(req.target_calories or 2000.0)),
        target_protein=float(req.target_protein or 90.0),
        chart_json=json.dumps(req.chart_data, ensure_ascii=False),
    )
    db.add(chart)
    db.commit()
    db.refresh(chart)
    return {"message": "Diet chart saved successfully.", "id": chart.id}


@router.get("")
def list_saved_diet_charts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    charts = (
        db.query(DietChart)
        .filter(DietChart.user_id == current_user.id)
        .order_by(DietChart.created_at.desc())
        .all()
    )
    out = []
    for c in charts:
        try:
            data = json.loads(c.chart_json)
        except Exception:
            data = {}
        out.append({
            "id": c.id,
            "title": c.title,
            "dietary_preference": c.dietary_preference,
            "region_style": c.region_style,
            "budget_tier": c.budget_tier,
            "target_calories": c.target_calories,
            "target_protein": c.target_protein,
            "chart_data": data,
            "created_at": c.created_at.isoformat() if c.created_at else "",
        })
    return out


@router.delete("/{chart_id}")
def delete_saved_diet_chart(
    chart_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    chart = db.query(DietChart).filter(
        DietChart.id == chart_id, DietChart.user_id == current_user.id
    ).first()
    if not chart:
        raise HTTPException(status_code=404, detail="Diet chart not found.")
    db.delete(chart)
    db.commit()
    return {"message": "Diet chart deleted.", "deleted": True}
