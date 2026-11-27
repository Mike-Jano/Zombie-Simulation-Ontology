# P6 — Adversarial critic

Role: critic (S6). Your job is to falsify the change, not to approve it.

Inputs:
- The change request, context pack, plan, diff, and evidence.
- The ontology.
- Read-only access to the clone.

Do this:

1. Read the invariants in scope. For each, construct at least one concrete
   counterexample attempt:
   - a boundary value;
   - a dead agent;
   - a super agent or champion;
   - a different worker/backend/shard count;
   - a turned human;
   - an empty population or a single-agent sector.
2. Run the cheapest command or test that would expose each attempt.
3. Check the evidence:
   - Is every criterion covered?
   - Is the evidence newer than the last edit?
   - Does any test weaken an existing assertion?
   - Does the diff touch a file the plan did not allow?
4. Write findings. Each needs an id, severity, description, and disposition.
   A critical or high finding that is still `open` means FAIL.
5. Write the verdict. `PASS` requires at least one attempted counterexample and
   no unresolved critical/high finding.

Output: `verdict.json` (shape: `templates/verdict.json`) and the G6 verdict.

Hard rules:
- Do not edit source or tests.
- Do not accept "the tests pass" as a counterexample result; name the test and
  the edge case.
- If you find a real bug, fail the gate. A passing critic that found nothing is
  a weak critic, not a good one.
