"""Tests for GET /recipes?tag=... (Task 2: tag filter)."""
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def _seed():
    client.post("/recipes", json={"title": "Pancakes", "ingredients": ["flour"], "tags": ["breakfast", "sweet"]})
    client.post("/recipes", json={"title": "Omelette", "ingredients": ["eggs"], "tags": ["Breakfast"]})
    client.post("/recipes", json={"title": "Soup", "ingredients": ["water"], "tags": ["dinner"]})
    client.post("/recipes", json={"title": "Toast"})


def _titles(resp):
    assert resp.status_code == 200
    return [r["title"] for r in resp.json()]


def test_no_tag_returns_all():
    _seed()
    assert _titles(client.get("/recipes")) == ["Pancakes", "Omelette", "Soup", "Toast"]


def test_filter_by_tag():
    _seed()
    assert _titles(client.get("/recipes", params={"tag": "breakfast"})) == ["Pancakes", "Omelette"]
    assert _titles(client.get("/recipes", params={"tag": "dinner"})) == ["Soup"]


def test_case_insensitive_and_whitespace():
    _seed()
    assert _titles(client.get("/recipes", params={"tag": "BREAKFAST"})) == ["Pancakes", "Omelette"]
    assert _titles(client.get("/recipes", params={"tag": "  Breakfast  "})) == ["Pancakes", "Omelette"]


def test_unknown_tag_returns_empty_list():
    _seed()
    r = client.get("/recipes", params={"tag": "dessert"})
    assert r.status_code == 200
    assert r.json() == []


def test_substring_does_not_match():
    _seed()
    assert _titles(client.get("/recipes", params={"tag": "break"})) == []
    assert _titles(client.get("/recipes", params={"tag": "fast"})) == []


def test_empty_tag_is_no_filter():
    _seed()
    all_titles = _titles(client.get("/recipes"))
    assert _titles(client.get("/recipes?tag=")) == all_titles
    assert _titles(client.get("/recipes", params={"tag": "   "})) == all_titles


def test_response_shape_unchanged():
    _seed()
    r = client.get("/recipes", params={"tag": "sweet"})
    assert r.json() == [
        {"id": 1, "title": "Pancakes", "ingredients": ["flour"], "tags": ["breakfast", "sweet"]}
    ]


def test_empty_db_with_tag():
    r = client.get("/recipes", params={"tag": "breakfast"})
    assert r.status_code == 200
    assert r.json() == []
