"""Delivery area and ETA: prep time plus distance-based travel time."""

from math import asin, ceil, cos, radians, sin, sqrt

from app.db.models import Restaurant, User
from app.domain.areas import AREAS, find_area
from app.domain.errors import DomainError

# Centre of the dataset's restaurants per city; the default pin when a user gives no coordinates.
CITY_CENTRES = {
    "Bengaluru": (12.9715, 77.5877),
    "Mumbai": (19.0707, 72.8796),
    "Delhi": (28.6182, 77.2077),
    "Hyderabad": (17.3915, 78.4870),
    "Chennai": (13.0813, 80.2822),
    "Pune": (18.5212, 73.8662),
}
_CITY_ALIASES = {"bangalore": "Bengaluru", "bombay": "Mumbai", "new delhi": "Delhi", "madras": "Chennai"}
ROAD_FACTOR = 1.3  # roads are longer than straight lines
SPEED_KMPH = 25


def normalise_city(value: str) -> str:
    key = value.strip().lower()
    city = _CITY_ALIASES.get(key, key.title())
    if city not in CITY_CENTRES:
        raise DomainError("INVALID_CITY", f"Twiggy delivers in: {', '.join(CITY_CENTRES)}.")
    return city


def pin_for(city: str, address: str) -> tuple[float, float]:
    """Where to measure from: the area named in the address, or the city centre if we do not know it."""
    area = find_area(city, address)
    return AREAS[city][area] if area else CITY_CENTRES[city]


def distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    a = (
        sin(radians(lat2 - lat1) / 2) ** 2
        + cos(radians(lat1)) * cos(radians(lat2)) * sin(radians(lng2 - lng1) / 2) ** 2
    )
    return 2 * 6371 * asin(sqrt(a))


def travel_minutes(user: User, restaurant: Restaurant) -> int:
    km = distance_km(user.lat, user.lng, restaurant.lat, restaurant.lng) * ROAD_FACTOR
    return ceil(km / SPEED_KMPH * 60)


def assert_deliverable(user: User, restaurant: Restaurant) -> None:
    if user.city != restaurant.city:
        raise DomainError(
            "OUT_OF_DELIVERY_AREA",
            f"{restaurant.name} is in {restaurant.city}, but the delivery address is in {user.city}.",
        )
