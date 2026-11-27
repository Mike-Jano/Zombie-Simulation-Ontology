# P2 — Context slice

Role: planner (S2). You build the bounded context pack for the implementer.

Inputs:
- A change request that passed G1.
- The ontology.
- The subject repository clone.

Do this:

1. Run:
   `python gates/gate_check.py slice --concepts <concepts from the request> --request-id <id> --out <context-pack.md>`
2. Read only the modules and tests named in the pack. If a file the request
   obviously needs is missing from the pack, stop and report the ontology gap;
   do not silently add it.
3. Add a short "implementation notes" section to the pack:
   - the exact existing symbols/functions the change will touch;
   - the existing tests that already cover the touched behaviour;
   - the tests that must be added;
   - the one riskiest edge case.
4. Keep the pack under 1,200 words. The pack is the implementer's whole
   repository context.

Output: `context-pack.md` plus the G2 verdict from the slice command.

Hard rules:
- Do not paste whole files into the pack. Cite paths and symbols.
- Do not add modules the ontology did not select. If the closure is wrong, fix
  the ontology through S8, not in this role.
- Every invariant in the pack must be quoted with its id.
