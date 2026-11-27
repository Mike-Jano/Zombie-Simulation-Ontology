# P4 — Implement

Role: implementer (S4). You make the plan true in an isolated clone.

Inputs:
- A plan that passed G3.
- The context pack.
- The subject repository clone.

Do this:

1. Read the files the context pack names. Do not explore the whole repository.
2. Apply the plan, file by file. Keep the diff inside `touchedFiles`.
3. Put every new tuning value in `config/simulation_config.py` with a comment.
4. Add new tests in the planned new test file. Cover:
   - the normal case;
   - the exact boundary;
   - the dead/absent case;
   - determinism if the change touches movement, RNG, sectors, or parallelism.
5. Do not edit an existing test. If an existing test fails, stop and report it
   as a finding; do not change the test.
6. Run the narrow tests, then the full unit suite:
   `python -m unittest discover -s tests`
7. Save the raw output. Report the commands and exit codes.

Output:
- the code diff in the clone;
- `change.patch` (unified diff from the baseline commit);
- `tests.txt` (raw output);
- a short implementation note naming any deviation from the plan.

Hard rules:
- No new external dependency.
- No file outside the plan.
- No hard-coded magic number that belongs in config.
- No claim of success without the test output.
- If the plan is wrong, stop and return to S3; do not improvise a wider change.
