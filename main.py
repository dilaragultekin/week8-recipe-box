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
import math
import re
import sqlite3
from contextlib import closing
from fractions import Fraction
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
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
def list_recipes(tag: str | None = None):
    """List all recipes, or only those carrying `tag` (exact tag match,
    case-insensitive, surrounding whitespace ignored; empty tag = no filter)."""
    with closing(get_db()) as conn:
        rows = conn.execute("SELECT * FROM recipes ORDER BY id").fetchall()
    recipes = [_row_to_recipe(r) for r in rows]
    wanted = (tag or "").strip().casefold()
    if not wanted:
        return recipes
    return [
        rec for rec in recipes
        if any(t.strip().casefold() == wanted for t in rec["tags"])
    ]


@app.get("/recipes/{recipe_id}")
def get_recipe(recipe_id: int):
    with closing(get_db()) as conn:
        row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="unknown recipe")
    return _row_to_recipe(row)


def _parse_ids(raw: str) -> list[int]:
    """Parse "1,2,3" into unique ints (first-seen order); raise 422 if malformed."""
    parts = [p.strip() for p in raw.split(",")]
    if not raw.strip() or any(p == "" for p in parts):
        raise HTTPException(status_code=422, detail="ids must be a comma-separated list of integers")
    ids: list[int] = []
    for p in parts:
        try:
            value = int(p)
        except ValueError:
            raise HTTPException(status_code=422, detail=f"invalid recipe id: {p!r}")
        if value < 1:
            raise HTTPException(status_code=422, detail=f"invalid recipe id: {p!r}")
        if value not in ids:
            ids.append(value)
    return ids


def _ingredient_key(name: str) -> str:
    return " ".join(name.split()).casefold()


@app.get("/shopping-list")
def shopping_list(ids: str):
    recipe_ids = _parse_ids(ids)
    placeholders = ",".join("?" for _ in recipe_ids)
    with closing(get_db()) as conn:
        rows = conn.execute(
            f"SELECT * FROM recipes WHERE id IN ({placeholders})", recipe_ids
        ).fetchall()
    by_id = {row["id"]: _row_to_recipe(row) for row in rows}
    missing = [rid for rid in recipe_ids if rid not in by_id]
    if missing:
        raise HTTPException(
            status_code=404,
            detail={"message": "unknown recipe id(s)", "missing_ids": missing},
        )
    seen: set[str] = set()
    items: list[str] = []
    for rid in recipe_ids:
        for ingredient in by_id[rid]["ingredients"]:
            key = _ingredient_key(ingredient)
            if not key or key in seen:
                continue
            seen.add(key)
            items.append(ingredient.strip())
    return {"recipe_ids": recipe_ids, "items": items}


# --- Ingredient scaling -------------------------------------------------------
_UNICODE_FRACTIONS = {
    "¼": Fraction(1, 4), "½": Fraction(1, 2), "¾": Fraction(3, 4),
    "⅓": Fraction(1, 3), "⅔": Fraction(2, 3), "⅛": Fraction(1, 8),
    "⅜": Fraction(3, 8), "⅝": Fraction(5, 8), "⅞": Fraction(7, 8),
}
_UF = "".join(_UNICODE_FRACTIONS)
# A number with thousands separators: "1,500", "1,000,000", "1,500.25".
_THOUSANDS = r"\d{1,3}(?:,\d{3})+(?![\d,])(?:\.\d+)?"
_THOUSANDS_RE = re.compile(rf"^{_THOUSANDS}$")
# One quantity: "1 1/2", "1½", "1/2", "½", "1,500", "1.5", "1,5", "200".
_NUM = rf"(?:\d+\s+\d+/\d+|\d+\s*[{_UF}]|\d+/\d+|[{_UF}]|{_THOUSANDS}|\d+(?:[.,]\d+)?)"
# Leading quantity, optionally a range ("2-3", "2 – 3", "2 to 3").
_QTY_RE = re.compile(rf"^(\s*)({_NUM})(?:(\s*(?:-|–|to)\s*)({_NUM}))?(?![\d/])")


def _parse_number(text: str) -> Fraction | None:
    """Parse one matched quantity ("200", "1,500", "1,5", "1/2", "1 1/2", "1½") exactly; None if invalid."""
    text = text.strip()
    try:
        if text[-1] in _UNICODE_FRACTIONS:
            whole = text[:-1].strip()
            return (Fraction(int(whole)) if whole else 0) + _UNICODE_FRACTIONS[text[-1]]
        if " " in text:  # mixed number "1 1/2"
            whole, frac = text.split()
            return Fraction(int(whole)) + Fraction(frac)
        if _THOUSANDS_RE.match(text):  # "1,500" -> 1500
            return Fraction(text.replace(",", ""))
        return Fraction(text.replace(",", "."))  # "1,5" is a decimal comma
    except (ValueError, ZeroDivisionError):
        return None


def _format_number(value: Fraction) -> str:
    """Format a non-negative quantity as a plain decimal (never scientific notation).

    Whole numbers print as integers; values >= 1 are rounded to 2 decimals; values < 1
    keep 3 significant figures (0.0149 -> "0.0149", 1/3 -> "0.333"). Rounding is half-up
    and done with exact integer arithmetic, so any magnitude is safe.
    """
    if value.denominator == 1:
        return str(value.numerator)
    if value >= 1:
        places = 2
    else:  # 3 significant figures: find exponent e with 10**e <= value < 10**(e+1)
        e = len(str(value.numerator)) - len(str(value.denominator))
        if Fraction(10) ** e > value:
            e -= 1
        places = 2 - e
    scaled = math.floor(value * 10**places + Fraction(1, 2))
    digits = str(scaled).rjust(places + 1, "0")
    return (digits[:-places] + "." + digits[-places:]).rstrip("0").rstrip(".")


def scale_ingredient(ingredient: str, factor: float) -> str:
    """Scale the leading quantity of an ingredient string, e.g. "200 g flour" * 2 -> "400 g flour".

    Ingredients without a leading quantity ("salt to taste") are returned unchanged.
    """
    m = _QTY_RE.match(ingredient)
    if not m:
        return ingredient
    # Exact factor: repr() gives the shortest decimal for the float (0.1 -> 1/10).
    f = Fraction(repr(float(factor)))
    if f == 1:  # scaling by 1 never rewrites the line
        return ingredient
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
    """Return the recipe with every ingredient's leading quantity multiplied by `factor` (> 0, finite)."""
    if not math.isfinite(factor):
        raise HTTPException(status_code=422, detail="factor must be a finite number")
    recipe = get_recipe(recipe_id)
    recipe["ingredients"] = [scale_ingredient(i, factor) for i in recipe["ingredients"]]
    recipe["factor"] = factor
    return recipe
