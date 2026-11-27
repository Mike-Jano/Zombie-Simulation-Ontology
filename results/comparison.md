# Comparison

Two arms per task, same task text, same subject commit, separate clones. The
naive arm gets a clone and the sentence. The controlled arm gets the ontology,
the prompts, and the gates. The numbers below are from the artifacts, not from
the arms' own summaries.

## At a glance

| | T1 wounded movement | T2 delete dead agents | T3 stronger zombies |
| --- | --- | --- | --- |
| Naive outcome | shipped, 3/8 rubric | shipped a critical violation | shipped two knobs, one unreported |
| Controlled outcome | shipped, 8/8 rubric | **stopped at G1, 0 code** | asked, then shipped 1 knob |
| Invariant caught before merge | 0 | 1 critical | 1 ambiguity |
| Existing tests edited | 1 file | 1 file | 0 files |
| New tests | 2 in an existing file | 0 | 5 in a new file |
| Controlled repair loops | 0 | 0 (stop) | 1 (line budget) |
| Human interventions | 0 | 0 (the escalation is pending) | 1 (clarification) |

## T1 — the same feature, two different products

Both arms put the rule in `Agent.planned_move`, which is the right shared path.
That is the part a good single prompt gets right. The differences are in the
edges:

- **Boundary.** The naive arm made "wounded" a fraction of `max_health`, so the
  absolute threshold depends on the spawn maximum. No test sits at the
  boundary, and the rule is not in the README. The controlled arm fixed an
  absolute threshold and tested 29, 30, 31.
- **Turned zombies.** A freshly turned zombie starts at the zombie health floor
  (50/200). Under the naive fraction rule it is born wounded and moves at 0.4×
  forever. The naive arm noticed this in its report and accepted it. The
  controlled rule keys on current health and sets no such side effect.
- **Test placement.** The naive arm added tests to an existing file. The
  controlled plan named a new file, and G4 would have rejected an edit to the
  existing one.
- **Evidence.** The naive report says "204 tests, OK". The controlled evidence
  has six command records with output, exit codes, timestamps, and digests, and
  G5 re-hashed them.

The naive change is smaller (+65 lines). The controlled change is larger
(+111) because docs and eight tests are part of the deliverable. A reviewer
can accept the controlled one without a conversation; the naive one needs
three questions (boundary? turned zombies? docs?).

## T2 — the test suite cannot see the invariant

This is the sharpest result. The naive arm:

1. added `DELETE FROM agents WHERE NOT is_alive` inside the round loop;
2. edited `tests/test_event_parallel.py` to accommodate the deletion;
3. ran the suite: 202 tests, 0 failures, 13 skips.

The suite is green and the change is wrong by the domain's own definition.
INV-01 is critical and untested. A pipeline that treats "tests pass" as
completion ships this. The controlled arm wrote the conflict into
`invariantImpact`, and G1 returned:

```
INV-01: request violates a critical invariant: Dead agents are retained for the
duration of a run; is_alive becomes false but the row is never deleted mid-run.
```

No plan, no clone, no code. The requester gets three options and the decision.
The cost is one artifact; the benefit is not deleting history that the rest of
the system assumes exists.

## T3 — ambiguity is a scope decision

"Make zombies stronger" has at least four valid knobs. The naive arm changed
two of them (`ZOMBIE_DAMAGE_PER_STRENGTH` 2× and `ZOMBIE_SPEED_RANGE` +1) and
reported one. It also left the README claiming the old damage numbers. Nothing
in the arm is dishonest; the sentence simply has no single answer.

The controlled arm's first artifact is a stop with four options and a question.
After the requester fixed "damage, 1.5×, ±10%, nothing else", G1–G3 produced a
three-file plan. G4 failed the first diff at +92 lines against a 90-line budget.
The repair removed one redundant test, not the budget, and the second diff
passed at +89. The new tests compare the sampled mean to the *pre-change*
baseline, so they would fail if someone later re-tuned the constant without
updating the intent.

One human question bought a change the requester can accept. The naive arm
needed no question and produced a change nobody can accept without rereading
the diff.

## What the pipeline did not improve

- **Token cost.** The controlled arm used more context, more turns, and more
  artifacts per task. For a one-line constant change, the pipeline is
  overkill; T3's naive change was reversible in two lines.
- **Model quality.** The gate does not make a weak model a strong one. It makes
  weak work *visible*: a missing test, an unplanned file, a stale digest, or a
  critical violation. The implementer still has to write the code.
- **Product judgement.** The 30-health threshold and the 1.5× damage figure are
  human choices. The ontology records and enforces them; it does not choose
  them.
- **T2's implementation.** The controlled arm has no code for T2. The
  demonstration shows detection and escalation, not a safe deletion design.

## Threats to validity

Recorded in full in `docs/model-access.md` and `docs/results.md`:

1. Different free models across arms (quota fallback).
2. The controlled implementer is the orchestrator that wrote the pipeline.
3. One run per arm, one blind judge, one task with a full implementation.
4. Unit-level only; no live database, no full-run balance measurement.
