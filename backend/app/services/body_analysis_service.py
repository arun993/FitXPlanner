"""Runs the body analysis engine on request data or on the user's saved profile."""

from app.calculators.body import BodyAnalysis, BodyMetricsInput, InvalidBodyDataError, analyse_body
from app.core.exceptions import DomainValidationError, NotFoundError
from app.models import User
from app.schemas.body_analysis import BodyAnalysisRequest

NO_PROFILE = "Set up your profile to see your body analysis."


def _run(metrics: BodyMetricsInput) -> BodyAnalysis:
    try:
        return analyse_body(metrics)
    except InvalidBodyDataError as exc:  # the schemas enforce the same ranges first
        raise DomainValidationError(str(exc)) from exc


def analyse_request(payload: BodyAnalysisRequest) -> BodyAnalysis:
    return _run(
        BodyMetricsInput(
            age=payload.age,
            gender=payload.gender,
            height_cm=payload.height_cm,
            weight_kg=payload.current_weight_kg,
            target_weight_kg=payload.target_weight_kg,
            activity_level=payload.activity_level,
            fitness_goal=payload.fitness_goal,
            body_fat_pct=payload.body_fat_pct,
            workout_days_per_week=payload.workout_days_per_week,
            is_pregnant_or_breastfeeding=payload.is_pregnant_or_breastfeeding,
            has_medical_condition=payload.has_medical_condition,
            diet_preference=payload.diet_preference,
            allergies=frozenset(payload.allergies),
        )
    )


def analyse_profile(user: User) -> BodyAnalysis:
    """Analysis of the signed-in user's own profile; nothing is stored."""
    profile = user.profile
    if profile is None:
        raise NotFoundError(NO_PROFILE)
    return _run(
        BodyMetricsInput(
            age=profile.age,
            gender=profile.gender,
            height_cm=profile.height_cm,
            weight_kg=profile.current_weight_kg,
            target_weight_kg=profile.target_weight_kg,
            activity_level=profile.activity_level,
            fitness_goal=profile.fitness_goal,
            body_fat_pct=profile.body_fat_pct,
            workout_days_per_week=profile.workout_days_per_week,
            is_pregnant_or_breastfeeding=profile.is_pregnant_or_breastfeeding,
            has_medical_condition=profile.has_medical_condition,
            diet_preference=profile.diet_preference,
            allergies=frozenset(allergy.allergen for allergy in user.allergies),
        )
    )
