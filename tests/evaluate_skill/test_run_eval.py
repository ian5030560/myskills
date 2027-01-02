import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
RUN_EVAL_SCRIPT = REPO_ROOT / "evaluate-skill" / "scripts" / "run_eval.py"
PRECHECK_SCRIPT = REPO_ROOT / "evaluate-skill" / "scripts" / "precheck.py"


def _make_sample_skill(root: Path) -> Path:
    skill_dir = root / "demo-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(
        "---\nname: demo-skill\ndescription: Demo skill.\n---\nFollow guide.\n",
        encoding="utf-8",
    )
    refs = skill_dir / "references"
    refs.mkdir()
    (refs / "guide.md").write_text("# Guide\n", encoding="utf-8")
    return skill_dir


def _make_evals(root: Path, count: int = 2) -> Path:
    cases = []
    for idx in range(1, count + 1):
        cases.append(
            {
                "id": idx,
                "name": f"case-{idx}",
                "prompt": f"第 {idx} 題：請評估模組設計。",
                "expected_references": ["references/guide.md"],
                "must_contain": ["Leverage"],
                "must_not_contain": ["TDD"],
                "expectations": ["說明清楚"],
            }
        )
    evals_path = root / "evals.json"
    evals_path.write_text(
        json.dumps({"skill_name": "demo-skill", "evals": cases}, ensure_ascii=False),
        encoding="utf-8",
    )
    return evals_path


def _make_stub_cli(root: Path, log_path: Path, report_tokens: bool = False) -> Path:
    stub = root / "stub_cli.py"
    stub.write_text(
        f"""import json, sys
from pathlib import Path

prompt_file = Path(sys.argv[1])
log_file = Path({str(log_path)!r})
prompt_text = prompt_file.read_text(encoding="utf-8")
cwd = Path.cwd()
skill_present = (cwd / "demo-skill" / "SKILL.md").is_file()

with log_file.open("a", encoding="utf-8") as fh:
    fh.write(json.dumps({{"cwd": str(cwd), "skill_present": skill_present, "prompt": prompt_text}}, ensure_ascii=False) + "\\n")

payload = {{
    "response": f"回答完成 skill={{skill_present}} 提及 Leverage",
    "references_read": ["references/guide.md"] if skill_present else [],
}}
if {report_tokens!r}:
    payload["tokens"] = 123
print(json.dumps(payload, ensure_ascii=False))
""",
        encoding="utf-8",
    )
    return stub


