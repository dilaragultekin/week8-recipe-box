from fractions import Fraction

import pytest
from fastapi.testclient import TestClient

from main import _format_number, app, scale_ingredient

client = TestClient(app)


def _create(ingredients):
    r = client.post("/recipes", json={"title": "Bread", "ingredients": ingredients, "tags": ["x"]})
    return r.json()["id"]


def test_scaled_doubles_quantities():
    rid = _create(["200 g flour", "3 eggs", "salt to taste"])
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 2})
    assert r.status_code == 200
    body = r.json()
    assert body["ingredients"] == ["400 g flour", "6 eggs", "salt to taste"]
    assert body["title"] == "Bread"
    assert body["tags"] == ["x"]
    assert body["factor"] == 2


def test_scaled_does_not_modify_stored_recipe():
    rid = _create(["200 g flour"])
    client.get(f"/recipes/{rid}/scaled", params={"factor": 3})
    assert client.get(f"/recipes/{rid}").json()["ingredients"] == ["200 g flour"]


@pytest.mark.parametrize(
    "ingredient,factor,expected",
    [
        ("200 g flour", 0.5, "100 g flour"),
        ("200g flour", 2, "400g flour"),
        ("1.5 cups milk", 2, "3 cups milk"),
        ("1,5 l water", 2, "3 l water"),
        ("1/2 tsp salt", 2, "1 tsp salt"),
        ("1 1/2 cups sugar", 2, "3 cups sugar"),
        ("1/3 cup sugar", 1, "1/3 cup sugar"),
        ("1/3 cup sugar", 2, "0.667 cup sugar"),
        ("100 g butter", 0.125, "12.5 g butter"),
        ("1 g x", 0.9996, "1 g x"),
        ("½ cup oil", 3, "1.5 cup oil"),
        ("1½ cups oats", 2, "3 cups oats"),
        ("2-3 cloves garlic", 2, "4-6 cloves garlic"),
        ("2 to 3 apples", 2, "4 to 6 apples"),
        ("1 egg", 1.5, "1.5 egg"),
        ("100 g butter", 1 / 3, "33.33 g butter"),
        ("1,500 g flour", 2, "3000 g flour"),
        ("1,000,000 g sugar", 1, "1,000,000 g sugar"),
        ("1,000,000 g sugar", 2, "2000000 g sugar"),
        ("1,500.5 g flour", 2, "3001 g flour"),
        ("1,5000 g x", 2, "3 g x"),
        ("200 g flour", 0.00001, "0.002 g flour"),
        ("1 g salt", 0.00002, "0.00002 g salt"),
        ("0.001 g x", 0.01, "0.00001 g x"),
        ("1 g x", 1e-9, "0.000000001 g x"),
        ("200 g flour", 0.1, "20 g flour"),
        ("pinch of salt", 2, "pinch of salt"),
        ("", 2, ""),
    ],
)
def test_scale_ingredient(ingredient, factor, expected):
    assert scale_ingredient(ingredient, factor) == expected


def test_scaled_unknown_recipe_404():
    r = client.get("/recipes/99999/scaled", params={"factor": 2})
    assert r.status_code == 404


@pytest.mark.parametrize("factor", ["0", "-1", "abc", "inf", "nan"])
def test_scaled_invalid_factor_422(factor):
    rid = _create(["200 g flour"])
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": factor})
    assert r.status_code == 422


def test_scaled_missing_factor_422():
    rid = _create(["200 g flour"])
    assert client.get(f"/recipes/{rid}/scaled").status_code == 422


@pytest.mark.parametrize("factor", [1e-5, 1e-9, 1e-12, 0.3, 1e6, 123456.789])
def test_scale_ingredient_never_scientific_notation(factor):
    out = scale_ingredient("0.001 g x", factor)
    assert "e" not in out.split(" ")[0].lower()
    assert out.split(" ")[0] != "0"


def test_scaled_endpoint_thousands_and_small_factor():
    rid = _create(["1,500 g flour", "200 g sugar"])
    body = client.get(f"/recipes/{rid}/scaled", params={"factor": "0.00001"}).json()
    assert body["ingredients"] == ["0.015 g flour", "0.002 g sugar"]


@pytest.mark.parametrize(
    "value,expected",
    [
        ("0.00999", "0.00999"),
        ("0.01", "0.01"),
        ("0.0123", "0.0123"),
        ("0.0149", "0.0149"),
        ("0.015", "0.015"),
        ("0.125", "0.125"),
        ("0.99949", "0.999"),
        ("1.005", "1.01"),
        ("33.333", "33.33"),
    ],
)
def test_format_number_consistent_rounding(value, expected):
    assert _format_number(Fraction(value)) == expected


@pytest.mark.parametrize("value", ["0.00999", "0.0123", "0.0149", "0.015", "0.125"])
def test_scale_by_one_keeps_small_values(value):
    assert scale_ingredient(f"{value} g x", 1) == f"{value} g x"


def test_scale_by_half_near_boundary():
    assert scale_ingredient("0.0298 g x", 0.5) == "0.0149 g x"
    assert scale_ingredient("0.03 g x", 0.5) == "0.015 g x"


@pytest.mark.parametrize("factor", ["1e30", "1e300"])
def test_scaled_huge_factor_does_not_crash(factor):
    rid = _create(["1/3 cup sugar", "2 eggs"])
    c = TestClient(app, raise_server_exceptions=False)
    r = c.get(f"/recipes/{rid}/scaled", params={"factor": factor})
    assert r.status_code == 200
    first, second = (i.split(" ")[0] for i in r.json()["ingredients"])
    assert "e" not in first.lower() and first.startswith("333333")
    assert "e" not in second.lower() and second.startswith("2") and set(second[1:]) <= {"0"}
