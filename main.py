"""Recipe Box — starter app for Week 8.

A tiny FastAPI service for recipes and tags, with a static frontend. Use it as the
playground for concurrent multi-agent work and a generator-critic loop.

Run:
    pip install -r requirements.txt
    uvicorn main:app --reload
    # open http://localhost:8000/
Test:
    pytest
"""
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

BASE = Path(__file__).parent
DB_PATH = BASE / "recipes.db"

app = FastAPI(title="Recipe Box")


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(get_db()) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS recipes (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT NOT NULL,
                ingredients TEXT NOT NULL,  -- JSON list of strings
                tags        TEXT NOT NULL   -- JSON list of strings
            )"""
        )
        conn.commit()


init_db()


class RecipeIn(BaseModel):
    title: str
    ingredients: list[str] = []
    tags: list[str] = []


def _row_to_recipe(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "ingredients": json.loads(row["ingredients"]),
        "tags": json.loads(row["tags"]),
    }


@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")


@app.post("/recipes")
def create_recipe(recipe: RecipeIn):
    with closing(get_db()) as conn:
        cur = conn.execute(
            "INSERT INTO recipes (title, ingredients, tags) VALUES (?, ?, ?)",
            (recipe.title, json.dumps(recipe.ingredients), json.dumps(recipe.tags)),
        )
        conn.commit()
        rid = cur.lastrowid
    return {"id": rid, **recipe.model_dump()}


@app.get("/recipes")
def list_recipes():
    with closing(get_db()) as conn:
        rows = conn.execute("SELECT * FROM recipes ORDER BY id").fetchall()
    return [_row_to_recipe(r) for r in rows]


@app.get("/recipes/{recipe_id}")
def get_recipe(recipe_id: int):
    with closing(get_db()) as conn:
        row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="unknown recipe")
    return _row_to_recipe(row)


# --- Ingredient scaling -------------------------------------------------------
import math
import re
from fractions import Fraction

from fastapi import Query

_UNICODE_FRACTIONS = {
    "¼": Fraction(1, 4), "½": Fraction(1, 2), "¾": Fraction(3, 4),
    "⅓": Fraction(1, 3), "⅔": Fraction(2, 3), "⅛": Fraction(1, 8),
    "⅜": Fraction(3, 8), "⅝": Fraction(5, 8), "⅞": Fraction(7, 8),
}
_UF = "".join(_UNICODE_FRACTIONS)
# One quantity: "1 1/2", "1½", "1/2", "½", "1.5", "1,5", "200".
_NUM = rf"(?:\d+\s+\d+/\d+|\d+\s*[{_UF}]|\d+/\d+|[{_UF}]|\d+(?:[.,]\d+)?)"
# Leading quantity, optionally a range ("2-3", "2 – 3", "2 to 3").
_QTY_RE = re.compile(rf"^(\s*)({_NUM})(?:(\s*(?:-|–|to)\s*)({_NUM}))?(?![\d/])")


def _parse_number(text: str) -> Fraction | None:
    text = text.strip()
    try:
        if text[-1] in _UNICODE_FRACTIONS:
            whole = text[:-1].strip()
            return (Fraction(int(whole)) if whole else 0) + _UNICODE_FRACTIONS[text[-1]]
        if " " in text:  # mixed number "1 1/2"
            whole, frac = text.split()
            return Fraction(int(whole)) + Fraction(frac)
        return Fraction(text.replace(",", "."))
    except (ValueError, ZeroDivisionError):
        return None


def _format_number(value: Fraction) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    s = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return s if s not in ("0", "-0") else f"{float(value):.3g}"


def scale_ingredient(ingredient: str, factor: float) -> str:
    """Scale the leading quantity of an ingredient string, e.g. "200 g flour" * 2 -> "400 g flour".

    Ingredients without a leading quantity ("salt to taste") are returned unchanged.
    """
    m = _QTY_RE.match(ingredient)
    if not m:
        return ingredient
    f = Fraction(factor).limit_denominator(10_000)
    first = _parse_number(m.group(2))
    if first is None:
        return ingredient
    out = m.group(1) + _format_number(first * f)
    if m.group(4) is not None:
        second = _parse_number(m.group(4))
        if second is None:
            return ingredient
        out += m.group(3) + _format_number(second * f)
    return out + ingredient[m.end():]


@app.get("/recipes/{recipe_id}/scaled")
def get_scaled_recipe(recipe_id: int, factor: float = Query(..., gt=0)):
    if not math.isfinite(factor):
        raise HTTPException(status_code=422, detail="factor must be a finite number")
    recipe = get_recipe(recipe_id)
    recipe["ingredients"] = [scale_ingredient(i, factor) for i in recipe["ingredients"]]
    recipe["factor"] = factor
    return recipe
