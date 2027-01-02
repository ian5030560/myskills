import json
from pathlib import Path

from precheck import run_precheck


def _write_unit(run_dir: Path, slug: str, model: str, condition: str, response: str, meta: dict) -> Path:
    cond_dir = "with" if condition == "with_skill" else "without"
    unit_dir = run_dir / slug / f"custom__{model}" / cond_dir
    unit_dir.mkdir(parents=True, exist_ok=True)
    (unit_dir / "response.md").write_text(response, encoding="utf-8")
    (unit_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    return unit_dir


def test_precheck_detects_missing_and_unexpected_refs_and_substrings(tmp_path):
    evals_path = tmp_path / "evals.json"
    evals_path.write_text(
        json.dumps(
            {
                "skill_name": "demo",
                "evals": [
                    {
                        "id": 1,
                        "name": "c1",
                        "prompt": "test",
                        "expected_references": ["references/a.md"],
                        "must_contain": ["Leverage"],
                        "must_not_contain": ["TDD"],
                        "expected_files": ["extra.md"],
                        "expectations": ["ok"],
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    run_dir = tmp_path / "run"
    _write_unit(
        run_dir,
        "1-c1",
        "m1",
        "with_skill",
        "這裡不小心提到 TDD",
        {"case_id": 1, "agent": "custom", "model": "m1", "condition": "with_skill", "references_read": ["references/b.md"]},
    )

    result = run_precheck(evals_path, run_dir)
    unit = result["units"][0]
    assert unit["passed"] is False
    assert unit["checks"]["expected_references"]["missing"] == ["references/a.md"]
    assert unit["checks"]["expected_references"]["unexpected"] == ["references/b.md"]
    assert unit["checks"]["must_contain"]["missing"] == ["Leverage"]
    assert unit["checks"]["must_not_contain"]["found"] == ["TDD"]
    assert unit["checks"]["expected_files"]["missing"] == ["extra.md"]
    assert len(unit["hard_constraints"]) == 5


def test_precheck_marks_null_references_as_not_reported(tmp_path):
    evals_path = tmp_path / "evals.json"
    evals_path.write_text(
        json.dumps(
            {
                "skill_name": "demo",
                "evals": [
                    {
                        "id": 1,
                        "name": "c1",
                        "prompt": "test",
                        "expected_references": ["references/a.md"],
                        "expectations": ["ok"],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    run_dir = tmp_path / "run"
    _write_unit(
        run_dir,
        "1-c1",
        "m1",
        "with_skill",
        "ok",
        {"case_id": 1, "agent": "custom", "model": "m1", "condition": "with_skill", "references_read": None},
    )
    result = run_precheck(evals_path, run_dir)
    assert result["units"][0]["checks"]["expected_references"]["status"] == "not_reported"
    assert result["units"][0]["passed"] is True


def test_precheck_runs_check_script_hook_and_handles_failure(tmp_path):
    good_hook = tmp_path / "good_hook.py"
    good_hook.write_text(
        """import json
print(json.dumps({"checks": [{"name": "custom", "passed": True, "detail": "ok"}], "hard_constraints": []}))
""",
        encoding="utf-8",
    )
    bad_hook = tmp_path / "bad_hook.py"
    bad_hook.write_text(
        """import json, sys
print(json.dumps({"checks": [{"name": "custom", "passed": False, "detail": "missing header"}], "hard_constraints": ["Missing header"]}))
sys.exit(1)
""",
        encoding="utf-8",
    )
    evals_path = tmp_path / "evals.json"
    evals_path.write_text(
        json.dumps(
            {
                "skill_name": "demo",
                "evals": [
                    {"id": 1, "name": "ok", "prompt": "p", "check_script": "good_hook.py", "expectations": ["e"]},
                    {"id": 2, "name": "bad", "prompt": "p", "check_script": "bad_hook.py", "expectations": ["e"]},
                ],
            }
        ),
        encoding="utf-8",
    )
    run_dir = tmp_path / "run"
    _write_unit(run_dir, "1-ok", "m1", "with_skill", "hi", {"case_id": 1, "agent": "custom", "model": "m1", "condition": "with_skill"})
    _write_unit(run_dir, "2-bad", "m1", "with_skill", "hi", {"case_id": 2, "agent": "custom", "model": "m1", "condition": "with_skill"})

    result = run_precheck(evals_path, run_dir)
    by_id = {u["case_id"]: u for u in result["units"]}
    assert by_id[1]["passed"] is True
    assert by_id[2]["passed"] is False
    assert "Missing header" in by_id[2]["hard_constraints"]
