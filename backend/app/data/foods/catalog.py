"""Which published food records FitPlanner imports, and the FitPlanner metadata for each.

Nutrient values never live here: they come from ifct2017.csv and usda_sr28.csv (see
SOURCES.md). This module only says which rows to use, how to name and classify them, and
which allergens their identity implies (paneer contains milk, atta contains gluten).

Keys are "ifct:<IFCT 2017 food code>" or "usda:<SR28 NDB number>".
"""

from dataclasses import dataclass

from app.core.enums import Allergen, DietPreference, MealRole, PreparationState

V, VG, EG, NV = (
    DietPreference.VEGAN,
    DietPreference.VEGETARIAN,
    DietPreference.EGGETARIAN,
    DietPreference.NON_VEGETARIAN,
)

# (slug, name, description); the order is the display order.
CATEGORIES: list[tuple[str, str, str]] = [
    ("cereals-millets", "Cereals and millets", "Rice, wheat, millets and their flours"),
    ("pulses-legumes", "Pulses and legumes", "Dals, whole pulses and soya foods"),
    ("cooked-dishes", "Cooked dishes", "Dishes computed from raw ingredients"),
    ("dairy", "Milk and dairy", "Milk, curd, paneer, butter and ghee"),
    ("eggs", "Eggs", "Eggs, raw and cooked"),
    ("meat-poultry", "Meat and poultry", "Chicken, mutton and other meats"),
    ("fish-seafood", "Fish and seafood", "Freshwater and marine fish, prawns and shellfish"),
    ("vegetables", "Vegetables", "Leafy and other vegetables, roots, tubers and mushrooms"),
    ("fruits", "Fruits", "Fresh and dried fruits"),
    ("nuts-seeds", "Nuts and seeds", "Nuts, oilseeds and coconut"),
    ("oils-fats", "Oils and fats", "Cooking oils, ghee and butter"),
    ("sugars", "Sugars and sweeteners", "Sugar, jaggery and honey"),
    ("spices", "Spices and herbs", "Spices, condiments and fresh herbs"),
    ("beverages", "Beverages", "Drinks such as coconut water and soy milk"),
    ("packaged", "Packaged foods", "Bread, spreads and protein powders"),
]


@dataclass(frozen=True)
class GroupRule:
    category: str
    diet: DietPreference
    role: MealRole
    allergens: frozenset[Allergen] = frozenset()


IFCT_GROUP_RULES: dict[str, GroupRule] = {
    "Cereals and Millets": GroupRule("cereals-millets", V, MealRole.STAPLE),
    "Grain Legumes": GroupRule("pulses-legumes", V, MealRole.PROTEIN),
    "Green Leafy Vegetables": GroupRule("vegetables", V, MealRole.VEGETABLE),
    "Other Vegetables": GroupRule("vegetables", V, MealRole.VEGETABLE),
    "Roots and Tubers": GroupRule("vegetables", V, MealRole.VEGETABLE),
    "Mushrooms": GroupRule("vegetables", V, MealRole.VEGETABLE),
    "Fruits": GroupRule("fruits", V, MealRole.FRUIT),
    "Milk and Milk Products": GroupRule("dairy", VG, MealRole.DAIRY, frozenset({Allergen.MILK})),
    "Egg and Egg Products": GroupRule("eggs", EG, MealRole.PROTEIN, frozenset({Allergen.EGG})),
    "Poultry": GroupRule("meat-poultry", NV, MealRole.PROTEIN),
    "Animal Meat": GroupRule("meat-poultry", NV, MealRole.PROTEIN),
    "Fresh Water Fish and Shellfish": GroupRule(
        "fish-seafood", NV, MealRole.PROTEIN, frozenset({Allergen.FISH})
    ),
    "Marine Fish": GroupRule("fish-seafood", NV, MealRole.PROTEIN, frozenset({Allergen.FISH})),
    "Marine Shellfish": GroupRule(
        "fish-seafood", NV, MealRole.PROTEIN, frozenset({Allergen.SHELLFISH})
    ),
    "Marine Mollusks": GroupRule(
        "fish-seafood", NV, MealRole.PROTEIN, frozenset({Allergen.SHELLFISH})
    ),
    "Nuts and Oil Seeds": GroupRule("nuts-seeds", V, MealRole.FAT),
    "Edible Oils and Fats": GroupRule("oils-fats", V, MealRole.FAT),
    "Sugars": GroupRule("sugars", V, MealRole.OTHER),
    "Condiments and Spices": GroupRule("spices", V, MealRole.OTHER),
    "Miscellaneous Foods": GroupRule("beverages", V, MealRole.BEVERAGE),
}

