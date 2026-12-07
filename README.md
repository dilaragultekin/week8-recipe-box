# Starter — Recipe Box

A tiny FastAPI + SQLite service with a static frontend. Your playground for concurrent
agents and a generator–critic loop.

## Setup
```bash
pip install -r requirements.txt
pytest                      # 81 tests
uvicorn main:app --reload   # http://localhost:8000  (UI at /, docs at /docs)
```

## Endpoints
- `POST /recipes` `{ "title": ..., "ingredients": [...], "tags": [...] }`
- `GET /recipes`, `GET /recipes/{id}`
- `GET /recipes?tag=breakfast` — only recipes with that tag (exact tag, case-insensitive) — Task 2
- `GET /shopping-list?ids=1,2,3` — merged, de-duplicated ingredients — Task 1
- `GET /recipes/{id}/scaled?factor=2` — ingredient quantities scaled — Task 3 (generator–critic loop)

## Parallel work with git worktrees
```bash
git worktree add ../recipe-task-a -b task-a
git worktree add ../recipe-task-b -b task-b
```

## Files
- `main.py` — the app
- `static/index.html` — minimal UI
- `test_main.py` — pytest suite
- `docs/TASKS.md` — independent tasks (safe to run in parallel)
- `writeup.md` — Week 8 write-up (concurrency, generator–critic loop, autonomy)
- `docs/generator-critic/` — rubric, critic reviews, per-round diffs, transcript
- `notes/` — each parallel agent's own work log
- `evidence/` — merge-collision experiment
