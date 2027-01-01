"""Validate and load evals.json files for evaluate-skill (stdlib only)."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

OPTIONAL_STRING_LIST_FIELDS = (
    "expected_references",
    "must_contain",
    "must_not_contain",
    "expected_files",
    "files",
)


def _is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def make_case_slug(case_id: int | str, name: str | None = None) -> str:
    raw = f"{case_id}-{name}" if name else str(case_id)
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", raw.strip()).strip("-")
    return cleaned or "case"


def normalize_expectation_text(expectation: str | dict[str, Any]) -> str:
    if isinstance(expectation, str):
        return expectation.strip()
    return str(expectation["text"]).strip()


def run_utf8_command(
    cmd: list[str],
    *,
    cwd: Path | None = None,
    timeout: int = 60,
) -> subprocess.CompletedProcess[str]:
    """Run a subprocess with UTF-8 decoding and replacement for Windows safety."""
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd is not None else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


def _validate_expectations(expectations: Any, prefix: str) -> list[str]:
    if not isinstance(expectations, list) or not expectations:
        return [f"{prefix}.expectations is required and must be a non-empty list"]
    errors: list[str] = []
    for exp_idx, exp in enumerate(expectations):
        if isinstance(exp, str):
            if not exp.strip():
                errors.append(f"{prefix}.expectations[{exp_idx}] must not be empty")
        elif isinstance(exp, dict):
            if not _is_non_empty_str(exp.get("text")):
                errors.append(
                    f"{prefix}.expectations[{exp_idx}].text must be a non-empty string"
                )
        else:
            errors.append(
                f"{prefix}.expectations[{exp_idx}] must be a string or an object with text"
            )
    return errors


def _validate_optional_fields(item: dict[str, Any], prefix: str) -> list[str]:
    errors: list[str] = []
    for str_field in ("name", "mode", "check_script"):
        if str_field in item and not _is_non_empty_str(item[str_field]):
            errors.append(
                f"{prefix}.{str_field} must be a non-empty string when provided"
            )
    for list_field in OPTIONAL_STRING_LIST_FIELDS:
        if list_field not in item:
            continue
        val = item[list_field]
        if not isinstance(val, list) or not all(
            isinstance(entry, str) and bool(entry.strip()) for entry in val
        ):
            errors.append(
                f"{prefix}.{list_field} must be a list of non-empty strings when provided"
            )
    return errors


def _validate_case(item: Any, idx: int, seen_ids: set[str]) -> list[str]:
    prefix = f"evals[{idx}]"
    if not isinstance(item, dict):
        return [f"{prefix} must be an object"]

    errors: list[str] = []
    case_id = item.get("id")
    if isinstance(case_id, bool) or not (
        isinstance(case_id, int) or _is_non_empty_str(case_id)
    ):
        errors.append(
            f"{prefix}.id is required and must be an int or non-empty string"
        )
    else:
        id_key = str(case_id).strip()
        if id_key in seen_ids:
            errors.append(f"{prefix}.id {id_key!r} is duplicated")
        seen_ids.add(id_key)

    if not _is_non_empty_str(item.get("prompt")):
        errors.append(f"{prefix}.prompt is required and must be a non-empty string")

    errors.extend(_validate_optional_fields(item, prefix))
    errors.extend(_validate_expectations(item.get("expectations"), prefix))
    return errors


def validate_evals(data: Any) -> list[str]:
    """Return a list of human-readable validation errors (empty means valid)."""
    if not isinstance(data, dict):
        return ["Top-level JSON value must be an object"]

    errors: list[str] = []
    if not _is_non_empty_str(data.get("skill_name")):
        errors.append("skill_name is required and must be a non-empty string")

    evals = data.get("evals")
    if not isinstance(evals, list) or not evals:
        errors.append("evals is required and must be a non-empty list")
        return errors

    seen_ids: set[str] = set()
    for idx, item in enumerate(evals):
        errors.extend(_validate_case(item, idx, seen_ids))
    return errors


def load_and_validate_evals(path: Path) -> dict[str, Any]:
    """Load a UTF-8 evals.json file and raise ValueError on schema violations."""
    if not path.is_file():
        raise ValueError(f"evals file not found: {path}")
    try:
        raw_text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"failed to read evals file {path}: {exc}") from exc
    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path}: {exc}") from exc

    errors = validate_evals(data)
    if errors:
        raise ValueError("Invalid evals.json:\n- " + "\n- ".join(errors))
    return data


def resolve_output_target(output_arg: str | None, run_dir_arg: str, default_name: str) -> Path:
    """Resolve explicit --output path or default file inside --run-dir."""
    if output_arg:
        return Path(output_arg).resolve()
    return Path(run_dir_arg).resolve() / default_name


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate an evals.json file.")
    parser.add_argument("--evals", required=True, help="Path to evals.json")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    evals_path = Path(args.evals)
    try:
        data = load_and_validate_evals(evals_path)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(
        f"OK: {data['skill_name']} ({len(data['evals'])} eval cases) — {evals_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
