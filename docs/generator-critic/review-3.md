# Critic review — round 3 (commit 6f4d3e0)

| # | Criterion | Result | Reason |
|---|---|---|---|
| 1 | Correctness – numbers | PASS | Values ≥ 1 now round to 2 decimals and values < 1 to 3 significant figures, using exact integer arithmetic. The round-2 boundary cases are fixed: 0.0149, 0.015, 0.0123 and 0.00999 (×1) all display exactly. Over 200,000 random fractions, the largest relative error was 0.496% (bound 0.5%), with no scientific notation. Round-1 fixes still hold (thousands separators, small factors). |
| 2 | Correctness – non-scalable lines | PASS | "salt to taste" and "fresh basil" come back unchanged, "2 eggs" ×1.5 gives "3 eggs", "200g flour" ×2 gives "400g flour", and "2 eggs, beaten" ×2 gives "4 eggs, beaten". The new factor == 1 rule returns every line exactly as stored. |
| 3 | Correctness – input and errors | PASS | The round-2 crash is fixed: factor 1e30 returns 200, and so do 1e300, 1e-300 and 5e-324. 0, -1, nan, ±inf, 1e309, abc and "" give 422. An unknown id gives 404. A missing factor gives 422 (tested). The stored recipe is not modified. |
| 4 | Tests | PASS | 64 passed (the 3 original tests included). There are new focused tests for rounding at the boundary, the factor == 1 rule, the ×0.5 boundary and huge factors (huge factors go through the endpoint with `raise_server_exceptions=False`). Two expectations changed; both are justified, see the note below. |
| 5 | Clarity | PASS | The dead `else s` branch and the `decimal` import are gone, and pyflakes is clean on main.py and test_scaling.py. Every branch in `_format_number` can run (`e -= 1` runs for e.g. 0.15; `rjust` runs for values < 1). The rounding rule is documented in the docstring. The response is GET /recipes/{id} plus `factor`. |

## Required changes
None.

### On the unrequested factor == 1 rule and the changed test expectations
The rule is acceptable under the rubric.
- With factor 1, each line is returned exactly as stored. That satisfies criterion 2 ("the rest of the text is preserved exactly"), and the rubric has no rule against it.
- It is tested directly: ("1/3 cup sugar", 1) and `test_scale_by_one_keeps_small_values`.
- It does not hide a rounding problem, because `_format_number` has its own tests at the boundary (`test_format_number_consistent_rounding`). Factors close to 1 still use the rounding rule ("1/3 cup" ×1.0000001 gives "0.333 cup").

Neither changed expectation was edited just to make the code pass:
- ("1,000,000 g sugar", 1) now expects "1,000,000 g sugar". This follows from the deliberate factor == 1 rule, and the new ("1,000,000 g sugar", 2) → "2000000 g sugar" case still tests the thousands separator.
- The endpoint test now expects "0.015 g flour" instead of "0.02 g flour". 1500 × 0.00001 = 0.015 exactly, so the old expectation was the rounding error flagged in round 2.

Non-blocking: with factor 1 the original formatting is kept ("1.50 cups" stays "1.50 cups", "1/3 cup" stays "1/3 cup"), while any other factor gives normalized decimals ("1.50 cups" ×2 gives "3 cups"). This is reasonable, but the `scale_ingredient` docstring could mention it.

## Evidence
- `pytest -q` in a copy at /tmp/critic (HEAD 6f4d3e0): 64 passed. `pyflakes main.py test_scaling.py`: no warnings.
- Round-1 inputs:
  - 1,500 g flour ×2 → 3000 g flour
  - 1,000,000 g ×2 → 2000000 g
  - 200 g flour ×1e-5 → 0.002 g flour
  - 1 g salt ×2e-5 → 0.00002 g salt
  - 0.001 g x ×0.01 → 0.00001 g x
  - 1,5 l water ×2 → 3 l water
- Round-2 rounding inputs:
  - ×1: 0.015 → 0.015; 0.0149 → 0.0149; 0.0123 → 0.0123; 0.00999 → 0.00999
  - 0.0149 ×2 → 0.0298; 0.03 ×0.5 → 0.015
  - 1/3 cup ×2 → 0.667 cup; 100 g butter ×(1/3) → 33.33 g
  - 0.9995 g ×2 → 2 g; 9.996 g ×1.0000000001 → 10 g
- Random check: 200,000 fractions through `_format_number`, max relative error 0.00496, no "e" in any output.
- Round-2 crash input: TestClient `factor=1e30` → 200, "333333333333333333333333333333.33 cup sugar". 1e300, 1e-300 and 5e-324 → 200.
- With factor=1 the endpoint returns ['1/3 cup sugar', '1,000 g flour', 'salt'] unchanged, and the stored recipe is unchanged.
- Other results: 0.1 cup ×3 → 0.3; 1 1/2 cups ×2 → 3; ½ cup ×3 → 1.5; 2-3 eggs ×0.5 → 1-1.5; "1/0 cup" → unchanged. The 422/404/missing-factor checks give the same results as in earlier rounds.

VERDICT: APPROVE
