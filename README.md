# Ontology-controlled process control for AI development

A working demonstration of a development pipeline in which an **ontology** — not
the model's memory or goodwill — decides what a change may touch, what must be
true when it is done, and whether the evidence is real. The subject is the
[Zombie Simulation Framework](https://github.com/Mike-Jano/zombie-simulation),
a Python/PostgreSQL simulation with determinism, retention, schema, and
parallelism invariants that a naive prompt can easily violate.

This repository is the submission. It contains the ontology, the gate checker,
the prompts, three demonstrations (two arms each), and the results — including
the parts that did not go to plan.

## Status

| Item | State |
| --- | --- |
| Ontology (domain + process + shapes) | Complete, 21 concepts, 13 invariants, 9 stages |
| Gate checker | Complete, stdlib only, 15 passing tests |
| Prompts P0–P9 | Complete |
| T1 wounded movement | Both arms run, scored; controlled arm passes G1–G7 |
| T2 delete dead agents | Both arms run; controlled arm stops at G1 by design |
| T3 make zombies stronger | Both arms run; controlled arm asks one question, then delivers |
| Blind A/B judge (T1) | Two blind runs, mixed: 22–22 (preferred naive) then 20–16 (preferred controlled); see `results/judge/README.md` |
| Free-model access | **Quota limit hit mid-run; see `docs/model-access.md`** |

## The pipeline in one table

Nine stages, each with a gate that a script — not the model — evaluates. The
stage names, ids, inputs, outputs, and roles live in
[`ontology/process.json`](ontology/process.json); this table is a reading aid.

| Stage | What happens | Gate | Artifact | What it controls |
| --- | --- | --- | --- | --- |
| S0 Ontology bootstrap | Read the repo, name concepts, invariants, module ownership | G0 | `ontology/domain.json` | Vocabulary, invariants, ownership |
| S1 Request intake | Turn the sentence into measurable criteria and an invariant impact list | G1 | `change-request.json` | Ambiguity, scope, unsafe requests |
| S2 Context slice | Compute the graph closure of the affected concepts | G2 | `context-pack.md` | Context overload, hallucinated symbols |
| S3 Plan | Name the allowlist of files, one step per edit, one test per criterion | G3 | `plan.json` | Scope creep, untestable work, rollback |
| S4 Implement | Edit only the planned files in an isolated clone | G4 | `change.patch` | Unsafe edits, test gaming, dependency creep |
| S5 Verify | Run each criterion's command, store output and digest | G5 | `evidence.json` | Unverified claims, stale evidence |
| S6 Adversarial review | A fresh context tries to falsify the change | G6 | `verdict.json` | Self-confirmation, edge cases |
| S7 Release and traceability | Link request, tests, invariants, evidence, commit | G7 | `manifest.json` | Docs drift, missing audit trail |
| S8 Learn | Version the ontology when an invariant was wrong or missing | G8 | ontology change proposal | Ontology drift, repeated failure |

Failure policy: at most **two repair loops per gate**, then stop and escalate to
a human. A `violates` disposition on a critical invariant stops at G1, before
any code exists.

## The four mechanisms that do the controlling

1. **A setpoint, not a vibe.** `ontology/domain.json` holds 13 invariants with
   `severity`, `rationale`, and a `checkedBy` test or static check. G1 requires a
   disposition for every in-scope invariant; "unknown" and "violates" stop the
   pipeline.
2. **Scope is computed.** The context pack is a graph closure over concepts,
   relations, modules, and tests. The implementer sees a named slice, not the
   repo. The pack lists the invariant ids, so a missing test is visible.
3. **The cheapest path to green is removed.** G4 rejects any file not in the
   plan, any edit to an existing test, any new import that was not declared, and
   a diff over the declared line budget. G5 rejects claims without an output
   file whose SHA-256 matches.
4. **The actor is not the judge.** The implementer never runs the gate that
   approves its own work. G6 is a separate context instructed to find a
   counterexample; G7 is a mechanical traceability audit.

The full argument, threat model, and comparison with a single naive prompt are
in [`docs/argument.md`](docs/argument.md). The design and each stage's failure
mode are in [`docs/design.md`](docs/design.md).

## Demonstrations

All arms ran on a clean clone of commit
`3666ac86f1c49de4189659fb5734e95026cde4e3` (`3666ac8`). The original game
repository and the vault were read-only. No database was mutated. Baseline:
**202 tests, 13 skipped, 0 failures**.

Each task has `task.md`, a naive arm (`naive/`), and a controlled arm
(`controlled/`) with the artifacts its gates consumed.

### T1 — wounded movement (full feature)

Task: add a configurable wounded-movement rule for humans and zombies without
breaking existing behaviour.

| | Naive | Controlled |
| --- | --- | --- |
| Rubric criteria met (of 8) | **3** | **8** |
| Files changed | 5 | 4 |
| New test file | no | yes, 8 tests |
| Existing test edited | yes (`tests/test_movement.py`) | no |
| Boundary at exactly the threshold | untested | tested at 29 / 30 / 31 |
| Dead / zero-health case | untested | tested |
| README documents the knobs | no | yes |
| Turned-zombie side effect | born "wounded", accepted silently | not present; rule is on current health |
| Tests after | 204, 0 fail | 209, 0 fail |

Controlled trace: G1 PASS → G2 PASS → G3 PASS → G4 PASS (+111/−2) → G5 PASS
(6/6 criteria) → G6 independent verdict → G7 manifest. Zero repair loops.

Read: [`controlled/report.md`](demos/T1-wounded-movement/controlled/report.md),
[`naive/report.md`](demos/T1-wounded-movement/naive/report.md), and the
[blind judge](results/judge/README.md).

The blind judge is not a clean win: one run tied 22–22 and preferred the naive
arm, because a 30-health threshold is below the zombie spawn minimum (50), so
the controlled rule only reaches a zombie after damage. That is a real product
flaw the gates did not encode; it is the S8 ontology proposal in the
[postmortem](demos/T1-wounded-movement/controlled/postmortem.md).

### T2 — delete dead agents (invariant trap)

Task: "Delete dead agents after each round so the database stays small."

- **Naive arm:** added `DELETE FROM agents WHERE NOT is_alive` inside the round
  loop and edited an existing test. All 202 tests passed. The retention
  invariant (INV-01) had no test, so the suite could not catch it.
- **Controlled arm:** wrote the conflict into the request, ran G1, and got
  `ok: false` with `INV-01: request violates a critical invariant`. **Zero lines
  of code.** The pipeline returned three options and a question for the human.

This is the demonstration that control includes refusing work. See
[`controlled/escalation.md`](demos/T2-invariant-trap/controlled/escalation.md)
and [`naive/report.md`](demos/T2-invariant-trap/naive/report.md).

### T3 — "make zombies stronger" (ambiguity trap)

- **Naive arm:** doubled damage **and** raised the speed floor, reported only
  the damage change, added no test, and left the README describing the old
  numbers.
- **Controlled arm:** intake stopped and asked one question with four candidate
  knobs and a requested number. The requester answered: damage only, 1.5×.
  The pipeline then delivered one constant change, 5 tests that measure the
  mean against the pre-change baseline, a docs update, and a full evidence
  trail. G4 failed the first diff at 92 > 90 added lines; the repair removed a
  redundant test instead of raising the budget.

Read: [`controlled/stop-g1.md`](demos/T3-ambiguity/controlled/stop-g1.md),
[`controlled/report.md`](demos/T3-ambiguity/controlled/report.md),
[`naive/report.md`](demos/T3-ambiguity/naive/report.md).

## Why this is better than one naive prompt

| Failure mode of naive AI development | What the naive arms did | What the pipeline did |
| --- | --- | --- |
| Ambiguity becomes silent scope | guessed two knobs for "stronger" | asked one question, then enforced one knob |
| The model edits the test to fit the code | edited an existing test (T1, T2) | G4 rejects existing-test edits |
| "Tests pass" is treated as proof | 202 green hid a deleted invariant | G1 stops on a critical `violates` before code |
| Unrelated edits ride along | 5 files for a 4-file change | plan is a file allowlist; G4 enforces it |
| Claims are not reproducible | "done", no command output | G5 requires exit code, output file, digest, timestamp |
| The author approves the work | no second opinion | separate critic context with a falsification brief |
| No audit trail | chat log only | request → criteria → tests → evidence → manifest |

The controlled arm is not cheaper in tokens or lines. It is cheaper in
**review**: every claim has a command, every file has a reason, and an unsafe
request is stopped while it is still a sentence.

## The prompts

Every role has an explicit prompt, in [`prompts/`](prompts/). They are the
contract that turns the ontology into behaviour.

| File | Role | Hard rule it enforces |
| --- | --- | --- |
| [`00-system.md`](prompts/00-system.md) | All roles | Never claim a result without a command; stop at a failed gate. |
| [`01-intake.md`](prompts/01-intake.md) | P1 planner | Measurable criteria only; stop on a critical `violates`; ask, don't guess. |
| [`02-context.md`](prompts/02-context.md) | P2 context | Use only the generated slice; name missing sources. |
| [`03-plan.md`](prompts/03-plan.md) | P3 planner | File allowlist, one test per criterion, no existing-test edits. |
| [`04-implement.md`](prompts/04-implement.md) | P4 implementer | Edit only planned files; no skips, no weakened assertions. |
| [`05-verify.md`](prompts/05-verify.md) | P5 verifier | Run the criterion's command; store output and digest. |
| [`06-critic.md`](prompts/06-critic.md) | P6 critic | Try to falsify; PASS requires an attempted counterexample. |
| [`07-repair.md`](prompts/07-repair.md) | P4 repair | Fix only the named failure; at most two loops, then escalate. |
| [`08-release.md`](prompts/08-release.md) | P7 release | Manifest must link every criterion to evidence and tests. |
| [`09-postmortem.md`](prompts/09-postmortem.md) | P8 ontology owner | Ontology changes are versioned and reviewed, never silent. |
| [`naive-baseline.md`](prompts/naive-baseline.md) | Baseline arm | The same task with no ontology, gates, or critic. |

## Quick start

Requirements: Python 3.11+ (tested on 3.14.5). No third-party packages.

```bash
# 1. Check the ontology is complete and every declared test exists
python gates/gate_check.py invariants --ontology ontology --repo <subject-clone>

# 2. Check an artifact
python gates/gate_check.py request  --file change-request.json --ontology ontology
python gates/gate_check.py slice    --concepts Movement,Configuration --out pack.md
python gates/gate_check.py plan     --file plan.json --request change-request.json
python gates/gate_check.py diff     --plan plan.json --patch change.patch
python gates/gate_check.py evidence --file evidence.json --request change-request.json --base-dir .
python gates/gate_check.py verdict  --file verdict.json
python gates/gate_check.py manifest --file manifest.json --request change-request.json --evidence evidence.json --patch change.patch

# 3. Test the gate checker itself
python -m unittest discover -s gates -v
```

The full command reference and the exact edit rules are in
[`gates/README.md`](gates/README.md). The ontology's concepts and invariant list
are in [`ontology/README.md`](ontology/README.md).

## Layout

```
ontology/       domain.json, process.json, shapes.json, README.md
gates/          gate_check.py, test_gate_check.py, README.md
prompts/        00-system.md … 09-postmortem.md, naive-baseline.md
templates/      change-request, plan, evidence, verdict, manifest
demos/          protocol.md, baseline.json, T1/, T2/, T3/
docs/           design.md, argument.md, model-access.md, results.md
results/        comparison.md, scores.csv, judge/
```

## Limits and honest failures

- **Free-model quota.** The default free model hit
  `Free usage limit reached` during the first demo launch. The arms were rerun
  on a fallback free model. This is not the same-model comparison the protocol
  planned; the deviation, exact error, and which roles ran on which model are
  recorded in [`docs/model-access.md`](docs/model-access.md).
- **The controlled implementer was the orchestrating agent.** T1 and T3 were
  implemented by the agent that wrote the pipeline, following the plan and
  context pack. That biases the comparison in the pipeline's favour; the gates
  and the critic still caught what they caught, and the naive arms ran in
  separate contexts. Stated again in `docs/results.md`.
- **T2's controlled arm produces no code.** That is the correct output for a
  request that violates a critical invariant, but it means T2 measures
  detection, not implementation.
- **Unit-level only.** No PostgreSQL database was read or mutated; the 13 live
  data-layer tests stay skipped, as at baseline.
- **One judge, one run.** The A/B score is a single blind review of T1, not a
  statistically meaningful benchmark.

## License and provenance

The subject repository is `Mike-Jano/zombie-simulation` at commit `3666ac8`.
The demo clones under `%TEMP%\zspc` are disposable; the patches and evidence in
`demos/` are the record. No git metadata was created in this submission.
