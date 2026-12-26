"""What the assistant is told about the user and which foods it may quote, from the database.

The model gets the numbers it needs as data: the profile, targets from the body analysis,
the food diary, the plans, check-ins and a short list of foods with their published values
per 100 g and estimated prices (D100). It is told to use only these numbers (D101).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.calculators.budget import Metric
from app.core.exceptions import NotFoundError
from app.models import FoodItem, User
from app.services import (
    body_analysis_service,
    diary_service,
    diet_service,
    food_service,
    progress_service,
    value_service,
    workout_service,
)
from app.services.diet_service import DIET_LABELS, MEAL_LABELS, Eater, nutrients_for_grams
from app.services.price_service import PriceBook

MAX_KEYWORDS = 6
FOODS_PER_KEYWORD = 3
VALUE_FOODS = 5
MAX_FOODS = 12
MAX_DIARY_FOODS = 20

# Words that say what the user wants rather than which food: searching for them would
# return unrelated foods ("protein" matches whey protein, "high" nothing useful).
_STOPWORDS_TEXT = """
    a about after all also alternative alternatives am an and any are as at be before best
    breakfast budget but by can cheap cheaper could daily day days diet dinner do does eat
    eating energy enough evening every fat fibre fiber food foods for from gain gaining get
    give good gram grams have healthy help high how i if in instead is it kcal kg less like
    lose losing low lunch make me meal meals more morning much my need needs not of on or
    plan please protein rs rupees should snack snacks some suggest suggestion target than
    that the then this to today under understand using vegan vegetarian want way weight
    what when which why will with within without workout would you your calorie calories
    carbs requirement requirements complete completing kya hai kaise mujhe kitna chahiye
    aur ke ki ka se mein liye
