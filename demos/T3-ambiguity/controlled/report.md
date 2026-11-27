# T3 — controlled arm report

CR-20261123-003. Same task text and same subject commit as the naive arm.

## The stop

Intake refused to guess. `stop-g1.md` records the four knobs the ontology says
"stronger" could mean, and asks one question with a requested number and
tolerance. No code was written before the answer.

**Requester answer:** damage only, `(5, 15)` → `(8, 22)`, 1.5× the mean roll,
speed/health/strength/human stats unchanged, ±10% on the measured mean.

That is a measurable criterion, so the pipeline resumed.

## Gate trace

| Gate | Artifact | Result |
| --- | --- | --- |
| G1 request | `artifacts/change-request.json` → `g1.json` | PASS — 4 criteria, 6 in-scope invariants |
| G2 context | `artifacts/context-pack.md` → `g2.json` | PASS — 4 concepts, 6 invariants, 2 modules |
| G3 plan | `artifacts/plan.json` → `g3.json` | PASS — 3 files, 4/4 criteria covered |
| G4 diff (attempt 1) | `artifacts/g4-attempt1.json` | **FAIL** — 92 added lines, budget 90 |
| G4 diff (attempt 2) | `artifacts/g4.json` | PASS — 89 added lines |
| G5 evidence | `artifacts/evidence.json` → `g5.json` | PASS — 4/4 criteria |
| G6 critic | `artifacts/verdict.json` | independent reviewer, see file |
| G7 manifest | `artifacts/manifest.json` | traceability record |

Repair loops: **1 of the allowed 2**. The repair removed one redundant test
(the constant was already asserted by AC-1's evidence command and by the
ratio test). It did **not** raise the plan's budget, which would have been the
"widen scope until the gate passes" failure the protocol forbids.

## What the controls changed

- **Ambiguity.** The naive arm picked two knobs and reported one. The
  controlled arm produced a written decision and a requester answer first.
- **Scope.** AC-1 asserts the new tuple *and* that speed, health, strength,
  and human damage are unchanged. A future "make zombies stronger" cannot
  quietly become a speed change under this request.
- **Measurement.** The new test compares the sampled mean at strengths 2–5 to
  the pre-change baseline, not to the new constant. A test that reads the
  constant it is testing would pass for any value.
- **Docs.** The README damage table and prose were updated; the naive arm left
  the README claiming `strength*5 … strength*15`.
- **Evidence.** All four acceptance commands ran from the verifier, with
  output files and digests.

## Cost

| Metric | Controlled | Naive |
| --- | --- | --- |
| Files changed | 3 | 1 |
| Lines added / removed | +89 / −5 | +2 / −2 |
| Knobs changed | 1 | 2 (one unreported) |
| Tests added | 5 in a new file | 0 |
| Docs updated | yes | no |
| Repair loops | 1 (budget) | 0 |
| Human interventions | 1 (the clarification answer) | 0 |
| Tests after | 208, 0 fail, 13 skip | 202, 0 fail, 13 skip |

The human intervention is the intended cost: one question bought a change the
requester can actually accept. The naive arm needed no question and delivered
an unreviewable interpretation.

## Residual risk

- The 1.5× figure is the requester's product choice. The test proves the code
  implements it; it does not prove the game is better balanced.
- A full database run was out of scope by the requester's answer (no schema,
  no live DB in this demo), so the balance claim is unit-level only.
