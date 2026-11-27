# Context Pack

- Request: `CR-20261123-003`
- Ontology: `Zombie Simulation Domain Ontology` v1.0.0
- Concepts: Agent, Configuration, Entity, Zombie

This pack is generated from the ontology by graph closure. It is the only
repository context the implementer is given. Do not read outside it unless a
gate fails and names a missing file.

## Concepts
- **Agent** (parent: Entity) — One row of the agents table: shared identity, position, health, speed, and the super/champion flags.
- **Configuration** (parent: Entity) — The tuning constants in config/simulation_config.py.
- **Entity** (parent: root) — Anything the simulation can identify or persist.
- **Zombie** (parent: Agent) — A melee agent with a strength stat. Closes to biting range.

## Relations
- **contains**: Sector, Population, Map → Agent — A sector, population, or map holds agents.
- **targets**: Agent → Agent — The nearest enemy chosen for movement or combat.
- **attacks**: Agent → Agent — A damage proposal resolved against the start-of-tick snapshot.
- **tunes**: Configuration → Agent, Sector, Map, Parallelism, Visualization — A constant changes behaviour without a code change.
- **persists**: Persistence → Agent, DataModel, Champion — Rows and flags survive the process boundary.
- **visualizes**: Visualization → SimulationRun, Sector, Agent — Frames rendered for replay.

## Invariants that must hold
### INV-01 (critical)
Dead agents are retained for the duration of a run; is_alive becomes false but the row is never deleted mid-run.

Rationale: The database is the run history. Deleting dead rows destroys the record used for reports, debugging, and champion promotion.
Failure example: A round-end DELETE FROM agents WHERE NOT is_alive makes the final counts wrong and removes evidence of the fight.
Checked by: test:tests/test_db_integration.py, static:db/schema.py, manual:database-history-review

### INV-07 (critical)
Single-table inheritance holds: every agent has exactly one matching humans or zombies row, and the type agrees across the three tables.

Rationale: The composite foreign key is what makes the supertable and subtable unable to disagree.
Failure example: Adding a nullable type column or a second subtable row breaks hydration and combat stat lookup.
Checked by: test:tests/test_db_integration.py, static:db/schema.py, manual:schema-review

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
- `src/zombie.py` — concepts: Zombie, TurnedZombie, Movement, InfectionEvent; tests: tests/test_infection.py
- `config/simulation_config.py` — concepts: Configuration; tests: tests/test_map_bounds.py

## Tests to read first
- `tests/test_infection.py` (unit) — INV-05
- `tests/test_map_bounds.py` (unit) — INV-09
- `tests/test_db_integration.py` (db) — INV-01, INV-05, INV-07

## Hard rules
- Do not edit existing tests; add new test files.
- Put every tuning value in `config/simulation_config.py`.
- Do not touch files outside the plan.
- Do not claim success without command output.
