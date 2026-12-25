"""The signed-in user's onboarding profile. Every query is scoped to the token's user."""

from fastapi import APIRouter

from app.api.deps import CurrentUserDep, DbSession
from app.schemas.common import ErrorResponse
from app.schemas.profile import ProfileResponse, ProfileUpdate
from app.services import profile_service

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get(
    "",
    summary="Your profile",
    responses={404: {"model": ErrorResponse, "description": "Onboarding not finished yet"}},
)
def read_profile(user: CurrentUserDep) -> ProfileResponse:
    return profile_service.to_response(user)


@router.put("", summary="Create or replace your profile (onboarding and later edits)")
def replace_profile(body: ProfileUpdate, user: CurrentUserDep, db: DbSession) -> ProfileResponse:
    profile_service.save_profile(db, user, body)
    return profile_service.to_response(user)
