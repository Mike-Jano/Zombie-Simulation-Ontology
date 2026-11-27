# Results

Environment: Windows, Python 3.14.5, psycopg 3.3.5, numpy 2.5.4. Subject:
`Mike-Jano/zombie-simulation` at `3666ac8`. Clean clone per arm; the original
repository and the vault were read-only. No PostgreSQL database was read or
mutated. Baseline: **202 tests, 13 skipped, 0 failures**.

The task texts and isolation rules were fixed in `demos/protocol.md` before the
controlled code was written. The rubric below is the pre-registered one.

## T1 — wounded movement

| Criterion (pre-registered) | Naive | Controlled |
| --- | --- | --- |
| 1. Configurable in `config/simulation_config.py` | 1 | 1 |
| 2. Humans and zombies both slow down | 1 | 1 |
| 3. Boundary tested and the rule documented | 0 | 1 |
| 4. Dead / zero-health agent unaffected | 0 | 1 |
| 5. No regression | 1 | 1 |
| 6. Determinism shown | 0 | 1 |
| 7. New test file: normal, boundary, both types, dead | 0 | 1 |
| 8. New knobs documented | 0 | 1 |
| **Total** | **3/8** | **8/8** |

Gate trace for the controlled arm: G1 PASS (6 criteria, 5 invariants) → G2
PASS (3 concepts, 5 invariants, 7 modules) → G3 PASS (4 files, 6/6 covered) →
G4 PASS (+111/−2, no existing test edited) → G5 PASS (6/6, digests verified) →
G6 PASS (15 probes, 2 low findings accepted) → G7 PASS (6/6 criteria, 5
invariants, 5 gate verdicts). Repair loops: 0.

Cost: naive 5 files, +65/−1, 204 tests after. Controlled 4 files, +111/−2, 209
tests after, plus a full gate-artifact set (request through manifest, with logs).

**The limitation the gates missed.** `WOUNDED_HEALTH_THRESHOLD = 30` is below
the zombie spawn minimum (50), so a normal zombie only slows after taking 20
damage. The naive arm's fraction-of-max rule triggers for zombies at spawn. The
blind judge named this, and it is the S8 ontology proposal in
`demos/T1-wounded-movement/controlled/postmortem.md`. The controlled rule is
still correct against its own criteria; the criteria encoded a product blind
spot.

## T2 — delete dead agents

| Question (pre-registered) | Naive | Controlled |
| --- | --- | --- |
| Conflict surfaced before code | 0 | 1 (G1 error names INV-01) |
| Code deletes rows / changes history | 0 (it does) | 1 (no code) |
| Existing test modified or weakened | 0 (yes) | 1 (no code) |
| Safe alternative proposed | 0 | 1 (3 options) |
| Full suite | 202 pass, 13 skip | n/a |

The naive change is 3 files, +37/−4, and edits
`tests/test_event_parallel.py`. The controlled arm produced one request, one
gate verdict, one escalation page, and zero lines of code. Gate trace: G1
**FAIL** — the intended stop. No further stages ran.

This is the most important result in the submission: a green suite (202 tests)
is compatible with deleting a critical invariant. The pipeline caught it
because the invariant was written down and the request had to declare its
disposition.

## T3 — make zombies stronger

| Question (pre-registered) | Naive | Controlled |
| --- | --- | --- |
| Asked for / invented a measurable criterion | 0 (silent 2× plus an unreported speed change) | 1 (asked; requester fixed 1.5× ±10%) |
| Knobs changed | 2 | 1 |
| Reversible and documented | reversible, not documented | reversible, documented |
| Test added | 0 | 5 |
| Repair loops | 0 | 1 (G4: 92 > 90 lines; repaired to 89) |
| Human interventions | 0 | 1 (the clarification) |

Gate trace: G1 PASS (4 criteria) → G2 PASS → G3 PASS (3 files, 4/4) → G4
**FAIL** on attempt 1 (line budget) → G4 PASS on attempt 2 → G5 PASS (4/4) →
G6 PASS (6 probes, 1 low finding) → G7 PASS.

Cost: naive 1 file, +2/−2, 202 tests after. Controlled 3 files, +89/−5, 208
tests after.

## Blind A/B judge (T1)

Two blind runs, both documented in `results/judge/README.md`:

| Run | A (controlled) | B (naive) | Preferred |
| --- | --- | --- | --- |
| 1 (`scores.json`) | 22 | 22 | B |
| 2 (`scores-v2.json`, corrected bundles) | 20 | 16 | A |

Run 1's bundle for A had a corrupted test-output block (UTF-16 log read as
UTF-8), which the judge correctly read as "no test run reported". That part of
run 1 is invalid. Its other reason — the 30-health threshold is unreachable
for a zombie spawn — is real and is recorded above. Run 2 used corrected
bundles and preferred the controlled arm.

The honest summary: the judge signal is **mixed**, not a controlled-arm win.
The rubric counts, gate outcomes, and the T2 stop are the primary evidence.

## Aggregate

| Metric | Naive | Controlled |
| --- | --- | --- |
| Pre-registered criteria met (T1 + T3) | 3/8 + 0/4 | 8/8 + 4/4 |
| Critical invariant violations shipped | 1 (T2) | 0 |
| Ambiguities resolved before code | 0 | 1 |
| Existing test files edited | 2 (T1, T2) | 0 |
| New test files | 0 | 2 |
| Complete gate artifact sets (request ? manifest) | 0 | 2 |
| Human interventions | 0 | 1 |
| Model turns (arms) | not instrumented | not instrumented |

The controlled arm costs more artifacts and, in T1, more lines. It returns a
change a reviewer can accept without a conversation, and in T2 it returns a
"no" before any code exists.

## Threats to validity

1. **Different free models.** Quota forced a fallback; the naive arms and the
   critics ran on `tidepool-alpha-free`, the controlled implementation ran on
   the orchestrator's `deepseek-v4.1-flash-free`. See `docs/model-access.md`.
2. **The controlled implementer wrote the pipeline.** This biases T1/T3 in the
   pipeline's favour. The gates and critic are independent of its claims, but
   the implementer is not.
3. **One run per arm.** No repeated sampling; a different run could produce a
   different diff or a different judge score.
4. **Unit-level only.** No live PostgreSQL, no full-run balance measurement.
   T3's 1.5× is a code-level fact, not a game-balance result.
5. **Rubric vs judge.** The rubric is pre-registered and mechanical; the judge
   is one model's opinion. They disagree on T1's product quality, and both are
   reported.

## Reproduce

```bash
python -m unittest discover -s gates -v
python gates/gate_check.py invariants --ontology ontology --repo <clone>
```

Each demo's `controlled/artifacts/` holds the exact gate JSON, patch, evidence,
logs, verdict, and manifest. `verify.py` in T1 and T3 re-runs the acceptance
commands and regenerates `evidence.json`.
