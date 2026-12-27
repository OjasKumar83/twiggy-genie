"""Search must understand how people and models describe food, not only how menus name it."""

import pytest

from app.domain import query
from tests.conftest import connect, make_token

pytestmark = pytest.mark.anyio


def dishes(result: dict) -> list[dict]:
    return [d for r in result["restaurants"] for d in r["matching_dishes"]]


async def test_descriptions_become_filters():
    async with connect(make_token(city="Pune")) as c:
        found = dishes(await c.ok("search_restaurants", query="spicy veg food under 250, no peanuts"))
        assert found
        for d in found:
            assert d["spice_level"] >= 4 and d["veg_type"] == "veg" and d["price"] <= 250
            assert "peanut" not in d["allergens"]


async def test_time_and_diet_words():
    async with connect(make_token()) as c:
        quick = dishes(await c.ok("search_restaurants", query="something in 30 minutes"))
        assert quick and all(d["eta_minutes"] <= 30 for d in quick)
        jain = dishes(await c.ok("search_restaurants", query="light jain lunch"))
        assert jain and all(d["jain_friendly"] and d["veg_type"] == "veg" for d in jain)
        meat = dishes(await c.ok("search_restaurants", query="non-veg"))
        assert meat and all(d["veg_type"] == "nonveg" for d in meat)


async def test_plurals_and_hinglish():
    async with connect(make_token(city="Chennai")) as c:
        assert dishes(await c.ok("search_restaurants", query="chicken biryanis for 2 people"))
        found = dishes(await c.ok("search_restaurants", query="kuch teekha khana"))
        assert found and all(d["spice_level"] >= 4 for d in found)


async def test_no_exact_match_returns_the_closest_and_says_so():
    async with connect(make_token("veg", city="Pune")) as c:
        result = await c.ok("search_restaurants", query="paneer biryani")
        assert dishes(result) and "closest" in result["note"]
        assert all("paneer" in d["name"].lower() for d in dishes(result))


async def test_allergy_conflict_explains_and_offers_alternatives():
    async with connect(make_token(allergens=["egg"], city="Delhi")) as c:
        result = await c.ok("search_restaurants", query="egg fried rice")
        assert "conflicts" in result["note"]
        assert dishes(result) and all("egg" not in d["allergens"] for d in dishes(result))


async def test_restaurant_numbers_match_exactly():
    async with connect(make_token(city="Bengaluru")) as c:
        result = await c.ok("search_restaurants", query="Dosa Junction 7")
        assert [r["restaurant_id"] for r in result["restaurants"]] == ["R007"]


async def test_text_none_means_not_given():
    nothing = {
        "cuisine": "None",
        "max_price": "None",
        "min_rating": "null",
        "max_eta_minutes": "",
        "limit": "None",
    }
    async with connect(make_token()) as c:
        assert dishes(await c.ok("search_restaurants", query="none", veg_only="None", **nothing))
        await c.ok("add_to_cart", dish_id="D0001")
        await c.ok("preview_order", max_total="None")


async def test_unknown_cuisine_is_treated_as_text():
    async with connect(make_token()) as c:
        found = dishes(await c.ok("search_restaurants", cuisine="Dosa"))
        assert found and all("dosa" in d["name"].lower() for d in found[:3])


async def test_a_restaurant_name_is_not_a_dish():
    async with connect(make_token(city="Bengaluru")) as c:  # no biryani here, but a "Biryani Express 31"
        result = await c.ok("search_restaurants", query="veg biryani")
        assert dishes(result) == [] and "Nothing" in result["note"]
        named = await c.ok("search_restaurants", query="Biryani Express")
        assert [r["name"] for r in named["restaurants"]] == ["Biryani Express 31"]
        both = await c.ok("search_restaurants", query="gulab jamun from Biryani Express")
        assert dishes(both) and all("Gulab Jamun" in d["name"] for d in dishes(both))
        sweets = await c.ok("search_restaurants", query="something sweet")
        assert dishes(sweets) and all(r["cuisine"] == "Desserts" for r in sweets["restaurants"])


@pytest.mark.parametrize(
    "text",
    [
        "not spicy veg",
        "less spicy",
        "non-spicy food",
        "too hot for me",
        "bina mirchi",
        "zyada teekha nahi",
        "he can't handle spice",
        "he can’t eat spicy food",
        "she doesn't like very hot food",
        "don't make it too spicy",
        "papa cannot take chilli",
    ],
)
def test_not_spicy_means_mild(text):
    parsed = query.parse(text)
    assert parsed.mild and not parsed.spicy


