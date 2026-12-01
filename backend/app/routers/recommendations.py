from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..schemas import RecommendationRequest, RecommendationResponse
from ..services.recommendation_engine import generate_ai_recommendations
from ..auth import get_current_user
from ..database import get_db
from ..models import User

router = APIRouter(prefix="/recommendations", tags=["AI Recommendations"])


@router.post("", response_model=RecommendationResponse)
def get_recommendations(
    req: RecommendationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Suggest practical, balanced, affordable protein & fiber foods matching user preferences."""
    return generate_ai_recommendations(req, db)
