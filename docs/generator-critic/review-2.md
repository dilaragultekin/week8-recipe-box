# Critic review — round 2 (commit 5154d19)
Revised after orchestrator asked for a strict re-check

| # | Criterion | Result | Reason |
|---|---|---|---|
| 1 | Correctness – numbers | FAIL | The round-1 bugs are fixed: thousands separators, exact factor and no scientific notation. The new rounding rule is not sensible. Precision drops 100× when a value crosses 0.01: "0.00999 g" ×1 shows "0.00999" (0% error), but "0.0149 g" ×1 shows "0.01" (32.9% error) and "0.015 g" ×1 shows "0.02" (33.3% error). Scaling by 1 changes these amounts. |
| 2 | Correctness – non-scalable lines | PASS | "salt to taste" and "fresh basil" come back unchanged, "2 eggs" ×1.5 gives "3 eggs", and units and text after the quantity are kept ("1,000-2,000 g" ×0.5 gives "500-1000 g"). |
| 3 | Correctness – input and errors | FAIL | 0, -1, nan, ±inf, 1e309, abc and "" give 422, an unknown id gives 404, and a missing factor gives 422 (tested). The stored recipe is not modified. But a valid, finite, positive factor can crash the server: "1/3 cup sugar" with `factor=1e30` returns **500** (`decimal.InvalidOperation` from `quantize`, which needs more than 28 digits). I missed this in the first version of this review. |
| 4 | Tests | PASS | 42 passed (the 3 original tests included). No original expectation was changed, and tests use the conftest temporary DB. The fixes for 1 and 3 will need their own new tests (see required changes). |
| 5 | Clarity | FAIL | The rubric says "no dead code". In `_format_number`, the `else s` in `return s.rstrip("0").rstrip(".") if "." in s else s` can never run. Both quantize steps (0.01, or 10^(adjusted−2) with adjusted ≤ −3) always give a string with ".". I checked 296,146 random non-integer fractions and found 0 cases that reach it. Imports, docstrings and the separation from the route are fine. |

## Required changes
1. **Rounding:** use one consistent rule, so that the relative error is small at every size and does not jump at 0.01.
   - Today: 0.0149 → "0.01" (32.9%), 0.015 → "0.02" (33.3%) and 0.0123 → "0.01" (18.7%), while 0.00999 → "0.00999" (0%).
   - Suggested rule: 3 significant figures for values < 1 and 2 decimals for values ≥ 1. Then 0.0149 → "0.0149", 0.015 → "0.015", 0.0123 → "0.0123", 1/3 → "0.333", 100/3 → "33.33". Error stays below about 0.5%.
   - Add tests at the 0.01 boundary, at least 0.0149, 0.015 and 0.00999.
2. **Large factors:** "1/3 cup sugar" with factor=1e30 gives 500; it should give a normal response or a 422. Either cap `factor` with an upper bound and return 422 above it (document and test the bound), or make the formatting safe for large values (e.g. a large enough `decimal` context). Add a test for it.
3. **Dead code:** remove the `else s` branch from `_format_number` (`return s.rstrip("0").rstrip(".")`), or change the code so the branch can actually run.

## Evidence
- `pytest -q` in a copy at /tmp/critic (HEAD 5154d19): 42 passed.
- Round-1 inputs, now fixed:
  - 1,500 g flour ×2 → 3000 g flour
  - 1,000,000 g ×1 → 1000000 g
  - 200 g flour ×1e-5 → 0.002 g flour
  - 0.001 g x ×0.01 → 0.00001 g x
  - 1,5 l water ×2 → 3 l water
- `_format_number` (value ×1 → shown, relative error):

  | Value | Shown | Relative error |
  |---|---|---|
  | 0.015 | 0.02 | 33.3% |
  | 0.0149 | 0.01 | 32.9% |
  | 0.0123 | 0.01 | 18.7% |
  | 0.01 | 0.01 | 0% |
  | 0.00999 | 0.00999 | 0% |
  | 0.0051 | 0.0051 | 0% |
  | 0.125 | 0.13 | 4.0% |

- `scale_ingredient`, large factors:
  - "1/3 cup" ×1e25 → "3333333333333333333333333.33 cup"
  - "1/3 cup" ×1e30 → `decimal.InvalidOperation`
- TestClient (`raise_server_exceptions=False`): `/recipes/{id}/scaled?factor=1e30` for ["1/3 cup sugar"] → 500.
- Dead branch: I copied the quantize step of `_format_number` and ran it on 296,146 random non-integer fractions. The string before stripping always contained ".", so `else s` never ran.
- The 422/404/missing-factor/unmodified-storage checks gave the same results as in round 1.

VERDICT: REVISE
