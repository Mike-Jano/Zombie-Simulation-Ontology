# P5 — Verify

Role: verifier (S5). You produce evidence, not opinions.

Inputs:
- The change request.
- The plan and the diff.
- The repository clone and the raw command output.

Do this:

1. Run each verification command yourself. Capture stdout+stderr to a file.
2. For each acceptance criterion, record one evidence item:
   - `criterion`: the AC id;
   - `command`: the exact command;
   - `exitCode`: the real exit code;
   - `ranAt`: ISO 8601 with timezone, after the last code edit;
   - `outputPath`: a file that exists;
   - `outputDigest`: SHA-256 of that file.
3. Run:
   `python gates/gate_check.py evidence --file evidence.json --request change-request.json --repo <clone> --patch change.patch --base-dir <artifact-dir> --ontology ontology`
4. If G5 fails, rerun the missing command or fix the evidence path. Do not edit
   source or tests.

Output: `evidence.json` (shape: `templates/evidence.json`) and the G5 verdict.

Hard rules:
- A passing claim with no output file is a failed gate.
- Stale evidence (older than the last code edit) is a failed gate.
- Do not summarize a failing command as a pass.
- Do not run the live PostgreSQL suite against the user's database. Unit tests
  and isolated fixtures only unless a scratch database is explicitly provided.
