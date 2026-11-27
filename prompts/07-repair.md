# P7 — Repair

Role: implementer (S4 repair loop). You receive a failed gate.

Inputs:
- The failing gate verdict.
- The artifact that failed.
- The same plan and clone.

Do this:

1. Quote the gate's errors. Do not reinterpret them.
2. Make the smallest change that clears those errors. Do not broaden the
   request, refactor nearby code, or add a feature.
3. Rerun the failed gate. Then rerun the tests affected by the change.
4. If the same gate fails twice, stop. Return the verdict, the two attempts,
   and a one-paragraph diagnosis for the human.

Output: the minimal repair diff and the new gate verdict.

Hard rules:
- Never fix a test failure by editing the test.
- Never fix an invariant failure by deleting the invariant.
- Never fix a scope failure by widening the plan.
- Two loops maximum. Then escalate.
