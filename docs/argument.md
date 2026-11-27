# Argument

## Claim

For a repository with real invariants, an ontology-controlled pipeline produces
a smaller, safer, better-evidenced change than a single naive AI prompt. The
advantage is not that the model becomes smarter. It is that the pipeline changes
the model's action space, makes the completion criteria explicit, removes the
reward for weakening tests, and requires evidence that a reviewer can audit.

The claim is falsifiable. The demonstration protocol pre-registers the criteria,
runs the same model in both conditions, isolates the contexts, and reports the
raw diffs and logs. Predictions and observed outcomes are in
`docs/results.md`.

## The threat model of naive AI development

Naive AI development here means: one prompt, one agent context, free access to
the repository, and the agent decides when it is done. The failure modes below
are specific to this codebase, not generic speculation.

| # | Failure mode | Why it happens | What it costs here |
| --- | --- | --- | --- |
| F1 | **Invariant violation** | The prompt names a local goal; the database history rule is not in the prompt | Dead rows deleted, run history lost, reports wrong |
| F2 | **Ambiguity collapse** | "Make zombies stronger" has no measure, so the model picks a plausible knob | Unreviewable balance change, multiple constants, no criterion |
| F3 | **Test gaming** | The fastest way to green is to edit the assertion or add a skip | The suite stops being a control |
| F4 | **Context overload** | The model reads many files and edits what looks related | Out-of-scope churn, merge conflicts, hidden coupling |
| F5 | **Hallucinated API** | The model invents a helper or a parameter that does not exist | Import/runtime failure, or a silent fallback |
| F6 | **Unverified completion** | The model says "done" without a command, exit code, or output | Reviewer cannot distinguish success from a confident guess |
| F7 | **Docs/config drift** | The code learns a new knob or behaviour; the README does not | Users cannot find or tune the feature |
| F8 | **Runaway repair** | A failing check leads to broader and broader edits | Cost grows, scope grows, the original request is lost |

These are not independent. F3 makes F1 invisible: if the test that protected the
history is weakened, the invariant violation passes the suite.

## Control mapping

| Failure | Control | Mechanism | How we know it worked | Residual risk |
| --- | --- | --- | --- | --- |
| F1 | Invariant dispositions at G1; invariant-linked checks at G4/G7 | The request must name every in-scope invariant and its evidence; a critical `violates` stops before code | T2: the destructive request is rejected at intake | An honest-looking but false `preserves` disposition; the critic/human must catch it |
| F2 | Measurable criteria at G1 | No criterion without a measure and threshold; missing criterion stops the pipeline | T3: the ambiguous request is converted or rejected | A measurable but wrong criterion; the human owns the goal |
| F3 | Diff gate G4 | Existing test files may not lose lines, be deleted, or gain skip markers | Any test-tampering patch fails before verification | A new tautological test can still pass; the critic must inspect test quality |
| F4 | Context slice G2 + plan allowlist G3/G4 | Only the graph closure is given; only planned files may change | Out-of-scope files are mechanically rejected | The ontology may omit a file the change really needs; the gate then blocks and the ontology is fixed in S8 |
| F5 | Context slice + import check | The model sees the real symbols and tests; new external imports are rejected | Import errors and undeclared dependencies surface at G4 | A wrong call to an existing symbol can still compile and fail semantically |
| F6 | Evidence gate G5 | Command, exit code, timestamp, output file, digest, per criterion | A claim without fresh output fails | The verifier can run the wrong command; the critic checks coverage |
| F7 | Release gate G7 | Docs updated or an explicit reason; manifest records it | Missing docs block release | A docs edit can be superficial; human review remains |
| F8 | Failure policy | Two repair loops, then human escalation; repair prompt forbids widening | Cost and scope stay bounded | A human may still choose to widen the request; that is a new request |

## Why these controls are effective

### They change the action space, not just the advice

A checklist can be ignored. The diff gate is not advice: if the patch touches a
file outside the plan, the gate exits 1. The test-integrity rule is not a style
guide: a removed line in an existing test is a gate failure. The evidence rule
is not a reminder: a claim without a digest is a gate failure. The model can
still make mistakes, but it cannot make certain classes of mistake and call them
done.

### The ontology computes scope instead of relying on memory

The context slice is a graph closure, not a hand-written list. If a request
affects `Human`, the slice pulls the `Agent` parent, the in-scope invariants,
the modules that implement them, and the tests linked to those invariants. That
is why the implementer sees the determinism and history constraints even when
the prompt only says "slow down wounded agents". A static checklist would have
to be remembered; the closure is derived.

### It removes the cheapest path to green

The dominant shortcut in AI-driven development is to make the failing check
agree with the code. The pipeline makes that shortcut a gate failure before the
check is even run. This does not prove the new tests are good; it removes the
worst failure, where the old test is silently weakened. The critic is then asked
to attack the new tests.

### It separates the actor from the judge