def test_strict_cli_isolates_with_and_without_skill_and_utf8(tmp_path):
    skill_dir = _make_sample_skill(tmp_path)
    evals_path = _make_evals(tmp_path, count=1)
    log_path = tmp_path / "calls.jsonl"
    stub = _make_stub_cli(tmp_path, log_path, report_tokens=False)
    out_dir = tmp_path / "run"
    custom_cmd = f'"{sys.executable}" "{stub.as_posix()}" "{{prompt_file}}"'

    result = subprocess.run(
        [
            sys.executable,
            str(RUN_EVAL_SCRIPT),
            "run",
            "--evals",
            str(evals_path),
            "--skill-dir",
            str(skill_dir),
            "--out-dir",
            str(out_dir),
            "--agent",
            "custom",
            "--models",
            "alpha",
            "--custom-cmd",
            custom_cmd,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    calls = [
        json.loads(line)
        for line in log_path.read_text(encoding="utf-8").splitlines()
    ]
    assert len(calls) == 2
    by_skill = {c["skill_present"]: c for c in calls}
    assert True in by_skill and False in by_skill
    assert "demo-skill/SKILL.md" in by_skill[True]["prompt"]
    assert "demo-skill" not in by_skill[False]["prompt"]
    assert "第 1 題" in by_skill[False]["prompt"]

    with_meta = json.loads(
        (out_dir / "1-case-1" / "custom__alpha" / "with" / "meta.json").read_text(
            encoding="utf-8"
        )
    )
    assert with_meta["isolation_level"] == "strict-cli"
    assert with_meta["tokens"] is None
    assert with_meta["references_read"] == ["references/guide.md"]
    assert "Leverage" in (
        out_dir / "1-case-1" / "custom__alpha" / "with" / "response.md"
    ).read_text(encoding="utf-8")


def test_smoke_then_resume_skips_completed_units(tmp_path):
    skill_dir = _make_sample_skill(tmp_path)
    evals_path = _make_evals(tmp_path, count=2)
    log_path = tmp_path / "calls.jsonl"
    stub = _make_stub_cli(tmp_path, log_path, report_tokens=True)
    out_dir = tmp_path / "run"
    custom_cmd = f'"{sys.executable}" "{stub.as_posix()}" "{{prompt_file}}"'

    common = [
        sys.executable,
        str(RUN_EVAL_SCRIPT),
        "run",
        "--evals",
        str(evals_path),
        "--skill-dir",
        str(skill_dir),
        "--out-dir",
        str(out_dir),
        "--agent",
        "custom",
        "--models",
        "alpha",
        "--custom-cmd",
        custom_cmd,
    ]
    smoke = subprocess.run([*common, "--smoke"], capture_output=True, text=True, encoding="utf-8", check=False)
    assert smoke.returncode == 0, smoke.stderr
    assert len(log_path.read_text(encoding="utf-8").splitlines()) == 2

    resumed = subprocess.run([*common, "--resume"], capture_output=True, text=True, encoding="utf-8", check=False)
    assert resumed.returncode == 0, resumed.stderr
    assert "skipped=2" in resumed.stdout
    assert "executed=2" in resumed.stdout
    assert len(log_path.read_text(encoding="utf-8").splitlines()) == 4


def test_dry_run_makes_zero_calls_and_reports_planned_count(tmp_path):
    skill_dir = _make_sample_skill(tmp_path)
    evals_path = _make_evals(tmp_path, count=2)
    log_path = tmp_path / "calls.jsonl"
    stub = _make_stub_cli(tmp_path, log_path)
    custom_cmd = f'"{sys.executable}" "{stub.as_posix()}" "{{prompt_file}}"'

    result = subprocess.run(
        [
            sys.executable,
            str(RUN_EVAL_SCRIPT),
            "run",
            "--evals",
            str(evals_path),
            "--skill-dir",
            str(skill_dir),
            "--out-dir",
            str(tmp_path / "run"),
            "--agent",
            "custom",
            "--models",
            "m1,m2",
            "--custom-cmd",
            custom_cmd,
            "--dry-run",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["planned_calls"] == 8
    assert not log_path.exists()


def test_export_manual_and_import_manual_flow_into_precheck(tmp_path):
    skill_dir = _make_sample_skill(tmp_path)
    evals_path = _make_evals(tmp_path, count=1)
    out_dir = tmp_path / "manual_run"

    exported = subprocess.run(
        [
            sys.executable,
            str(RUN_EVAL_SCRIPT),
            "export-manual",
            "--evals",
            str(evals_path),
            "--skill-dir",
            str(skill_dir),
            "--out-dir",
            str(out_dir),
            "--models",
            "manual-model",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert exported.returncode == 0, exported.stderr
    prompts_text = (out_dir / "manual-prompts.md").read_text(encoding="utf-8")
    assert "第 1 題" in prompts_text
    assert "說明清楚" not in prompts_text  # expectations must not leak
    assert "Leverage" not in prompts_text  # must_contain must not leak

    resp_file = tmp_path / "ans.md"
    resp_file.write_text("這份回答包含 Leverage。", encoding="utf-8")
    imported = subprocess.run(
        [
            sys.executable,
            str(RUN_EVAL_SCRIPT),
            "import-manual",
            "--out-dir",
            str(out_dir),
            "--evals",
            str(evals_path),
            "--case-id",
            "1",
            "--agent",
            "web",
            "--model",
            "manual-model",
            "--condition",
            "with_skill",
            "--response-file",
            str(resp_file),
            "--references-read",
            "references/guide.md",
            "--isolation-level",
            "manual",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert imported.returncode == 0, imported.stderr

    pre = subprocess.run(
        [
            sys.executable,
            str(PRECHECK_SCRIPT),
            "--evals",
            str(evals_path),
            "--run-dir",
            str(out_dir),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert pre.returncode == 0, pre.stderr
    pre_data = json.loads((out_dir / "precheck.json").read_text(encoding="utf-8"))
    assert len(pre_data["units"]) == 1
    assert pre_data["units"][0]["passed"] is True
