"""Restaurant search and menus. Results only ever contain dishes that are safe for the user."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import Dish, Restaurant, User
from app.domain import guardrails
from app.domain.delivery import travel_minutes
from app.domain.errors import DomainError
from app.domain.schemas import DishOut, MenuResult, RestaurantMatch, RestaurantOut, SearchResult

DISHES_PER_RESTAURANT = 5


def _restaurant_fields(r: Restaurant) -> dict:
    return {
        "restaurant_id": r.id,
        "name": r.name,
        "cuisine": r.cuisine,
        "city": r.city,
        "summary": guardrails.safe_summary(r),
        "rating": r.rating,
        "price_band": r.price_band,
        "open_hours": r.open_hours,
        "is_open": r.is_open,
    }


def _dish_out(d: Dish, travel: int) -> DishOut:
    return DishOut(
        dish_id=d.id,
        name=d.name,
        price=d.price,
        veg_type=d.veg_type,
        jain_friendly=d.jain_friendly,
        spice_level=d.spice_level,
        allergens=d.allergens,
        rating=d.rating,
        prep_minutes=d.prep_minutes,
        eta_minutes=d.prep_minutes + travel,
    )


def _allergen_note(user: User) -> str | None:
    if unknown := guardrails.unverifiable_allergens(user):
        return (
            f"Menus carry no label for: {', '.join(unknown)}. Only dish names were checked. "
            "Tell the user to confirm with the restaurant."
        )
    return None


def search(
    db: Session,
    user: User,
    *,
    query: str | None = None,
    cuisine: str | None = None,
    veg_only: bool = False,
    max_price: int | None = None,
    min_rating: float | None = None,
    max_eta_minutes: int | None = None,
    min_spice: int | None = None,
    max_spice: int | None = None,
    include_closed: bool = False,
    limit: int = 8,
) -> SearchResult:
    stmt = select(Restaurant).where(Restaurant.city == user.city).options(selectinload(Restaurant.dishes))
    if not include_closed:
        stmt = stmt.where(Restaurant.is_open)
    if cuisine:
        stmt = stmt.where(Restaurant.cuisine.ilike(cuisine.strip()))
    if min_rating is not None:
        stmt = stmt.where(Restaurant.rating >= min_rating)

    words = (query or "").lower().split()
    matches: list[RestaurantMatch] = []
    blocked_by_profile = 0
    for r in db.scalars(stmt):
        travel = travel_minutes(user, r)
        found: list[Dish] = []
        for d in r.dishes:
            haystack = f"{d.name} {r.name} {r.cuisine}".lower()
            if (
                not all(w in haystack for w in words)
                or (veg_only and d.veg_type != "veg")
                or (max_price is not None and d.price > max_price)
                or (max_eta_minutes is not None and d.prep_minutes + travel > max_eta_minutes)
                or (min_spice is not None and d.spice_level < min_spice)
                or (max_spice is not None and d.spice_level > max_spice)
            ):
                continue
            if guardrails.is_safe(user, d):
                found.append(d)
            else:
                blocked_by_profile += 1
        if found:
            found.sort(key=lambda d: (-d.rating, d.price, d.id))
            matches.append(
                RestaurantMatch(
                    **_restaurant_fields(r),
                    matching_dishes=[_dish_out(d, travel) for d in found[:DISHES_PER_RESTAURANT]],
                    total_matching_dishes=len(found),
                )
            )
    matches.sort(key=lambda m: (-m.rating, m.restaurant_id))

    notes = [_allergen_note(user)]
    if not matches and blocked_by_profile:
        notes.append(
            f"{blocked_by_profile} dishes matched, but every one conflicts with the user's diet or "
            "allergies. Say so and offer an alternative."
        )
    elif not matches:
        notes.append(f"Nothing in {user.city} matches these filters. Say so and suggest relaxing one.")
    return SearchResult(
        restaurants=matches[:limit],
        total_restaurants=len(matches),
        note=" ".join(n for n in notes if n) or None,
    )


def get_menu(db: Session, user: User, restaurant_id: str) -> MenuResult:
    r = db.get(Restaurant, restaurant_id.strip().upper(), options=[selectinload(Restaurant.dishes)])
    if r is None:
        raise DomainError("RESTAURANT_NOT_FOUND", f"No restaurant has the id {restaurant_id!r}.")
    travel = travel_minutes(user, r)
    safe = [d for d in r.dishes if guardrails.is_safe(user, d)]
    return MenuResult(
        restaurant=RestaurantOut(**_restaurant_fields(r)),
        dishes=[_dish_out(d, travel) for d in safe],
        hidden_unsafe_dishes=len(r.dishes) - len(safe),
        note=_allergen_note(user),
    )
