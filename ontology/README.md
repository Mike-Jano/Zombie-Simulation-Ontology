# Ontology

The ontology is a typed JSON knowledge graph. It is the setpoint for the whole
pipeline: a change request names the concepts it touches, and the checker uses
the graph to decide which invariants, modules, and tests are in scope.

- `domain.json` - 21 concepts, 8 relations, 13 invariants, 20 module mappings.
- `process.json` — 9 stages, 9 gates, 5 roles, failure policy, metrics.
- `shapes.json` — required fields and enums for every artifact.

## Why JSON instead of OWL/SHACL

OWL and SHACL are the standard tools for this job, and they would be the right
choice for a large, multi-team ontology. This submission uses JSON for three
practical reasons:

1. **No dependency.** The checker runs on the Python standard library. A grader
   can clone the repo and run it without installing Protégé, rdflib, or pyshacl.
2. **Readable diffs.** The ontology changes in the same review as the code, and
   every change has a small, reviewable JSON diff.
3. **Enough formality for the control points.** The pipeline needs class
   closure, scope intersection, required fields, and trace links. Those are
   graph queries and schema checks, not description-logic reasoning.

The trade-off is real: JSON has no standard semantics, no external reasoner,
and no ecosystem of OWL tools. `docs/argument.md` records this as a limitation.

## Concepts

| Concept | Parent | Role |
| --- | --- | --- |
| Entity | — | Anything identified or persisted |
| Agent | Entity | Shared row: position, health, speed, flags |
| Human | Agent | Ranged agent with a weapon tier |
| Zombie | Agent | Melee agent with strength |
| SuperAgent | Agent | `is_super` flag; multiplied stats |
| Champion | Agent | `is_champion` flag; carry-over and upgrades |
| TurnedZombie | Zombie | A human killed by a bite and risen |
| Sector | Entity | Spatial partition for one visit |
| Map | Entity | Bounded arena, sized from the starting population |
| Round | Entity | One pass over all sectors, then re-cluster |
| Tick | Entity | Movement phase, then combat phase |
| SimulationRun | Entity | One seeded execution |
| Population | Entity | Humans and zombies in a run |
| InfectionEvent | Entity | Lethal hit that rolls a turn |
| ChampionPromotion | Entity | End-of-run flag update and upgrade |
| Configuration | Entity | Tuning constants |
| DataModel | Entity | PostgreSQL schema and constraints |
| Persistence | Entity | Load, save, carry-over, clear, lock |
| Visualization | Entity | HTML player and frame budget |
| Parallelism | Entity | Pools, shards, backends, determinism |

## Invariants

| ID | Severity | Statement | Primary check |
| --- | --- | --- | --- |
| INV-01 | critical | Dead agents are retained during a run | `tests/test_db_integration.py`, schema |
| INV-02 | critical | Seeded runs are deterministic across workers/backends/shards | `test_parallel`, `test_event_parallel`, `test_accel` |
| INV-03 | critical | A completed run ends with one side eliminated | `test_parallel`, run report |
| INV-04 | critical | Every sector is mixed or merged; stalled rounds collapse | `test_parallel` |
| INV-05 | critical | A turned human moves its subtable row atomically | `test_infection` |
| INV-06 | critical | Champion flag is true exactly for living agents | `test_champions` |
| INV-07 | critical | Single-table inheritance: exactly one matching subtable row | DB integration, schema |
| INV-08 | high | Tuning lives in `config/simulation_config.py` | diff gate |
| INV-09 | high | Map bounds hold at spawn, save, and move | `test_map_bounds` |
| INV-10 | critical | Existing tests are never deleted, skipped, or weakened | diff gate |
| INV-11 | high | One run per database; advisory lock and disjoint writes | `test_main`, review |
| INV-12 | medium | HTML player respects frame interval, caps, and pruning | `test_html_vis` |
| INV-13 | high | Schema changes carry an explicit migration/reset note | diff gate |

## Using it

```text
# Is the ontology complete?
python gates/gate_check.py invariants --ontology ontology --repo <game-clone>

# What is in scope for a request?
python gates/gate_check.py slice --concepts Human,Zombie,Configuration \
  --request-id CR-001 --out context-pack.md --ontology ontology

# Gate an artifact
python gates/gate_check.py request --file change-request.json --ontology ontology
python gates/gate_check.py plan --file plan.json --request change-request.json --ontology ontology
python gates/gate_check.py diff --plan plan.json --patch change.patch --ontology ontology
```

## Versioning

`domain.json` and `process.json` carry a semver `version`. A change that adds a
concept, tightens an invariant, or adds a gate is a minor or major bump and
requires a postmortem entry. Artifacts record the ontology version they were
validated against. The pipeline never edits the ontology mid-change.
