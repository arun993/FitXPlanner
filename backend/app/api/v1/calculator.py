"""Calculators. Phase 4: body analysis. Phase 5 adds the food calculator here."""

from fastapi import APIRouter

from app.api.deps import CurrentUserDep
from app.schemas.body_analysis import BodyAnalysisRequest, BodyAnalysisResponse
from app.schemas.common import ErrorResponse
from app.services import body_analysis_service

router = APIRouter(prefix="/calculator", tags=["calculator"])

_DESCRIPTION = (
    "BMI with WHO and Asian-Indian categories, BMR (Mifflin-St Jeor; Katch-McArdle when body "
    "fat is known), maintenance calories (TDEE), a moderate calorie target for the goal, and "
    "protein, carbohydrate, fat and fibre targets. Each figure comes with its formula and an "
    "explanation. Under 18, pregnancy or breastfeeding, or a medical condition keep the "
    "target at maintenance. All figures are estimates, not medical advice."
)


@router.post(
    "/body-analysis",
    summary="Analyse the given body measurements and goal",
    description=_DESCRIPTION + " Nothing is saved.",
)
def body_analysis(body: BodyAnalysisRequest, _: CurrentUserDep) -> BodyAnalysisResponse:
    return BodyAnalysisResponse.model_validate(body_analysis_service.analyse_request(body))


@router.get(
    "/body-analysis",
    summary="Analyse your saved profile",
    description=_DESCRIPTION,
    responses={404: {"model": ErrorResponse, "description": "Onboarding not finished yet"}},
)
def my_body_analysis(user: CurrentUserDep) -> BodyAnalysisResponse:
    return BodyAnalysisResponse.model_validate(body_analysis_service.analyse_profile(user))
