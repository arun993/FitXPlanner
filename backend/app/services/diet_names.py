"""Meal names after a food is swapped: "Roti, paneer and peas" with soya chunks for paneer
becomes "Roti, soya chunks and peas". Standard library only."""

import re

# Foods whose catalog name is not what a meal calls them.
_MEAL_WORDS = {"roti": "roti"}  # serving unit -> word, e.g. atta, jowar and bajra are "roti"


def short_food_name(name: str, serving_unit: str = "g") -> str:
    """What a meal name calls a food: "Soya chunks (defatted soy flour)" -> "soya chunks",
    "Chicken, poultry, breast, skinless" -> "chicken", atta (served as rotis) -> "roti"."""
    if serving_unit in _MEAL_WORDS:
        return _MEAL_WORDS[serving_unit]
    return re.split(r"[,(]", name, maxsplit=1)[0].strip().lower()


_SWAPPED = re.compile(r" \(([^()]+) instead of ([^()]+)\)")


def renamed_meal(meal_name: str, old: str, new: str, *, mention: bool = True) -> str:
    """`meal_name` with the food `old` replaced by `new`, keeping a capital at the start.
    "Kala chana" also matches a meal's "chana". When the meal does not name the old food,
    say what changed if `mention` (a main food), else keep the name (oil, vegetables).
    Swapping again updates the note: "(sunflower oil instead of ghee)" then rice bran oil
    gives "(rice bran oil instead of ghee)", and going back to ghee removes the note."""
    if old == new:
        return meal_name
    base = _SWAPPED.sub("", meal_name)
    notes = [(m.group(1), m.group(2)) for m in _SWAPPED.finditer(meal_name)]
    for index, (now, was) in enumerate(notes):
        if now == old:
            notes[index] = (new, was)
            kept = [n for n in notes if n[0] != n[1]]
            return (base + "".join(f" ({a} instead of {b})" for a, b in kept))[:150]
    words = old.split()
    for candidate in dict.fromkeys([old, words[-1]]):
        match = re.search(rf"\b{re.escape(candidate)}\b", base, re.IGNORECASE)
        if match:
            replacement = new.capitalize() if match.group(0)[0].isupper() else new
            base = base[: match.start()] + replacement + base[match.end() :]
            return (base + "".join(f" ({a} instead of {b})" for a, b in notes))[:150]
    if not mention:
        return meal_name
    return (meal_name + f" ({new} instead of {old})")[:150]
