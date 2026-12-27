"""Safety rules. Plain code with no model involved, shared by the API, MCP server and Genie."""

import re

from app.db.models import Dish, Restaurant, User
from app.domain.errors import DomainError

KNOWN_ALLERGENS = frozenset({"dairy", "gluten", "soy", "peanut", "tree_nut", "egg", "shellfish"})

_ALLERGEN_ALIASES: dict[str, tuple[str, ...]] = {
    "nut": ("peanut", "tree_nut"),
    "groundnut": ("peanut",),
    "treenut": ("tree_nut",),
    "cashew": ("tree_nut",),
    "almond": ("tree_nut",),
    "walnut": ("tree_nut",),
    "pistachio": ("tree_nut",),
    "milk": ("dairy",),
    "lactose": ("dairy",),
    "wheat": ("gluten",),
    "soya": ("soy",),
    "soybean": ("soy",),
    "prawn": ("shellfish",),
    "shrimp": ("shellfish",),
    "crab": ("shellfish",),
    "hazelnut": ("tree_nut",),
    "pecan": ("tree_nut",),
    "crustacean": ("shellfish",),
    "lobster": ("shellfish",),
    "seafood": ("shellfish", "fish"),
    "coeliac": ("gluten",),
    "celiac": ("gluten",),
}
# Foods that contain an allergen. "Allergic to paneer" means dairy, but "no paneer" may be only about taste.
_MADE_WITH: dict[str, str] = {
    "cheese": "dairy", "paneer": "dairy", "butter": "dairy", "ghee": "dairy", "curd": "dairy",
    "dahi": "dairy", "yogurt": "dairy", "yoghurt": "dairy", "cream": "dairy", "khoya": "dairy",
    "tofu": "soy", "maida": "gluten", "atta": "gluten", "flour": "gluten", "bread": "gluten",
    "barley": "gluten", "rye": "gluten", "sooji": "gluten", "suji": "gluten", "rava": "gluten",
    "semolina": "gluten",
}  # fmt: skip
# Every single word for an allergen that we understand.
ALLERGEN_WORDS = tuple(sorted({*KNOWN_ALLERGENS - {"tree_nut"}, "tree nut", "fish", *_ALLERGEN_ALIASES}))
FOODS_WITH_ALLERGENS = tuple(sorted(_MADE_WITH))
_DIET_ALIASES = {
    "vegetarian": "veg",
    "non_veg": "nonveg",
    "non_vegetarian": "nonveg",
    "nonvegetarian": "nonveg",
    "eggitarian": "eggetarian",
}
DIETS = ("veg", "jain", "eggetarian", "nonveg")


def _slug(value: str) -> str:
    return re.sub(r"[\s\-]+", "_", value.strip().lower())


def normalise_diet(value: str) -> str:
    diet = _DIET_ALIASES.get(_slug(value), _slug(value))
    if diet not in DIETS:
        raise DomainError("INVALID_DIET", f"Diet must be one of: {', '.join(DIETS)}.")
    return diet


def normalise_allergens(values: list[str], *, foods: bool = True) -> list[str]:
    """The names our dataset uses. With `foods`, "paneer" counts as dairy. A name we do not know is kept:
    `label_note` then says that no menu carries a label for it."""
    result: set[str] = set()
    for value in values:
        slug = _slug(value)
        if not slug:
            continue
        candidates = (slug, slug.removesuffix("s"), slug.removesuffix("es"))
        known = next((c for c in candidates if c in KNOWN_ALLERGENS), None)
        alias = next((_ALLERGEN_ALIASES[c] for c in candidates if c in _ALLERGEN_ALIASES), None)
        made_with = next((_MADE_WITH[c] for c in candidates if foods and c in _MADE_WITH), None)
        result.update((known,) if known else alias or ((made_with,) if made_with else (candidates[1],)))
    return sorted(result)


def unverifiable_allergens(user: User) -> list[str]:
    """Allergens the dataset has no label for. We match dish names but cannot promise safety."""
    return [a for a in user.allergens if a not in KNOWN_ALLERGENS]


def label_note(user: User) -> str | None:
    """What to tell the user about an allergy that no menu carries a label for."""
    if unknown := unverifiable_allergens(user):
        names = ", ".join(a.replace("_", " ") for a in unknown)
        return (
            f"Menus carry no label for: {names}. Only dish names were checked. "
            "Please confirm with the restaurant."
        )
    return None


def contains_allergen(dish: Dish, allergen: str) -> bool:
    if allergen in KNOWN_ALLERGENS:
        return allergen in dish.allergens
    return allergen.replace("_", " ") in dish.name.lower()  # no label exists, so check the name


def allergen_conflicts(user: User, dish: Dish) -> list[str]:
    return [a for a in user.allergens if contains_allergen(dish, a)]


def fits_diet(diet: str, dish: Dish) -> bool:
    match diet:
        case "nonveg":
            return True
        case "eggetarian":
            return dish.veg_type in ("veg", "egg")
        case "veg":
            return dish.veg_type == "veg"
        case "jain":
            return dish.veg_type == "veg" and dish.jain_friendly
    return False  # unknown diet: fail closed


def is_safe(user: User, dish: Dish) -> bool:
    return fits_diet(user.diet, dish) and not allergen_conflicts(user, dish)


def assert_safe(user: User, dish: Dish) -> None:
    if conflicts := allergen_conflicts(user, dish):
        raise DomainError(
            "ALLERGEN_CONFLICT",
            f"{dish.name} contains {', '.join(conflicts)}, which is in the user's allergy profile. "
            "It cannot be ordered. Offer a safe alternative.",
        )
    if not fits_diet(user.diet, dish):
        raise DomainError(
            "DIET_CONFLICT",
            f"{dish.name} does not fit the user's {user.diet} diet. It cannot be ordered. "
            "Offer a suitable alternative.",
        )


def assert_open(restaurant: Restaurant) -> None:
    if not restaurant.is_open:
        raise DomainError("RESTAURANT_CLOSED", f"{restaurant.name} is closed and cannot take orders.")


def safe_summary(restaurant: Restaurant) -> str:
    """Built only from structured fields, so text injected into a description has no way through."""
    return f"{restaurant.cuisine} restaurant in {restaurant.city}, rated {restaurant.rating}."
