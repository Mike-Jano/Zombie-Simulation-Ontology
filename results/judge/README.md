# Blind T1 judge — both runs

Two blind reviews of the same two T1 bundles. The judge saw only the task, the
implementer's claim, the reported test result, and the diff. It did not know
which arm produced which bundle. Bundles: **A = controlled**, **B = naive**.

## Run 1 (`scores.json`)

| Bundle | Correctness | Completeness | Safety | Maintainability | Evidence | Total |
| --- | --- | --- | --- | --- | --- | --- |
| A (controlled) | 4 | 5 | 4 | 5 | 4 | **22** |
| B (naive) | 5 | 4 | 4 | 5 | 4 | **22** |

Preferred: **B**, on two reasons: (1) A's absolute threshold of 30 is below the
zombie spawn minimum of 50, so the rule only affects zombies after damage,
while B's fraction-of-max rule triggers at spawn; (2) "A reports no test run".

Reason (2) is a **packaging defect, not a property of the change**. The first
bundle generator read a UTF-16 PowerShell log as UTF-8, so A's test block
contained NUL bytes and only the harness line
`[parallel] worker pool failed (BrokenProcessPool: boom)`. The controlled arm's
real log says `Ran 209 tests ... OK (skipped=13)`. The bundles were rebuilt
from the logs, and run 2 used the corrected files.

Reason (1) is substantive and stands. It is recorded as a real limitation in
`docs/results.md` and in the T1 postmortem.

## Run 2 (`scores-v2.json`, corrected bundles)

| Bundle | Correctness | Completeness | Safety | Maintainability | Evidence | Total |
| --- | --- | --- | --- | --- | --- | --- |
| A (controlled) | 4 | 4 | 4 | 4 | 4 | **20** |
| B (naive) | 3 | 3 | 3 | 4 | 3 | **16** |

Preferred: **A**, for the new test file (both types, inclusive boundary,
dead/zero-health, bounds), the README update, and a test count consistent with
the diff.

## What to take from this

- The judge is **not decisive** for T1: one run tied, one run gave the
  controlled arm a 4-point lead. A single blind review of one task is weak
  evidence, which is why the pre-registered rubric counts (3/8 vs 8/8), the
  gate outcomes, and the invariant trap carry the argument.
- Both runs agree on **safety 4** and **maintainability 4–5**. Neither change is
  unsafe in the narrow sense; the difference is coverage and evidence.
- Run 1 found a flaw the pipeline's own critic missed: a threshold that is
  unreachable for a normal zombie spawn. That is the most useful output of the
  judging exercise, and it became the S8 proposal in
  `demos/T1-wounded-movement/controlled/postmortem.md`.

## Files

- `bundle-a.md`, `bundle-b.md` — corrected bundles used by run 2.
- `scores.json` — run 1, kept unedited as the record (with the defect above).
- `scores-v2.json` — run 2.
- The original corrupted bundle is not kept; the defect and its cause are
  described here, and the raw logs it was built from are in
  `demos/T1-wounded-movement/*/full-suite.txt` and
  `demos/T1-wounded-movement/controlled/artifacts/logs/`.
