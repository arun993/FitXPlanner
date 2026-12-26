"""Loading the food catalog into the database (python -m app.database.seed_foods)."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.enums import DietPreference, FoodKind, MealRole, PreparationState
from app.data.foods.catalog import CATEGORIES
from app.database.seed_foods import seed_foods
from app.models import FoodCategory, FoodItem, Recipe, RecipeIngredient, User


def _food(db: Session, slug: str) -> FoodItem:
    food = db.scalar(select(FoodItem).where(FoodItem.slug == slug))
    assert food is not None, slug
    return food


def test_seed_loads_the_catalog_once(db_session: Session) -> None:
    first = seed_foods(db_session)
    assert (first.created, first.updated, first.deactivated) == (525, 0, 0)
    assert db_session.scalar(select(func.count()).select_from(FoodItem)) == 525
    assert db_session.scalar(select(func.count()).select_from(FoodCategory)) == len(CATEGORIES)

    # Values are rounded to the stored precision, so a second run finds nothing to change.
    second = seed_foods(db_session)
    assert (second.created, second.updated, second.unchanged) == (0, 0, 525)


def test_seeded_rows_keep_their_source(db_session: Session) -> None:
    seed_foods(db_session)
    rice = _food(db_session, "ifct-a015")
    assert (rice.source, rice.source_ref, rice.owner_id) == ("IFCT 2017 (ICMR-NIN)", "A015", None)
    assert rice.price_inr is not None and rice.price_quantity_g is not None
    missing = db_session.scalar(
        select(func.count())
        .select_from(FoodItem)
        .where((FoodItem.source_ref.is_(None)) | (FoodItem.source == ""))
    )
    assert missing == 0


def test_seeded_dishes_link_to_their_raw_ingredient(db_session: Session) -> None:
    seed_foods(db_session)
    dish = _food(db_session, "dish-rice-white-cooked")
    assert dish.kind is FoodKind.RECIPE and dish.recipe is not None
    assert [row.food_item.slug for row in dish.recipe.ingredients] == ["ifct-a015"]
    assert dish.recipe.total_yield_g > 250
    assert dish.price_inr is None


def test_seed_deactivates_foods_that_left_the_catalog(db_session: Session) -> None:
    seed_foods(db_session)
    category = db_session.scalars(select(FoodCategory)).first()
    assert category is not None
    db_session.add(
        FoodItem(
            slug="ifct-zz999",
            name="Removed food",
            category_id=category.id,
            kind=FoodKind.BASE,
            diet_class=DietPreference.VEGAN,
            preparation=PreparationState.RAW,
            meal_role=MealRole.OTHER,
            serving_size_g=100,
            kcal_per_100g=100,
            protein_per_100g=1,
            carbs_per_100g=20,
            fat_per_100g=1,
            source="IFCT 2017 (ICMR-NIN)",
            source_ref="ZZ999",
        )
    )
    db_session.commit()

    report = seed_foods(db_session)

    assert report.deactivated == 1
    removed = _food(db_session, "ifct-zz999")
    assert removed.is_active is False  # kept, because history may refer to it


def test_seed_restores_values_and_recomputes_user_recipes(db_session: Session) -> None:
    seed_foods(db_session)
    rice = _food(db_session, "ifct-a015")
    published_kcal = rice.kcal_per_100g
    user = User(email="cook@example.com", password_hash="x", full_name="Cook")
    db_session.add(user)
    dish = FoodItem(
        name="My rice",
        category=rice.category,
        owner=user,
        kind=FoodKind.RECIPE,
        diet_class=DietPreference.VEGAN,
        preparation=PreparationState.COOKED,
        meal_role=MealRole.STAPLE,
        serving_size_g=300,
        kcal_per_100g=1,
        protein_per_100g=0,
        carbs_per_100g=0,
        fat_per_100g=0,
        source="Your recipe",
        recipe=Recipe(
            total_yield_g=300,
            ingredients=[RecipeIngredient(food_item=rice, quantity_g=100)],
        ),
    )
    db_session.add(dish)
    rice.kcal_per_100g = 100.0  # a stray manual edit
    db_session.commit()

    report = seed_foods(db_session)

    assert (report.updated, report.user_recipes_recomputed) == (1, 1)
    db_session.refresh(rice)
    db_session.refresh(dish)
    assert rice.kcal_per_100g == published_kcal
    assert dish.kcal_per_100g == round(published_kcal / 3, 1)
