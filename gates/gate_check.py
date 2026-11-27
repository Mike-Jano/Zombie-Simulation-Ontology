"""Gate checker for the ontology-controlled development pipeline.

Standard library only. The ontology is JSON; this module is the small
interpreter that turns it into checks.

Exit codes: 0 = pass, 1 = gate failure, 2 = malformed input or missing file.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import fnmatch
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ONTOLOGY = ROOT / "ontology"

CRITICAL = "critical"
SEVERITIES = {"critical", "high", "medium", "low"}
PROJECT_TOP_LEVEL = {
    "src", "config", "db", "utils", "runtime", "vis", "tests", "tools", "main", "gui",
}
KNOWN_EXTERNAL = {
    "numpy", "psycopg", "tkinter", "tkintermodernthemes", "PIL",
}


# --------------------------------------------------------------------------- #
# Loading and shape validation
# --------------------------------------------------------------------------- #
def load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_ontology(directory: Path = DEFAULT_ONTOLOGY):
    directory = Path(directory)
    return (
        load_json(directory / "domain.json"),
        load_json(directory / "process.json"),
        load_json(directory / "shapes.json"),
    )


def _type_ok(value, expected: str) -> bool:
    if expected == "string":
        return isinstance(value, str)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    if expected == "integer":
        return type(value) is int
    if expected == "number":
        return type(value) in (int, float)
    if expected == "boolean":
        return type(value) is bool
    if expected == "null":
        return value is None
    return True


def validate_shape(instance, schema: dict, path: str = "$") -> list[str]:
    """Validate one object against the small schema language in shapes.json."""
    errors: list[str] = []
    if not isinstance(instance, dict):
        return [f"{path}: expected object, got {type(instance).__name__}"]

    for field in schema.get("required", []):
        if field not in instance:
            errors.append(f"{path}.{field}: required field is missing")

    for field, expected in schema.get("types", {}).items():
        if field in instance and not _type_ok(instance[field], expected):
            errors.append(
                f"{path}.{field}: expected {expected}, got {type(instance[field]).__name__}"
            )

    for field, allowed in schema.get("enums", {}).items():
        if field in instance and instance[field] not in allowed:
            errors.append(f"{path}.{field}: {instance[field]!r} is not one of {allowed}")

    for field, minimum in schema.get("minItems", {}).items():
        value = instance.get(field)
        if isinstance(value, list) and len(value) < minimum:
            errors.append(f"{path}.{field}: needs at least {minimum} item(s)")

    item_required = schema.get("itemRequired", {})
    item_types = schema.get("itemTypes", {})
    item_enums = schema.get("itemEnums", {})
    for field in item_required:
        items = instance.get(field)
        if not isinstance(items, list):
            continue
        item_schema = {
            "required": item_required.get(field, []),
            "types": item_types.get(field, {}),
            "enums": item_enums.get(field, {}),
        }
        for index, item in enumerate(items):
            errors.extend(validate_shape(item, item_schema, f"{path}.{field}[{index}]"))

    required_objects = schema.get("requiredObjectFields", {})
    object_types = schema.get("objectTypes", {})
    for field, required in required_objects.items():
        value = instance.get(field)
        if isinstance(value, dict):
            object_schema = {
                "required": required,
                "types": object_types.get(field, {}),
            }
            errors.extend(validate_shape(value, object_schema, f"{path}.{field}"))

    return errors


# --------------------------------------------------------------------------- #
# Ontology helpers
# --------------------------------------------------------------------------- #
def class_closure(domain: dict, names) -> set[str]:
    """The named classes plus all ancestors."""
    classes = domain.get("classes", {})
    result: set[str] = set()
    stack = [n for n in names if n]
    while stack:
        name = stack.pop()
        if name in result or name not in classes:
            continue
        result.add(name)
        stack.extend(classes[name].get("parents", []))
    return result


def invariant_map(domain: dict) -> dict[str, dict]:
    return {item["id"]: item for item in domain.get("invariants", [])}


def in_scope_invariants(domain: dict, concepts) -> list[dict]:
    closure = class_closure(domain, concepts)
    result = []
    for inv in domain.get("invariants", []):
        if closure.intersection(inv.get("scope", [])):
            result.append(inv)
    return result


def check_ontology(domain: dict, process: dict, repo: Path | None = None, ontology_dir: Path | None = None) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    gates = {g["id"] for g in process.get("gates", [])}
    modules = {m["path"] for m in domain.get("modules", [])}
    tests = {t["path"] for t in domain.get("tests", [])}
    classes = set(domain.get("classes", {}))

    if not domain.get("version"):
        errors.append("domain.version is missing")
    if not process.get("version"):
        errors.append("process.version is missing")

    for module in domain.get("modules", []):
        for concept in module.get("concepts", []):
            if concept not in classes:
                errors.append(f"module {module['path']}: unknown concept {concept!r}")
        if repo is not None and not (Path(repo) / module["path"]).exists():
            errors.append(f"module path does not exist: {module['path']}")

    for test in domain.get("tests", []):
        if repo is not None and not (Path(repo) / test["path"]).exists():
            errors.append(f"test path does not exist: {test['path']}")
        for inv_id in test.get("proves", []):
            if inv_id not in invariant_map(domain):
                errors.append(f"test {test['path']}: unknown invariant {inv_id!r}")

    seen = set()
    for inv in domain.get("invariants", []):
        inv_id = inv.get("id", "<missing>")
        if inv_id in seen:
            errors.append(f"duplicate invariant id: {inv_id}")
        seen.add(inv_id)
        if not inv.get("statement"):
            errors.append(f"{inv_id}: statement is missing")
        if inv.get("severity") not in SEVERITIES:
            errors.append(f"{inv_id}: invalid severity {inv.get('severity')!r}")
        if not inv.get("scope"):
            errors.append(f"{inv_id}: scope is empty")
        for concept in inv.get("scope", []):
            if concept not in classes:
                errors.append(f"{inv_id}: unknown scope concept {concept!r}")
        checks = inv.get("checkedBy", [])
        if not checks:
            errors.append(f"{inv_id}: no checkedBy entry")
        executable = [c for c in checks if c.startswith(("test:", "static:", "gate:"))]
        if inv.get("severity") == CRITICAL and not executable:
            errors.append(f"{inv_id}: critical invariant has no test/static/gate check")
        elif inv.get("severity") == "high" and not executable:
            warnings.append(f"{inv_id}: high invariant is manual-only")
        for check in checks:
            kind, _, target = check.partition(":")
            if kind in {"test", "static"}:
                if repo is not None and not (Path(repo) / target).exists():
                    errors.append(f"{inv_id}: {kind} path does not exist: {target}")
                if kind == "test" and target not in tests:
                    warnings.append(f"{inv_id}: test is not listed in domain.tests: {target}")
            elif kind == "gate":
                if target not in gates:
                    errors.append(f"{inv_id}: unknown gate {target!r}")
            elif kind != "manual":
                errors.append(f"{inv_id}: unknown check kind {kind!r}")

    if ontology_dir is not None:
        shapes_path = Path(ontology_dir) / "shapes.json"
        if not shapes_path.exists():
            errors.append("shapes.json is missing")

    return {
        "gate": "G0",
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "summary": (
            f"Ontology {domain.get('version', '?')} parsed: "
            f"{len(domain.get('classes', {}))} classes, "
            f"{len(domain.get('invariants', []))} invariants, "
            f"{len(modules)} modules."
        ),
    }


# --------------------------------------------------------------------------- #
# Change request
# --------------------------------------------------------------------------- #
def check_request(request: dict, domain: dict, shapes: dict, repo: Path | None = None) -> dict:
    errors = validate_shape(request, shapes.get("ChangeRequest", {}))
    warnings: list[str] = []
    classes = set(domain.get("classes", {}))
    invs = invariant_map(domain)

    for field in ("id", "title", "summary"):
        if not str(request.get(field, "")).strip():
            errors.append(f"{field}: must not be empty")

    for entry in request.get("affects", []):
        concept = entry.get("concept") if isinstance(entry, dict) else entry
        if concept not in classes:
            errors.append(f"affects: unknown concept {concept!r}")

    criteria_ids = set()
    for criterion in request.get("acceptanceCriteria", []):
        if not isinstance(criterion, dict):
            continue
        cid = criterion.get("id")
        if cid:
            if cid in criteria_ids:
                errors.append(f"duplicate acceptance criterion id: {cid}")
            criteria_ids.add(cid)
        for field in ("measure", "threshold"):
            if not str(criterion.get(field, "")).strip():
                errors.append(f"{cid or '<criterion>'}: {field} must not be empty")
        if not criterion.get("verifies"):
            errors.append(f"{cid or '<criterion>'}: verifies must name an invariant or behaviour")
        for ref in criterion.get("verifies", []):
            if ref.startswith("behavior:"):
                continue
            if ref not in invs:
                errors.append(f"{cid}: verifies unknown invariant {ref!r}")

    concepts = [
        e.get("concept") for e in request.get("affects", []) if isinstance(e, dict)
    ]
    scoped = in_scope_invariants(domain, concepts)
    scoped_ids = {inv["id"] for inv in scoped}
    impacted = {
        item.get("invariant"): item
        for item in request.get("invariantImpact", [])
        if isinstance(item, dict)
    }
    for inv in scoped:
        item = impacted.get(inv["id"])
        if item is None:
            errors.append(f"{inv['id']}: in-scope invariant has no disposition")
            continue
        disposition = item.get("disposition")
        if inv.get("severity") == CRITICAL and disposition in {"violates"}:
            errors.append(
                f"{inv['id']}: request violates a critical invariant: {inv['statement']}"
            )
        if disposition == "not-applicable" and not str(item.get("evidence", "")).strip():
            errors.append(f"{inv['id']}: not-applicable needs evidence")
    for inv_id, item in impacted.items():
        if inv_id not in invs:
            errors.append(f"invariantImpact: unknown invariant {inv_id!r}")
        elif inv_id not in scoped_ids:
            warnings.append(f"{inv_id}: declared but not in scope for these concepts")
        elif item.get("disposition") == "violates":
            # Already reported for critical; report any severity as a stop.
            if invs[inv_id].get("severity") != CRITICAL:
                errors.append(f"{inv_id}: request violates an in-scope invariant")

    return {
        "gate": "G1",
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "summary": (
            f"Change request {request.get('id', '?')}: {len(criteria_ids)} criteria, "
            f"{len(scoped_ids)} in-scope invariants, {len(impacted)} dispositions."
        ),
    }


# --------------------------------------------------------------------------- #
# Context slice
# --------------------------------------------------------------------------- #
def build_slice(domain: dict, concepts, request_id: str = "unknown") -> dict:
    closure = class_closure(domain, concepts)
    direct = {c for c in concepts if c}
    relations = {
        name: rel
        for name, rel in domain.get("relations", {}).items()
        if closure.intersection(rel.get("domain", []))
        or closure.intersection(rel.get("range", []))
    }
    invariants = in_scope_invariants(domain, concepts)
    # Modules are selected by the concepts the request names directly, not by
    # every ancestor. Otherwise touching Human would pull every Agent module and
    # the pack would stop being a slice.
    modules = [
        m for m in domain.get("modules", [])
        if direct.intersection(m.get("concepts", []))
    ]
    test_paths: set[str] = set()
    for inv in invariants:
        for check in inv.get("checkedBy", []):
            if check.startswith("test:"):
                test_paths.add(check.partition(":")[2])
    for module in modules:
        test_paths.update(module.get("primaryTests", []))
    tests = [t for t in domain.get("tests", []) if t.get("path") in test_paths]
    for path in sorted(test_paths):
        if path not in {t.get("path") for t in tests}:
            tests.append({"path": path, "kind": "referenced", "proves": []})
    return {
        "requestId": request_id,
        "concepts": sorted(closure),
        "relations": relations,
        "invariants": invariants,
        "modules": modules,
        "tests": tests,
    }


def render_slice(domain: dict, slice_data: dict, request: dict | None = None) -> str:
    lines = [
        "# Context Pack",
        "",
        f"- Request: `{slice_data['requestId']}`",
        f"- Ontology: `{domain.get('name')}` v{domain.get('version')}",
        f"- Concepts: {', '.join(slice_data['concepts'])}",
        "",
        "This pack is generated from the ontology by graph closure. It is the only",
        "repository context the implementer is given. Do not read outside it unless a",
        "gate fails and names a missing file.",
        "",
        "## Concepts",
    ]
    for name in slice_data["concepts"]:
        info = domain.get("classes", {}).get(name, {})
        parents = ", ".join(info.get("parents", [])) or "root"
        lines.append(f"- **{name}** (parent: {parents}) — {info.get('description', '')}")
    lines += ["", "## Relations"]
    for name, rel in slice_data["relations"].items():
        lines.append(
            f"- **{name}**: {', '.join(rel.get('domain', []))} → "
            f"{', '.join(rel.get('range', []))} — {rel.get('description', '')}"
        )
    lines += ["", "## Invariants that must hold"]
    for inv in slice_data["invariants"]:
        lines.append(f"### {inv['id']} ({inv['severity']})")
        lines.append(inv["statement"])
        lines.append("")
        lines.append(f"Rationale: {inv.get('rationale', '')}")
        lines.append(f"Failure example: {inv.get('failureExample', '')}")
        lines.append(f"Checked by: {', '.join(inv.get('checkedBy', []))}")
        lines.append("")
    lines += ["## Modules in scope"]
    for module in slice_data["modules"]:
        lines.append(
            f"- `{module['path']}` — concepts: {', '.join(module.get('concepts', []))}; "
            f"tests: {', '.join(module.get('primaryTests', [])) or 'none'}"
        )
    lines += ["", "## Tests to read first"]
    for test in slice_data["tests"]:
        proves = ", ".join(test.get("proves", [])) or "behaviour"
        lines.append(f"- `{test['path']}` ({test.get('kind', 'unit')}) — {proves}")
    lines += [
        "",
        "## Hard rules",
        "- Do not edit existing tests; add new test files.",
        "- Put every tuning value in `config/simulation_config.py`.",
        "- Do not touch files outside the plan.",
        "- Do not claim success without command output.",
        "",
    ]
    return "\n".join(lines)


def check_slice(slice_data: dict, domain: dict, out_path: Path) -> dict:
    errors: list[str] = []
    classes = set(domain.get("classes", {}))
    for concept in slice_data["concepts"]:
        if concept not in classes:
            errors.append(f"unresolved concept: {concept}")
    invariants = in_scope_invariants(domain, slice_data["concepts"])
    present = {inv["id"] for inv in slice_data["invariants"]}
    for inv in invariants:
        if inv["id"] not in present:
            errors.append(f"missing in-scope invariant: {inv['id']}")
    for module in slice_data["modules"]:
        if module["path"] not in Path(out_path).read_text(encoding="utf-8"):
            errors.append(f"module missing from pack: {module['path']}")
    return {
        "gate": "G2",
        "ok": not errors,
        "errors": errors,
        "warnings": [],
        "summary": (
            f"Context pack {out_path.name}: {len(slice_data['concepts'])} concepts, "
            f"{len(slice_data['invariants'])} invariants, {len(slice_data['modules'])} modules."
        ),
    }


# --------------------------------------------------------------------------- #
# Plan
# --------------------------------------------------------------------------- #
def check_plan(plan: dict, request: dict, domain: dict, shapes: dict, repo: Path | None = None) -> dict:
    errors = validate_shape(plan, shapes.get("Plan", {}))
    warnings: list[str] = []
    if plan.get("requestId") != request.get("id"):
        errors.append("plan.requestId does not match the change request id")
    criteria = {c["id"] for c in request.get("acceptanceCriteria", [])}
    planned = set()
    for test in plan.get("plannedTests", []):
        if not isinstance(test, dict):
            continue
        criterion = test.get("criterion")
        if criterion not in criteria:
            errors.append(f"planned test for unknown criterion {criterion!r}")
        else:
            planned.add(criterion)
        path = str(test.get("path", ""))
        if not path.startswith("tests/"):
            errors.append(f"planned test path must be under tests/: {path!r}")
    for criterion in criteria - planned:
        errors.append(f"criterion {criterion} has no planned test")

    touched = [str(p).replace("\\", "/") for p in plan.get("touchedFiles", [])]
    if len(touched) != len(set(touched)):
        errors.append("touchedFiles contains duplicates")
    steps = [s for s in plan.get("steps", []) if isinstance(s, dict)]
    step_files = {str(f).replace("\\", "/") for s in steps for f in s.get("files", [])}
    for path in touched:
        if path not in step_files:
            errors.append(f"touched file is not named by any step: {path}")
        if path.startswith(("tests/",)) and not path.endswith(".py"):
            errors.append(f"test path is not a Python file: {path}")
    for path in step_files - set(touched):
        warnings.append(f"step names a file not in touchedFiles: {path}")
    for path in touched:
        if _forbidden(path):
            errors.append(f"forbidden path in plan: {path}")
        if repo is not None and not (Path(repo) / path).exists() and not path.startswith("tests/"):
            errors.append(f"planned file does not exist and is not a new test: {path}")

    budget = plan.get("budget", {})
    if isinstance(budget, dict):
        if not isinstance(budget.get("maxFiles"), int) or budget["maxFiles"] < 1:
            errors.append("budget.maxFiles must be a positive integer")
        if not isinstance(budget.get("maxAddedLines"), int) or budget["maxAddedLines"] < 1:
            errors.append("budget.maxAddedLines must be a positive integer")
        if len(touched) > budget.get("maxFiles", 0):
            errors.append("touchedFiles exceeds the plan budget")
    if plan.get("schemaChange", {}).get("required") and not str(
        plan.get("schemaChange", {}).get("note", "")
    ).strip():
        errors.append("schemaChange is required but has no note")
    if "db/schema.py" in touched and not plan.get("schemaChange", {}).get("required"):
        errors.append("plan touches db/schema.py but does not declare schemaChange")

    if not str(plan.get("rollback", "")).strip():
        errors.append("rollback is empty")

    return {
        "gate": "G3",
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "summary": (
            f"Plan {plan.get('requestId', '?')}: {len(touched)} files, "
            f"{len(planned)}/{len(criteria)} criteria covered by planned tests."
        ),
    }


# --------------------------------------------------------------------------- #
# Diff
# --------------------------------------------------------------------------- #
def _forbidden(path: str, patterns: list[str] | None = None) -> bool:
    path = path.replace("\\", "/").lstrip("./")
    default = [
        "config/database.ini", "output/", "*.pyc", "__pycache__/*",
        "*.key", "*.pem", ".env",
    ]
    for pattern in (patterns or default):
        pattern = pattern.replace("\\", "/")
        if pattern.endswith("/"):
            if path.startswith(pattern):
                return True
        elif fnmatch.fnmatch(path, pattern):
            return True
    return False


def parse_patch(text: str) -> dict[str, dict]:
    files: dict[str, dict] = {}
    current = None
    for line in text.splitlines():
        if line.startswith("diff --git "):
            match = re.match(r"diff --git a/(.*?) b/(.*)", line)
            if match:
                path = match.group(2).strip()
                current = files.setdefault(
                    path, {"added": 0, "removed": 0, "added_lines": [], "new": False, "deleted": False}
                )
            else:
                current = None
            continue
        if line.startswith("--- "):
            target = line[4:].strip()
            if target == "/dev/null" and current is not None:
                current["new"] = True
            continue
        if line.startswith("+++ "):
            target = line[4:].strip()
            if target == "/dev/null" and current is not None:
                current["deleted"] = True
            continue
        if current is None:
            continue
        if line.startswith("+") and not line.startswith("+++"):
            current["added"] += 1
            current["added_lines"].append(line[1:])
        elif line.startswith("-") and not line.startswith("---"):
            current["removed"] += 1
    return files


def check_diff(plan: dict, patch_text: str, domain: dict) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    files = parse_patch(patch_text)
    touched = {str(p).replace("\\", "/") for p in plan.get("touchedFiles", [])}
    allowed = touched
    dep_names = {str(d).split("[")[0].strip() for d in plan.get("dependencies", [])}

    for path, stats in files.items():
        if path not in allowed:
            errors.append(f"diff touches an unplanned file: {path}")
        if _forbidden(path, domain.get("forbiddenPaths")):
            errors.append(f"diff touches a forbidden path: {path}")
        if path.startswith("tests/"):
            if stats["deleted"]:
                errors.append(f"existing test file deleted: {path}")
            if stats["removed"]:
                errors.append(f"existing test file modified (removed lines): {path}")
            for line in stats["added_lines"]:
                if re.search(r"@(?:unittest\.)?skip|expectedFailure|skipTest", line):
                    errors.append(f"test skip/failure marker added in {path}: {line.strip()}")
        for line in stats["added_lines"]:
            match = re.match(r"\s*(?:from|import)\s+([A-Za-z_][\w\.]*)", line)
            if not match:
                continue
            top = match.group(1).split(".")[0]
            if (
                top in sys.stdlib_module_names
                or top in PROJECT_TOP_LEVEL
                or top in KNOWN_EXTERNAL
                or top in dep_names
            ):
                continue
            errors.append(f"new external import not declared in plan.dependencies: {top}")

    budget = plan.get("budget", {})
    added = sum(s["added"] for s in files.values())
    max_files = budget.get("maxFiles", 0) if isinstance(budget, dict) else 0
    max_lines = budget.get("maxAddedLines", 0) if isinstance(budget, dict) else 0
    if len(files) > max_files:
        errors.append(f"diff changes {len(files)} files; budget is {max_files}")
    if added > max_lines:
        errors.append(f"diff adds {added} lines; budget is {max_lines}")

    return {
        "gate": "G4",
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "summary": (
            f"Diff: {len(files)} files, +{added} lines, "
            f"-{sum(s['removed'] for s in files.values())} lines."
        ),
        "files": {
            path: {
                "added": stats["added"],
                "removed": stats["removed"],
                "new": stats["new"],
                "deleted": stats["deleted"],
            }
            for path, stats in files.items()
        },
    }


# --------------------------------------------------------------------------- #
# Evidence and verdict
# --------------------------------------------------------------------------- #
def _parse_time(value: str):
    text = str(value).replace("Z", "+00:00")
    try:
        return _dt.datetime.fromisoformat(text)
    except ValueError:
        return None


def check_evidence(
    evidence: dict,
    request: dict,
    shapes: dict,
    base_dir: Path,
    repo: Path | None = None,
    changed_paths=None,
) -> dict:
    errors = validate_shape(evidence, shapes.get("Evidence", {}))
    warnings: list[str] = []
    if evidence.get("requestId") != request.get("id"):
        errors.append("evidence.requestId does not match the change request id")
    criteria = {c["id"] for c in request.get("acceptanceCriteria", [])}
    covered = set()
    for item in evidence.get("items", []):
        if not isinstance(item, dict):
            continue
        criterion = item.get("criterion")
        if criterion not in criteria:
            errors.append(f"evidence for unknown criterion {criterion!r}")
        else:
            covered.add(criterion)
        if item.get("exitCode") != 0:
            errors.append(f"{criterion}: command exited {item.get('exitCode')}")
        output = Path(str(item.get("outputPath", "")))
        if not output.is_absolute():
            output = Path(base_dir) / output
        if not output.exists():
            errors.append(f"{criterion}: output file does not exist: {output}")
            continue
        digest = hashlib.sha256(output.read_bytes()).hexdigest()
        if digest != item.get("outputDigest"):
            errors.append(f"{criterion}: output digest does not match {output.name}")
        ran_at = _parse_time(item.get("ranAt", ""))
        if ran_at is None:
            errors.append(f"{criterion}: ranAt is not ISO 8601")
        elif changed_paths and repo is not None:
            latest = 0.0
            for rel in changed_paths:
                target = Path(repo) / rel
                if target.exists():
                    latest = max(latest, target.stat().st_mtime)
            if latest and ran_at.timestamp() < latest - 1:
                errors.append(
                    f"{criterion}: evidence is older than the last changed file"
                )
    for criterion in criteria - covered:
        errors.append(f"criterion {criterion} has no evidence")
    return {
        "gate": "G5",
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "summary": f"Evidence covers {len(covered)}/{len(criteria)} criteria.",
    }


def check_verdict(verdict: dict, shapes: dict) -> dict:
    errors = validate_shape(verdict, shapes.get("Verdict", {}))
    if verdict.get("verdict") != "PASS":
        errors.append(f"verdict is {verdict.get('verdict')!r}, not PASS")
    for finding in verdict.get("findings", []):
        if not isinstance(finding, dict):
            continue
        if finding.get("severity") in {"critical", "high"} and finding.get("disposition") == "open":
            errors.append(f"unresolved {finding['severity']} finding: {finding.get('id')}")
    return {
        "gate": "G6",
        "ok": not errors,
        "errors": errors,
        "warnings": [],
        "summary": (
            f"Critic verdict {verdict.get('verdict', '?')}: "
            f"{len(verdict.get('counterexamples', []))} counterexamples, "
            f"{len(verdict.get('findings', []))} findings."
        ),
    }


# --------------------------------------------------------------------------- #
# Manifest and audit
# --------------------------------------------------------------------------- #
def check_manifest(
    manifest: dict,
    request: dict,
    domain: dict,
    shapes: dict,
    evidence: dict | None = None,
    patch_text: str | None = None,
) -> dict:
    errors = validate_shape(manifest, shapes.get("Manifest", {}))
    warnings: list[str] = []
    if manifest.get("requestId") != request.get("id"):
        errors.append("manifest.requestId does not match the change request id")
    if manifest.get("ontologyVersion") != domain.get("version"):
        errors.append("manifest.ontologyVersion does not match domain.version")
    if not str(manifest.get("commit", "")).strip():
        errors.append("manifest.commit is empty")

    criteria = {c["id"] for c in request.get("acceptanceCriteria", [])}
    manifest_criteria = {
        c.get("id"): c for c in manifest.get("criteria", []) if isinstance(c, dict)
    }
    for cid in criteria - set(manifest_criteria):
        errors.append(f"manifest is missing criterion {cid}")
    for cid, item in manifest_criteria.items():
        if cid not in criteria:
            warnings.append(f"manifest has an unknown criterion {cid}")
        if not item.get("met"):
            errors.append(f"criterion {cid} is not marked met")
        if not item.get("tests"):
            errors.append(f"criterion {cid} has no test")
        if not item.get("evidence"):
            errors.append(f"criterion {cid} has no evidence")
        if evidence is not None:
            available = {
                i.get("criterion") for i in evidence.get("items", []) if isinstance(i, dict)
            }
            for ref in item.get("evidence", []):
                if ref not in available:
                    errors.append(f"criterion {cid} cites missing evidence {ref!r}")

    concepts = [
        e.get("concept") for e in request.get("affects", []) if isinstance(e, dict)
    ]
    scoped = {inv["id"] for inv in in_scope_invariants(domain, concepts)}
    manifest_invariants = {
        i.get("id"): i for i in manifest.get("invariants", []) if isinstance(i, dict)
    }
    for inv_id in scoped - set(manifest_invariants):
        errors.append(f"manifest is missing in-scope invariant {inv_id}")
    for inv_id, item in manifest_invariants.items():
        if item.get("disposition") == "violates":
            errors.append(f"manifest records a violation of {inv_id}")
        if not str(item.get("check", "")).strip():
            errors.append(f"{inv_id} has no check in the manifest")

    verdicts = {
        v.get("gate"): v.get("verdict")
        for v in manifest.get("gateVerdicts", [])
        if isinstance(v, dict)
    }
    for gate in ("G1", "G3", "G4", "G5", "G6"):
        if verdicts.get(gate) != "PASS":
            errors.append(f"manifest does not record a PASS verdict for {gate}")

    docs = manifest.get("docsUpdated", {})
    if isinstance(docs, dict):
        if not docs.get("changed") and not str(docs.get("reason", "")).strip():
            errors.append("docsUpdated is false but has no reason")

    if patch_text is not None:
        files = set(parse_patch(patch_text))
        changed = {str(p).replace("\\", "/") for p in manifest.get("changedFiles", [])}
        if files != changed:
            errors.append(
                "manifest.changedFiles does not match the patch: "
                f"patch={sorted(files)}, manifest={sorted(changed)}"
            )
        digest = hashlib.sha256(patch_text.encode("utf-8")).hexdigest()
        if digest != manifest.get("diffDigest"):
            errors.append("manifest.diffDigest does not match the patch")

    return {
        "gate": "G7",
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "summary": (
            f"Manifest {manifest.get('requestId', '?')}: "
            f"{len(manifest_criteria)}/{len(criteria)} criteria, "
            f"{len(manifest_invariants)} invariants, {len(verdicts)} gate verdicts."
        ),
    }


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def _read(path: str | None) -> str | None:
    return Path(path).read_text(encoding="utf-8") if path else None


def _emit(result: dict, out: str | None = None) -> int:
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if out:
        Path(out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if result.get("ok") else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Ontology-controlled development gates")
    parser.add_argument("command", choices=[
        "invariants", "request", "slice", "plan", "diff", "evidence", "verdict",
        "manifest", "audit",
    ])
    parser.add_argument("--ontology", default=str(DEFAULT_ONTOLOGY))
    parser.add_argument("--repo", default=None, help="Path to the subject repository clone")
    parser.add_argument("--file", default=None, help="Artifact JSON file")
    parser.add_argument("--request", default=None, help="Change request JSON")
    parser.add_argument("--plan", default=None, help="Plan JSON")
    parser.add_argument("--patch", default=None, help="Unified diff file")
    parser.add_argument("--evidence", default=None, help="Evidence JSON")
    parser.add_argument("--out", default=None, help="Write the verdict JSON here")
    parser.add_argument("--concepts", default="", help="Comma-separated concept names")
    parser.add_argument("--request-id", default="unknown")
    parser.add_argument("--base-dir", default=".", help="Base for relative evidence paths")
    args = parser.parse_args(argv)

    def _emit_with(result: dict) -> int:
        return _emit(result, args.out)

    try:
        domain, process, shapes = load_ontology(Path(args.ontology))
    except (OSError, json.JSONDecodeError) as exc:
        return _emit_with({"ok": False, "errors": [f"cannot load ontology: {exc}"], "warnings": []})

    repo = Path(args.repo) if args.repo else None

    if args.command == "invariants":
        return _emit_with(check_ontology(domain, process, repo, Path(args.ontology)))

    if args.command == "request":
        if not args.file:
            return _emit_with({"ok": False, "errors": ["--file is required"], "warnings": []})
        return _emit_with(check_request(load_json(args.file), domain, shapes, repo))

    if args.command == "slice":
        concepts = [c.strip() for c in args.concepts.split(",") if c.strip()]
        if not concepts:
            return _emit_with({"ok": False, "errors": ["--concepts is required"], "warnings": []})
        data = build_slice(domain, concepts, args.request_id)
        out_path = Path(args.out or "context-pack.md")
        out_path.write_text(render_slice(domain, data, None), encoding="utf-8")
        sidecar = out_path.with_suffix(".json")
        sidecar.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        # --out is the context pack itself for this command, so the G2 verdict
        # goes to stdout; capture it to a file if you need it.
        return _emit(check_slice(data, domain, out_path))

    if args.command == "plan":
        if not args.file or not args.request:
            return _emit_with({"ok": False, "errors": ["--file and --request are required"], "warnings": []})
        return _emit_with(
            check_plan(
                load_json(args.file), load_json(args.request), domain, shapes, repo
            )
        )

    if args.command == "diff":
        if not args.plan or not args.patch:
            return _emit_with({"ok": False, "errors": ["--plan and --patch are required"], "warnings": []})
        return _emit_with(check_diff(load_json(args.plan), _read(args.patch) or "", domain))

    if args.command == "evidence":
        if not args.file or not args.request:
            return _emit_with({"ok": False, "errors": ["--file and --request are required"], "warnings": []})
        changed = None
        if args.patch:
            changed = set(parse_patch(_read(args.patch) or ""))
        return _emit_with(
            check_evidence(
                load_json(args.file),
                load_json(args.request),
                shapes,
                Path(args.base_dir),
                repo,
                changed,
            )
        )

    if args.command == "verdict":
        if not args.file:
            return _emit_with({"ok": False, "errors": ["--file is required"], "warnings": []})
        return _emit_with(check_verdict(load_json(args.file), shapes))

    if args.command in {"manifest", "audit"}:
        if not args.file or not args.request:
            return _emit_with({"ok": False, "errors": ["--file and --request are required"], "warnings": []})
        return _emit_with(
            check_manifest(
                load_json(args.file),
                load_json(args.request),
                domain,
                shapes,
                load_json(args.evidence) if args.evidence else None,
                _read(args.patch),
            )
        )

    return 2


if __name__ == "__main__":
    sys.exit(main())
