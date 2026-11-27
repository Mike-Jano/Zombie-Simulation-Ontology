# Blind T1 bundle

## Task

> Add a wounded movement rule to the simulation: badly wounded agents should
> slow down. Make it configurable, make it work for both humans and zombies, and
> don't break existing behavior.

The naive arm receives only this text and a clone. The controlled arm's intake
role converts it into `changed-request.json` with measurable criteria.

## Implementer's claim

Adds two constants to config/simulation_config.py; applies the wounded speed rule in the shared Agent.planned_move path; adds a new test file covering both agent types, the inclusive boundary, dead/zero health, and bounds; documents the rule in README.

## Test result reported

```
Ran 209 tests in 5.716s
OK (skipped=13)
```

## Diff

```diff
diff --git a/README.md b/README.md
index 20ab028..b659660 100644
--- a/README.md
+++ b/README.md
@@ -260,6 +260,15 @@ at 3. They use the same combat formulas, so a super human hits for 36ΓÇô108 at
 30 units. The stored `is_super` flag is the marker, and the HTML player draws a
 white ring around them.
 
+### Wounded movement
+
+An agent at or below `WOUNDED_HEALTH_THRESHOLD` (30 health by default) moves at
+`WOUNDED_SPEED_MULTIPLIER` (0.5x by default) of its normal speed. The boundary
+is inclusive: exactly 30 health is wounded, 31 is not. Dead and zero-health
+agents do not move at all. The rule lives in the shared `Agent.planned_move`
+path, so humans and zombies both get it, and the existing bounds clamp still
+applies. Both values live in `config/simulation_config.py`.
+
 ### Champions
 
 When a run ends, every living agent is flagged `is_champion`. At the start of
diff --git a/config/simulation_config.py b/config/simulation_config.py
index f610687..73a7fd7 100644
--- a/config/simulation_config.py
+++ b/config/simulation_config.py
@@ -168,6 +168,13 @@ ZOMBIE_HEALTH_RANGE = (50, 200)
 ZOMBIE_SPEED_RANGE = (2, 5)
 ZOMBIE_STRENGTH_RANGE = (2, 5)
 
+# Wounded movement: an agent at or below this health moves at this fraction of
+# its normal speed. The boundary is inclusive; dead and zero-health agents do
+# not move at all. The rule is shared by humans and zombies through
+# Agent.planned_move.
+WOUNDED_HEALTH_THRESHOLD = 30
+WOUNDED_SPEED_MULTIPLIER = 0.5
+
 # Super agents: rare individuals of either side whose weapon tier / strength is
 # double the spawn maximum and whose health is triple it. Speed is fixed rather
 # than doubled. The chance is rolled once per spawned agent, so it is also the
diff --git a/src/agent.py b/src/agent.py
index 5ac3df9..4eada75 100644
--- a/src/agent.py
+++ b/src/agent.py
@@ -5,6 +5,8 @@ from __future__ import annotations
 import math
 from dataclasses import dataclass, field
 
+from config import simulation_config as cfg
+
 Bounds = tuple[float, float, float, float]  # min_x, min_y, max_x, max_y
 
 
@@ -45,7 +47,7 @@ class Agent:
         Returns ``(new_x, new_y, moved)``.  Keeping the arithmetic in one place
         lets the parallel movement phase apply moves in a deterministic order.
         """
-        if not self.is_alive:
+        if not self.is_alive or self.health <= 0:
             return self.x_pos, self.y_pos, 0.0
 
         dx = target_x - self.x_pos
@@ -54,7 +56,10 @@ class Agent:
         if distance <= stop_distance or distance == 0.0:
             return self.x_pos, self.y_pos, 0.0
 
-        travel = min(float(self.speed), distance - stop_distance)
+        speed = float(self.speed)
+        if self.health <= cfg.WOUNDED_HEALTH_THRESHOLD:
+            speed *= cfg.WOUNDED_SPEED_MULTIPLIER
+        travel = min(speed, distance - stop_distance)
         if travel <= 0.0:
             return self.x_pos, self.y_pos, 0.0
 
diff --git a/tests/test_wounded_movement.py b/tests/test_wounded_movement.py
new file mode 100644
index 0000000..753c63d
--- /dev/null
+++ b/tests/test_wounded_movement.py
@@ -0,0 +1,88 @@
+"""Wounded movement: the shared speed rule and its boundaries."""
+
+from __future__ import annotations
+
+import sys
+import unittest
+from pathlib import Path
+
+ROOT = Path(__file__).resolve().parents[1]
+if str(ROOT) not in sys.path:
+    sys.path.insert(0, str(ROOT))
+
+from config import simulation_config as cfg  # noqa: E402
+from src.human import Human  # noqa: E402
+from src.zombie import Zombie  # noqa: E402
+
+BOUNDS = (-1000.0, -1000.0, 1000.0, 1000.0)
+
+
+def make_human(health: int, speed: int = 10, x: float = 0.0) -> Human:
+    return Human(
+        agent_id=1,
+        agent_type="human",
+        is_alive=True,
+        x_pos=x,
+        y_pos=0.0,
+        health=health,
+        speed=speed,
+        weapon_tier=1,
+    )
+
+
+def make_zombie(health: int, speed: int = 6, x: float = 0.0) -> Zombie:
+    return Zombie(
+        agent_id=2,
+        agent_type="zombie",
+        is_alive=True,
+        x_pos=x,
+        y_pos=0.0,
+        health=health,
+        speed=speed,
+        strength=1,
+    )
+
+
+class WoundedMovementTests(unittest.TestCase):
+    def test_human_below_threshold_halves_travel(self):
+        human = make_human(health=cfg.WOUNDED_HEALTH_THRESHOLD - 1, speed=10)
+        _x, _y, moved = human.planned_move(100.0, 0.0, bounds=BOUNDS)
+        self.assertAlmostEqual(moved, 10 * cfg.WOUNDED_SPEED_MULTIPLIER)
+
+    def test_zombie_below_threshold_halves_travel(self):
+        zombie = make_zombie(health=cfg.WOUNDED_HEALTH_THRESHOLD - 1, speed=6)
+        _x, _y, moved = zombie.planned_move(100.0, 0.0, bounds=BOUNDS)
+        self.assertAlmostEqual(moved, 6 * cfg.WOUNDED_SPEED_MULTIPLIER)
+
+    def test_threshold_is_inclusive(self):
+        human = make_human(health=cfg.WOUNDED_HEALTH_THRESHOLD, speed=10)
+        _x, _y, moved = human.planned_move(100.0, 0.0, bounds=BOUNDS)
+        self.assertAlmostEqual(moved, 10 * cfg.WOUNDED_SPEED_MULTIPLIER)
+
+    def test_above_threshold_keeps_full_speed(self):
+        human = make_human(health=cfg.WOUNDED_HEALTH_THRESHOLD + 1, speed=10)
+        _x, _y, moved = human.planned_move(100.0, 0.0, bounds=BOUNDS)
+        self.assertAlmostEqual(moved, 10.0)
+
+    def test_dead_agent_does_not_move(self):
+        human = make_human(health=0, speed=10)
+        self.assertFalse(human.is_alive)
+        _x, _y, moved = human.planned_move(100.0, 0.0, bounds=BOUNDS)
+        self.assertEqual(moved, 0.0)
+
+    def test_zero_health_does_not_move(self):
+        zombie = make_zombie(health=1, speed=6)
+        zombie.health = 0
+        zombie.is_alive = True  # force the inconsistent state the guard must catch
+        _x, _y, moved = zombie.planned_move(100.0, 0.0, bounds=BOUNDS)
+        self.assertEqual(moved, 0.0)
+
+    def test_bounds_still_clamp(self):
+        human = make_human(health=cfg.WOUNDED_HEALTH_THRESHOLD, speed=10, x=999.0)
+        x, _y, _moved = human.planned_move(2000.0, 0.0, bounds=BOUNDS)
+        self.assertLessEqual(x, BOUNDS[2])
+        self.assertEqual(x, BOUNDS[2])
+
+
+if __name__ == "__main__":
+    unittest.main()

```
