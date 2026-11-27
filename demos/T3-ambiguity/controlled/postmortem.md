# T3 — postmortem (S8)

## What worked

- The intake stop is the whole demonstration: one artifact, zero code, one
  question, and the requester's answer became a measurable criterion.
- AC-1 doubles as a scope guard: it asserts the new tuple and the four
  neighbouring constants that must not move. The naive arm changed two knobs.
- The new test compares the sampled mean to the pre-change `(5, 15)` baseline,
  not to the constant under test, so a later re-tune cannot silently pass.
- G4's budget caught a real overrun (92 > 90). The repair removed a redundant
  test instead of raising the budget.

## What the pipeline missed

- The diff budget is a proxy for scope, not scope itself. The repair removed a
  legitimate (if redundant) test to satisfy a line count; a plan with a 90-line
  budget for a 92-line change is a planning miss. Future plans should estimate
  from the test file's real size.
- The `not-applicable` dispositions for INV-01 and INV-07 were accepted on the
  strength of "no DB code touched". G4 confirms the files, but a reviewer
  should still check that no indirect caller changes row behaviour. Nothing
  did here.

## Ontology change

None proposed. The ambiguity, the one-knob rule, and the scope guard are
already covered by G1 and the existing invariants (INV-08 for the constant,
INV-10 for tests). This is the case where the process worked as designed.

## Lesson for the process

The requester answer is the most valuable artifact in this task. It should be
stored next to the change request with a timestamp and the requester's name, so
the decision is auditable after the fact. `stop-g1.md` records it in prose;
the template should gain a `resolvedBy` field.
