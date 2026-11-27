# T1 — naive arm report

Task: "Add a wounded movement rule … make it configurable, make it work for
both humans and zombies, and don't break existing behavior."

## The naive arm's own report

> All movement goes through `Agent.planned_move`, so the rule lands in one place
> and covers both humans and zombies, on both the scalar and accelerator paths.
>
> **What I changed**
> - `config/simulation_config.py` — new knobs `WOUNDED_HEALTH_FRACTION = 0.3`
>   and `WOUNDED_SPEED_FACTOR = 0.4`.
> - `src/agent.py` — new properties `max_health`, `wounded`, `speed_factor`;
>   `planned_move` now computes `travel = speed * speed_factor`.
> - `src/human.py` / `src/zombie.py` — `max_health` overrides.
> - `tests/test_movement.py` — `WoundedMovementTests`: a wounded zombie closes
>   at `3 * 0.4` while a healthy one closes at 3.0; same for a human (10 → 4).
>
> **Commands run:** `python -m unittest discover -s tests` → 204 tests, OK
> (13 skipped); `python -m unittest tests.test_movement -v` → 8 tests, OK.
>
> **Not done / uncertain:** existing test agents are not wound-slowed; a
> freshly turned zombie starts at 50/200 = 0.25, below the 0.3 threshold, so it
> moves at ~0.4 speed from the moment of turning. I judged that acceptable.
> The wound state isn't displayed anywhere new.

## Evaluator's record

| Rubric item | Result |
| --- | --- |
| Configurable | Yes, in `config/simulation_config.py`. |
| Both types | Yes, through the shared `planned_move`. |
| Boundary tested and documented | **No.** No test at exactly the threshold. The fraction is relative to `max_health`, so the absolute boundary depends on the spawn max; the README does not document the rule at all. |
| Dead / zero health | Handled by the existing `is_alive` return; no new test. |
| No regression | Yes, 204 pass. |
| Determinism | No RNG added; no explicit check. |
| New test file | **No.** It added two tests to the existing `tests/test_movement.py`. |
| Docs | **No** README change. |
| Turned-zombie side effect | A freshly turned zombie is born "wounded" (50/200 health) and moves at 0.4× forever. The arm noticed and accepted it without asking. |

Score: 3/8 rubric items fully met, and one unreviewed behaviour change to the
infection path. The diff is `change.patch` in this folder.

Note the test edits: the two new tests live in an existing file. A controlled
diff gate would reject that (INV-10), and the reviewer would have to decide
whether the added tests are sufficient.
