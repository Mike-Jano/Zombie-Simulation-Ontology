# Gate checker

`gate_check.py` is the controller. It reads the JSON ontology and turns it into
checks. It uses only the Python standard library.

## Commands

| Command | Gate | What it proves |
| --- | --- | --- |
| `invariants` | G0 | Ontology parses; critical invariants have checks; paths exist |
| `request` | G1 | Criteria are measurable; every in-scope invariant has a disposition |
| `slice` | G2 | Context pack contains every in-scope invariant, module, and test |
| `plan` | G3 | One planned test per criterion; allowlist; rollback; budget |
| `diff` | G4 | Diff is inside the plan; existing tests are not weakened; no new deps |
| `evidence` | G5 | Every criterion has fresh command output with a matching digest |
| `verdict` | G6 | Critic verdict is PASS with no open critical/high finding |
| `manifest` | G7 | Request → criteria → evidence → tests → invariants → commit |
| `audit` | G7 | Same traceability check, named for release review |

Exit codes: `0` pass, `1` gate failure, `2` malformed input.

## Examples

```text
python gates/gate_check.py invariants --ontology ontology --repo ../game
python gates/gate_check.py request --file artifacts/change-request.json --ontology ontology
python gates/gate_check.py slice --concepts Human,Zombie,Configuration \
  --request-id CR-001 --out artifacts/context-pack.md --ontology ontology
python gates/gate_check.py plan --file artifacts/plan.json \
  --request artifacts/change-request.json --repo ../game --ontology ontology
python gates/gate_check.py diff --plan artifacts/plan.json \
  --patch artifacts/change.patch --ontology ontology
python gates/gate_check.py evidence --file artifacts/evidence.json \
  --request artifacts/change-request.json --repo ../game \
  --patch artifacts/change.patch --base-dir artifacts --ontology ontology
python gates/gate_check.py verdict --file artifacts/verdict.json --ontology ontology
python gates/gate_check.py manifest --file artifacts/manifest.json \
  --request artifacts/change-request.json --evidence artifacts/evidence.json \
  --patch artifacts/change.patch --ontology ontology
```

## What it deliberately does not do

- It does not run tests. The verifier runs them; the checker verifies the
  evidence's exit code, timestamp, and digest.
- It does not prove semantic correctness. Passing G4 means the diff is in scope
  and does not weaken tests, not that the code is right.
- It is not a general JSON Schema implementation. `shapes.json` supports the
  fields the pipeline actually gates.
- It cannot detect a dishonest invariant disposition. The critic and human
  review cover that gap; the ontology makes the dishonesty auditable.

## Tests

```text
python -m unittest discover -s gates -v
```

The suite covers ontology completeness, request rejection, context closure,
plan coverage, diff scope, test tampering, undeclared imports, evidence
digests, and manifest traceability.
