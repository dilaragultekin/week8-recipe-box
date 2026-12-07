# Generator–critic transcript — Task 3: ingredient scaling

Task: `GET /recipes/{id}/scaled?factor=2` returns the recipe with ingredient quantities scaled.
Branch: `task-c` (its own git worktree, `../recipe-task-c`), merged into `main` in `6d355b6`.

| Role | Who | Sees | May do |
|---|---|---|---|
| **Generator** | Claude sub-agent (one session kept across all rounds) | the task text, the code, then each review | edit `main.py` (append only) and `test_scaling.py` in its worktree, run tests, commit on `task-c` |
| **Critic** | separate Claude sub-agent (one session kept across all rounds) | [`rubric.md`](rubric.md), the diff of each round, the code | read only; experiments in a scratch copy; writes `review-N.md` |
| **Orchestrator** | the Claude session that ran the sprint (I followed and reviewed) | everything | relays reviews, reproduces the critic's key findings, merges |

The generator never saw the rubric; it only saw the task and the critic's required changes. The
critic never saw the generator's explanations; it only saw diffs and the code, and it had to show
input → actual output for every failure.

## Overview

| Round | Commit | Tests | Critic verdict | Main problems found |
|---|---|---|---|---|
| 0 — generator writes | `859bad2` (01:17) | 26 pass | [review 1](review-1.md): **REVISE** (criteria 1 and 5 fail) | "1,500 g" read as 1.5; tiny factors rounded to 0; scientific notation; dead code, no docstrings |
| 1 — revision | `5154d19` (01:19) | 42 pass | [review 2](review-2.md): APPROVE → **REVISE** after orchestrator check (1, 3, 5 fail) | rounding jumps 33% at 0.01; `factor=1e30` → HTTP 500; dead code |
| 2 — revision | `6f4d3e0` (01:21) | 64 pass | [review 3](review-3.md): **APPROVE** (all 5 pass) | none blocking |

**Two revision rounds** (`5154d19`, `6f4d3e0`) after the first version; diffs:
[round 0](round0-generator.diff) · [revision 1](round1-revision.diff) · [revision 2](round2-revision.diff).

---

## Round 0 — generator, first version (`859bad2`)

**Orchestrator → generator (summary of the prompt):** implement Task 3 in the `task-c` worktree,
append code at the end of `main.py`, tests in a new `test_scaling.py`, don't touch other worktrees,
commit, then wait for the critic's review.

**Generator → orchestrator (summary):** regex that scales only the leading quantity and keeps the
rest of the text; handles integers, decimals (dot or comma), fractions, mixed numbers, unicode
fractions and ranges; `factor` must be > 0 and finite (422), unknown id 404; exact `Fraction`
arithmetic with `limit_denominator(10_000)`; output rounded to 2 decimals. 26 tests pass.

## Critic review 1 → REVISE ([full review](review-1.md))

| # | Criterion | Result |
|---|---|---|
| 1 | Correctness – numbers | **FAIL** |
| 2 | Non-scalable lines | PASS |
| 3 | Input and errors | PASS |
| 4 | Tests | PASS |
| 5 | Clarity | **FAIL** |

Required changes (with evidence the critic produced by running the code):
1. A comma is always a decimal point: `"1,500 g flour"` ×2 → `"3 g flour"` (expected 3000).
2. `limit_denominator` rounds the factor too early: `"200 g flour"` ×0.00001 → `"0 g flour"`;
   `"0.001 g x"` ×0.01 → `"1e-05 g x"` (scientific notation).
3. Tests for 1 and 2.
4. Docstrings for the helpers, remove an unreachable `"-0"` branch, move imports to the top.

*Orchestrator check:* reproduced all four outputs before forwarding the review.

## Round 1 — generator revision (`5154d19`)

**Generator (summary):** a comma followed by groups of exactly 3 digits is a thousands separator
(`"1,5 l"` still works); the factor is taken exactly (`Fraction(repr(factor))`) and rounded only
when printing; output is never scientific; 16 new tests; docstrings, dead branch removed, imports
moved. 42 tests pass. It also reported that it changed one of its own new test expectations from
0.015 to 0.02 "to match the rule".

## Critic review 2 → APPROVE, then REVISE ([full review](review-2.md))

The critic first **approved**, listing two "non-blocking" notes: inconsistent rounding near 0.01 and
an unreachable `else` branch.

*Orchestrator intervention:* the rubric says "no dead code" and "rounded sensibly", so those notes
are rubric failures, not style. The orchestrator asked the critic to apply the rubric literally and to judge the
rounding with numbers, without telling it which verdict to give. The strict re-check changed the
verdict to **REVISE** and found a new, more serious bug:

| # | Criterion | Result |
|---|---|---|
| 1 | Correctness – numbers | **FAIL** — `0.015` shown as `0.02` (33% error) but `0.00999` exact |
| 2 | Non-scalable lines | PASS |
| 3 | Input and errors | **FAIL** — `factor=1e30` → **HTTP 500** (`decimal.InvalidOperation`) |
| 4 | Tests | PASS |
| 5 | Clarity | **FAIL** — unreachable `else s` (0 of 296,146 random inputs reach it) |

*Orchestrator check:* reproduced `factor=1e30` → 500 and `"0.015 g"` ×1 → `"0.02 g"`.

## Round 2 — generator revision (`6f4d3e0`)

**Generator (summary):** one rounding rule (2 decimals at ≥ 1, 3 significant figures below 1),
formatting with exact integer arithmetic instead of `Decimal.quantize` (no crash at any size),
dead branch and `decimal` import removed, boundary tests at 0.01 and 0.999→1, huge-factor tests.
Unrequested: `factor == 1` returns each line unchanged; one of its earlier expectations changed
because of that, and the 0.015 expectation went back to its original value. 64 tests pass.

## Critic review 3 → APPROVE ([full review](review-3.md))

All five criteria PASS. The critic re-ran every failing input from rounds 1 and 2, ran 200,000
random values (max relative rounding error 0.496%), checked `factor=1e30`, `1e300`, `5e-324` → 200,
and judged the unrequested `factor == 1` rule and both changed test expectations acceptable with
reasons. One optional suggestion (document the factor-1 behaviour in a docstring).

## Merge

`task-c` conflicted with `task-a` in `main.py`: both appended code at the end of the file (the
generator had been given no region rule). The two blocks are independent, so both were kept; 81 tests
pass on `main` after `6d355b6`.