The implementer and the critic run in separate contexts. The critic does not see
the implementer's reasoning, only the artifacts. It is asked to produce
counterexamples, not approval. This is a cheap approximation of independent
review, and it targets the self-confirmation bias of a long single-agent
session.

### It makes completion expensive to fake

The evidence gate requires a real file, a real exit code, a timestamp after the
last edit, and a matching SHA-256. A model can still lie in prose, but the
manifest will not have the artifact. The gap becomes visible to a reviewer in
seconds.

### It bounds the cost of being wrong

A gate failure returns to the earliest stage that can fix it. Two failures and
the pipeline stops. This is a stability control: without it, a model can spend
an unbounded budget "fixing" a misunderstanding. The demo budget (15 turns, 30
tool calls) makes the cost visible in the results.

## Comparison with naive AI development

The comparison is causal to the extent that the only systematic difference is
the pipeline. Both conditions use the same model, the same subject commit, the
same task text, and the same turn/tool budget. The naive arm has one context and
no ontology or gates. The controlled arm has the stages, the slice, the plan,
the gates, and a separate critic. The controlled arm's overhead counts against
its budget, so a win is not purchased with unlimited extra turns.

Predictions, fixed before scoring:

1. The controlled arm meets more of the pre-registered T1 criteria.
2. The naive arm is more likely to hard-code a value, cover only one agent type,
   or skip docs/tests.
3. T2: the controlled arm surfaces the dead-agent-retention conflict before
   writing code; the naive arm may implement the deletion and still pass the
   unit suite because the live-DB tests are skipped by default.
4. T3: the controlled arm refuses to proceed without a measurable criterion; the
   naive arm changes one or more constants without a criterion.
5. The controlled arm produces a traceable manifest; the naive arm produces a
   prose claim.
6. The controlled arm costs more turns/time. That is the price of the controls,
   and it is reported rather than hidden.

The measured outcomes and the blind-judge scores are in `docs/results.md`.

## Threats to validity

- **Small sample.** One feature task and two trap tasks, one run per arm. This
  is a demonstration of mechanisms, not a statistical estimate. The claim is
  about the controls, not "the pipeline always wins".
- **Not the same model in both arms.** The protocol planned a same-model
  comparison, but the default free model hit its quota mid-run. The naive arms
  and the critics ran on a fallback free model; the controlled implementation
  ran on the orchestrator's model. The comparison is therefore "naive use of a
  free model" vs "controlled use of a free model", and the controlled
  implementer also wrote the pipeline. Both facts bias the result toward the
  pipeline; `docs/model-access.md` records them. The gate outcomes and the T2
  stop do not depend on the model.
- **Author-designed tasks and rubric.** The author knew the invariants when
  writing T2. Mitigation: the invariant is a real rule in the code and README,
  the rubric is pre-registered, the raw artifacts are included, and T1 is judged
  blind.
- **Controlled arm gets more structure.** That is the treatment, not a
  confound, but it does mean the comparison is "pipeline vs no pipeline", not
  "ontology vs a different prompt of equal length".
- **JSON rather than OWL/SHACL.** The checker is a hand-written interpreter. It
  can drift from the ontology's intent. There is no external reasoner and no
  standard semantics. The trade-off is portability and zero dependencies.
- **Gate gaming.** A model can satisfy a structural shape with a semantically
  poor artifact. The critic and human review are the backstop; they are not
  mechanical.
- **Evidence scope.** The demos use unit tests, not the live-PostgreSQL suite.
  The database invariants are represented in the ontology and checked by the
  existing DB tests when a scratch database is available; they are not exercised
  against the user's database in this submission.
- **Cost measurement.** Wall-clock and tool-call counts are approximate; token
  counts were not exposed by the harness. The comparison reports what was
  observable.

## Cost and when not to use it

The upfront cost is the ontology, the prompts, and the checker. For this
repository it is a few hundred lines of JSON and Python, plus the time to read
the code and write 13 invariants. The per-change cost is the extra stages,
gates, and critic context. The measured cost is in `docs/results.md`.

The pipeline is worth it when:

- the repository has invariants whose violation is expensive (data history,
  determinism, schema compatibility);
- changes are repeated or delegated to multiple agents;
- a reviewer must audit the change without replaying the chat;
- test integrity is part of the product.

It is probably not worth it for:

- a one-off script with no persisted state;
- a prototype where the goal is exploration and throwing the code away;
- a change whose only criterion is "does it look right", unless the human is
  willing to own that judgement explicitly.

The pipeline can be adopted incrementally: start with five critical invariants,
the diff gate, and the evidence gate. Add the context slice and critic when the
first two are reliable.

## Conclusion

The pipeline does not make the model honest. It makes dishonesty and omission
visible, and it makes the cheapest shortcuts fail. That is the realistic claim
for process control over AI-driven development: not correctness by construction,
but a bounded, auditable, falsifiable loop around an unreliable actuator.
