"""Calculators: body analysis (Phase 4) and the food calorie calculator (Phase 5)."""

from fastapi import APIRouter

from app.api.deps import CurrentUserDep, DbSession
from app.schemas.body_analysis import BodyAnalysisRequest, BodyAnalysisResponse
from app.schemas.common import ErrorResponse
from app.schemas.food import FoodCalculationRequest, FoodCalculationResponse
from app.services import body_analysis_service, food_calculator_service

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


@router.post(
    "/food",
    summary="Nutrients and estimated cost of foods in given quantities",
    description="Each item gives grams or servings. Values are the food's stored "
    "composition per 100 g multiplied by the grams. Costs are estimates from editable "
    "prices, not market prices.",
)
def food_calculator(
    body: FoodCalculationRequest, user: CurrentUserDep, db: DbSession
) -> FoodCalculationResponse:
    return food_calculator_service.calculate(db, user, body)
