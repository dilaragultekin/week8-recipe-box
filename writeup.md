# Week 8 — Agent Orchestration: The Recipe Box Sprint

- **Repository:** https://github.com/dilaragultekin/week8-recipe-box
- **Tooling:** one Claude session acted as the **orchestrator**; it launched separate Claude
  sub-agents (each with its own context) and ran them in the background at the same time. Every
  agent worked in its own **git worktree**. In this write-up, **"orchestrator"** means that Claude
  session: at my request it wrote the agent rules and the rubric, launched the agents, merged and
  checked their work. I chose the approach and reviewed the results.
- **Result on `main`:** Tasks 1, 2 and 3 done, **81 tests pass**.

```
*   6d355b6 merge: task-c (generator-critic loop, ingredient scaling)
|\
| * 6f4d3e0 fix(scaling): address critic round 2 (...)
| * 5154d19 fix(scaling): address critic round 1 (...)
| * 859bad2 feat(scaling): ... (generator round 0)
* |   1f47516 merge: task-b (Agent B, tag filter)
| * | b29e25f feat(tags): GET /recipes?tag=... filters recipes by tag
* |   bce441a merge: task-a (Agent A, shopping list)
| * 1eaf453 feat(shopping-list): GET /shopping-list merges and de-duplicates ingredients
* dd95f10 chore: Week 8 Recipe Box starter (unchanged) + per-test temporary DB
```

---

## Part I — Concurrent agents

