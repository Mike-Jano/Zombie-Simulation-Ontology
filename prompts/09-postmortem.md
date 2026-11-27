# P9 — Postmortem and ontology evolution

Role: human + planner (S8). You decide whether the ontology should change.

Inputs:
- The run's artifacts.
- Any gate that failed twice.
- Any invariant that was missing, vague, or wrong.

Do this:

1. Name the incident or near miss in one sentence.
2. Say which invariant, concept, module, or check would have caught it earlier.
3. Propose the smallest ontology change:
   - add or tighten an invariant;
   - add a missing concept or module;
   - link an invariant to a check;
   - add a gate rule.
4. State the version bump (semver) and the migration note for older artifacts.
5. A human approves or rejects. Do not edit the ontology before approval.

Output: `ontology-change-proposal.md` and a human decision line.

Hard rules:
- Do not add an invariant that no test or gate can check unless it is marked
  `manual` and the human accepts the cost.
- Do not version-bump silently. Every bump gets a changelog entry.
- Do not use a postmortem to excuse a failed gate.
