# Agent A work log — Task 1: Shopping list

- Start: 2026-12-08T01:16:18+03:00
- End: 2026-12-08T01:16:41+03:00
- Branch/worktree: task-a, /home/claude/w8/recipe-task-a

## What I built
`GET /shopping-list?ids=1,2,3` returns `{"recipe_ids": [...], "items": [...]}` with the
ingredients of the given recipes merged and de-duplicated.

## Design decisions
- `ids` is a required string query param, parsed manually (`_parse_ids`). Spaces around ids are allowed.
- 422 for: missing param, empty string, empty segments (`1,,2`, `,`), non-integers (`abc`, `1.5`), ids < 1.
- Same id listed twice counts once; `recipe_ids` is the de-duplicated list in first-seen order.
- 404 when any id is unknown; `detail = {"message": "unknown recipe id(s)", "missing_ids": [...]}` (all missing ids, in request order).
- Dedup key: whitespace collapsed (`" ".join(s.split())`) + `casefold()`. First spelling kept (outer whitespace stripped), first-seen order across recipes in `ids` order. Blank ingredients skipped.
- One SQL query (`WHERE id IN (...)`) with parameter placeholders.

## Files / regions touched
- `main.py`: appended `_parse_ids`, `_ingredient_key`, `shopping_list` at the end of the file (after `get_recipe`). No existing lines edited, no new imports.
- `test_shopping_list.py`: new, 9 tests.
- `notes/agent-a.md`: this file.

## Final pytest
`12 passed in 0.16s`
