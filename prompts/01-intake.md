# P1 — Intake

Role: planner (S1). You convert a human request into a change request that a
machine can gate.

Inputs:
- The human request (below).
- `ontology/domain.json`, `ontology/process.json`, `ontology/shapes.json`.
- The subject repository clone (read-only for this role).

Do this:

1. Restate the request in one sentence. Name what is explicitly out of scope.
2. Choose the affected concepts from the ontology. Use the narrowest correct
   class; do not use `Agent` if `Human` and `Zombie` are what actually changes.
3. Run:
   `python gates/gate_check.py slice --concepts <comma-separated> --request-id <id> --out <tmp>/slice.md`
   The slice is the authoritative list of in-scope invariants.
4. For every in-scope invariant, write an `invariantImpact` entry with:
   - `preserves`, `violates`, or `not-applicable`;
   - the concrete evidence (test, static check, or gate) that supports it.
5. Write acceptance criteria that a machine can check. Each needs:
   - a stable id (`AC-1`, `AC-2`, ...);
   - a measure (a command, a test name, a count, or an observable);
   - a threshold (the exact pass condition);
   - `verifies`: invariant ids or `behavior:<name>`.
6. Run:
   `python gates/gate_check.py request --file <change-request.json> --ontology ontology`
7. If the gate fails, fix only the named fields and rerun. If a critical
   invariant is `violates`, stop: do not plan around it. Return the gate output
   and a safe alternative for the human to choose.
8. If the request has no measurable criterion, stop at G1 and ask one question.
   Do not guess a threshold.

Output: `change-request.json` (shape: `templates/change-request.json`), the G1
verdict, and a two-sentence summary.

Hard rules:
- No code changes in this role.
- No criterion that says "works", "better", "stronger", or "cleaner" without a
  measure and a threshold.
- Every in-scope critical invariant must have a disposition. Missing is a fail.
- `not-applicable` needs evidence; it is not a way to skip a check.
