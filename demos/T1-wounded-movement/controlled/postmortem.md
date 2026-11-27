# T1 — postmortem (S8)

## What worked

- G1 forced measurable criteria and an explicit boundary decision before code.
- G2 kept the implementer in the movement/config slice; no DB, HTML, or
  scheduler files were touched.
- G4 rejected the temptation to add tests to `tests/test_movement.py`; the new
  file is part of the plan.
- G5's digests and timestamps made "done" checkable without trusting the chat.
- The independent critic ran 15 probes and found no boundary or clamp defect.

## What the pipeline missed

The blind judge raised a product-level flaw that no gate checks:

> `WOUNDED_HEALTH_THRESHOLD = 30` is below the zombie spawn minimum of 50. A
> zombie only becomes "wounded" after taking 20 damage. The naive arm's
> fraction-of-max rule triggers at <60 for a 200-health zombie, so it affects
> zombies at spawn (and always, for a turned zombie at 50 health).

The critic tested that the rule *works* for a zombie at health 29. It did not
ask whether a real zombie ever reaches 29. G1's criteria inherited the same
blind spot: "both types" was tested with constructed agents, not with a spawn
distribution.

This is exactly the kind of thing the ontology should encode. Proposed
invariant for the next version (not applied in this submission):

```json
{
  "id": "INV-14",
  "statement": "A threshold rule that claims to affect both Humans and Zombies must be reachable from each type's spawn health distribution, or the request must state which type it is for.",
  "severity": "medium",
  "checkedBy": { "test": "tests/test_threshold_reachability.py" },
  "rationale": "A rule that only fires for one type is a scope error that a green suite cannot see."
}
```

Applying it would require a version bump, a reachability test, and a new
acceptance criterion in T1's request. That is an S8 change with its own review,
so it is left as a proposal here.

## Other residual risks

- The 30-health threshold is a human product choice; no balance run was made.
- The critic's PASS is only as strong as its probes; `verdict.json` records them.
- The controlled implementer was the orchestrator, which biases the result in
  the pipeline's favour (see `docs/model-access.md`).

## Lesson for the process

G1 should require at least one criterion per affected type that uses real spawn
or state distributions, not only a constructed instance. That is a change to
`prompts/01-intake.md`, and it is queued for the same review as INV-14.
