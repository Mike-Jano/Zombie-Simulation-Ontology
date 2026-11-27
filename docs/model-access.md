# Model access and the quota limit

The assignment asks for free-tier models and says to report limits immediately.
This file is that report.

## What happened

During the first demonstration launch (2026-11-23), four subagents — naive T1,
naive T2, naive T3, and the controlled T1 planner — were started on the
default free model, `opencode/deepseek-v4.1-flash-free`. All four returned:

```
Free usage limit reached. Connect a provider or subscribe to OpenCode Go to
keep going, or switch models.
```

No code was produced by that launch and no result was invented to cover it.

## What was done instead

The demo roles were rerun on another free model,
`opencode/tidepool-alpha-free`. That model completed the naive arms, the T1
critic, the T3 critic, and the blind judge. The orchestrating session stayed on
`opencode/deepseek-v4.1-flash-free` and performed the controlled T1 and T3
implementation steps itself, following the prompts and the generated context
packs.

| Role | Model | Free? |
| --- | --- | --- |
| Orchestrator; T1/T3 controlled implementer and verifier | `opencode/deepseek-v4.1-flash-free` | yes |
| Naive T1, naive T2, naive T3 | `opencode/tidepool-alpha-free` | yes |
| T1 independent critic (G6) | `opencode/tidepool-alpha-free` | yes |
| T3 independent critic (G6) | `opencode/tidepool-alpha-free` | yes |
| Blind T1 judge | `opencode/tidepool-alpha-free` | yes |
| Gate checker, verifier scripts | no model (stdlib Python) | — |

No paid provider was connected. No model was given more than the budget in
`demos/protocol.md` for the arm runs (15 assistant turns / 30 tool calls); the
orchestrator's own turn count is recorded in `docs/results.md`.

## What this costs the comparison

1. **It is not the same-model comparison the protocol planned.** T1's naive arm
   and T1's controlled implementation ran on different free models. The
   comparison is therefore "naive use of a free model" vs "controlled use of a
   free model", not a controlled model swap. This weakens any claim that the
   difference is caused *only* by the pipeline.
2. **The controlled implementer knew the pipeline.** The orchestrator wrote the
   prompts, so it cannot be treated as an independent implementer. The gates and
   the critic are still independent of the implementer's claims, and the naive
   arms ran in separate contexts that never saw the ontology. But the
   implementation step is biased in the pipeline's favour. This is a real
   threat to validity, not a footnote.
3. **The quota can fail again.** If the fallback model is exhausted, the
   remaining demo roles cannot be rerun. The artifacts already captured are the
   record; `demos/*/controlled/artifacts/logs/` and the patches do not depend on
   model access afterwards, and every gate can be re-run offline.

## Reproducing without model access

The checker and every recorded gate are deterministic and offline:

```bash
python -m unittest discover -s gates -v
python gates/gate_check.py invariants --ontology ontology --repo <subject-clone>
```

Re-running the *arms* needs a model and the budget from the protocol. The
prompts are in `prompts/`; the tasks are in `demos/*/task.md`; the isolation
rules are in `demos/protocol.md`.
