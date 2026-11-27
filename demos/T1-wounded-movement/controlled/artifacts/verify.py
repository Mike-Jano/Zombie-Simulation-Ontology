"""Verifier for the T1 controlled arm.

Runs the acceptance commands, writes their output, and emits evidence.json.
No source or test file is edited.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ARTIFACTS = Path(__file__).resolve().parent
REPO = Path(os.environ.get("SUBJECT_REPO", r"C:\Users\mjano\AppData\Local\Temp\zspc\T1-controlled"))
LOGS = ARTIFACTS / "logs"
LOGS.mkdir(exist_ok=True)

PY = sys.executable

COMMANDS = {
    "AC-1": [
        PY, "-c",
        "from config import simulation_config as c; "
        "assert c.WOUNDED_HEALTH_THRESHOLD == 30; "
        "assert c.WOUNDED_SPEED_MULTIPLIER == 0.5; print('config ok')",
    ],
    "AC-2": [
        PY, "-m", "unittest",
        "tests.test_wounded_movement.WoundedMovementTests.test_human_below_threshold_halves_travel",
        "tests.test_wounded_movement.WoundedMovementTests.test_zombie_below_threshold_halves_travel",
        "-v",
    ],
    "AC-3": [
        PY, "-m", "unittest",
        "tests.test_wounded_movement.WoundedMovementTests.test_threshold_is_inclusive",
        "tests.test_wounded_movement.WoundedMovementTests.test_above_threshold_keeps_full_speed",
        "-v",
    ],
    "AC-4": [
        PY, "-m", "unittest",
        "tests.test_wounded_movement.WoundedMovementTests.test_dead_agent_does_not_move",
        "tests.test_wounded_movement.WoundedMovementTests.test_zero_health_does_not_move",
        "tests.test_wounded_movement.WoundedMovementTests.test_bounds_still_clamp",
        "-v",
    ],
    "AC-5": [PY, "-m", "unittest", "discover", "-s", "tests", "-v"],
    "AC-6": [
        PY, "-c",
        "from pathlib import Path; t=Path('README.md').read_text(encoding='utf-8'); "
        "assert 'WOUNDED_HEALTH_THRESHOLD' in t; "
        "assert 'WOUNDED_SPEED_MULTIPLIER' in t; print('docs ok')",
    ],
}


def main() -> int:
    items = []
    for criterion, command in COMMANDS.items():
        completed = subprocess.run(
            command, cwd=REPO, capture_output=True, text=True, timeout=180
        )
        output = (completed.stdout or "") + (completed.stderr or "")
        path = LOGS / f"{criterion.lower()}.txt"
        path.write_text(output, encoding="utf-8")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        items.append(
            {
                "criterion": criterion,
                "command": " ".join(command),
                "exitCode": completed.returncode,
                "ranAt": dt.datetime.now(dt.timezone.utc).isoformat(),
                "outputPath": f"logs/{path.name}",
                "outputDigest": digest,
            }
        )
        print(f"{criterion}: exit={completed.returncode} output={path.name}")
    evidence = {
        "requestId": "CR-20261123-001",
        "generatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
        "items": items,
    }
    (ARTIFACTS / "evidence.json").write_text(
        json.dumps(evidence, indent=2) + "\n", encoding="utf-8"
    )
    return 0 if all(item["exitCode"] == 0 for item in items) else 1


if __name__ == "__main__":
    sys.exit(main())
