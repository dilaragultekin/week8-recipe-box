from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def _make(title, ingredients):
    r = client.post("/recipes", json={"title": title, "ingredients": ingredients})
    assert r.status_code == 200
    return r.json()["id"]


def test_merges_and_dedupes_case_and_whitespace_insensitive():
    a = _make("Pancakes", ["Flour", "milk", "eggs"])
    b = _make("Omelette", ["  EGGS ", "Milk", "cheese", "flour"])
    r = client.get(f"/shopping-list?ids={a},{b}")
    assert r.status_code == 200
    assert r.json() == {"recipe_ids": [a, b], "items": ["Flour", "milk", "eggs", "cheese"]}


def test_internal_whitespace_collapsed_and_first_spelling_kept():
    a = _make("A", ["Olive  Oil"])
    b = _make("B", ["olive oil", "salt"])
    r = client.get(f"/shopping-list?ids={a},{b}")
    assert r.json()["items"] == ["Olive  Oil", "salt"]


def test_order_follows_ids_order():
    a = _make("A", ["apple"])
    b = _make("B", ["banana"])
    r = client.get(f"/shopping-list?ids={b},{a}")
    assert r.json() == {"recipe_ids": [b, a], "items": ["banana", "apple"]}


def test_same_id_twice_counts_once():
    a = _make("A", ["rice", "beans"])
    r = client.get(f"/shopping-list?ids={a},{a}")
    assert r.status_code == 200
    assert r.json() == {"recipe_ids": [a], "items": ["rice", "beans"]}


def test_spaces_around_ids_allowed():
    a = _make("A", ["x"])
    r = client.get("/shopping-list", params={"ids": f" {a} "})
    assert r.status_code == 200
    assert r.json()["recipe_ids"] == [a]


def test_recipe_without_ingredients():
    a = _make("Empty", [])
    r = client.get(f"/shopping-list?ids={a}")
    assert r.json() == {"recipe_ids": [a], "items": []}


def test_missing_ids_404_names_them():
    a = _make("A", ["x"])
    r = client.get(f"/shopping-list?ids={a},9998,9999")
    assert r.status_code == 404
    assert r.json()["detail"]["missing_ids"] == [9998, 9999]


def test_malformed_ids_422():
    for bad in ["abc", "1,abc", "", ",", "1,,2", "1.5", "0", "-1"]:
        r = client.get("/shopping-list", params={"ids": bad})
        assert r.status_code == 422, bad


def test_ids_param_absent_422():
    r = client.get("/shopping-list")
    assert r.status_code == 422
