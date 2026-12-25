"""The onboarding profile: body data, lifestyle, goal, diet, budget, allergies and food likes."""

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.enums import FoodPreferenceKind
from app.core.exceptions import DomainValidationError, NotFoundError
from app.models import FoodItem, User, UserAllergy, UserFoodPreference, UserProfile
from app.schemas.profile import FoodRef, ProfileData, ProfileResponse, ProfileUpdate

_RELATION_FIELDS = {"allergies", "preferred_food_ids", "disliked_food_ids"}


def get_profile(user: User) -> UserProfile:
    if user.profile is None:
        raise NotFoundError("You have not set up your profile yet.")
    return user.profile


def to_response(user: User) -> ProfileResponse:
    profile = get_profile(user)
    data = {field: getattr(profile, field) for field in ProfileData.model_fields}
    data["updated_at"] = profile.updated_at

    def foods(kind: FoodPreferenceKind) -> list[FoodRef]:
        chosen = [pref.food_item for pref in user.food_preferences if pref.preference == kind]
        return [
            FoodRef(id=food.id, name=food.name) for food in sorted(chosen, key=lambda f: f.name)
        ]

    data.update(
        allergies=sorted(allergy.allergen for allergy in user.allergies),
        preferred_foods=foods(FoodPreferenceKind.PREFERRED),
        disliked_foods=foods(FoodPreferenceKind.DISLIKED),
    )
    return ProfileResponse.model_validate(data)


def _check_foods_visible(db: Session, user: User, payload: ProfileUpdate) -> None:
    """Only system foods and the user's own custom foods may be chosen. Another user's food is
    reported as not found, so the API does not reveal that it exists."""
    requested = {"preferred_food_ids": payload.preferred_food_ids}
    requested["disliked_food_ids"] = payload.disliked_food_ids
    all_ids = {food_id for ids in requested.values() for food_id in ids}
    if not all_ids:
        return
    visible = set(
        db.scalars(
            select(FoodItem.id).where(
                FoodItem.id.in_(all_ids),
                FoodItem.is_active.is_(True),
                or_(FoodItem.owner_id.is_(None), FoodItem.owner_id == user.id),
            )
        )
    )
    details = [
        {"field": f"body.{field}", "message": f"Unknown food: {', '.join(map(str, missing))}"}
        for field, ids in requested.items()
        if (missing := sorted(set(ids) - visible))
    ]
    if details:
        raise DomainValidationError("Some of the chosen foods were not found.", details=details)


def save_profile(db: Session, user: User, payload: ProfileUpdate) -> UserProfile:
    """Create the profile or replace it completely (PUT semantics)."""
    _check_foods_visible(db, user, payload)

    profile = user.profile or UserProfile()
    for field, value in payload.model_dump(exclude=_RELATION_FIELDS).items():
        setattr(profile, field, value)
    user.profile = profile

    # Keep rows that stay, so unchanged associations are not deleted and inserted again.
    wanted_allergies = set(payload.allergies)
    kept_allergies = [row for row in user.allergies if row.allergen in wanted_allergies]
    kept_names = {row.allergen for row in kept_allergies}
    user.allergies = kept_allergies + [
        UserAllergy(allergen=allergen)
        for allergen in payload.allergies
        if allergen not in kept_names
    ]

    wanted_preferences = dict.fromkeys(payload.preferred_food_ids, FoodPreferenceKind.PREFERRED)
    wanted_preferences |= dict.fromkeys(payload.disliked_food_ids, FoodPreferenceKind.DISLIKED)
    kept_preferences = []
    for row in user.food_preferences:
        if row.food_item_id in wanted_preferences:
            row.preference = wanted_preferences.pop(row.food_item_id)
            kept_preferences.append(row)
    user.food_preferences = kept_preferences + [
        UserFoodPreference(food_item_id=food_id, preference=kind)
        for food_id, kind in wanted_preferences.items()
    ]

    db.commit()
    db.refresh(user)
    return profile
