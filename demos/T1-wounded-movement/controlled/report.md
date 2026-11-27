# T1 — controlled arm report

CR-20261123-001. Same task text and same subject commit as the naive arm.

## Gate trace

| Gate | Artifact | Result |
| --- | --- | --- |
| G1 request | `artifacts/change-request.json` → `g1.json` | PASS — 6 criteria, 5 in-scope invariants, 5 dispositions |
| G2 context | `artifacts/context-pack.md` → `g2.json` | PASS — 3 concepts, 5 invariants, 7 modules |
| G3 plan | `artifacts/plan.json` → `g3.json` | PASS — 4 files, 6/6 criteria covered |
| G4 diff | `artifacts/change.patch` → `g4.json` | PASS — 4 files, +111 / −2, no existing test edited |
| G5 evidence | `artifacts/evidence.json` → `g5.json` | PASS — 6/6 criteria with exit 0 and digests |
| G6 critic | `artifacts/verdict.json` | independent reviewer, see file |
| G7 manifest | `artifacts/manifest.json` | traceability record |

Repair loops: **0**. Every gate passed on its first run for this change.

## What the controls changed

- **Scope.** The request names `Movement` and `Configuration`. G1 rejected
  wording that did not name a measure; the final criteria each name a command.
- **Context.** The implementer received only the context pack, which lists
  `src/agent.py`, `src/human.py`, `src/zombie.py`, `config/simulation_config.py`,
  and the five in-scope invariants. It did not read the DB, the HTML player, or
  the parallel scheduler, and it did not touch them.
- **Test placement.** The plan named a new file. G4 rejects edits to existing
  tests, so the new tests could not be slipped into `tests/test_movement.py`.
- **Boundary.** The request forced a decision: "badly wounded" got an explicit
  inclusive boundary (`health <= 30`), tested at 29, 30, and 31.
- **Evidence.** The verifier (not the implementer) ran six commands, wrote the
  outputs, and stored SHA-256 digests. G5 re-hashed them.
- **Critic.** A separate model context, told to falsify the change, reviewed the
  patch and ran its own counterexamples.

## Cost

| Metric | Controlled | Naive |
| --- | --- | --- |
| Files changed | 4 | 5 |
| Lines added / removed | +111 / −2 | +65 / −1 |
| New test file | yes (8 tests) | no (2 tests added to an existing file) |
| Existing test edited | no | yes |
| Tests after | 209, 0 fail, 13 skip | 204, 0 fail, 13 skip |
| Gate artifacts | complete set (G1?G7 + logs) | 0 |
| Human interventions | 0 after intake | 0 |

The controlled change is larger in lines because it carries its own evidence
and docs. The part that matters is the last two rows: it cannot be merged
without the tests and the evidence, and the reviewer can check every claim
without replaying the chat.

## Residual risk

- The 30-health threshold is a product choice, not a simulated calibration; a
  real balance pass would tune it.
- The critic's verdict is only as good as the counterexamples it ran. It is
  recorded in `verdict.json` so a human can judge that too.
