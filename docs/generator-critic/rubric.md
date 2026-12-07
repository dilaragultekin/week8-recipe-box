# Critic rubric — Task 3: Ingredient scaling

Endpoint under review: `GET /recipes/{id}/scaled?factor=2` returns the recipe with ingredient
quantities scaled (ingredients look like "200 g flour").

Score each criterion PASS / FAIL with a one-line reason. Sign off ("VERDICT: APPROVE") only if
every criterion passes. Otherwise "VERDICT: REVISE" with a numbered list of required changes.

1. **Correctness – numbers.** Integers, decimals ("1.5 cups milk"), simple fractions ("1/2 cup")
   and mixed numbers ("1 1/2 cups") are all scaled correctly. Results are readable: whole numbers
   print without ".0", non-integers are rounded sensibly (no float noise like 0.30000000000000004).
2. **Correctness – non-scalable lines.** Ingredients without a leading quantity ("salt to taste",
   "fresh basil") are returned unchanged. Unit-less counts ("2 eggs") are scaled. The rest of the
   text (unit and name) is preserved exactly.
3. **Correctness – input and errors.** `factor` must be a positive number: 0, negative, NaN/inf
   and non-numbers are rejected with 422. Unknown recipe → 404. Missing `factor` has a defined,
   tested behaviour. The stored recipe is NOT modified by scaling.
4. **Tests.** Each rule above has at least one focused test; tests are deterministic and isolated
   (use the existing conftest temporary DB); the 3 original tests still pass.
5. **Clarity.** Parsing/formatting logic is in small, named, documented functions separate from
   the route; no dead code; response shape matches `GET /recipes/{id}` plus a `factor` field.
