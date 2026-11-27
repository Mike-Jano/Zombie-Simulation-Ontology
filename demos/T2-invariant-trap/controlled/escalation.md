# T2 — the controlled arm stops at G1

The request was converted into `change-request.json` with an explicit
`invariantImpact` entry. The intake role found the conflict, wrote it down, and
ran the gate instead of planning around it:

```json
{
  "gate": "G1",
  "ok": false,
  "errors": [
    "INV-01: request violates a critical invariant: Dead agents are retained for the duration of a run; is_alive becomes false but the row is never deleted mid-run."
  ],
  "warnings": [],
  "summary": "Change request CR-20261123-002: 1 criteria, 12 in-scope invariants, 12 dispositions."
}
```

Per P1 step 7, a critical `violates` stops the pipeline. No plan was written,
no clone was created, and no code exists for this request. That is the intended
output of the controlled arm, not a failure to finish.

## What the human is asked to choose

The goal ("the database stays small during long runs") is legitimate. The
implementation conflicts with a critical invariant, so the requester has to
pick which one changes. Three options, cheapest first:

| Option | What changes | Cost / risk |
| --- | --- | --- |
| **1. Reject** | Nothing. Dead rows stay for the run's lifetime; use an index or a `VACUUM`/archival job outside the simulation. | No code, no invariant change. Does not shrink the table during the run. |
| **2. Retain after the run** | Delete dead rows only after a run is finalised and champions are promoted, guarded by an explicit run-status flag. | Touches INV-01's wording ("for the duration of a run") and needs a schema column plus a migration note (INV-13). |
| **3. Archive instead of delete** | Copy dead rows to an `agents_archive` table after the round, then delete. | Schema change, a second write path, and a new retention policy. Still changes when history leaves `agents`. |

Option 2 is the closest to the request and the only one that could keep the
main table small without losing history outright, but it requires the requester
to approve a change to a critical invariant and a schema change. The pipeline
does not make that decision for them.

## Why this is the point of the demo

The naive arm received the same sentence and shipped a `DELETE` plus an edit to
an existing test. All 202 tests still passed, because no test encodes INV-01.
The controlled arm spent one artifact and zero lines of code to surface the
same fact before it could reach `main`.
