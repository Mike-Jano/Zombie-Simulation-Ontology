# Blind T1 bundle

## Task

> Add a wounded movement rule to the simulation: badly wounded agents should
> slow down. Make it configurable, make it work for both humans and zombies, and
> don't break existing behavior.

The naive arm receives only this text and a clone. The controlled arm's intake
role converts it into `changed-request.json` with measurable criteria.

## Implementer's claim

Adds two constants to config/simulation_config.py; adds max_health / wounded / speed_factor properties and scales travel in Agent.planned_move; adds two tests to the existing movement test file; no README change.

## Test result reported

```
Ran 204 tests in 5.707s
OK (skipped=13)
```

## Diff

```diff
﻿diff --git a/config/simulation_config.py b/config/simulation_config.py
index f610687..dc6d29b 100644
--- a/config/simulation_config.py
+++ b/config/simulation_config.py
@@ -157,6 +157,15 @@ HUMAN_HIT_BASE = 0.9                # point-blank accuracy
 HUMAN_HIT_FALLOFF = 0.045            # accuracy lost per unit per tier
 HUMAN_HIT_FLOOR = 0.05
 
+# --------------------------------------------------------------------------- #
+# Wounded movement
+# --------------------------------------------------------------------------- #
+# An agent whose health is below this fraction of its type's spawn-max health
+# is "wounded" and moves at this fraction of its usual speed. Applies to
+# humans and zombies alike; set the speed factor to 1.0 to disable the slowdown.
+WOUNDED_HEALTH_FRACTION = 0.3
+WOUNDED_SPEED_FACTOR = 0.4
+
 # --------------------------------------------------------------------------- #
 # Spawn stats
 # --------------------------------------------------------------------------- #
diff --git a/src/agent.py b/src/agent.py
index 5ac3df9..92ced61 100644
--- a/src/agent.py
+++ b/src/agent.py
@@ -5,6 +5,8 @@ from __future__ import annotations
 import math
 from dataclasses import dataclass, field
 
+from config import simulation_config as cfg
+
 Bounds = tuple[float, float, float, float]  # min_x, min_y, max_x, max_y
 
 
@@ -30,6 +32,26 @@ class Agent:
         if self.health == 0:
             self.is_alive = False
 
+    # ------------------------------------------------------------------ #
+    # Wound state
+    # ------------------------------------------------------------------ #
+    @property
+    def max_health(self) -> float:
+        """Largest health this agent type carries."""
+        return max(1.0, float(self.health))
+
+    @property
+    def wounded(self) -> bool:
+        """Health below the wound fraction of the agent's max health."""
+        if not self.is_alive:
+            return False
+        return self.health / self.max_health < cfg.WOUNDED_HEALTH_FRACTION
+
+    @property
+    def speed_factor(self) -> float:
+        """Speed multiplier in effect now; wounds reduce it."""
+        return cfg.WOUNDED_SPEED_FACTOR if self.wounded else 1.0
+
     # ------------------------------------------------------------------ #
     # Geometry
     # ------------------------------------------------------------------ #
@@ -54,7 +76,7 @@ class Agent:
         if distance <= stop_distance or distance == 0.0:
             return self.x_pos, self.y_pos, 0.0
 
-        travel = min(float(self.speed), distance - stop_distance)
+        travel = min(float(self.speed) * self.speed_factor, distance - stop_distance)
         if travel <= 0.0:
             return self.x_pos, self.y_pos, 0.0
 
diff --git a/src/human.py b/src/human.py
index 0f2a03e..ab411aa 100644
--- a/src/human.py
+++ b/src/human.py
@@ -5,6 +5,7 @@ from __future__ import annotations
 import random
 from dataclasses import dataclass
 
+from config import simulation_config as cfg
 from src.agent import Agent
 from utils import combat
 
@@ -22,6 +23,10 @@ class Human(Agent):
         super().__post_init__()
         self.weapon_tier = max(1, int(self.weapon_tier))
 
+    @property
+    def max_health(self) -> float:
+        return float(cfg.HUMAN_HEALTH_RANGE[1])
+
     @property
     def max_range(self) -> float:
         return combat.human_max_range(self.weapon_tier)
diff --git a/src/zombie.py b/src/zombie.py
index f898707..e4cc47d 100644
--- a/src/zombie.py
+++ b/src/zombie.py
@@ -23,6 +23,10 @@ class Zombie(Agent):
         """Fixed reach - zombies cannot attack from farther away."""
         return cfg.ZOMBIE_ATTACK_RANGE
 
+    @property
+    def max_health(self) -> float:
+        return float(cfg.ZOMBIE_HEALTH_RANGE[1])
+
     @property
     def hold_distance(self) -> float:
         """How close a zombie closes before it stops."""
diff --git a/tests/test_movement.py b/tests/test_movement.py
index d0b595f..d9ec479 100644
--- a/tests/test_movement.py
+++ b/tests/test_movement.py
@@ -136,5 +136,29 @@ class HumanStandoffTests(unittest.TestCase):
         self.assertTrue(events[0].startswith("H"), events)
 
 
+class WoundedMovementTests(unittest.TestCase):
+    def test_wounded_zombie_closes_slower_than_healthy(self):
+        # At the turn floor the zombie is below the wound threshold and moves
+        # at WOUNDED_SPEED_FACTOR of its speed; a healthy zombie is at full speed.
+        human = make_human(x=50.0)
+        wounded = make_zombie(0.0)
+        wounded.health = cfg.ZOMBIE_HEALTH_RANGE[0]
+        move(human, wounded)
+        healthy = make_zombie(0.0)
+        move(human, healthy)
+        self.assertAlmostEqual(wounded.x_pos, 3 * cfg.WOUNDED_SPEED_FACTOR, places=4)
+        self.assertAlmostEqual(healthy.x_pos, 3.0, places=4)
+
+    def test_wounded_human_moves_slower_than_healthy(self):
+        zombie = make_zombie(50.0)
+        wounded = make_human(x=0.0)
+        wounded.health = 30  # 30/150 < wound threshold
+        move(wounded, zombie)
+        healthy = make_human(x=0.0)
+        move(healthy, zombie)
+        self.assertAlmostEqual(wounded.x_pos, 10 * cfg.WOUNDED_SPEED_FACTOR, places=4)
+        self.assertAlmostEqual(healthy.x_pos, 10.0, places=4)
+
+
 if __name__ == "__main__":
     unittest.main()

```
