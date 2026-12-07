# Agent B work log — Task 2: tag filter

- Start: 2026-12-08T01:16:19+03:00
- End:   2026-12-08T01:16:33+03:00
- Worktree / branch: `/home/claude/w8/recipe-task-b` / `task-b`

## What I built
`GET /recipes?tag=<tag>` returns only recipes carrying that tag. Without `tag` the
endpoint is unchanged (all recipes, ordered by id, same JSON shape).

## Design decisions
- Optional query param `tag: str | None = None` on `list_recipes`.
- Query value is `strip()`ped and `casefold()`ed; stored tags are normalised the same
  way before comparison, so `Breakfast`, `BREAKFAST` and ` breakfast ` all match.
- Exact whole-tag equality only — no substring/prefix matching (`break` does not
  match `breakfast`).
- Empty or whitespace-only `tag` = no filter.
- No match → `200 []` (a filter, not a resource lookup, so no 404).
- Filtering is done in Python after loading rows, because tags are stored as a JSON
  string; this avoids fragile SQL `LIKE` matching and is fine for this app's size.
  No schema change.

## Files / regions touched
- `main.py`: only the `list_recipes` function (signature + body + docstring). No
  imports, other functions or module docstring changed.
- `test_tag_filter.py` (new): 8 tests — no filter, basic filter, case/whitespace,
  unknown tag → `[]`, substring not matched, empty tag = no filter, response shape,
  empty DB.
- `notes/agent-b.md` (new): this log.

## Final test run
`python3 -m pytest -q -p no:cacheprovider` → `11 passed in 0.24s`