# Allergens implied by a food's identity, on top of its group rule.
IFCT_EXTRA_ALLERGENS: dict[str, frozenset[Allergen]] = {
    **{
        code: frozenset({Allergen.GLUTEN})
        for code in ("A004", "A018", "A019", "A020", "A021", "A022", "A023", "A024")
    },  # fmt: skip
    "B024": frozenset({Allergen.SOY}),
    "B025": frozenset({Allergen.SOY}),
    **{code: frozenset({Allergen.TREE_NUT}) for code in ("H001", "H005", "H017", "H018", "H021")},
    "H009": frozenset({Allergen.SESAME}),
    "H010": frozenset({Allergen.SESAME}),
    "H011": frozenset({Allergen.SESAME}),
    "H012": frozenset({Allergen.PEANUT}),
    "H013": frozenset({Allergen.MUSTARD}),
    # Oils keep the allergen of their seed: cold-pressed (kachi ghani) oils, common in India,
    # are not refined enough to remove it. Over-tagging is the safer error.
    "T004": frozenset({Allergen.SESAME}),
    "T005": frozenset({Allergen.PEANUT}),
    "T006": frozenset({Allergen.MUSTARD}),
    "T011": frozenset({Allergen.SOY}),
    "T013": frozenset({Allergen.MILK}),  # ghee
    "P092": frozenset({Allergen.FISH}),
    # Crab and prawns sit in the freshwater fish group but are shellfish.
    **{code: frozenset({Allergen.SHELLFISH}) for code in ("S007", "S008", "S009", "S010")},
}

# Rows left out, with the reason (documented in SOURCES.md).
IFCT_EXCLUDED: dict[str, str] = {
    "K001": "Toddy is an alcoholic drink",
    **dict.fromkeys(
        ("H002", "H003", "H004"), "Areca nut is a known carcinogen (IARC Group 1), not a food"
    ),  # fmt: skip
    # Numbered cultivars; the "all varieties" rows (D031, G008) are kept instead.
    **{f"D{n:03d}": "Numbered brinjal cultivar" for n in range(10, 31)},
    **{f"G{n:03d}": "Numbered green chilli cultivar" for n in range(1, 8)},
}
# Rows whose published energy disagrees with their own macronutrients by more than 25 %
# (and over 100 kJ) under the IFCT 2017 energy factors. One of the two values must be a
# transcription error, so neither is used (app/data/foods/build.py checks this as well).
ENERGY_CHECK_TOLERANCE = 0.25
ENERGY_CHECK_MIN_KJ = 100


@dataclass(frozen=True)
class Curated:
    """FitPlanner metadata for an everyday food. Unset fields fall back to the group rule."""

    name: str | None = None
    aliases: tuple[str, ...] = ()
    category: str | None = None
    diet: DietPreference | None = None
    role: MealRole | None = None
    preparation: PreparationState | None = None
    allergens: frozenset[Allergen] | None = None  # replaces the derived set when given
    serving: tuple[str, float] | None = None  # (unit, grams), from USDA household measures
    note: str | None = None


C = Curated
COOKED = PreparationState.COOKED
PACKAGED = PreparationState.PACKAGED

# Flours for roti and bhakri: a serving is the flour for one roti. Cooking on a tawa drives
# off the dough's water, so the roti's nutrients are its flour's. 30 g is a FitPlanner
# portion, not a published weight; the note tells users to weigh their own.
ROTI_SERVING = ("roti", 30.0)
ROTI_NOTE = (
    "One roti serving is the flour for one roti: 30 g. Rotis vary, so weigh your flour "
    "if you can. Ghee or oil on the roti is not included."
)

