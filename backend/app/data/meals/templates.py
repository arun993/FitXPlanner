"""Indian meal templates the diet planner fills with foods the user can eat.

A template names a familiar meal ("Rice, toor dal and vegetables") and lists its foods by
catalog slug with realistic portion limits for that meal. It holds no nutrient values:
those come from the food catalog (app/data/foods/), and the optimiser sizes each portion
within the limits (app/calculators/diet.py).

Each item lists one or more foods. The first one the user can eat is used (paneer, then
tofu for a vegan), or with `vary` any of them, chosen by the plan's seed (a different
vegetable or fruit each time). An `optional` item is left out when the user can eat none
of its foods (curd on the side for a vegan); otherwise the template is not offered, so a
template's name mentions only foods that are always there. A side
(an optional item whose minimum is 0 g) is added only when the plan needs it, for example
curd with a large lunch.

Portions are grams of the food as listed: cooked rice and boiled dal as served, flour for
rotis (30 g a roti), dry weight for poha, oats and soya chunks, raw weight for vegetables,
meat and fish.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.core.enums import MealType

# Foods (catalog slugs)
RICE = "dish-rice-white-cooked"
TOOR = "dish-toor-dal-boiled"
MOONG = "dish-moong-dal-boiled"
MASOOR = "dish-masoor-dal-boiled"
CHANA = "dish-chana-boiled"
RAJMA = "dish-rajma-boiled"
SOYA_BEAN = "dish-soya-bean-boiled"
SOYA_CHUNKS = "usda-16117"
PANEER = "ifct-l003"
TOFU = "usda-16426"
CURD = "usda-01116"
EGG_BOILED = "ifct-m004"
EGG_RAW = "ifct-m001"
CHICKEN = "ifct-n003"
ROHU, MACKEREL, SARDINE = "ifct-s006", "ifct-p034", "ifct-p071"
RICE_FLAKES = "ifct-a011"
RICE_PUFFED = "ifct-a012"
SEMOLINA = "ifct-a022"
BULGUR = "ifct-a021"
RAGI = "ifct-a010"
OATS = "usda-08120"
BESAN = "usda-16157"
MOONG_DAL_RAW = "ifct-b010"
CHANA_WHOLE = "ifct-b002"  # roasted chana: dry-roasted whole Bengal gram
GREEN_GRAM_WHOLE = "ifct-b011"  # for sprouts, weighed dry
PEANUTS = "ifct-h012"
PEANUT_BUTTER = "usda-16398"
ALMOND = "ifct-h001"
DATES = "ifct-e017"
BANANA = "ifct-e012"
ONION, TOMATO, CUCUMBER = "ifct-g017", "ifct-d075", "ifct-d043"
CARROT, PEAS, CAPSICUM = "ifct-f002", "ifct-d061", "ifct-d033"
GHEE = "ifct-t013"

MILKS = ("usda-01079", "ifct-l002", "usda-16120")  # toned, cow, soy milk
ROTI_FLOURS = ("ifct-a019", "ifct-a005", "ifct-a003")  # atta, jowar, bajra
BREADS = ("usda-18075", "usda-18069")  # whole wheat, white
# Sunflower and rice bran oil first: no allergen. Groundnut, mustard and soybean oil keep
# their seed's allergen (catalog rule), so allergic users get the others.
OILS = ("ifct-t012", "ifct-t008", "ifct-t005", "ifct-t006", "ifct-t011")
VEGETABLES = (
    "ifct-c015",  # cabbage
    "ifct-d036",  # cauliflower
    "ifct-d056",  # ladies finger
    "ifct-d007",  # bottle gourd
    "ifct-c033",  # spinach
    "ifct-d031",  # brinjal
    "ifct-d065",  # pumpkin
    "ifct-c020",  # fenugreek leaves
    CARROT,
    CAPSICUM,
)
FRUITS = (
    BANANA,
    "ifct-e001",  # apple
    "ifct-e028",  # guava
    "ifct-e049",  # papaya
    "ifct-e047",  # orange
    "ifct-e034",  # sweet lime
    "ifct-e055",  # pomegranate
    "ifct-e065",  # watermelon
)
FISH = (ROHU, MACKEREL, SARDINE)

B = frozenset({MealType.BREAKFAST})
SNACK = frozenset({MealType.MID_MORNING_SNACK, MealType.EVENING_SNACK})
MAIN = frozenset({MealType.LUNCH, MealType.DINNER})


# Foods that can stand in for each other in a dish, for cheaper swaps and "replace this
# food". A template item names its group; an item without one is not swapped (the eggs of
# an omelette, the oats of porridge).
SWAP_GROUPS: dict[str, tuple[str, ...]] = {
    # Proteins cooked in a curry or bhurji: paneer can become soya chunks (brief §7).
    "curry-protein": (
        PANEER, TOFU, SOYA_CHUNKS, SOYA_BEAN, CHANA, RAJMA, EGG_BOILED, CHICKEN, *FISH,
    ),
    "dal": (TOOR, MOONG, MASOOR),
    "roti-flour": ROTI_FLOURS,
    "cooked-rice": (RICE, "dish-rice-brown-cooked"),
    "milk": (*MILKS, "ifct-l001"),  # and buffalo milk
    "oil": (*OILS, GHEE),
    "bread": BREADS,
    "nuts": (PEANUTS, ALMOND),
    "vegetables": (*VEGETABLES, PEAS),
    "fruits": FRUITS,
}  # fmt: skip


@dataclass(frozen=True)
class TemplateItem:
    foods: tuple[str, ...]
    usual_g: float
    min_g: float
    max_g: float
    step_g: float
    vary: bool = False  # pick any allowed food (seeded) instead of the first
    optional: bool = False  # leave out when no food is allowed
    main: bool = False  # the meal's main food: avoided in a second meal of the same day
    swap: str | None = None  # the SWAP_GROUPS group it may be swapped within


def item(
    foods: str | tuple[str, ...],
    usual: float,
    low: float,
    high: float,
    step: float,
    *,
    vary: bool = False,
    optional: bool = False,
    main: bool = False,
    swap: str | None = None,
) -> TemplateItem:
    choices = (foods,) if isinstance(foods, str) else foods
    return TemplateItem(choices, usual, low, high, step, vary, optional, main, swap)


@dataclass(frozen=True)
class MealTemplate:
    key: str
    name: str
    meals: frozenset[MealType]
    items: tuple[TemplateItem, ...]
    # The meal's name when a substitute is used, e.g. ((TOFU, "Tofu bhurji with roti"),).
    renames: tuple[tuple[str, str], ...] = ()

    def name_for(self, foods: set[str]) -> str:
        return next((name for food, name in self.renames if food in foods), self.name)


def oil(usual: float = 5) -> TemplateItem:
    return item(OILS, usual, 5, 10, 5, swap="oil")


def roti(usual: float = 60, high: float = 150) -> TemplateItem:
    return item(ROTI_FLOURS, usual, 30, high, 30, swap="roti-flour")


def milk(usual: float = 200, low: float = 100, high: float = 300) -> TemplateItem:
    return item(MILKS, usual, low, high, 50, swap="milk")


def vegetables(usual: float = 100) -> TemplateItem:
    return item(VEGETABLES, usual, 50, 200, 25, vary=True, swap="vegetables")


def onion(usual: float = 30) -> TemplateItem:
    return item(ONION, usual, 20, 40, 10)


def tomato(usual: float = 50) -> TemplateItem:
    return item(TOMATO, usual, 25, 75, 25)


def rice(usual: float = 200) -> TemplateItem:
    return item(RICE, usual, 100, 450, 25, swap="cooked-rice")


def bread() -> TemplateItem:
    return item(BREADS, 64, 32, 128, 32, swap="bread")


def dal(food: str) -> TemplateItem:
    return item(food, 150, 75, 300, 25, main=True, swap="dal")


def protein(
    foods: str | tuple[str, ...], usual: float, low: float, high: float, step: float, **extra: bool
) -> TemplateItem:
    """The protein of a curry or bhurji, which may be swapped for another such protein."""
    return item(foods, usual, low, high, step, main=True, swap="curry-protein", **extra)


def fruit(usual: float, low: float, high: float) -> TemplateItem:
    return item(FRUITS, usual, low, high, 50, vary=True, swap="fruits")


def side(foods: str | tuple[str, ...], usual: float, high: float, step: float) -> TemplateItem:
    """Used only when the plan needs it (0 g otherwise), and left out if not allowed."""
    return item(foods, usual, 0, high, step, optional=True)


def curd_side() -> TemplateItem:
    return side(CURD, 100, 200, 50)


T = MealTemplate

TEMPLATES: tuple[MealTemplate, ...] = (
    # Breakfast
    T("poha", "Poha", B, (
        item(RICE_FLAKES, 50, 30, 100, 10, main=True), side(PEANUTS, 15, 30, 5), onion(),
        oil(), curd_side(),
    )),
    T("upma", "Vegetable upma", B, (
        item(SEMOLINA, 50, 30, 100, 10, main=True),
        item((CARROT, PEAS, CAPSICUM), 50, 25, 100, 25, vary=True, swap="vegetables"),
        onion(20), oil(),
        side(PEANUTS, 10, 20, 5),
    )),
    T("oats-milk", "Oats porridge with milk and banana", B, (
        item(OATS, 40, 30, 80, 10, main=True), milk(250, 150, 400),
        item(BANANA, 100, 50, 200, 50), side(ALMOND, 10, 20, 5),
    )),
    T("besan-chilla", "Besan chilla", B, (
        item(BESAN, 50, 30, 100, 10, main=True), onion(20), tomato(25), oil(), curd_side(),
    )),
    T("moong-chilla", "Moong dal chilla", B, (
        item(MOONG_DAL_RAW, 50, 30, 100, 10, main=True), onion(20), oil(), curd_side(),
    )),
    T("dalia", "Dalia with milk", B, (
        item(BULGUR, 40, 30, 80, 10, main=True), milk(250, 150, 400), side(DATES, 10, 30, 10),
    )),
    T("ragi-porridge", "Ragi porridge with milk", B, (
        item(RAGI, 30, 20, 70, 10, main=True), milk(250, 150, 400), side(BANANA, 100, 150, 50),
    )),
    T("paneer-bhurji-roti", "Paneer bhurji with roti", B, (
        protein((PANEER, TOFU), 75, 50, 150, 25), onion(20), tomato(25), oil(),
        roti(60, 120),
    ), ((TOFU, "Tofu bhurji with roti"),)),
    T("tofu-bhurji-toast", "Tofu bhurji with toast", B, (
        item(TOFU, 100, 50, 200, 25, main=True), onion(20), tomato(25), oil(), bread(),
    )),
    T("eggs-toast-milk", "Boiled eggs with toast", B, (
        item(EGG_BOILED, 100, 50, 200, 50, main=True), bread(), side(MILKS, 200, 300, 50),
    )),
    T("omelette-toast", "Omelette with toast", B, (
        item(EGG_RAW, 100, 50, 200, 50, main=True), onion(20), tomato(25), oil(), bread(),
    )),
    T("peanut-butter-toast", "Peanut butter toast with banana", B, (
        bread(), item(PEANUT_BUTTER, 16, 16, 48, 8, main=True), item(BANANA, 100, 50, 200, 50),
    )),
    # Snacks
    T("fruit", "Seasonal fruit", SNACK, (fruit(150, 100, 300),)),
    T("roasted-chana", "Roasted chana", SNACK, (item(CHANA_WHOLE, 30, 20, 80, 10, main=True),)),
    T("peanuts-fruit", "Peanuts and fruit", SNACK, (
        item(PEANUTS, 20, 10, 40, 5, main=True, swap="nuts"), fruit(100, 100, 200),
    )),
    T("curd-fruit", "Curd with fruit", SNACK, (
        item(CURD, 150, 100, 300, 50, main=True), fruit(100, 50, 150),
    )),
    T("milk", "A glass of milk", SNACK, (milk(200, 150, 400),)),
    T("sprouts", "Sprouts salad", SNACK, (
        item(GREEN_GRAM_WHOLE, 40, 30, 80, 10, main=True), item(CUCUMBER, 50, 25, 75, 25),
        tomato(), onion(20),
    )),
    T("bhel", "Puffed rice bhel", SNACK, (
        item(RICE_PUFFED, 30, 20, 50, 10, main=True), onion(20), tomato(25),
        side(PEANUTS, 10, 30, 5),
    )),
    T("boiled-eggs", "Boiled eggs", SNACK, (item(EGG_BOILED, 100, 50, 150, 50, main=True),)),
    T("dates-almonds", "Dates and almonds", SNACK, (
        item(DATES, 20, 10, 40, 10), item(ALMOND, 15, 10, 30, 5, main=True),
    )),
    # Lunch and dinner
    T("rice-toor-dal", "Rice, toor dal and vegetables", MAIN, (
        rice(), dal(TOOR), vegetables(), oil(), curd_side(),
    )),
    T("roti-moong-dal", "Roti, moong dal and vegetables", MAIN, (
        roti(), dal(MOONG), vegetables(), oil(), curd_side(),
    )),
    T("roti-masoor-dal", "Roti, masoor dal and vegetables", MAIN, (
        roti(), dal(MASOOR), vegetables(), oil(), curd_side(),
    )),
    T("roti-rajma", "Roti, rajma and salad", MAIN, (
        roti(), protein(RAJMA, 150, 75, 300, 25), item(CUCUMBER, 50, 25, 100, 25),
        onion(), oil(), curd_side(),
    )),
    T("rajma-chawal", "Rajma chawal", MAIN, (
        rice(), protein(RAJMA, 150, 75, 300, 25), onion(), tomato(), oil(),
    )),
    T("rice-chana", "Rice and chana curry", MAIN, (
        rice(), protein(CHANA, 150, 75, 300, 25), onion(), tomato(), oil(),
    )),
    T("roti-paneer-peas", "Roti, paneer and peas", MAIN, (
        roti(), protein((PANEER, TOFU), 75, 50, 200, 25), item(PEAS, 50, 25, 100, 25),
        tomato(), oil(),
    ), ((TOFU, "Roti, tofu and peas"),)),
    T("soya-chunk-rice", "Soya chunk curry with rice", MAIN, (
        protein(SOYA_CHUNKS, 30, 20, 70, 10), rice(), onion(), tomato(), oil(),
    )),
    T("roti-soya-bean", "Roti and soya bean curry", MAIN, (
        roti(), protein(SOYA_BEAN, 100, 50, 250, 25), onion(), tomato(), oil(),
    )),
    T("curd-rice", "Curd rice and salad", MAIN, (
        rice(), item(CURD, 150, 100, 300, 50, main=True), item(CUCUMBER, 50, 25, 100, 25),
        oil(),
    )),
    T("khichdi", "Moong dal khichdi", MAIN, (
        rice(150), dal(MOONG), item((GHEE, *OILS), 5, 5, 10, 5, swap="oil"),
        curd_side(),
    )),
    T("egg-curry-roti", "Egg curry with roti", MAIN, (
        protein(EGG_BOILED, 100, 50, 200, 50), roti(), onion(), tomato(), oil(),
    )),
    T("egg-curry-rice", "Egg curry with rice", MAIN, (
        protein(EGG_BOILED, 100, 50, 200, 50), rice(), onion(), tomato(), oil(),
    )),
    T("chicken-rice", "Chicken curry with rice", MAIN, (
        protein(CHICKEN, 120, 80, 250, 10), rice(), onion(40), tomato(), oil(),
    )),
    T("chicken-roti", "Chicken curry with roti and salad", MAIN, (
        protein(CHICKEN, 120, 80, 250, 10), roti(), onion(), tomato(),
        item(CUCUMBER, 50, 25, 100, 25), oil(),
    )),
    T("fish-rice", "Fish curry with rice", MAIN, (
        protein(FISH, 120, 80, 250, 10, vary=True), rice(), onion(), tomato(), oil(),
    )),
)  # fmt: skip

TEMPLATES_BY_KEY = {template.key: template for template in TEMPLATES}