### Which two tasks
| Agent | Task | Worktree / branch | Ran (from its own log) | Commit | Tests added |
|---|---|---|---|---|---|
| **A** | 1 — Shopping list `GET /shopping-list?ids=1,2,3` | `../recipe-task-a` / `task-a` | 01:16:18 → 01:16:41 | [`1eaf453`](https://github.com/dilaragultekin/week8-recipe-box/commit/1eaf453) | 9 (`test_shopping_list.py`) |
| **B** | 2 — Tag filter `GET /recipes?tag=breakfast` | `../recipe-task-b` / `task-b` | 01:16:19 → 01:16:33 | [`b29e25f`](https://github.com/dilaragultekin/week8-recipe-box/commit/b29e25f) | 8 (`test_tag_filter.py`) |

The two agents were started in the same step and ran at the same time (their windows overlap; both
commits have the timestamp 01:16:42). A third agent, the Part II generator, started a few seconds
later in a third worktree, so for a while three agents were working in parallel. Each agent's own
log is in [`notes/agent-a.md`](https://github.com/dilaragultekin/week8-recipe-box/blob/main/notes/agent-a.md) and
[`notes/agent-b.md`](https://github.com/dilaragultekin/week8-recipe-box/blob/main/notes/agent-b.md).

### Worktree setup
```bash
git worktree add ../recipe-task-a -b task-a
git worktree add ../recipe-task-b -b task-b
git worktree add ../recipe-task-c -b task-c     # Part II
# each agent: cd ../recipe-task-X, implement, pytest, commit on its own branch
git merge --no-ff task-a && git merge --no-ff task-b && git merge --no-ff task-c   # orchestrator
```

### How they were kept from colliding
Worktrees separate the **files on disk**, but both tasks still touch the same `main.py`, so the
real risk is the **merge**. Each agent got written rules in its prompt:

1. **Workspace boundary:** work only inside your worktree; no checkout/merge/rebase/push, no
   `git worktree`, never read or write the other worktrees.
2. **Region ownership in shared files:** Agent A may only **append** new code after `get_recipe`;
   Agent B may only change the existing `list_recipes` function. Different hunks, so git can merge.
3. **New files for everything else:** each agent writes its tests and its log to its own new file;
   nobody edits `test_main.py`, `conftest.py`, README or docs.
4. **Isolated test databases:** `conftest.py` gives every test a temporary SQLite file, so parallel
   test runs never share `recipes.db`.
5. **Only the orchestrator merges**, and runs the whole suite after each merge.

Result: `task-a` and `task-b` merged **cleanly** ("Auto-merging main.py"), 20 tests passed.

**Evidence that the rule mattered** ([`evidence/collision-experiment.txt`](https://github.com/dilaragultekin/week8-recipe-box/blob/main/evidence/collision-experiment.txt)):
in a scratch clone the orchestrator made two branches that both append a route at the end of `main.py`; merging
them gives `CONFLICT (content): Merge conflict in main.py`. And it happened for real in Part II:
the generator was given no region rule, it also appended at the end of the file, and merging
`task-c` conflicted with `task-a`. The two blocks were independent, so both were kept
([`6d355b6`](https://github.com/dilaragultekin/week8-recipe-box/commit/6d355b6)).

### Other risks I saw
- **Semantic collisions git cannot see.** Two agents could both add a helper with the same name, or
  change the same behaviour in different places, and still merge cleanly. Running the full test
  suite after every merge is the safety net; here it stayed green.
- **Duplicated effort / inconsistent style.** Agent A and the generator each wrote their own number/ID parsing
  in a different style. Fine for a sprint; a shared module would be better in a real codebase.
- **Review of agent code is still needed.** Agent A builds `IN (?,?,…)` with an f-string. It is safe
  (only `?` placeholders go into the string), but last week's Semgrep rule would still flag it, and
  it raises `HTTPException` inside `except` without `from`. Neither is a bug; both are notes for a
  follow-up.

---

## Part II — Generator–critic loop (Task 3, ingredient scaling)

Full transcript: **[`docs/generator-critic/transcript.md`](https://github.com/dilaragultekin/week8-recipe-box/blob/main/docs/generator-critic/transcript.md)**
(with the [rubric](https://github.com/dilaragultekin/week8-recipe-box/blob/main/docs/generator-critic/rubric.md), the three reviews and the
diff of every round).

- **Generator:** one Claude sub-agent, kept across rounds; it saw only the task and the critic's
  required changes, never the rubric.
- **Critic:** a separate Claude sub-agent, read-only; it judged against a 5-point rubric
  (numbers, non-scalable lines, input/errors, tests, clarity) and had to prove each failure with
  input → actual output from experiments in a scratch copy.

| Round | Commit | Tests | Verdict | What the critic found |
|---|---|---|---|---|
| 0 | [`859bad2`](https://github.com/dilaragultekin/week8-recipe-box/commit/859bad2) | 26 | REVISE | `"1,500 g flour"` ×2 → `"3 g flour"`; `×0.00001` → `"0 g"`; `"1e-05 g"`; dead code |
| 1 | [`5154d19`](https://github.com/dilaragultekin/week8-recipe-box/commit/5154d19) | 42 | APPROVE → **REVISE** | `0.015` shown as `0.02` (33% error); **`factor=1e30` → HTTP 500**; dead code |
| 2 | [`6f4d3e0`](https://github.com/dilaragultekin/week8-recipe-box/commit/6f4d3e0) | 64 | **APPROVE** | all criteria pass; 200,000 random values, max rounding error 0.496% |

**Two revision rounds** after the first version. The most interesting moment was round 2: the critic
first approved while listing dead code and odd rounding as "non-blocking". The rubric explicitly
says "no dead code" and "rounded sensibly", so the orchestrator asked it to apply the rubric
literally (without telling it what verdict to give). The strict re-check found a real crash
(`factor=1e30` → 500). The orchestrator reproduced each key finding before sending it to the
generator.

---

## Autonomy levels and supervision

| Agent | Autonomy allowed | Not allowed | How it was supervised |
|---|---|---|---|
| Agent A, Agent B | **High within a sandbox:** edit code in its own worktree, run tests, commit on its own branch, decide the API details | other worktrees, other branches, merge/rebase/push, editing shared test/config files, changing the git identity | written rules in the prompt; the orchestrator read every diff (`git diff main..task-x`), re-ran the tests and did the merges |
| Generator | Same as A/B (own worktree `task-c`) | seeing the rubric; touching other worktrees | each revision was a separate commit; tests re-run on every commit |
| Critic | **Read-only:** read code and diffs, run experiments in `/tmp` scratch copies | editing the worktree, committing, writing production code | had to show evidence for every FAIL; the orchestrator reproduced the key findings and sent it back to the rubric when it was too lenient |
| Orchestrator (Claude session) | creates worktrees, launches agents, writes rules and rubric, relays reviews, merges, resolves conflicts | pushing to GitHub or opening PRs on its own | I chose the approach, followed the run and reviewed the results; publishing (push, PR) is done by me |

Nothing was pushed by an agent; I am the only one who publishes.

---

## What I learned

Running agents in parallel is easy; keeping their work mergeable is the real job. Worktrees stop
agents from overwriting each other's files, but they do nothing about merge conflicts. Simple
ownership rules ("you only append here, you only edit this function, tests go in your own file")
were what made the first merge clean, and forgetting that rule for the third agent gave me a real
conflict. The generator–critic loop worked best when the critic was separate, had a written rubric
and had to prove each failure with an input and an output. Even then it was too lenient once, and
only a second check against the rubric uncovered a crash. So I would give agents high
autonomy inside a sandbox, but keep merging, publishing and the final "is this good enough?" with a
person.