# Serving sizes come from USDA SR28 household weights (weight1/weight2 columns) where the
# same kind of food exists there: 1 large egg 50 g, 1 tbsp oil 13.5 g, 1 cup milk 244 g.
CURATED: dict[str, Curated] = {
    # Cereals and millets
    "ifct:A015": C(aliases=("white rice", "chawal", "raw rice")),
    "ifct:A014": C(aliases=("parboiled rice", "sela")),
    "ifct:A013": C(aliases=("brown rice",)),
    "ifct:A011": C(aliases=("poha", "flattened rice", "beaten rice", "chivda")),
    "ifct:A012": C(aliases=("murmura", "puffed rice", "mamra")),
    "ifct:A019": C(
        aliases=("atta", "whole wheat flour", "chapati flour", "roti flour", "roti", "chapati"),
        serving=ROTI_SERVING,
        note=ROTI_NOTE,
    ),
    "ifct:A018": C(aliases=("maida", "all purpose flour")),
    "ifct:A022": C(aliases=("suji", "sooji", "rava")),
    "ifct:A023": C(aliases=("seviyan", "semiya")),
    "ifct:A021": C(aliases=("dalia", "broken wheat")),
    "ifct:A010": C(aliases=("finger millet", "nachni", "mandua")),
    "ifct:A005": C(
        aliases=("sorghum", "jowar roti", "bhakri"), serving=ROTI_SERVING, note=ROTI_NOTE
    ),
    "ifct:A003": C(
        aliases=("pearl millet", "bajra roti", "bhakri"), serving=ROTI_SERVING, note=ROTI_NOTE
    ),
    "ifct:A006": C(aliases=("corn", "makka")),
    "ifct:A004": C(aliases=("jau",)),
    # Pulses and legumes
    "ifct:B021": C(aliases=("toor dal", "arhar dal", "tuvar dal", "pigeon pea")),
    "ifct:B010": C(aliases=("moong dal", "mung dal", "yellow moong")),
    "ifct:B011": C(aliases=("whole moong", "sabut moong", "green moong")),
    "ifct:B013": C(aliases=("masoor dal", "red lentils")),
    "ifct:B003": C(aliases=("urad dal",)),
    "ifct:B001": C(aliases=("chana dal",)),
    "ifct:B002": C(aliases=("kala chana", "desi chana", "black chickpeas")),
    "ifct:B020": C(aliases=("rajma", "red kidney beans")),
    "ifct:B005": C(aliases=("lobia", "chawli", "black eyed peas")),
    "ifct:B025": C(aliases=("soybean", "soya")),
    "ifct:B017": C(aliases=("dried peas", "matar")),
    "ifct:B012": C(aliases=("kulthi",)),
    "ifct:B016": C(aliases=("matki",)),
    # Milk and dairy
    "ifct:L002": C(aliases=("cow milk", "doodh", "full cream milk"), serving=("cup", 244)),
    "ifct:L001": C(aliases=("buffalo milk",), serving=("cup", 244)),
    "ifct:L003": C(aliases=("chhena", "cottage cheese"), role=MealRole.PROTEIN),
    "ifct:L004": C(aliases=("khoya", "mawa"), role=MealRole.OTHER),
    # Eggs (1 large egg = 50 g edible portion, USDA 01123)
    "ifct:M001": C(aliases=("anda", "egg"), serving=("egg", 50)),
    "ifct:M004": C(aliases=("boiled egg", "anda"), serving=("egg", 50), preparation=COOKED),
    "ifct:M005": C(aliases=("boiled egg white",), preparation=COOKED),
    "ifct:M006": C(preparation=COOKED),
    "ifct:M007": C(
        name="Egg, poultry, omelette", aliases=("omelette", "omlet"), preparation=COOKED
    ),
    "ifct:M009": C(preparation=COOKED),
    "ifct:M010": C(name="Egg, country hen, omelette", preparation=COOKED),
    "ifct:M011": C(preparation=COOKED),
    "ifct:M013": C(name="Egg, duck, whole, omelette", preparation=COOKED),
    "ifct:M015": C(name="Egg, quail, whole, boiled", preparation=COOKED),
    "ifct:M014": C(name="Egg, quail, whole, raw"),
    # Meat, poultry, fish
    "ifct:N003": C(aliases=("chicken breast",)),
    "ifct:O001": C(aliases=("mutton",)),
    "ifct:O003": C(aliases=("mutton leg",)),
    "ifct:S006": C(aliases=("rohu fish",)),
    "ifct:P071": C(aliases=("mathi", "chaala")),
    "ifct:P034": C(aliases=("bangda", "ayala")),
    "ifct:S008": C(aliases=("jhinga", "prawns")),
    "ifct:S001": C(name="Cat fish, freshwater"),
    "ifct:P009": C(name="Cat fish, marine"),
    "ifct:S007": C(name="Crab, freshwater"),
    # Nuts and seeds
    "ifct:H012": C(
        name="Groundnut (peanut)",
        aliases=("peanut", "moongphali", "shengdana"),
        role=MealRole.PROTEIN,
    ),
    "ifct:H001": C(aliases=("badam",)),
    "ifct:H005": C(aliases=("kaju",)),
    "ifct:H021": C(aliases=("akhrot",)),
    "ifct:H018": C(aliases=("pista",)),
    "ifct:H014": C(aliases=("flaxseed", "alsi")),
    "ifct:H011": C(aliases=("sesame", "til")),
    "ifct:H007": C(aliases=("nariyal", "fresh coconut")),
    # Oils and fats (1 tbsp oil = 13.5 g, USDA 04042; 1 tbsp ghee = 12.8 g, USDA 01003)
    "ifct:T013": C(diet=VG, serving=("tbsp", 12.8)),
    "ifct:T006": C(aliases=("sarson ka tel",), serving=("tbsp", 13.5)),
    "ifct:T005": C(aliases=("peanut oil", "moongphali tel"), serving=("tbsp", 13.5)),
    "ifct:T012": C(serving=("tbsp", 13.5)),
    "ifct:T011": C(aliases=("soybean oil",), serving=("tbsp", 13.5)),
    "ifct:T001": C(serving=("tbsp", 13.5)),
    "ifct:T008": C(serving=("tbsp", 13.5)),
    # Vegetables
    "ifct:C033": C(aliases=("palak",)),
    "ifct:C020": C(aliases=("methi",)),
    "ifct:C015": C(aliases=("patta gobhi", "band gobhi")),
    "ifct:D036": C(aliases=("phool gobhi", "gobi")),
    "ifct:D056": C(aliases=("okra", "bhindi")),
    "ifct:D061": C(aliases=("green peas", "matar")),
    "ifct:D075": C(aliases=("tamatar",)),
    "ifct:G017": C(aliases=("pyaz", "kanda"), category="vegetables", role=MealRole.VEGETABLE),
    "ifct:G018": C(
        aliases=("shallot", "sambar onion"), category="vegetables", role=MealRole.VEGETABLE
    ),
    "ifct:F006": C(aliases=("aloo",)),
    "ifct:F013": C(aliases=("shakarkandi",)),
    "ifct:F002": C(aliases=("gajar",)),
    "ifct:D043": C(aliases=("kheera",)),
    "ifct:D031": C(name="Brinjal, all varieties", aliases=("baingan", "eggplant", "brinjal")),
    "ifct:D007": C(aliases=("lauki", "doodhi")),
    "ifct:D004": C(aliases=("karela",)),
    "ifct:D033": C(aliases=("shimla mirch",)),
    "ifct:D065": C(aliases=("kaddu",)),
    "ifct:J001": C(aliases=("mushroom",)),
    # Fruits
    "ifct:E012": C(aliases=("kela", "banana")),
    "ifct:E001": C(aliases=("seb", "apple")),
    "ifct:E028": C(aliases=("amrood", "guava")),
    "ifct:E049": C(aliases=("papita",)),
    "ifct:E047": C(aliases=("santra", "narangi")),
    "ifct:E055": C(aliases=("anar",)),
    "ifct:E065": C(aliases=("tarbooz",)),
    "ifct:E057": C(aliases=("kishmish",)),
    "ifct:E017": C(aliases=("khajur",)),
    "ifct:E034": C(aliases=("mosambi", "sweet lime")),
    # Sugars, spices, drinks
    "ifct:I001": C(aliases=("gur", "jaggery")),
    "ifct:I002": C(aliases=("ganne ka ras",), category="beverages", role=MealRole.BEVERAGE),
    "ifct:K002": C(aliases=("nariyal pani", "tender coconut water")),
    "ifct:G008": C(name="Chillies, green", aliases=("hari mirch",)),
    "ifct:G033": C(aliases=("haldi",)),
    "ifct:G025": C(aliases=("jeera",)),
    "ifct:G014": C(aliases=("adrak",)),
    "ifct:G011": C(aliases=("lehsun", "garlic")),
    "ifct:G009": C(aliases=("dhania", "cilantro")),
    "ifct:G016": C(aliases=("pudina",)),
    # USDA SR28 foods that IFCT 2017 does not list
    "usda:01116": C(
        name="Curd (plain yogurt, whole milk)",
        aliases=("dahi", "yogurt", "yoghurt"),
        category="dairy",
        diet=VG,
        role=MealRole.DAIRY,
        preparation=PACKAGED,
        allergens=frozenset({Allergen.MILK}),
    ),
    "usda:01079": C(
        name="Milk, reduced fat (2% fat)",
        aliases=("toned milk", "low fat milk"),
        category="dairy",
        diet=VG,
        role=MealRole.DAIRY,
        preparation=PACKAGED,
        allergens=frozenset({Allergen.MILK}),
        serving=("cup", 244),
    ),
    "usda:01001": C(
        name="Butter, salted",
        aliases=("makhan",),
        category="oils-fats",
        diet=VG,
        role=MealRole.FAT,
        preparation=PACKAGED,
        allergens=frozenset({Allergen.MILK}),
        serving=("tbsp", 14.2),
    ),
    "usda:08120": C(
        name="Oats, rolled (dry)",
        aliases=("oatmeal", "jai", "rolled oats"),
        category="cereals-millets",
        diet=V,
        role=MealRole.STAPLE,
        preparation=PACKAGED,
        allergens=frozenset(),
        serving=("1/3 cup", 27),
        note="Oats are often processed with wheat; choose certified gluten-free oats if needed.",
    ),
    "usda:12006": C(
        name="Chia seeds, dried",
        category="nuts-seeds",
        diet=V,
        role=MealRole.FAT,
        preparation=PACKAGED,
        allergens=frozenset(),
        serving=("oz", 28.35),
    ),
    "usda:14058": C(
        name="Whey protein isolate powder",
        aliases=("whey", "protein powder"),
        category="packaged",
        diet=VG,
        role=MealRole.PROTEIN,
        preparation=PACKAGED,
        allergens=frozenset({Allergen.MILK}),
        serving=("scoop", 28.7),
        note="Brands differ; check your product's label.",
    ),
    "usda:16117": C(
        name="Soya chunks (defatted soy flour)",
        aliases=("soya chunks", "soya bari", "nutrela", "meal maker", "textured soy protein"),
        category="pulses-legumes",
        diet=V,
        role=MealRole.PROTEIN,
        preparation=PACKAGED,
        allergens=frozenset({Allergen.SOY}),
        note="Soya chunks are extruded defatted soy flour; values are for defatted soy flour.",
    ),
    "usda:16120": C(
        name="Soy milk, unfortified",
        aliases=("soya milk",),
        category="beverages",
        diet=V,
        role=MealRole.DAIRY,
        preparation=PACKAGED,
        allergens=frozenset({Allergen.SOY}),
        serving=("cup", 243),
    ),
    "usda:16157": C(
        name="Chickpea flour (besan)",
        aliases=("besan", "gram flour"),
        category="pulses-legumes",
        diet=V,
        role=MealRole.STAPLE,
        preparation=PACKAGED,
        allergens=frozenset(),
    ),
    "usda:16398": C(
        name="Peanut butter, smooth, unsalted",
        aliases=("peanut butter",),
        category="packaged",
        diet=V,
        role=MealRole.FAT,
        preparation=PACKAGED,
        allergens=frozenset({Allergen.PEANUT}),
        serving=("2 tbsp", 32),
    ),
    "usda:16426": C(
        name="Tofu, firm",
        aliases=("tofu", "soya paneer", "bean curd"),
        category="pulses-legumes",
        diet=V,
        role=MealRole.PROTEIN,
        preparation=PACKAGED,
        allergens=frozenset({Allergen.SOY}),
        serving=("1/2 cup", 126),
    ),
    "usda:18069": C(
        name="Bread, white",
        aliases=("white bread", "sandwich bread"),
        category="packaged",
        diet=VG,
        role=MealRole.STAPLE,
        preparation=PACKAGED,
        allergens=frozenset({Allergen.GLUTEN}),
        serving=("slice", 29),
        note="Commercial breads may contain milk, soy or sesame; check the label.",
    ),
    "usda:18075": C(
        name="Bread, whole wheat",
        aliases=("brown bread", "atta bread"),
        category="packaged",
        diet=VG,
        role=MealRole.STAPLE,
        preparation=PACKAGED,
        allergens=frozenset({Allergen.GLUTEN}),
        serving=("slice", 32),
        note="Commercial breads may contain milk, soy or sesame; check the label.",
    ),
    "usda:19335": C(
        name="Sugar, white",
        aliases=("cheeni", "shakkar", "sugar"),
        category="sugars",
        diet=V,
        role=MealRole.OTHER,
        preparation=PACKAGED,
        allergens=frozenset(),
        serving=("tsp", 4.2),
    ),
    "usda:19296": C(
        name="Honey",
        aliases=("shahad",),
        category="sugars",
        diet=VG,
        role=MealRole.OTHER,
        preparation=PACKAGED,
        allergens=frozenset(),
        serving=("tbsp", 21),
    ),
}

