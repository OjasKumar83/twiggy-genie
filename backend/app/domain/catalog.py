"""Restaurant search and menus. Results only ever contain dishes that are safe for the user."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import Dish, Restaurant, User
from app.domain import guardrails
from app.domain import query as queries
from app.domain.delivery import travel_minutes
from app.domain.errors import DomainError
from app.domain.schemas import DishOut, MenuResult, RestaurantMatch, RestaurantOut, SearchResult

DISHES_PER_RESTAURANT = 5
SPICY, MILD = 4, 2
CUISINES = (
    "South Indian", "North Indian", "Chinese", "Street Food", "Healthy", "Seafood", "Biryani", "Desserts"
)  # fmt: skip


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


def dish_out(d: Dish, travel: int) -> DishOut:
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
            "Please confirm with the restaurant."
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
    known_cuisine = next((c for c in CUISINES if cuisine and c.lower() == cuisine.strip().lower()), None)
    if cuisine and not known_cuisine:
        query = f"{query or ''} {cuisine}"  # "dosa" or "vegetarian" is not a cuisine; treat it as text
    q = queries.parse(query)
    veg_only = veg_only or q.veg
    min_spice = min_spice or (SPICY if q.spicy else None)
    max_spice = max_spice or (MILD if q.mild else None)
    max_price = max_price if max_price is not None else q.max_price
    max_eta_minutes = max_eta_minutes or q.max_eta_minutes

    stmt = select(Restaurant).where(Restaurant.city == user.city).options(selectinload(Restaurant.dishes))
    if not include_closed:
        stmt = stmt.where(Restaurant.is_open)
    if known_cuisine:
        stmt = stmt.where(Restaurant.cuisine == known_cuisine)
    if min_rating is not None:
        stmt = stmt.where(Restaurant.rating >= min_rating)

    # Every dish that passes the filters, with how many of the words its names contain.
    scored: list[tuple[int, Restaurant, Dish]] = []
    travel: dict[str, int] = {}
    for r in db.scalars(stmt):
        travel[r.id] = travel_minutes(user, r)
        for d in r.dishes:
            if (
                (veg_only and d.veg_type != "veg")
                or (q.nonveg and d.veg_type != "nonveg")
                or (q.jain and not guardrails.fits_diet("jain", d))
                or (max_price is not None and d.price > max_price)
                or (max_eta_minutes is not None and d.prep_minutes + travel[r.id] > max_eta_minutes)
                or (min_spice is not None and d.spice_level < min_spice)
                or (max_spice is not None and d.spice_level > max_spice)
            ):
                continue
            scored.append((queries.score(q.words, f"{d.name} {r.cuisine}", r.name), r, d))

    def safe(d: Dish) -> bool:
        return guardrails.is_safe(user, d) and not any(guardrails.contains_allergen(d, a) for a in q.avoid)

    exact = [(r, d) for score, r, d in scored if score == len(q.words)]
    chosen = [(r, d) for r, d in exact if safe(d)]
    notes = [_allergen_note(user)]
    match = "exact" if chosen else "unsafe" if exact else "none"
    if exact and not chosen:
        notes.append(
            f"{len(exact)} dishes matched, but every one conflicts with the diet, the "
            "allergies or what was asked to avoid. Try a different dish."
        )
    if not chosen and q.words:
        near = [(score, r, d) for score, r, d in scored if score and safe(d)]
        best = max((score for score, _, _ in near), default=0)
        chosen = [(r, d) for score, r, d in near if score == best]
        if chosen:
            match = match if match == "unsafe" else "closest"
            notes.append(
                f"Nothing available matches '{' '.join(q.words)}' exactly. These are the closest dishes. "
                "They are not the same dish, so check before adding one."
            )
    if not chosen and not exact:
        notes.append(
            f"Nothing in {user.city} matches these filters. Changing one, such as the price, may help."
        )

    by_restaurant: dict[str, tuple[Restaurant, list[Dish]]] = {}
    for r, d in chosen:
        by_restaurant.setdefault(r.id, (r, []))[1].append(d)
    results = [
        RestaurantMatch(
            **_restaurant_fields(r),
            matching_dishes=[
                dish_out(d, travel[r.id])
                for d in sorted(dishes, key=lambda d: (-d.rating, d.price, d.id))[:DISHES_PER_RESTAURANT]
            ],
            total_matching_dishes=len(dishes),
        )
        for r, dishes in by_restaurant.values()
    ]
    results.sort(key=lambda m: (-m.rating, m.restaurant_id))
    return SearchResult(
        restaurants=results[:limit],
        total_restaurants=len(results),
        match=match,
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
        dishes=[dish_out(d, travel) for d in safe],
        hidden_unsafe_dishes=len(r.dishes) - len(safe),
        note=_allergen_note(user),
    )
