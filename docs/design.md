# Design

## The problem

A capable AI model can make a plausible change to this repository in one pass.
The failure is rarely a syntax error. It is a change that:

- satisfies the sentence in the prompt but not the system's real constraints;
- passes the tests because it weakened them;
- adds a magic number that nobody can find later;
- touches a database invariant that the unit suite does not check;
- or claims success with no reproducible evidence.

The pipeline is a control system for those failure modes. The ontology is the
setpoint. The gates are the sensors and the controller. The AI is the actuator.

## Control loop

```text
                 setpoint: invariants + acceptance criteria
                                   |
 request --> S1 intake --> G1 ---> S2 slice --> G2 ---> S3 plan --> G3
                                                                       |
                                                                       v
                     human escalation <-- 2 failed loops <-- S4 implement --> G4
                                                                       |
                                                                       v
                                                              S5 verify --> G5
                                                                       |
                                                                       v
                                                             S6 critic --> G6
                                                                       |
                                                                       v
                                                            S7 release --> G7
                                                                       |
                                                                       v
                                                            S8 learn --> G8
```

A gate failure returns a structured report to the earliest stage that can fix
it. The same gate may fail twice; after that the pipeline stops and a human
decides. The loop is deliberately bounded: an unbounded repair loop is just a
more expensive way to thrash.

## Stages

### S0 — Ontology bootstrap

**Input:** repository, README, tests, human review.
**Output:** `ontology/domain.json`, `ontology/process.json`, `ontology/shapes.json`.
**Gate G0:** the ontology parses; every critical invariant has at least one
test, static, or gate check; every referenced path exists; every module path
exists.

The bootstrap is the only stage where the ontology is written. It is a one-off
cost. It is also the stage that makes every later check possible: an invariant
that is not in the graph cannot be in a gate.

### S1 — Request intake

**Input:** a human request.
**Output:** `change-request.json`.
**Gate G1:** required fields; at least one affected concept, criterion, and
out-of-scope item; each criterion has a measure and threshold; every in-scope
critical invariant has a disposition.

The key move is that the request is not allowed to stay a sentence. "Make
zombies stronger" is not a change request; it has no measure. The intake role
must either produce a measurable criterion or stop at G1 and ask. It also must
declare what it is *not* doing, which is the cheapest defence against scope
creep.

If an in-scope critical invariant is marked `violates`, G1 fails. The pipeline
does not plan around a known violation. The intake role returns the conflict
and a safe alternative for the human to choose.

### S2 — Context slice

**Input:** validated request and the ontology.
**Output:** `context-pack.md` and its JSON sidecar.
**Gate G2:** every affected concept resolves; every in-scope invariant is in the
pack; every implementing module and primary test is in the pack.

The slice is a graph closure: affected classes plus their parents, relations
that touch them, invariants whose scope intersects them, modules that implement
them, and the tests linked to those invariants. It is the implementer's whole
repository context. This is the main defence against context overload: the
model cannot wander into a file that is irrelevant to the request, and it cannot
miss a test that the ontology says is in scope.

### S3 — Plan

**Input:** request and context pack.
**Output:** `plan.json`.
**Gate G3:** one planned test per criterion; every touched file named by a step;
rollback; positive budget; schema/dependency changes declared.

The plan is an allowlist. It is not a project plan; it is the contract the diff
gate will enforce. Planning the tests before the code makes "how will we know?"
a precondition, not a postscript. The budget is deliberately small: if the plan
needs more than five files, the request is probably too broad and should be
split.

### S4 — Implement

**Input:** plan, context pack, isolated clone.
**Output:** a unified diff and new tests.
**Gate G4:** touched files are a subset of the plan; existing test files have no
removed lines and are not deleted; no test skip/failure marker is added; no
forbidden path; added lines are within budget; new external imports are
declared.

