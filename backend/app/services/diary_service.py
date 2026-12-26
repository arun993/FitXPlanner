"""The daily food diary: log foods to the meals of a day, change or remove them, add meals from
the saved diet plan, and compare each day with the targets.

Entries keep a snapshot of their nutrients (D7): the food's values per 100 g multiplied by
the grams when the entry is saved, so editing a custom food later leaves past days as they
were. Changing an entry's grams works the snapshot out again from the food (D78).
Dates are the user's local calendar dates, sent by the client.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.calculators.diet import meal_slots
from app.core.enums import MealType
from app.core.exceptions import ConflictError, DomainValidationError, NotFoundError
from app.models import FoodDiaryEntry, FoodItem, User
from app.schemas.diary import (
    CopyPlanRequest,
    DiaryDay,
    DiaryDayTotal,
    DiaryEntryCreate,
    DiaryEntryResponse,
    DiaryEntryUpdate,
    DiaryMeal,
    DiarySummary,
    DiaryTargets,
)
from app.schemas.diet import PlanNutrients
from app.services import body_analysis_service, diet_service, food_service
from app.services.diet_service import MEAL_LABELS, Eater, add_nutrients, nutrients_for_grams

# Enough for any real day and any history, while a script cannot fill the database through
# a free guest account.
MAX_ENTRIES_PER_DAY = 100
MAX_ENTRIES = 20_000
MAX_SUMMARY_DAYS = 92
# Meals shown before the profile says how many a day (the brief's four).
DEFAULT_MEALS_PER_DAY = 4
ENTRY_NOT_FOUND = "Diary entry not found."
NO_SAVED_PLAN = "Save a diet plan first, then you can add its meals to your diary."
MEAL_ORDER = list(MealType)


def _entry_query():
    return select(FoodDiaryEntry).options(
        selectinload(FoodDiaryEntry.food_item).options(
            selectinload(FoodItem.category), selectinload(FoodItem.allergens)
        )
    )


def own_entry(db: Session, user: User, entry_id: int) -> FoodDiaryEntry:
    entry = db.scalar(
        _entry_query().where(FoodDiaryEntry.id == entry_id, FoodDiaryEntry.user_id == user.id)
    )
    if entry is None:
        raise NotFoundError(ENTRY_NOT_FOUND)
    return entry


def _snapshot(entry: FoodDiaryEntry, food: FoodItem) -> None:
    nutrients = nutrients_for_grams(food, entry.quantity_g)
    entry.kcal = nutrients.kcal
    entry.protein_g = nutrients.protein_g
    entry.carbs_g = nutrients.carbs_g
    entry.fat_g = nutrients.fat_g
    entry.fibre_g = nutrients.fibre_g


def _count(db: Session, user: User, day: date | None = None) -> int:
    query = (
        select(func.count()).select_from(FoodDiaryEntry).where(FoodDiaryEntry.user_id == user.id)
    )
    if day is not None:
        query = query.where(FoodDiaryEntry.entry_date == day)
    return db.scalar(query) or 0


def _check_room(db: Session, user: User, day: date, adding: int) -> None:
    if _count(db, user, day) + adding > MAX_ENTRIES_PER_DAY:
        raise ConflictError(f"A day can hold up to {MAX_ENTRIES_PER_DAY} diary entries.")
    if _count(db, user) + adding > MAX_ENTRIES:
        raise ConflictError(
            f"Your diary can hold up to {MAX_ENTRIES:,} entries. Remove old ones to add more."
        )


def _new_entry(
    user: User, day: date, meal_type: MealType, food: FoodItem, grams: float
) -> FoodDiaryEntry:
    entry = FoodDiaryEntry(
        user_id=user.id, entry_date=day, meal_type=meal_type, food_item=food, quantity_g=grams
    )
    _snapshot(entry, food)
    return entry


# --- Changing ------------------------------------------------------------------------------


def add_entry(db: Session, user: User, body: DiaryEntryCreate) -> FoodDiaryEntry:
    food = food_service.visible_foods_by_id(db, user, {body.food_id}).get(body.food_id)
    if food is None:
        raise DomainValidationError(
            food_service.FOOD_NOT_FOUND,
            details=[{"field": "body.food_id", "message": "Food not found"}],
        )
    _check_room(db, user, body.entry_date, 1)
    entry = _new_entry(user, body.entry_date, body.meal_type, food, body.quantity_g)
    db.add(entry)
    db.commit()
    return own_entry(db, user, entry.id)


def update_entry(db: Session, user: User, entry_id: int, body: DiaryEntryUpdate) -> FoodDiaryEntry:
    entry = own_entry(db, user, entry_id)
    entry.meal_type = body.meal_type
    entry.quantity_g = body.quantity_g
    # A deleted custom food keeps its row and values, so this works for it too.
    _snapshot(entry, entry.food_item)
    db.commit()
    db.expire_all()
    return own_entry(db, user, entry_id)


def delete_entry(db: Session, user: User, entry_id: int) -> None:
    db.delete(own_entry(db, user, entry_id))
    db.commit()


def copy_plan(db: Session, user: User, body: CopyPlanRequest) -> int:
    """Log the foods and grams of the saved plan the user follows (one meal or all of them).
    Returns how many entries were added."""
    try:
        plan = diet_service.current_plan(db, user, saved_only=True)
    except NotFoundError as exc:
        raise NotFoundError(NO_SAVED_PLAN) from exc
    meals = [meal for meal in plan.meals if body.meal_type in (None, meal.meal_type)]
    if not meals:
        label = MEAL_LABELS[body.meal_type] if body.meal_type else "meal"
        raise DomainValidationError(
            f"Your saved plan has no {label}.",
            details=[{"field": "body.meal_type", "message": "Not a meal of your saved plan"}],
        )
    rows = [(meal.meal_type, item) for meal in meals for item in meal.items]
    _check_room(db, user, body.entry_date, len(rows))
    for meal_type, item in rows:
        db.add(_new_entry(user, body.entry_date, meal_type, item.food_item, item.quantity_g))
    db.commit()
    return len(rows)


# --- Reading -------------------------------------------------------------------------------


def targets(user: User) -> DiaryTargets | None:
    if user.profile is None:
        return None
    analysis = body_analysis_service.analyse_profile(user)
    return DiaryTargets(
        kcal=analysis.calorie_target_kcal,
        protein_g=analysis.macros.protein_g,
        carbs_g=analysis.macros.carbs_g,
        fat_g=analysis.macros.fat_g,
        fibre_g=analysis.macros.fibre_g,
    )


def _nutrients(entry: FoodDiaryEntry) -> PlanNutrients:
    return PlanNutrients(
        kcal=entry.kcal,
        protein_g=entry.protein_g,
        carbs_g=entry.carbs_g,
        fat_g=entry.fat_g,
        fibre_g=entry.fibre_g,
    )


def _warnings(food: FoodItem, eater: Eater | None) -> list[str]:
    if eater is None:
        return []
    warnings = [
        f"Contains {allergen.value.replace('_', ' ')}, one of your allergies."
        for allergen in eater.allergens_in(food)
    ]
    if not eater.fits_diet(food):
        warnings.append(f"Not part of your {diet_service.DIET_LABELS[eater.diet].lower()} diet.")
    return warnings


def _eater(user: User) -> Eater | None:
    return Eater.of(user) if user.profile is not None else None


def to_entry_response(
    entry: FoodDiaryEntry, user: User, eater: Eater | None = None
) -> DiaryEntryResponse:
    return DiaryEntryResponse(
        id=entry.id,
        entry_date=entry.entry_date,
        meal_type=entry.meal_type,
        food=food_service.to_summary(entry.food_item, user),
        quantity_g=entry.quantity_g,
        nutrients=_nutrients(entry),
        warnings=_warnings(entry.food_item, eater if eater is not None else _eater(user)),
        created_at=entry.created_at,
        updated_at=entry.updated_at,
    )


def day_view(db: Session, user: User, day: date) -> DiaryDay:
    entries = list(
        db.scalars(
            _entry_query()
            .where(FoodDiaryEntry.user_id == user.id, FoodDiaryEntry.entry_date == day)
            .order_by(FoodDiaryEntry.created_at, FoodDiaryEntry.id)
        )
    )
    meals_per_day = user.profile.meals_per_day if user.profile else DEFAULT_MEALS_PER_DAY
    shown = {meal for meal, _ in meal_slots(meals_per_day)} | {e.meal_type for e in entries}
    eater = _eater(user)
    meals = []
    for meal_type in (meal for meal in MEAL_ORDER if meal in shown):
        rows = [entry for entry in entries if entry.meal_type == meal_type]
        meals.append(
            DiaryMeal(
                meal_type=meal_type,
                totals=add_nutrients([_nutrients(entry) for entry in rows]),
                entries=[to_entry_response(entry, user, eater) for entry in rows],
            )
        )
    totals = add_nutrients([_nutrients(entry) for entry in entries])
    goal = targets(user)
    return DiaryDay(
        date=day,
        targets=goal,
        totals=totals,
        remaining_kcal=round(goal.kcal - totals.kcal, 1) if goal else None,
        meals=meals,
        entry_count=len(entries),
    )


def daily_totals(
    db: Session, user: User, start: date, end: date
) -> dict[date, tuple[PlanNutrients, int]]:
    """Totals and entry counts for each day from start to end that has entries."""
    rows = db.execute(
        select(
            FoodDiaryEntry.entry_date,
            func.sum(FoodDiaryEntry.kcal),
            func.sum(FoodDiaryEntry.protein_g),
            func.sum(FoodDiaryEntry.carbs_g),
            func.sum(FoodDiaryEntry.fat_g),
            func.sum(FoodDiaryEntry.fibre_g),
            func.count(),
        )
        .where(
            FoodDiaryEntry.user_id == user.id,
            FoodDiaryEntry.entry_date >= start,
            FoodDiaryEntry.entry_date <= end,
        )
        .group_by(FoodDiaryEntry.entry_date)
    )
    totals: dict[date, tuple[PlanNutrients, int]] = {}
    for day, kcal, protein, carbs, fat, fibre, count in rows:
        totals[day] = (
            PlanNutrients(
                kcal=round(float(kcal), 1),
                protein_g=round(float(protein), 2),
                carbs_g=round(float(carbs), 2),
                fat_g=round(float(fat), 2),
                fibre_g=round(float(fibre), 2),
            ),
            count,
        )
    return totals


def summary(db: Session, user: User, start: date, end: date) -> DiarySummary:
    if end < start:
        raise DomainValidationError(
            "The end date is before the start date.",
            details=[{"field": "query.end", "message": "Use a date on or after the start"}],
        )
    span = (end - start).days + 1
    if span > MAX_SUMMARY_DAYS:
        raise DomainValidationError(
            f"Ask for at most {MAX_SUMMARY_DAYS} days at a time.",
            details=[{"field": "query.end", "message": f"At most {MAX_SUMMARY_DAYS} days"}],
        )
    found = daily_totals(db, user, start, end)
    empty = PlanNutrients(kcal=0, protein_g=0, carbs_g=0, fat_g=0, fibre_g=0)
    days = []
    for offset in range(span):
        day = start + timedelta(days=offset)
        totals, count = found.get(day, (empty, 0))
        days.append(DiaryDayTotal(date=day, totals=totals, entry_count=count))
    averages = None
    if found:
        summed: defaultdict[str, float] = defaultdict(float)
        for totals, _ in found.values():
            for key, value in totals.model_dump().items():
                summed[key] += value
        averages = PlanNutrients(
            **{key: round(value / len(found), 1) for key, value in summed.items()}
        )
    return DiarySummary(
        start=start,
        end=end,
        targets=targets(user),
        days=days,
        logged_days=len(found),
        averages=averages,
    )
