# T3 — the ambiguity stop (G1)

**Request as received:** "Make zombies stronger."

**Intake decision: stop. Do not guess.**

`make zombies stronger` has no measure. The ontology gives at least four
different knobs that all make a zombie hit harder or survive longer, and they
have different effects on balance, determinism, and the champion path:

| Option | Knob | Effect | Cost |
| --- | --- | --- | --- |
| A | `ZOMBIE_DAMAGE_PER_STRENGTH` | Every zombie, including champions and turned humans, deals more damage per point of strength. | Changes combat outcomes; needs a damage-range test. |
| B | `ZOMBIE_SPEED_RANGE` | Zombies close distance faster; also changes spawn statistics and seeded runs. | Changes movement and spawn, two concepts. |
| C | `ZOMBIE_HEALTH_RANGE` | Zombies survive longer; changes how many ticks a fight lasts. | Changes spawn and stop-condition timing. |
| D | `ZOMBIE_STRENGTH_RANGE` | Raises the strength stat itself; multiplies damage and interacts with the DB check constraint. | Schema-adjacent, highest blast radius. |

Picking one silently would be a guess, and two different guesses are not the
same change. Under the pipeline's rule (P1, step 8) the intake role asks one
question instead.

**Question to the requester:**

> Which knob should "stronger" mean, and by how much? Please give a number and
> a tolerance, for example: "zombie damage per strength ×1.5, speed and health
> unchanged, ±10% on the mean roll".

**Requester answer (recorded before any code was written):**

> Damage. Raise `ZOMBIE_DAMAGE_PER_STRENGTH` from `(5, 15)` to `(8, 22)`,
> which is 1.5× on the mean roll. Leave speed, health, strength, and every
> human stat unchanged. A test must show the mean roll is 1.5× ±10% at
> strengths 2–5. No schema change.

That answer is a measurable criterion, so the request now proceeds to G1.
