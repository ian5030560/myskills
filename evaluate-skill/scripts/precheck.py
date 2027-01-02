"""Mechanical pre-check engine for evaluate-skill (stdlib only)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from eval_schema import (
    load_and_validate_evals,
    make_case_slug,
    resolve_output_target,
    run_utf8_command,
)


def _normalize_rel(path_str: str) -> str:
    return path_str.replace("\\", "/").lstrip("./")


def _check_references(
    expected_refs: list[str], references_read: list[str] | None
) -> tuple[dict[str, Any], list[str]]:
    expected_norm = [_normalize_rel(r) for r in expected_refs]
    if references_read is None:
        return (
            {
                "status": "not_reported",
                "expected": expected_norm,
                "missing": [],
                "unexpected": [],
            },
            [],
        )

    expected_set = set(expected_norm)
    read_set = {_normalize_rel(r) for r in references_read}
    missing = sorted(expected_set - read_set)
    unexpected = sorted(read_set - expected_set)
    constraints: list[str] = []
    if missing:
        constraints.append(f"Missing expected references: {', '.join(missing)}")
    if unexpected:
        constraints.append(f"Unexpected references read: {', '.join(unexpected)}")
    return (
        {
            "status": "pass" if not missing and not unexpected else "fail",
            "expected": expected_norm,
            "missing": missing,
            "unexpected": unexpected,
        },
        constraints,
    )


def _check_substrings(
    response_text: str, required: list[str], forbidden: list[str]
) -> tuple[dict[str, Any], list[str]]:
    missing = [term for term in required if term not in response_text]
    found_forbidden = [term for term in forbidden if term in response_text]
    constraints: list[str] = []
    if missing:
        constraints.append(f"Missing required text: {', '.join(missing)}")
    if found_forbidden:
        constraints.append(f"Forbidden text found: {', '.join(found_forbidden)}")
    return (
        {
            "must_contain": {"status": "pass" if not missing else "fail", "missing": missing},
            "must_not_contain": {
                "status": "pass" if not found_forbidden else "fail",
                "found": found_forbidden,
            },
        },
        constraints,
    )


def _check_expected_files(
    expected_files: list[str], unit_dir: Path
) -> tuple[dict[str, Any], list[str]]:
    missing = [rel for rel in expected_files if not (unit_dir / rel).exists()]
    constraints = [f"Missing expected files: {', '.join(missing)}"] if missing else []
    return {"status": "pass" if not missing else "fail", "missing": missing}, constraints


def _run_check_script(
    script_spec: str, evals_dir: Path, unit_dir: Path, timeout: int
) -> tuple[dict[str, Any], list[str]]:
    script_path = Path(script_spec)
    if not script_path.is_absolute():
        script_path = (evals_dir / script_path).resolve()
    if not script_path.is_file():
        msg = f"check_script not found: {script_path}"
        return {"status": "error", "detail": msg, "checks": []}, [msg]

    cmd = [
        sys.executable,
        str(script_path),
        "--response",
        str(unit_dir / "response.md"),
        "--meta",
        str(unit_dir / "meta.json"),
        "--unit-dir",
        str(unit_dir),
    ]
    try:
        proc = run_utf8_command(cmd, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        msg = f"check_script execution failed: {exc}"
        return {"status": "error", "detail": msg, "checks": []}, [msg]

    checks: list[dict[str, Any]] = []
    constraints: list[str] = []
    if proc.stdout.strip():
        try:
            payload = json.loads(proc.stdout)
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict):
            if isinstance(payload.get("checks"), list):
                checks = payload["checks"]
            if isinstance(payload.get("hard_constraints"), list):
                constraints.extend(str(x) for x in payload["hard_constraints"])
        elif proc.returncode != 0:
            constraints.append(f"check_script failed: {proc.stdout.strip()}")

    if proc.returncode != 0:
        detail = proc.stderr.strip() or proc.stdout.strip() or f"exit code {proc.returncode}"
        if not constraints:
            constraints.append(f"check_script failed (exit {proc.returncode}): {detail}")
        return {"status": "fail", "detail": detail, "checks": checks}, constraints

    return {"status": "pass", "detail": "", "checks": checks}, constraints


def _resolve_case(
    case_slug: str,
    meta: dict[str, Any],
    cases_by_slug: dict[str, dict[str, Any]],
    cases: list[dict[str, Any]],
) -> dict[str, Any] | None:
    if case_slug in cases_by_slug:
        return cases_by_slug[case_slug]
    return next((c for c in cases if str(c["id"]) == str(meta.get("case_id"))), None)


def _run_case_checks(
    case: dict[str, Any],
    meta: dict[str, Any],
    unit_dir: Path,
    evals_dir: Path,
    timeout: int,
) -> tuple[dict[str, Any], list[str]]:
    checks: dict[str, Any] = {}
    constraints: list[str] = []
    if meta.get("condition") == "with_skill" and "expected_references" in case:
        ref_res, ref_constraints = _check_references(
            case["expected_references"], meta.get("references_read")
        )
        checks["expected_references"] = ref_res
        constraints.extend(ref_constraints)

    sub_res, sub_constraints = _check_substrings(
        (unit_dir / "response.md").read_text(encoding="utf-8"),
        case.get("must_contain") or [],
        case.get("must_not_contain") or [],
    )
    checks.update(sub_res)
    constraints.extend(sub_constraints)

    if case.get("expected_files"):
        file_res, file_constraints = _check_expected_files(case["expected_files"], unit_dir)
        checks["expected_files"] = file_res
        constraints.extend(file_constraints)

    if case.get("check_script"):
        hook_res, hook_constraints = _run_check_script(
            case["check_script"], evals_dir, unit_dir, timeout
        )
        checks["check_script"] = hook_res
        constraints.extend(hook_constraints)
    return checks, constraints


def _evaluate_unit(
    meta_path: Path,
    run_dir: Path,
    evals_dir: Path,
    cases: list[dict[str, Any]],
    timeout: int,
) -> dict[str, Any] | None:
    unit_dir = meta_path.parent
    if not (unit_dir / "response.md").is_file():
        return None
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    rel_parts = unit_dir.relative_to(run_dir).parts
    case_slug = rel_parts[0] if rel_parts else ""
    cases_by_slug = {make_case_slug(c["id"], c.get("name")): c for c in cases}
    case = _resolve_case(case_slug, meta, cases_by_slug, cases)
    if case is None:
        return None

    checks, constraints = _run_case_checks(case, meta, unit_dir, evals_dir, timeout)
    passed = not any(
        isinstance(val, dict) and val.get("status") in ("fail", "error")
        for val in checks.values()
    )
    return {
        "case_id": case["id"],
        "case_slug": case_slug,
        "agent": meta.get("agent"),
        "model": meta.get("model"),
        "condition": meta.get("condition"),
        "unit_dir": unit_dir.relative_to(run_dir).as_posix(),
        "checks": checks,
        "hard_constraints": constraints,
        "passed": passed,
    }


def run_precheck(
    evals_path: Path, run_dir: Path, output_path: Path | None = None, timeout: int = 60
) -> dict[str, Any]:
    """Run mechanical pre-checks for every unit found under run_dir."""
    data = load_and_validate_evals(evals_path)
    units: list[dict[str, Any]] = []
    for meta_path in sorted(run_dir.rglob("meta.json")):
        evaluated = _evaluate_unit(
            meta_path, run_dir, evals_path.parent, data["evals"], timeout
        )
        if evaluated is not None:
            units.append(evaluated)

    result = {"skill_name": data["skill_name"], "units": units}
    target = output_path or (run_dir / "precheck.json")
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run mechanical pre-checks on a run directory.")
    parser.add_argument("--evals", required=True)
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--output")
    parser.add_argument("--timeout", type=int, default=60)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    target = resolve_output_target(args.output, args.run_dir, "precheck.json")
    try:
        result = run_precheck(
            Path(args.evals).resolve(),
            Path(args.run_dir).resolve(),
            Path(args.output).resolve() if args.output else None,
            timeout=args.timeout,
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    failed = sum(1 for u in result["units"] if not u["passed"])
    print(f"Precheck done: {len(result['units'])} units, {failed} failed -> {target.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