"""
STOPWORDS = frozenset(_STOPWORDS_TEXT.split())
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)


def keywords(message: str) -> list[str]:
    """Words of the message that may name a food, in order, without repeats."""
    found: list[str] = []
    for word in _WORD.findall(message.lower()):
        if len(word) >= 3 and word not in STOPWORDS and word not in found:
            found.append(word)
    return found[:MAX_KEYWORDS]


@dataclass
class UserContext:
    data: dict[str, Any] = field(default_factory=dict)
    used: list[str] = field(default_factory=list)


def _round(value: float | None, digits: int = 1) -> float | None:
    return None if value is None else round(value, digits)


def _profile(user: User) -> dict[str, Any]:
    profile = user.profile
    assert profile is not None
    preferences = {"preferred": [], "disliked": []}
    for row in user.food_preferences:
        preferences[row.preference.value].append(row.food_item.name)
    return {
        "age": profile.age,
        "gender": profile.gender.value,
        "height_cm": profile.height_cm,
        "weight_kg": profile.current_weight_kg,
        "target_weight_kg": profile.target_weight_kg,
        "body_fat_pct": profile.body_fat_pct,
        "goal": profile.fitness_goal.value.replace("_", " "),
        "activity": profile.activity_level.value.replace("_", " "),
        "workout_days_per_week": profile.workout_days_per_week,
        "workout_experience": profile.workout_experience.value,
        "diet": DIET_LABELS[profile.diet_preference].lower(),
        "allergies": sorted(row.allergen.value.replace("_", " ") for row in user.allergies),
        "liked_foods": sorted(preferences["preferred"]),
        "disliked_foods": sorted(preferences["disliked"]),
        "daily_food_budget_inr": profile.daily_budget_inr,
        "meals_per_day": profile.meals_per_day,
        "has_medical_condition": profile.has_medical_condition,
        "pregnant_or_breastfeeding": profile.is_pregnant_or_breastfeeding,
    }


def _targets(user: User) -> dict[str, Any]:
    analysis = body_analysis_service.analyse_profile(user)
    category = analysis.bmi.asian_indian_category or analysis.bmi.who_category
    return {
        "calories_kcal": analysis.calorie_target_kcal,
        "protein_g": analysis.macros.protein_g,
        "carbs_g": analysis.macros.carbs_g,
        "fat_g": analysis.macros.fat_g,
        "fibre_g": analysis.macros.fibre_g,
        "protein_g_per_kg": analysis.macros.protein_g_per_kg,
        "maintenance_kcal": analysis.tdee_kcal,
        "bmr_kcal": analysis.bmr_kcal,
        "bmi": analysis.bmi.value,
        "bmi_category": category.value.replace("_", " ") if category else None,
        "healthy_weight_range_kg": [
            analysis.bmi.healthy_weight_min_kg,
            analysis.bmi.healthy_weight_max_kg,
        ],
        "expected_weekly_change_kg": analysis.expected_weekly_change_kg,
        "weeks_to_target": analysis.weeks_to_target,
        "notes": [advisory.message for advisory in analysis.advisories],
    }


def _today(db: Session, user: User, today: date) -> dict[str, Any]:
    day = diary_service.day_view(db, user, today)
    entries = [entry for meal in day.meals for entry in meal.entries]
    return {
        "date": today.isoformat(),
        "eaten": day.totals.model_dump(),
        "calories_left_kcal": day.remaining_kcal,
        "foods": [
            f"{MEAL_LABELS[entry.meal_type]}: {entry.food.name}, {entry.quantity_g:g} g"
            for entry in entries[:MAX_DIARY_FOODS]
        ],
    }


def _last_week(db: Session, user: User, today: date) -> dict[str, Any] | None:
    summary = diary_service.summary(db, user, today - timedelta(days=6), today)
    if not summary.logged_days or summary.averages is None:
        return None
    return {
        "days_logged": summary.logged_days,
        "average_kcal": summary.averages.kcal,
        "average_protein_g": summary.averages.protein_g,
    }


def _diet_plan(db: Session, user: User) -> dict[str, Any] | None:
    try:
        plan = diet_service.current_plan(db, user, saved_only=True)
    except NotFoundError:
        return None
    response = diet_service.to_response(plan, user, PriceBook.for_user(db, user))
    return {
        "name": response.name,
        "kcal": response.totals.kcal,
        "protein_g": response.totals.protein_g,
        "estimated_cost_inr": round(response.cost.total_inr),
        "meals": [
            {"meal": MEAL_LABELS[meal.meal_type], "dish": meal.name, "kcal": meal.totals.kcal}
            for meal in response.meals
        ],
    }


def _workout_plan(db: Session, user: User) -> dict[str, Any] | None:
    try:
        plan = workout_service.active_plan(db, user)
    except NotFoundError:
        return None
    return {
        "name": plan.name,
        "minutes_per_session": plan.session_duration_min,
        "equipment": plan.equipment or ["none"],
        "days": [day.title for day in plan.days],
    }


def _weight(db: Session, user: User, today: date) -> dict[str, Any] | None:
    goal = progress_service.summary(db, user, today).goal
    if goal is None:
        return None
    return {
        "first_check_in": {"date": goal.start_date.isoformat(), "kg": goal.start_weight_kg},
        "latest_check_in": {"date": goal.current_date.isoformat(), "kg": goal.current_weight_kg},
        "goal_completion_pct": goal.completion_pct,
    }


def user_context(db: Session, user: User, today: date | None) -> UserContext:
    context = UserContext()
    if user.profile is None:
        return context
    context.data["profile"] = _profile(user)
    context.data["targets"] = _targets(user)
    context.used.append("your profile and targets")
    if today is not None:
        context.data["today"] = _today(db, user, today)
        context.used.append("today's food diary")
        week = _last_week(db, user, today)
        if week:
            context.data["last_7_days"] = week
            context.used.append("the last 7 days of your diary")
        weight = _weight(db, user, today)
        if weight:
            context.data["weight_check_ins"] = weight
            context.used.append("your check-ins")
    plan = _diet_plan(db, user)
    if plan:
        context.data["diet_plan"] = plan
        context.used.append("your saved diet plan")
    workout = _workout_plan(db, user)
    if workout:
        context.data["workout_plan"] = workout
        context.used.append("your workout plan")
    return context


# --- Foods ---------------------------------------------------------------------------------


def relevant_foods(db: Session, user: User, message: str) -> list[FoodItem]:
    """Foods the message names (search over names and Hindi and regional names), then the
    best protein per ₹ the user can eat."""
    chosen: dict[int, FoodItem] = {}
    for word in keywords(message):
        found, _ = food_service.search_foods(db, user, q=word, limit=FOODS_PER_KEYWORD)
        for food in found:
            chosen.setdefault(food.id, food)
    if user.profile is not None:
        picks = value_service.best_value(db, user, Metric.PROTEIN, VALUE_FOODS)
        ids = [item.food.id for item in picks.items if item.food.id not in chosen]
        found_by_id = food_service.visible_foods_by_id(db, user, set(ids))
        for food_id in ids:
            if food_id in found_by_id:
                chosen.setdefault(food_id, found_by_id[food_id])
    return list(chosen.values())[:MAX_FOODS]


def serving_label(food: FoodItem) -> str:
    """ "1 cup (158 g)", "1/2 cup (126 g)" or "100 g", as the app shows servings."""
    grams = f"{food.serving_size_g:g} g"
    if food.serving_unit == "g":
        return grams
    unit = food.serving_unit if food.serving_unit[:1].isdigit() else f"1 {food.serving_unit}"
    return f"{unit} ({grams})"


def food_facts(food: FoodItem, prices: PriceBook, eater: Eater | None) -> dict[str, Any]:
    per_100g = prices.per_100g(food)
    per_serving = nutrients_for_grams(food, food.serving_size_g)
    return {
        "name": food.name,
        "per_100g": {
            "kcal": food.kcal_per_100g,
            "protein_g": food.protein_per_100g,
            "carbs_g": food.carbs_per_100g,
            "fat_g": food.fat_per_100g,
            "fibre_g": food.fibre_per_100g,
        },
        "serving": serving_label(food),
        "per_serving": per_serving.model_dump(),
        "estimated_cost_inr_per_100g": _round(per_100g, 2),
        "diet": food.diet_class.value.replace("_", "-"),
        "allergens": sorted(row.allergen.value for row in food.allergens),
        "fits_your_diet_and_allergies": eater.can_eat(food) if eater else None,
        "source": food.source,
    }
