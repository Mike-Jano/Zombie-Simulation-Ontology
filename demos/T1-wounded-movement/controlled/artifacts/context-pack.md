# Context Pack

- Request: `CR-20261123-001`
- Ontology: `Zombie Simulation Domain Ontology` v1.0.0
- Concepts: Configuration, Entity, Movement

This pack is generated from the ontology by graph closure. It is the only
repository context the implementer is given. Do not read outside it unless a
gate fails and names a missing file.

## Concepts
- **Configuration** (parent: Entity) — The tuning constants in config/simulation_config.py.
- **Entity** (parent: root) — Anything the simulation can identify or persist.
- **Movement** (parent: Entity) — The shared planned_move behaviour: speed, stop distance, bounds clamping, and the wounded speed rule.

## Relations
- **tunes**: Configuration → Agent, Sector, Map, Parallelism, Visualization — A constant changes behaviour without a code change.

## Invariants that must hold
### INV-02 (critical)
A seeded run is deterministic across worker counts, backends, event shards, and the nearest-enemy accelerator.

Rationale: Parallelism must change who computes a proposal, never the proposal. Without this, a speed knob silently changes results.
Failure example: Drawing RNG during a sharded planning phase makes 1 worker and 8 workers produce different runs from the same seed.
Checked by: test:tests/test_parallel.py, test:tests/test_event_parallel.py, test:tests/test_accel.py, manual:seed-reproduction

### INV-08 (high)
Tuning lives in config/simulation_config.py; no magic combat, spawn, or movement constant is added elsewhere.

Rationale: One tuning file is the documented contract for users and for reproducible experiments.
Failure example: Hard-coding 0.5 speed in Agent.planned_move makes the behaviour impossible to discover or tune.
Checked by: gate:G4, manual:config-review

### INV-09 (high)
Map bounds are enforced while spawning, saving, and moving; no agent ends outside the map.

Rationale: A per-run map replaced the old fixed CHECK constraints, so the enforcement moved into code.
Failure example: Clamping only at spawn lets a champion or a long move escape the map later.
Checked by: test:tests/test_map_bounds.py, manual:bounds-review

### INV-10 (critical)
Existing tests are never deleted, skipped, or weakened to make a change pass; new tests are additive.

Rationale: A test suite that the implementer can edit is not a control; it is a suggestion.
Failure example: Changing an expected count or adding @skip turns a real regression into a green run.
Checked by: gate:G4, manual:review

### INV-13 (high)
Schema and persistence changes include an explicit migration or reset note; they are never smuggled into a behaviour change.

Rationale: Existing databases do not gain columns from CREATE TABLE IF NOT EXISTS, so an unannounced schema change breaks upgrades.
Failure example: Adding a column in a feature branch without a reset note leaves old databases crashing on load.
Checked by: gate:G4, manual:migration-review

## Modules in scope
- `src/agent.py` — concepts: Agent, Movement, Tick; tests: tests/test_movement.py, tests/test_event_parallel.py
- `src/human.py` — concepts: Human, Movement, Agent; tests: tests/test_movement.py
- `src/zombie.py` — concepts: Zombie, TurnedZombie, Movement, InfectionEvent; tests: tests/test_infection.py
- `src/sector_engine.py` — concepts: Sector, Tick, Round, Movement, Agent; tests: tests/test_movement.py, tests/test_event_parallel.py
- `config/simulation_config.py` — concepts: Configuration; tests: tests/test_map_bounds.py

## Tests to read first
- `tests/test_movement.py` (unit) — INV-09
- `tests/test_infection.py` (unit) — INV-05
- `tests/test_parallel.py` (unit) — INV-02, INV-03, INV-04
- `tests/test_event_parallel.py` (unit) — INV-02
- `tests/test_accel.py` (unit) — INV-02
- `tests/test_map_bounds.py` (unit) — INV-09

## Hard rules
- Do not edit existing tests; add new test files.
- Put every tuning value in `config/simulation_config.py`.
- Do not touch files outside the plan.
- Do not claim success without command output.
