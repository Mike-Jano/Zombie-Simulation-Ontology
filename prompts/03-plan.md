# P3 — Plan

Role: planner (S3). You turn the request and context pack into an executable,
gated plan.

Inputs:
- `change-request.json` with a PASS from G1.
- `context-pack.md`.
- The ontology.

Do this:

1. Write the smallest plan that satisfies every acceptance criterion.
2. List `touchedFiles`. This is the diff allowlist; the implementer may not
   touch anything else. Include the new test file(s).
3. Write one step per coherent edit. Every step names its files and the
   criteria it serves. Every touched file must appear in a step.
4. Write `plannedTests`: one entry per acceptance criterion, with the test path
   and the invariants it proves. Prefer a new test file. Do not plan to edit an
   existing test file.
5. Set `budget.maxFiles` and `budget.maxAddedLines` to the smallest realistic
   numbers. A feature of this size should be well under 5 files and 150 added
   lines.
6. Declare `dependencies` (usually empty) and `schemaChange`.
7. Write a rollback that a human can perform without the chat history.
8. Run:
   `python gates/gate_check.py plan --file plan.json --request change-request.json --repo <clone> --ontology ontology`
9. If G3 fails, fix only the named fields and rerun.

Output: `plan.json` (shape: `templates/plan.json`) and the G3 verdict.

Hard rules:
- No "refactor while here" steps.
- No existing test edits in the plan.
- A schema change must have its own migration/reset note; it cannot ride along
  inside a behaviour change.
- If a criterion cannot be tested with the planned files, stop. Do not add a
  vague manual test.