# The USDA rows imported as foods (the others in usda_sr28.csv are moisture references).
USDA_FOODS = [key.removeprefix("usda:") for key in CURATED if key.startswith("usda:")]


@dataclass(frozen=True)
class RecipeSpec:
    """A dish computed from raw ingredients. The cooked weight comes from conserving dry
    matter: raw moisture from the ingredient's own record, cooked moisture from the USDA
    record of the same food cooked the same way."""

    key: str  # stable identifier, stored as source_ref
    name: str
    ingredient: str  # catalog key of the raw ingredient (100 g)
    cooked_moisture_from: str  # catalog key of the USDA "cooked, boiled" record
    aliases: tuple[str, ...] = ()
    role: MealRole = MealRole.STAPLE
    serving: tuple[str, float] | None = None  # from the same USDA record
    instructions: str = "Boiled in water, without salt or oil."


RECIPES: list[RecipeSpec] = [
    RecipeSpec("rice-white-cooked", "Rice, white, cooked", "ifct:A015", "usda:20445",
               ("cooked rice", "boiled rice", "bhaat", "steamed rice"), serving=("cup", 158)),
    RecipeSpec("rice-brown-cooked", "Rice, brown, cooked", "ifct:A013", "usda:20037",
               ("cooked brown rice",), serving=("cup", 202)),
    RecipeSpec("toor-dal-boiled", "Toor dal, boiled", "ifct:B021", "usda:16102",
               ("arhar dal", "cooked dal", "dal"), MealRole.PROTEIN, ("cup", 168)),
    RecipeSpec("moong-dal-boiled", "Moong dal, boiled", "ifct:B010", "usda:16081",
               ("cooked moong dal", "dal"), MealRole.PROTEIN, ("cup", 202)),
    RecipeSpec("masoor-dal-boiled", "Masoor dal, boiled", "ifct:B013", "usda:16070",
               ("cooked masoor dal", "dal"), MealRole.PROTEIN, ("cup", 198)),
    RecipeSpec("chana-boiled", "Kala chana, boiled", "ifct:B002", "usda:16057",
               ("boiled chickpeas", "chana"), MealRole.PROTEIN, ("cup", 164)),
    RecipeSpec("rajma-boiled", "Rajma, boiled", "ifct:B020", "usda:16033",
               ("cooked kidney beans",), MealRole.PROTEIN, ("cup", 177)),
    RecipeSpec("soya-bean-boiled", "Soya bean, boiled", "ifct:B025", "usda:16109",
               ("cooked soybean",), MealRole.PROTEIN, ("cup", 172)),
    RecipeSpec("oats-porridge-water", "Oats porridge, made with water", "usda:08120", "usda:08121",
               ("oatmeal", "cooked oats"), serving=("cup", 234),
               instructions="Cooked in water, without salt, milk or sugar."),
]  # fmt: skip
