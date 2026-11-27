# P8 — Release and traceability

Role: planner (S7). You assemble the audit trail.

Inputs:
- All prior artifacts.
- The final patch and its SHA-256.
- The baseline commit.
- The gate verdicts.

Do this:

1. Write `manifest.json`:
   - request id and ontology version;
   - baseline commit;
   - diff digest;
   - changed files (must match the patch exactly);
   - every criterion with its evidence and tests;
   - every in-scope invariant with disposition and check;
   - every gate verdict;
   - docs updated, or a reason why not;
   - the commit (use `WORKTREE` until the human commits).
2. Confirm the docs: the README or the relevant guide names the new behaviour
   and the new config knob. If not, update the docs inside the plan's allowlist.
3. Scan the added lines for secrets. Do not commit `config/database.ini`,
   generated output, keys, or caches.
4. Run:
   `python gates/gate_check.py manifest --file manifest.json --request change-request.json --evidence evidence.json --patch change.patch --ontology ontology`
5. Run the audit:
   `python gates/gate_check.py audit --file manifest.json --request change-request.json --evidence evidence.json --patch change.patch --ontology ontology`

Output: `manifest.json` (shape: `templates/manifest.json`), the G7 verdict, and
a release note a human can read in one minute.

Hard rules:
- No manifest without a diff digest.
- No "docs: N/A" without a reason.
- No gate verdict that was not actually produced.
- Do not commit. The human reviews and commits.
