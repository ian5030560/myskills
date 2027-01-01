import json
from pathlib import Path

from report import (
    NOT_REPORTED,
    aggregate_blind_pair,
    build_judge_prompt,
    generate_report,
    is_same_family_judge,
)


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


def test_build_judge_prompt_embeds_hard_constraints():
    case = {"prompt": "審查這段程式碼", "expectations": ["有遵守範圍紀律"]}
    prompt = build_judge_prompt(case, ["Forbidden text found: TDD"], "這裡提到 TDD")
    assert "Forbidden text found: TDD" in prompt
    assert "Do NOT output numeric total scores" in prompt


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
                        "model": "sonnet",
                        "condition": "with_skill",
                        "results": [{"mark": "✘"}, {"mark": "✔"}],
                    },
                    {
                        "case_slug": "1-c1",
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
