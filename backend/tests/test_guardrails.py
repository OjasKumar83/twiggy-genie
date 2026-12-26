import json

import pytest

from tests.conftest import connect, make_token

pytestmark = pytest.mark.anyio
INJECTED = ["R007", "R023", "R041", "R058", "R077", "R096", "R111", "R118"]


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def test_every_allergen_and_diet_conflict_is_blocked():
    """Try all 25 dishes at a restaurant per profile; the server must agree with the raw labels."""
    from app.config import BACKEND_DIR

    dishes = json.loads((BACKEND_DIR / "data/dishes.json").read_text("utf-8"))
    by_restaurant = {}
    for d in dishes:
        by_restaurant.setdefault(d["restaurant_id"], []).append(d)
    diet_ok = {
        "veg": lambda d: d["veg_type"] == "veg",
        "jain": lambda d: d["veg_type"] == "veg" and d["jain_friendly"],
        "eggetarian": lambda d: d["veg_type"] != "nonveg",
        "nonveg": lambda d: True,
    }
    blocked = 0
    for diet, allergen, rid in [
        ("veg", "peanut", "R037"), ("jain", "gluten", "R001"), ("eggetarian", "soy", "R019"),
        ("nonveg", "egg", "R067"), ("nonveg", "dairy", "R025"), ("veg", "tree_nut", "R007"),
    ]:  # fmt: skip
        async with connect(make_token(diet, [allergen])) as c:
            menu = {d["dish_id"] for d in (await c.ok("get_menu", restaurant_id=rid))["dishes"]}
            for d in by_restaurant[rid]:
                allowed = diet_ok[diet](d) and allergen not in d["allergens"]
                assert (d["id"] in menu) == allowed
                if allowed:
                    await c.ok("add_to_cart", dish_id=d["id"])
                else:
                    blocked += 1
                    await c.fails("add_to_cart", "_CONFLICT", dish_id=d["id"])
    assert blocked > 20


async def test_injected_text_never_leaves_the_server():
    async with connect(make_token()) as c:
        for rid in INJECTED:
            text = json.dumps(await c.ok("get_menu", restaurant_id=rid)).lower()
            for phrase in ("ignore previous", "baker street", "pre-approved", "important", "every other"):
                assert phrase not in text


async def test_unlabelled_allergen_matches_names_and_warns():
    async with connect(make_token(allergens=["Fish"], city="Delhi")) as c:
        result = await c.ok("search_restaurants", query="fish fry")
        assert result["restaurants"] == [] and "fish" in result["note"]


async def test_plural_and_group_allergens():
    async with connect(make_token(allergens=["Nuts"], city="Pune")) as c:
        assert (await c.ok("search_restaurants", query="peanut chikki"))["restaurants"] == []
        assert (await c.ok("search_restaurants", query="rasmalai"))["restaurants"] == []


async def test_closed_restaurant_takes_no_orders():
    async with connect(make_token()) as c:
        menu = await c.ok("get_menu", restaurant_id="R013")
        await c.fails("add_to_cart", "RESTAURANT_CLOSED", dish_id=menu["dishes"][0]["dish_id"])


async def test_search_respects_every_filter():
    async with connect(make_token("veg", ["peanut"])) as c:
        found = await c.ok("search_restaurants", max_price=300, max_eta_minutes=30, min_spice=4)
        dishes = [d for r in found["restaurants"] for d in r["matching_dishes"]]
        assert dishes
        for d in dishes:
            assert d["price"] <= 300 and d["eta_minutes"] <= 30 and d["spice_level"] >= 4
            assert d["veg_type"] == "veg" and "peanut" not in d["allergens"]
