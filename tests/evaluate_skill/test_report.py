import json
from pathlib import Path

import pytest

import report as report_mod
from report import (
    NOT_REPORTED,
    aggregate_blind_pair,
    detect_model_family,
    generate_report,
    is_same_family_judge,
    main as report_main,
)


@pytest.fixture(autouse=True)
def _disable_live_model_registry(monkeypatch):
    monkeypatch.setattr(report_mod, "_ONLINE_FAMILY_CACHE", {})


def _write_unit(run_dir: Path, slug: str, model: str, condition: str, meta_extra: dict | None = None):
    cond_dir = "with" if condition == "with_skill" else "without"
    unit_dir = run_dir / slug / f"custom__{model}" / cond_dir
    unit_dir.mkdir(parents=True, exist_ok=True)
    (unit_dir / "response.md").write_text("ok", encoding="utf-8")
    meta = {
        "case_id": 1,
        "agent": "custom",
        "model": model,
        "condition": condition,
        "isolation_level": "strict-cli",
        "references_read": [],
        "tokens": None,
        "duration_ms": None,
        "exit_code": 0,
        "notes": "",
    }
    if meta_extra:
        meta.update(meta_extra)
    (unit_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")


def test_aggregate_blind_pair_requires_both_orders_to_agree():
    # Pass 1 (A, B) picks A ("first"); Pass 2 (B, A) picks A ("second") -> A wins
    assert aggregate_blind_pair("first", "second") == "A"
    assert aggregate_blind_pair("A", "A") == "A"
    # Pass 1 picks B ("second"); Pass 2 picks B ("first") -> B wins
    assert aggregate_blind_pair("second", "first") == "B"
    assert aggregate_blind_pair("B", "B") == "B"
    # Position bias: always picks first -> tie
    assert aggregate_blind_pair("first", "first") == "tie"
    assert aggregate_blind_pair("A", "B") == "tie"
    assert aggregate_blind_pair("A", "tie") == "tie"


def test_same_family_judge_detection():
    assert is_same_family_judge("claude-sonnet-4", ["opus", "gpt-4o"]) is True
    assert is_same_family_judge("gemini-2.5-pro", ["sonnet", "haiku"]) is False
    assert is_same_family_judge(None, ["sonnet"]) is False


def test_aggregate_blind_pair_rejects_invalid_winner():
    with pytest.raises(ValueError):
        aggregate_blind_pair("frst", "second")


def test_generate_report_with_same_family_warning_attribution_and_no_total_score(tmp_path):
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
                        "expectations": ["規則一", "規則二"],
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    run_dir = tmp_path / "run"
    _write_unit(run_dir, "1-c1", "sonnet", "with_skill")
    _write_unit(run_dir, "1-c1", "sonnet", "without_skill")
    _write_unit(run_dir, "1-c1", "haiku", "with_skill")
    _write_unit(run_dir, "1-c1", "haiku", "without_skill")

    (run_dir / "grades.json").write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "case_slug": "1-c1",
                        "agent": "custom",
                        "model": "sonnet",
                        "condition": "with_skill",
                        "results": [{"mark": "✘"}, {"mark": "✔"}],
                    },
                    {
                        "case_slug": "1-c1",
                        "agent": "custom",
                        "model": "haiku",
                        "condition": "with_skill",
                        "results": [{"mark": "✘"}, {"mark": "部分"}],
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (run_dir / "blind.json").write_text(
        json.dumps(
            {
                "pairs": [
                    {
                        "case_slug": "1-c1",
                        "kind": "within-model",
                        "a_label": "sonnet-with",
                        "b_label": "sonnet-without",
                        "ab_winner": "first",
                        "ba_winner": "second",
                        "notes": "結構更完整",
                    },
                    {
                        "case_slug": "1-c1",
                        "kind": "within-model",
                        "a_label": "haiku-with",
                        "b_label": "haiku-without",
                        "ab_winner": "first",
                        "ba_winner": "first",
                        "notes": "位置偏誤",
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    text = generate_report(run_dir, evals_path, judge_model="claude-opus-4")
    assert "同源評審風險提醒" in text
    assert NOT_REPORTED in text
    assert "strict-cli" in text
    assert "✔" in text and "✘" in text and "部分" in text
    assert "A 勝（sonnet-with）" in text
    assert "| 平 |" in text
    # Attribution checks
    assert "規則一" in text.split("### 偏向規則寫得不夠清楚")[1].split("### 偏向模型能力上限")[0]
    assert "規則二" in text.split("### 偏向模型能力上限")[1]
    # Must never compute numeric total score / weighted average
    assert "總分：" not in text
    assert "平均分" not in text


def test_generate_report_omits_unexecuted_cases_by_default_and_supports_all_cases(tmp_path):
    evals_path = tmp_path / "evals.json"
    evals_path.write_text(
        json.dumps(
            {
                "skill_name": "demo",
                "evals": [
                    {"id": 1, "name": "c1", "prompt": "p1", "expectations": ["規則一"]},
                    {"id": 2, "name": "c2", "prompt": "p2", "expectations": ["規則二"]},
                    {"id": 3, "name": "c3", "prompt": "p3", "expectations": ["規則三"]},
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    run_dir = tmp_path / "run"
    _write_unit(run_dir, "1-c1", "sonnet", "with_skill")
    _write_unit(run_dir, "1-c1", "sonnet", "without_skill")

    default_text = generate_report(run_dir, evals_path)
    assert "### 1-c1" in default_text
    assert "### 2-c2" not in default_text
    assert "### 3-c3" not in default_text
    assert "未執行測項" in default_text
    assert "2-c2" in default_text
    assert "3-c3" in default_text
    assert "--all-cases" in default_text

    full_text = generate_report(run_dir, evals_path, all_cases=True)
    assert "### 1-c1" in full_text
    assert "### 2-c2" in full_text
    assert "### 3-c3" in full_text

    cli_out = tmp_path / "cli-report.md"
    rc = report_main(
        [
            "--evals",
            str(evals_path),
            "--run-dir",
            str(run_dir),
            "--output",
            str(cli_out),
            "--all-cases",
        ]
    )
    assert rc == 0
    cli_text = cli_out.read_text(encoding="utf-8")
    assert "### 1-c1" in cli_text
    assert "### 2-c2" in cli_text
    assert "### 3-c3" in cli_text


def _write_agent_unit(
    run_dir: Path, slug: str, agent: str, model: str, condition: str, meta_extra: dict | None = None
):
    cond_dir = "with" if condition == "with_skill" else "without"
    unit_dir = run_dir / slug / f"{agent}__{model}" / cond_dir
    unit_dir.mkdir(parents=True, exist_ok=True)
    (unit_dir / "response.md").write_text("ok", encoding="utf-8")
    meta = {
        "case_id": 1,
        "agent": agent,
        "model": model,
        "condition": condition,
        "isolation_level": "strict-cli",
        "references_read": None,
        "tokens": None,
        "duration_ms": None,
        "exit_code": 0,
        "notes": "",
    }
    if meta_extra:
        meta.update(meta_extra)
    (unit_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")


def test_generate_report_separates_same_model_across_agents_and_shows_not_reported(tmp_path):
    evals_path = tmp_path / "evals.json"
    evals_path.write_text(
        json.dumps(
            {
                "skill_name": "demo",
                "evals": [{"id": 1, "name": "c1", "prompt": "p1", "expectations": ["規則一"]}],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    run_dir = tmp_path / "run"
    _write_agent_unit(
        run_dir, "1-c1", "claude", "default", "with_skill", {"isolation_level": None}
    )
    _write_agent_unit(run_dir, "1-c1", "claude", "default", "without_skill")
    _write_agent_unit(run_dir, "1-c1", "codex", "default", "with_skill")
    _write_agent_unit(run_dir, "1-c1", "codex", "default", "without_skill")

    (run_dir / "precheck.json").write_text(
        json.dumps(
            {
                "units": [
                    {
                        "case_slug": "1-c1",
                        "agent": "claude",
                        "model": "default",
                        "condition": "with_skill",
                        "passed": True,
                        "checks": {"expected_references": {"status": "not_reported"}},
                        "hard_constraints": [],
                    },
                    {
                        "case_slug": "1-c1",
                        "agent": "codex",
                        "model": "default",
                        "condition": "with_skill",
                        "passed": False,
                        "checks": {"expected_references": {"status": "fail"}},
                        "hard_constraints": ["Missing expected references: references/a.md"],
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (run_dir / "grades.json").write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "case_slug": "1-c1",
                        "agent": "claude",
                        "model": "default",
                        "condition": "with_skill",
                        "results": [{"mark": "✔"}],
                    },
                    {
                        "case_slug": "1-c1",
                        "agent": "codex",
                        "model": "default",
                        "condition": "with_skill",
                        "results": [{"mark": "✘"}],
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    text = generate_report(run_dir, evals_path)
    assert "claude/default (with)" in text
    assert "codex/default (with)" in text
    assert "| 規則一 | ✔ | 未評 | ✘ | 未評 |" in text
    assert "| 未回傳 |" in text
    assert "| None |" not in text
    assert "unknown" not in text
    assert NOT_REPORTED in text


def test_generate_report_renders_precheck_details_evidence_notes_and_paths(tmp_path):
    evals_path = tmp_path / "evals.json"
    evals_path.write_text(
        json.dumps(
            {
                "skill_name": "demo",
                "evals": [{"id": 1, "name": "c1", "prompt": "p1", "expectations": ["規則一"]}],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    run_dir = tmp_path / "run"
    _write_agent_unit(
        run_dir,
        "1-c1",
        "claude",
        "sonnet",
        "with_skill",
        {"exit_code": 1, "notes": "timed out"},
    )
    _write_agent_unit(run_dir, "1-c1", "claude", "sonnet", "without_skill")
    (run_dir / "precheck.json").write_text(
        json.dumps(
            {
                "units": [
                    {
                        "case_slug": "1-c1",
                        "agent": "claude",
                        "model": "sonnet",
                        "condition": "with_skill",
                        "passed": False,
                        "checks": {"expected_references": {"status": "fail"}},
                        "hard_constraints": ["Missing expected references: references/a.md"],
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (run_dir / "grades.json").write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "case_slug": "1-c1",
                        "agent": "claude",
                        "model": "sonnet",
                        "condition": "with_skill",
                        "results": [{"mark": "✘", "evidence": "缺少參考檔引用"}],
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    text = generate_report(run_dir, evals_path)
    assert "### 機械預檢明細" in text
    assert "Missing expected references: references/a.md" in text
    assert "缺少參考檔引用" in text
    assert "exit_code=1" in text
    assert "timed out" in text
    assert "## 證據路徑" in text
    assert "precheck.json" in text
    assert "grades.json" in text
    assert "1-c1/claude__sonnet/with/response.md" in text
    assert "1-c1/claude__sonnet/with/meta.json" in text


def test_attribution_handles_single_model_and_ungraded_models(tmp_path):
    evals_path = tmp_path / "evals.json"
    evals_path.write_text(
        json.dumps(
            {
                "skill_name": "demo",
                "evals": [{"id": 1, "name": "c1", "prompt": "p1", "expectations": ["規則一"]}],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # Single model: failure must NOT be blamed on shared unclear rules
    single_run = tmp_path / "single"
    _write_agent_unit(single_run, "1-c1", "claude", "sonnet", "with_skill")
    _write_agent_unit(single_run, "1-c1", "claude", "sonnet", "without_skill")
    (single_run / "grades.json").write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "case_slug": "1-c1",
                        "agent": "claude",
                        "model": "sonnet",
                        "condition": "with_skill",
                        "results": [{"mark": "✘"}],
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    single_text = generate_report(single_run, evals_path)
    assert "單一受測模型（無法區分規則或模型上限）" in single_text
    assert "規則一" in single_text.split("單一受測模型（無法區分規則或模型上限）")[1]

    # Two models where only one is graded: denominator is 1 graded model, not 2
    partial_run = tmp_path / "partial"
    _write_agent_unit(partial_run, "1-c1", "claude", "sonnet", "with_skill")
    _write_agent_unit(partial_run, "1-c1", "claude", "sonnet", "without_skill")
    _write_agent_unit(partial_run, "1-c1", "codex", "gpt-4o", "with_skill")
    _write_agent_unit(partial_run, "1-c1", "codex", "gpt-4o", "without_skill")
    (partial_run / "grades.json").write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "case_slug": "1-c1",
                        "agent": "claude",
                        "model": "sonnet",
                        "condition": "with_skill",
                        "results": [{"mark": "✘"}],
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    partial_text = generate_report(partial_run, evals_path)
    assert "偏向模型能力上限" in partial_text
    gaps_section = partial_text.split("### 偏向模型能力上限")[1].split("### 單一受測模型")[0]
    assert "規則一" not in gaps_section
    assert "僅 1 組已評" in partial_text.split("### 單一受測模型")[1]


def test_partition_cases_falls_back_to_case_id_and_fixes_all_cases_text(tmp_path):
    evals_path = tmp_path / "evals.json"
    evals_path.write_text(
        json.dumps(
            {
                "skill_name": "demo",
                "evals": [
                    {"id": 1, "name": "c1", "prompt": "p1", "expectations": ["規則一"]},
                    {"id": 2, "name": "c2", "prompt": "p2", "expectations": ["規則二"]},
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    run_dir = tmp_path / "run"
    # Directory slug does not match make_case_slug(1, "c1"), but meta.case_id is 1
    _write_agent_unit(run_dir, "custom-folder-1", "claude", "sonnet", "with_skill", {"case_id": 1})

    default_text = generate_report(run_dir, evals_path)
    assert "### 1-c1" in default_text
    assert "### 2-c2" not in default_text
    assert "2-c2" in default_text
    assert "預設略過展開" in default_text

    full_text = generate_report(run_dir, evals_path, all_cases=True)
    assert "### 2-c2" in full_text
    assert "預設略過展開" not in full_text
    assert "已由 `--all-cases` 展開全表" in full_text


def test_detect_model_family_prefers_online_registry_and_falls_back_safely():
    fake_registry = {
        "acme/foo-1": "acme",
        "grok-3": "xai",
    }
    assert detect_model_family("grok-3", online_families=fake_registry) == "xai"
    assert detect_model_family("acme/foo-1", online_families=fake_registry) == "acme"
    # Fallback rules cover o-series beyond o4 and do not guess unknown prefixes
    assert detect_model_family("o5-mini", online_families={}) == "openai"
    assert detect_model_family("custom-a", online_families={}) == "unknown"
    assert detect_model_family("custom-b", online_families={}) == "unknown"
    assert is_same_family_judge("custom-a", ["custom-b"], online_families={}) is False


def test_detect_model_family_online_lookup_and_error_fallback(monkeypatch):
    import io
    import urllib.error
    import report as report_mod

    payload = json.dumps({"data": [{"id": "x-ai/grok-3"}, {"id": "mistralai/mixtral-8x7b"}]})

    def fake_urlopen(req, timeout=3):  # pylint: disable=unused-argument
        return io.BytesIO(payload.encode("utf-8"))

    monkeypatch.setattr(report_mod.urllib.request, "urlopen", fake_urlopen)
    report_mod._ONLINE_FAMILY_CACHE = None  # pylint: disable=protected-access
    assert detect_model_family("grok-3") == "x-ai"

    def failing_urlopen(req, timeout=3):  # pylint: disable=unused-argument
        raise urllib.error.URLError("offline")

    monkeypatch.setattr(report_mod.urllib.request, "urlopen", failing_urlopen)
    report_mod._ONLINE_FAMILY_CACHE = None  # pylint: disable=protected-access
    assert detect_model_family("o5-mini") == "openai"
    assert detect_model_family("custom-a") == "unknown"


def test_spec_edge_cases_alias_not_reported_relpath_and_malformed_json(tmp_path, monkeypatch):
    import io

    # Malformed online JSON falls back safely
    monkeypatch.setattr(
        report_mod.urllib.request,
        "urlopen",
        lambda req, timeout=3: io.BytesIO(b'{"data": "not-a-list"}'),
    )
    report_mod._ONLINE_FAMILY_CACHE = None  # pylint: disable=protected-access
    assert detect_model_family("custom-z") == "unknown"
    monkeypatch.setattr(report_mod, "_ONLINE_FAMILY_CACHE", {})

    evals_path = tmp_path / "evals.json"
    evals_path.write_text(
        json.dumps(
            {
                "skill_name": "demo",
                "evals": [{"id": 1, "name": "c1", "prompt": "p1", "expectations": ["規則一"]}],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    run_dir = tmp_path / "run"
    _write_agent_unit(run_dir, "alias-1", "claude", "default", "with_skill", {"case_id": 1})
    _write_agent_unit(run_dir, "alias-1", "codex", "default", "with_skill", {"case_id": 1})
    (run_dir / "precheck.json").write_text(
        json.dumps(
            {
                "units": [
                    {
                        "case_slug": "alias-1",
                        "agent": "claude",
                        "condition": "with_skill",
                        "passed": True,
                        "checks": {"expected_references": {"status": "not_reported"}},
                        "hard_constraints": [],
                    },
                    {
                        "case_slug": "alias-1",
                        "agent": "codex",
                        "condition": "with_skill",
                        "passed": False,
                        "checks": {"expected_references": {"status": "fail"}},
                        "hard_constraints": ["Missing ref"],
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    out_file = tmp_path / "reports" / "out.md"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    text = generate_report(run_dir, evals_path, output_path=out_file)
    # Alias slug synced across overview and expectation table, missing model -> default
    assert "Missing ref" in text.split("### 1-c1")[1].split("| 準則")[0]
    # not_reported excluded from pre_evaluated denominator -> single bucket, not gaps
    assert "偏向規則寫得不夠清楚（全部已評模型共通）" in text
    assert "單一受測模型（無法區分規則或模型上限）" in text
    assert "機械預檢未通過（僅 1 組已評：codex/default）" in text
    # Relative links point back to run_dir when --output is outside run_dir
    assert "../run/precheck.json" in text
    assert "../run/alias-1/claude__default/with/response.md" in text