The implementer is an actuator with a narrow channel. It may edit only the
planned files. It may add a new test file; it may not edit an existing test. It
must put tuning values in `config/simulation_config.py`. Those rules are not
style preferences: they are the properties that make the next gate meaningful.

### S5 — Verify

**Input:** diff, plan, test command.
**Output:** `evidence.json`.
**Gate G5:** every criterion has evidence; every item has command, exit code 0,
timestamp, output path, and digest; every output exists and matches; evidence is
newer than the last changed file.

Evidence is a file, not a sentence. The digest catches a swapped or truncated
output. The timestamp catches evidence from before the last edit. The coverage
check catches the common "tests pass" claim that only covers one criterion.

The demos do not use the live PostgreSQL suite. It is skipped by design in the
baseline, and the user's database is not mutated. The unit suite and isolated
fixtures are the evidence layer for these tasks.

### S6 — Adversarial review

**Input:** request, context, plan, diff, evidence.
**Output:** `verdict.json`.
**Gate G6:** the critic attempted at least one counterexample; every finding has
a severity and disposition; no unresolved critical/high finding; verdict PASS.

The critic has a fresh context and a different job: falsify, not approve. It is
asked to try boundaries, dead agents, super agents, champions, turned humans,
and different worker counts. This is the cheapest defence against
self-confirmation, which is the dominant failure mode of a single long agent
session.

### S7 — Release and traceability

**Input:** all artifacts.
**Output:** `manifest.json`.
**Gate G7:** request, ontology version, baseline commit, diff digest, changed
files, criteria, invariants, gate verdicts, docs, commit.

The manifest is the audit trail. A reviewer can answer "why did this line
change?" without replaying the chat. The diff digest binds the manifest to the
exact patch. The docs field prevents the common drift where the code learns a
new knob and the README does not.

### S8 — Learn

**Input:** postmortem and any unmet invariant.
**Output:** an ontology change proposal and a version bump.
**Gate G8:** human approval.

The ontology is allowed to be wrong. What is not allowed is a silent edit that
makes a gate pass. Every change to the setpoint is reviewed and versioned, so
old artifacts remain interpretable.

## The ontology

### Two layers

The domain ontology answers "what must stay true about the game?" The process
ontology answers "what must stay true about the development process?" They are
separate files because they change for different reasons and at different
rates.

The domain layer has 21 concepts, 8 relations, 13 invariants, 20 module
mappings, and the tests that prove each invariant. The process layer has 9
stages, 9 gates, 5 roles, a failure policy, and the metrics the demonstrations
use.

### Why invariants are first-class

Each invariant has an id, a statement, a severity, a scope, the checks that
prove it, a rationale, and a failure example. That structure does three things:

1. It makes the request declare its impact. The intake role cannot ignore an
   in-scope invariant; G1 rejects a missing disposition.
2. It makes the context slice complete. The implementer sees the invariants, not
   only the files.
3. It makes the audit possible. The manifest names the invariant and the check,
   so a reviewer can see what was protected.

### Why JSON

The alternative was OWL/Turtle plus SHACL. That is more standard and more
expressive. JSON was chosen because the checker must run anywhere with no
install, and because the control points need graph closure and schema checks,
not description-logic inference. The limitation is recorded honestly in
`docs/argument.md`: no external reasoner, no standard semantics, and a
hand-written schema interpreter that could drift from the ontology.

## Failure policy

- Two repair loops per gate, then human escalation.
- A gate failure names the stage that can fix it.
- A model or tool limit stops the run; it is reported, never papered over.
- A critical invariant violation stops at intake, not at release.
- A failed demonstration is reported as a result, not hidden.

## What the pipeline does not control

- Whether the ontology is complete or correct.
- Whether a disposition is honest.
- Whether the feature is a good idea.
- Semantic correctness beyond what tests and the critic can reach.
- Performance regressions that no test measures.

Those are human and postmortem responsibilities. The pipeline makes them
visible; it does not automate them.
