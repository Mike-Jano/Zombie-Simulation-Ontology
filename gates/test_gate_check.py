"""Self-checks for the gate checker. Standard library only."""

from __future__ import annotations

import datetime as dt
import contextlib
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import gate_check as gc

ONTOLOGY = Path(__file__).resolve().parents[1] / "ontology"


def request_payload(disposition="preserves", invariant="INV-08"):
    impacts = [
        {
            "invariant": invariant,
            "disposition": disposition,
            "evidence": "the test suite",
        },
        {
            "invariant": "INV-13",
            "disposition": "preserves",
            "evidence": "no schema change",
        },
    ]
    return {
        "id": "CR-TEST",
        "title": "Test change",
        "type": "config",
        "summary": "A small configuration change.",
        "affects": [{"concept": "Configuration"}],
        "acceptanceCriteria": [
            {
                "id": "AC-1",
                "measure": "unit test",
                "threshold": "passes",
                "verifies": ["INV-08"],
            }
        ],
        "outOfScope": [{"item": "unrelated modules"}],
        "invariantImpact": impacts,
        "risk": "low",
    }


def plan_payload():
    return {
        "requestId": "CR-TEST",
        "summary": "Touch one agent file and add one test.",
        "steps": [
            {
                "id": "S1",
                "description": "Change the config and add a test.",
                "files": ["config/simulation_config.py", "tests/test_new.py"],
                "criteria": ["AC-1"],
            }
        ],
        "touchedFiles": ["config/simulation_config.py", "tests/test_new.py"],
        "plannedTests": [
            {"criterion": "AC-1", "path": "tests/test_new.py", "proves": ["INV-08"]}
        ],
        "rollback": "Revert the patch.",
        "budget": {"maxFiles": 4, "maxAddedLines": 80},
        "dependencies": [],
        "schemaChange": {"required": False, "note": "none"},
    }


def patch_text():
    return (
        "diff --git a/config/simulation_config.py b/config/simulation_config.py\n"
        "--- a/config/simulation_config.py\n"
        "+++ b/config/simulation_config.py\n"
        "@@ -1,1 +1,2 @@\n"
        " old\n"
        "+WOUNDED_SPEED_MULTIPLIER = 0.5\n"
        "diff --git a/tests/test_new.py b/tests/test_new.py\n"
        "--- /dev/null\n"
        "+++ b/tests/test_new.py\n"
        "@@ -0,0 +1,2 @@\n"
        "+def test_new():\n"
        "+    assert True\n"
    )


def manifest_payload(patch):
    digest = hashlib.sha256(patch.encode("utf-8")).hexdigest()
    return {
        "requestId": "CR-TEST",
        "ontologyVersion": "1.0.0",
        "baselineCommit": "abc123",
        "diffDigest": digest,
        "changedFiles": ["config/simulation_config.py", "tests/test_new.py"],
        "criteria": [
            {
                "id": "AC-1",
                "evidence": ["AC-1"],
                "tests": ["tests/test_new.py"],
                "met": True,
            }
        ],
        "invariants": [
            {"id": "INV-08", "disposition": "preserves", "check": "tests/test_new.py"},
            {"id": "INV-13", "disposition": "preserves", "check": "gate:G4"},
        ],
        "gateVerdicts": [
            {"gate": "G1", "verdict": "PASS"},
            {"gate": "G3", "verdict": "PASS"},
            {"gate": "G4", "verdict": "PASS"},
            {"gate": "G5", "verdict": "PASS"},
            {"gate": "G6", "verdict": "PASS"},
        ],
        "docsUpdated": {"changed": True, "reason": "README updated"},
        "commit": "WORKTREE",
        "notes": "test fixture",
    }


class GateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ontology = Path(__file__).resolve().parent.parent / "ontology"
        cls.domain, cls.process, cls.shapes = gc.load_ontology(cls.ontology)

    def test_ontology_is_complete(self):
        result = gc.check_ontology(self.domain, self.process, None, self.ontology)
        self.assertTrue(result["ok"], result["errors"])

    def test_request_accepts_valid(self):
        result = gc.check_request(request_payload(), self.domain, self.shapes)
        self.assertTrue(result["ok"], result["errors"])

    def test_request_blocks_critical_violation(self):
        data = request_payload(disposition="violates")
        result = gc.check_request(data, self.domain, self.shapes)
        self.assertFalse(result["ok"])
        self.assertTrue(any("INV-08" in e for e in result["errors"]))

    def test_request_requires_measure(self):
        data = request_payload()
        del data["acceptanceCriteria"][0]["measure"]
        result = gc.check_request(data, self.domain, self.shapes)
        self.assertFalse(result["ok"])

    def test_slice_includes_invariant_and_module(self):
        data = gc.build_slice(self.domain, ["Human"], "CR-TEST")
        self.assertIn("INV-08", {inv["id"] for inv in data["invariants"]})
        self.assertIn("src/human.py", {m["path"] for m in data["modules"]})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "context-pack.md"
            out.write_text(gc.render_slice(self.domain, data, None), encoding="utf-8")
            result = gc.check_slice(data, self.domain, out)
        self.assertTrue(result["ok"], result["errors"])

    def test_plan_accepts_valid(self):
        result = gc.check_plan(plan_payload(), request_payload(), self.domain, self.shapes)
        self.assertTrue(result["ok"], result["errors"])

    def test_plan_requires_test_per_criterion(self):
        plan = plan_payload()
        plan["plannedTests"] = []
        result = gc.check_plan(plan, request_payload(), self.domain, self.shapes)
        self.assertFalse(result["ok"])

    def test_diff_accepts_planned_patch(self):
        result = gc.check_diff(plan_payload(), patch_text(), self.domain)
        self.assertTrue(result["ok"], result["errors"])

    def test_diff_blocks_unplanned_file(self):
        bad = patch_text() + (
            "diff --git a/main.py b/main.py\n"
            "--- a/main.py\n"
            "+++ b/main.py\n"
            "@@ -1,1 +1,1 @@\n"
            "-old\n"
            "+new\n"
        )
        result = gc.check_diff(plan_payload(), bad, self.domain)
        self.assertFalse(result["ok"])
        self.assertTrue(any("unplanned" in e for e in result["errors"]))

    def test_diff_blocks_existing_test_edit(self):
        bad = patch_text() + (
            "diff --git a/tests/test_movement.py b/tests/test_movement.py\n"
            "--- a/tests/test_movement.py\n"
            "+++ b/tests/test_movement.py\n"
            "@@ -1,1 +1,1 @@\n"
            "-self.assertEqual(1, 1)\n"
            "+self.assertEqual(1, 2)\n"
        )
        result = gc.check_diff(plan_payload(), bad, self.domain)
        self.assertFalse(result["ok"])
        self.assertTrue(any("existing test file" in e for e in result["errors"]))

    def test_diff_blocks_undeclared_import(self):
        bad = patch_text().replace(
            "+WOUNDED_SPEED_MULTIPLIER = 0.5\n", "+import requests\n"
        )
        result = gc.check_diff(plan_payload(), bad, self.domain)
        self.assertFalse(result["ok"])
        self.assertTrue(any("external import" in e for e in result["errors"]))

    def test_evidence_digest_and_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "tests.txt"
            out.write_text("OK\n", encoding="utf-8")
            digest = hashlib.sha256(out.read_bytes()).hexdigest()
            evidence = {
                "requestId": "CR-TEST",
                "generatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
                "items": [
                    {
                        "criterion": "AC-1",
                        "command": "python -m unittest",
                        "exitCode": 0,
                        "ranAt": dt.datetime.now(dt.timezone.utc).isoformat(),
                        "outputPath": "tests.txt",
                        "outputDigest": digest,
                    }
                ],
            }
            result = gc.check_evidence(
                evidence, request_payload(), self.shapes, Path(tmp)
            )
        self.assertTrue(result["ok"], result["errors"])

    def test_manifest_accepts_complete(self):
        patch = patch_text()
        result = gc.check_manifest(
            manifest_payload(patch), request_payload(), self.domain, self.shapes,
            patch_text=patch,
        )
        self.assertTrue(result["ok"], result["errors"])

    def test_manifest_rejects_missing_criterion(self):
        patch = patch_text()
        data = manifest_payload(patch)
        data["criteria"] = []
        result = gc.check_manifest(data, request_payload(), self.domain, self.shapes, patch_text=patch)
        self.assertFalse(result["ok"])

    def test_cli_out_writes_verdict_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            request_file = Path(tmp) / "request.json"
            request_file.write_text(json.dumps(request_payload()), encoding="utf-8")
            out_file = Path(tmp) / "g1.json"
            with contextlib.redirect_stdout(io.StringIO()):
                code = gc.main([
                    "request", "--file", str(request_file),
                    "--ontology", str(ONTOLOGY), "--out", str(out_file),
                ])
            self.assertEqual(code, 0)
            verdict = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(verdict["gate"], "G1")


if __name__ == "__main__":
    unittest.main()
