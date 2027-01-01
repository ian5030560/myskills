import json
import subprocess
import sys
from pathlib import Path

import pytest

from eval_schema import load_and_validate_evals, make_case_slug, validate_evals

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
EVAL_SCHEMA_SCRIPT = REPO_ROOT / "evaluate-skill" / "scripts" / "eval_schema.py"


def _minimal_evals():
    return {
        "skill_name": "demo-skill",
        "evals": [
            {
                "id": 1,
                "name": "basic-case",
                "prompt": "請審查這個模組邊界。",
                "expectations": ["有指出隱藏的設計決策"],
            }
        ],
    }


def test_real_code_design_evals_json_is_valid():
    path = REPO_ROOT / "benchmarks" / "code-design" / "evals.json"
    data = load_and_validate_evals(path)
    assert data["skill_name"] == "code-design"
    assert len(data["evals"]) >= 1


def test_all_optional_fields_are_accepted(tmp_path):
    payload = _minimal_evals()
    payload["evals"][0].update(
        {
            "mode": "Mode 1",
            "expected_references": ["references/modules.md"],
            "must_contain": ["Leverage"],
            "must_not_contain": ["TDD"],
            "expected_files": ["notes.md"],
            "files": ["fixtures/sample.py"],
            "check_script": "checks/custom_check.py",
            "expectations": [
                "純文字準則",
                {"text": "物件準則", "category": "scope"},
            ],
        }
    )
    evals_path = tmp_path / "evals.json"
    evals_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    data = load_and_validate_evals(evals_path)
    assert data["evals"][0]["expected_references"] == ["references/modules.md"]


@pytest.mark.parametrize(
    "mutator, expected_error",
    [
        (lambda d: d.pop("skill_name"), "skill_name"),
        (lambda d: d.update({"evals": []}), "evals"),
        (lambda d: d["evals"][0].pop("id"), ".id"),
        (lambda d: d["evals"][0].update({"id": True}), ".id"),
        (lambda d: d["evals"][0].pop("prompt"), ".prompt"),
        (lambda d: d["evals"][0].update({"expectations": []}), ".expectations"),
        (lambda d: d["evals"][0].update({"expectations": [{"category": "x"}]}), ".text"),
        (lambda d: d["evals"][0].update({"must_contain": "not-a-list"}), "must_contain"),
        (lambda d: d["evals"][0].update({"expected_references": [""]}), "expected_references"),
        (lambda d: d["evals"][0].update({"check_script": "  "}), "check_script"),
        (
            lambda d: d["evals"].append(dict(d["evals"][0])),
            "duplicated",
        ),
    ],
)
def test_invalid_evals_are_rejected(mutator, expected_error):
    data = _minimal_evals()
    mutator(data)
    errors = validate_evals(data)
    assert any(expected_error in err for err in errors), errors


def test_non_object_top_level_is_rejected():
    assert validate_evals(["not", "an", "object"])


def test_cli_exits_0_for_valid_and_1_for_invalid(tmp_path):
    valid_path = tmp_path / "valid.json"
    valid_path.write_text(
        json.dumps(_minimal_evals(), ensure_ascii=False), encoding="utf-8"
    )
    ok = subprocess.run(
        [sys.executable, str(EVAL_SCHEMA_SCRIPT), "--evals", str(valid_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert ok.returncode == 0
    assert "OK:" in ok.stdout

    invalid_path = tmp_path / "invalid.json"
    invalid_path.write_text("{not-json", encoding="utf-8")
    bad = subprocess.run(
        [sys.executable, str(EVAL_SCHEMA_SCRIPT), "--evals", str(invalid_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert bad.returncode == 1
    assert "invalid JSON" in bad.stderr


def test_make_case_slug_normalizes_whitespace_and_symbols():
    assert make_case_slug(1, "hello world/test") == "1-hello-world-test"
    assert make_case_slug("case A") == "case-A"