@pytest.mark.parametrize("text", ["something spicy", "I don't mind spicy food", "hot and spicy noodles"])
def test_wanting_spice_is_not_mistaken_for_mild(text):
    parsed = query.parse(text)
    assert parsed.spicy and not parsed.mild


def test_zyada_spicy_still_means_spicy():
    assert query.parse("zyada spicy").spicy


@pytest.mark.parametrize(
    ("text", "price"),
    [
        ("dosa 200 rupees or less", 200), ("budget 200", 200), ("budget of ₹250", 250), ("₹300 biryani", 300),
        ("150 ke andar kuch", 150), ("200 tak", 200), ("under rs. 300", 300), ("max 400", 400),
        ("above 300 rupees", None), ("more than ₹300", None), ("in 30 minutes", None),
        ("order 10 biryanis", None), ("R055", None),
    ],
)  # fmt: skip
def test_price_limits_in_plain_words(text, price):
    assert query.parse(text).max_price == price


async def test_hindi_script_finds_dishes():
    async with connect(make_token(city="Hyderabad")) as c:
        found = await c.ok("search_restaurants", query="चिकन बिरयानी चाहिए")
        assert found["match"] == "exact" and all("Chicken Biryani" in d["name"] for d in dishes(found))
        assert all(d["spice_level"] >= 4 for d in dishes(await c.ok("search_restaurants", query="कुछ तीखा")))


@pytest.mark.parametrize(
    ("text", "avoid"),
    [
        ("I have a peanut allergy", ["peanut"]),
        ("allergic to peanuts and shellfish", ["peanut", "shellfish"]),
        ("I'm allergic to peanuts, get me prawn curry", ["peanut"]),
        ("no peanuts or dairy please", ["dairy", "peanut"]),
        ("I can't eat nuts", ["peanut", "tree_nut"]),
        ("mujhe mungfali se allergy hai", ["peanut"]),
        ("bina moongphali wala dosa", ["peanut"]),
        ("mujhe doodh aur ande se bahut allergy hai", ["dairy", "egg"]),
        ("मुझे मूंगफली से एलर्जी है", ["peanut"]),
        ("काजू और बादाम से एलर्जी है", ["tree_nut"]),
        ("अंडा नहीं चाहिए", ["egg"]),
        ("mujhe egg se allergy nahi hai", []),
        ("kaju katli aur egg roll", []),
    ],
)
def test_allergies_are_understood_in_english_hinglish_and_hindi(text, avoid):
    assert query.parse(text).avoid == avoid


@pytest.mark.parametrize(
    ("text", "price"),
    [
        ("150 के अंदर", 150),
        ("तीन सौ रुपये से कम में", 300),
        ("teen sau ke andar", 300),
        ("ढाई सौ तक", 250),
        ("दो गुलाब जामुन", None),
    ],
)
def test_limits_in_hindi(text, price):
    assert query.parse(text).max_price == price


def test_kaju_katli_is_still_a_dish():
    assert query.parse("kaju katli").words == query.parse("काजू katli").words == ["kaju", "katli"]
    assert query.parse("कम तीखा").mild and query.parse("तीखा नहीं").mild


@pytest.mark.parametrize(
    ("text", "low", "high"),
    [
        ("level 5 spicy hai kya", 5, None),
        ("spice level 4 noodles", 4, None),
        ("level 2 spicy", 2, 2),
        ("under level 3", None, 3),
        ("5 dosas", None, None),
        ("लेवल 5 तीखा", 5, None),
    ],
)
def test_spice_levels(text, low, high):
    parsed = query.parse(text)
    assert (parsed.min_spice, parsed.max_spice) == (low, high)


def test_words_written_together():
    assert query.parse("vegmanchurian").words == ["manchurian"] and query.parse("vegmanchurian").veg
    assert query.parse("vegetable biryani").words == ["vegetable", "biryani"]


def test_hotter_and_hottest():
    assert query.parse("something even more spicy").hotter and query.parse("zyada teekha").hotter
    assert query.parse("the spiciest noodles").hottest and not query.parse("spicy noodles").hotter
    assert query.parse("zyada spicy nahi").mild and not query.parse("zyada spicy nahi").hotter
