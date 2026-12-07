# Critic review — round 1 (commit 859bad2)

| # | Criterion | Result | Reason |
|---|---|---|---|
| 1 | Correctness – numbers | FAIL | Integers, decimals, fractions and mixed numbers work, but a comma is always read as a decimal point: "1,500 g flour" ×2 gives "3 g flour", and "1,000,000 g" ×1 gives "1,000 g". Small factors are cut down by `limit_denominator(10_000)`: "200 g flour" ×0.00001 gives "0 g flour" (should be 0.002), and some results print in scientific notation ("0.001 g x" ×0.01 gives "1e-05 g x"). |
| 2 | Correctness – non-scalable lines | PASS | "salt to taste", "pinch of salt" and "" come back unchanged. "2 eggs" becomes "4 eggs". Units glued to numbers and text after the quantity are kept ("200g flour" becomes "400g flour", "2 eggs, beaten" becomes "4 eggs, beaten"). |
| 3 | Correctness – input and errors | PASS | 0, 0.0, -1, nan, inf, -inf, 1e309, abc and "" all return 422. An unknown id returns 404. A missing factor returns 422 and has a test. GET /recipes/{id} after scaling still shows the original ingredients. |
| 4 | Tests | PASS | The suite passes (26 tests, the 3 original ones included). Every rule has a focused test, and the tests use the conftest temporary DB. Nothing covers the number-format bugs above, though (see required change 3). |
| 5 | Clarity | FAIL | `_parse_number` and `_format_number` have no docstrings. The `"-0"` check in `_format_number` can never run, because quantities are never negative and factor > 0. The `import math/re/Fraction/Query` lines sit in the middle of the file, below the routes, instead of with the module imports at the top. |

## Required changes
1. Thousands separators: "1,500 g flour" ×2 gives "3 g flour"; expected "3000 g flour" (or "3,000 g flour"). "1,000,000 g" ×1 gives "1,000 g"; expected the line unchanged. A comma followed by exactly 3 digits (repeated) must not be read as a decimal comma. Keep the existing "1,5 l water" ×2 → "3 l water" result.
2. Do not round the factor with `limit_denominator(10_000)`. "200 g flour" ×0.00001 gives "0 g flour"; expected "0.002 g flour". Use `Fraction(str(factor))` or the exact `Fraction(factor)`, then round only when formatting. Never print scientific notation: "0.001 g x" ×0.01 gives "1e-05 g x"; it should give a plain decimal (e.g. "0.00001") or a clear rule for very small amounts.
3. Add tests for 1 and 2: thousands separator, a very small factor, and no scientific notation.
4. Add one-line docstrings to `_parse_number` and `_format_number` (and the route). Remove the unreachable `"-0"` branch. Move the new imports to the top of `main.py`.

## Evidence
- `pytest -q` in a copy at /tmp/critic: 26 passed.
- `scale_ingredient` called directly:
  - "1,500 g flour", 2 → "3 g flour"   (wrong)
  - "1,000,000 g", 1 → "1,000 g"   (wrong; factor 1 changes the amount)
  - "200 g flour", 1e-05 → "0 g flour"; "1 g salt", 2e-05 → "0 g salt"   (wrong)
  - "0.001 g x", 0.01 → "1e-05 g x"   (not readable)
  - Correct: "0.1 cup x"×3 → "0.3 cup x"; "1/3 cup x"×3 → "1 cup x"; "1 1/2 cups"×(1/3) → "0.5 cups"; "100 g butter"×(1/3) → "33.33 g butter"; "2-3 eggs"×0.5 → "1-1.5 eggs"; "1 (14 oz) can"×2 → "2 (14 oz) can"; "  2 eggs"×2 → "  4 eggs"; "1/0 cup" → unchanged.
- TestClient:
  - factor 0 / 0.0 / -1 / nan / NaN / -inf / 1e-400 / abc / "" → 422 (pydantic); inf / Infinity / 1e309 → 422 "factor must be a finite number"; factor 2e0 → 200.
  - Missing factor → 422 "Field required". `/recipes/99999/scaled?factor=2` → 404.
  - The stored recipe after scaling is still ['200 g flour', 'salt to taste'].
  - Response: {'id','title','ingredients','tags','factor': 2.0}.

VERDICT: REVISE
