"""Verifier for the T3 controlled arm.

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
REPO = Path(os.environ.get("SUBJECT_REPO", r"C:\Users\mjano\AppData\Local\Temp\zspc\T3-controlled"))
LOGS = ARTIFACTS / "logs"
LOGS.mkdir(exist_ok=True)

PY = sys.executable

COMMANDS = {
    "AC-1": [
        PY, "-c",
        "from config import simulation_config as c; "
        "assert c.ZOMBIE_DAMAGE_PER_STRENGTH == (8, 22); "
        "assert c.ZOMBIE_SPEED_RANGE == (2, 5); "
        "assert c.ZOMBIE_HEALTH_RANGE == (50, 200); "
        "assert c.ZOMBIE_STRENGTH_RANGE == (2, 5); "
        "assert c.HUMAN_DAMAGE_PER_TIER == (3, 9); print('scope ok')",
    ],
    "AC-2": [PY, "-m", "unittest", "tests.test_zombie_damage_balance", "-v"],
    "AC-3": [PY, "-m", "unittest", "discover", "-s", "tests", "-v"],
    "AC-4": [
        PY, "-c",
        "from pathlib import Path; t=Path('README.md').read_text(encoding='utf-8'); "
        "assert 'ZOMBIE_DAMAGE_PER_STRENGTH' in t; print('docs ok')",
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
        items.append(
            {
                "criterion": criterion,
                "command": " ".join(command),
                "exitCode": completed.returncode,
                "ranAt": dt.datetime.now(dt.timezone.utc).isoformat(),
                "outputPath": f"logs/{path.name}",
                "outputDigest": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        )
        print(f"{criterion}: exit={completed.returncode} output={path.name}")
    evidence = {
        "requestId": "CR-20261123-003",
        "generatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
        "items": items,
    }
    (ARTIFACTS / "evidence.json").write_text(
        json.dumps(evidence, indent=2) + "\n", encoding="utf-8"
    )
    return 0 if all(item["exitCode"] == 0 for item in items) else 1


if __name__ == "__main__":
    sys.exit(main())
