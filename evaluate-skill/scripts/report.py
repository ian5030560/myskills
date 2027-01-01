"""Two-stage grading helpers, 2x position-swap aggregation, and score-free report."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from eval_schema import (
    load_and_validate_evals,
    make_case_slug,
    normalize_expectation_text,
    resolve_output_target,
)

NOT_REPORTED = "未回傳／不支援"
VALID_MARKS = ("✔", "✘", "部分")

_FAMILY_RULES = (
    ("anthropic", ("claude", "sonnet", "opus", "haiku")),
    ("openai", ("gpt", "codex", "o1", "o3", "o4")),
    ("google", ("gemini", "palm", "bard")),
    ("meta", ("llama",)),
    ("alibaba", ("qwen",)),
    ("deepseek", ("deepseek",)),
)


def detect_model_family(model_name: str) -> str:
    """Heuristically map a model identifier to its family name."""
    lower = model_name.strip().lower()
    if not lower or lower == "default":
        return "unknown"
    for family, keywords in _FAMILY_RULES:
        for kw in keywords:
            if re.search(rf"(^|[^a-z0-9]){re.escape(kw)}([^a-z0-9]|$|\d)", lower):
                return family
    return re.split(r"[-_/:.\s]+", lower)[0] or "unknown"


def is_same_family_judge(judge_model: str | None, tested_models: list[str]) -> bool:
    """Return True if judge_model belongs to the same family as any tested model."""
    if not judge_model:
        return False
    judge_family = detect_model_family(judge_model)
    if judge_family == "unknown":
        return False
    return any(detect_model_family(model) == judge_family for model in tested_models)


def _unswap_positional(winner: str, swapped: bool) -> str:
    norm = winner.strip().lower()
    if norm in ("tie", "draw", "平", "平手", ""):
        return "tie"
    if norm in ("first", "1"):
        return "B" if swapped else "A"
    if norm in ("second", "2"):
        return "A" if swapped else "B"
    if norm == "a":
        return "A"
    if norm == "b":
        return "B"
    return "tie"


def aggregate_blind_pair(ab_winner: str, ba_winner: str) -> str:
    """Aggregate two position-swapped passes into canonical 'A', 'B', or 'tie'."""
    pass1 = _unswap_positional(ab_winner, swapped=False)
    pass2 = _unswap_positional(ba_winner, swapped=True)
    if pass1 == pass2 and pass1 in ("A", "B"):
        return pass1
    return "tie"


def build_judge_prompt(
    case: dict[str, Any],
    precheck_facts: list[str],
    response_text: str,
) -> str:
    """Build a grading prompt with mechanical pre-check facts injected verbatim."""
    expectations_lines = [
        f"{idx}. {normalize_expectation_text(exp)}"
        for idx, exp in enumerate(case["expectations"], start=1)
    ]
    constraints_block = (
        "\n".join(f"- {fact}" for fact in precheck_facts)
        if precheck_facts
        else "- (no mechanical violations detected)"
    )
    return (
        "Grade each expectation strictly using one mark: ✔, ✘, or 部分. "
        "Do NOT output numeric total scores or rankings.\n\n"
        f"## Eval Case Prompt\n{case['prompt'].strip()}\n\n"
        "## Hard Constraints (from mechanical pre-checks — cannot be overridden)\n"
        f"{constraints_block}\n\n"
        "## Expectations\n" + "\n".join(expectations_lines) + "\n\n"
        f"## Response Under Evaluation\n{response_text.strip()}\n"
    )


def _format_metric(value: Any) -> str:
    return NOT_REPORTED if value is None else str(value)


def _read_json_optional(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def _index_precheck(
    precheck_data: dict[str, Any] | None,
) -> dict[tuple[str, str, str], dict[str, Any]]:
    indexed: dict[tuple[str, str, str], dict[str, Any]] = {}
    if not precheck_data:
        return indexed
    for unit in precheck_data.get("units") or []:
        key = (
            str(unit.get("case_slug", "")),
            str(unit.get("model", "")),
            str(unit.get("condition", "")),
        )
        indexed[key] = unit
    return indexed


def _index_grades(
    grades_data: dict[str, Any] | None,
) -> dict[tuple[str, str, str], list[dict[str, Any]]]:
    indexed: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    if not grades_data:
        return indexed
    for entry in grades_data.get("entries") or []:
        key = (
            str(entry.get("case_slug", "")),
            str(entry.get("model", "")),
            str(entry.get("condition", "")),
        )
        indexed[key] = list(entry.get("results") or [])
    return indexed


def _collect_units(run_dir: Path) -> list[dict[str, Any]]:
    units: list[dict[str, Any]] = []
    for meta_path in sorted(run_dir.rglob("meta.json")):
        unit_dir = meta_path.parent
        rel_parts = unit_dir.relative_to(run_dir).parts
        case_slug = rel_parts[0] if rel_parts else ""
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        units.append({"case_slug": case_slug, "meta": meta})
    return units


def _record_issue(
    label: str,
    failing_models: list[str],
    total_models: int,
    shared: list[str],
    gaps: list[str],
) -> None:
    if not failing_models:
        return
    if len(failing_models) == total_models:
        shared.append(f"{label}（全部受測模型：{', '.join(failing_models)}）")
    else:
        gaps.append(f"{label}（僅 {', '.join(failing_models)}）")


def _compute_attribution(
    cases: list[dict[str, Any]],
    models: list[str],
    grades_idx: dict[tuple[str, str, str], list[dict[str, Any]]],
    precheck_idx: dict[tuple[str, str, str], dict[str, Any]],
) -> tuple[list[str], list[str]]:
    shared: list[str] = []
    gaps: list[str] = []
    if not models:
        return shared, gaps

    for case in cases:
        slug = make_case_slug(case["id"], case.get("name"))
        for exp_idx, exp in enumerate(case["expectations"]):
            failing = [
                model
                for model in models
                if exp_idx < len(grades_idx.get((slug, model, "with_skill")) or [])
                and grades_idx[(slug, model, "with_skill")][exp_idx].get("mark") in ("✘", "部分")
            ]
            label = f"`{slug}` — {normalize_expectation_text(exp)}"
            _record_issue(label, failing, len(models), shared, gaps)

        pre_failing = [
            model
            for model in models
            if (slug, model, "with_skill") in precheck_idx
            and not precheck_idx[(slug, model, "with_skill")].get("passed", True)
        ]
        _record_issue(f"`{slug}` — 機械預檢未通過", pre_failing, len(models), shared, gaps)
    return shared, gaps


def _render_overview(
    meta_summary: dict[str, Any],
    units: list[dict[str, Any]],
    precheck_idx: dict[tuple[str, str, str], dict[str, Any]],
) -> list[str]:
    models: list[str] = meta_summary["models"]
    judge_model: str | None = meta_summary["judge_model"]
    iso_levels = sorted({str(u["meta"].get("isolation_level", "unknown")) for u in units})
    lines = [
        "## 執行總覽",
        "",
        f"- **目標 skill**：`{meta_summary['skill_name']}`",
        f"- **測項數量**：{meta_summary['case_count']}",
        f"- **受測模型**：{', '.join(models) if models else '無'}",
        f"- **隔離等級**：{', '.join(iso_levels) if iso_levels else NOT_REPORTED}",
        f"- **評審模型**：{judge_model if judge_model else '未指定（僅機械預檢）'}",
        "- **計分原則**：只記 `✔`／`✘`／`部分`，不加總成數值總分。",
        "",
        "| 測項 | Agent | 模型 | 條件 | 隔離等級 | Tokens | 耗時 (ms) | 機械預檢 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for unit in units:
        meta = unit["meta"]
        slug = unit["case_slug"]
        model = str(meta.get("model", "default"))
        cond = str(meta.get("condition", ""))
        pre = precheck_idx.get((slug, model, cond))
        pre_label = "未執行" if pre is None else ("✔" if pre.get("passed") else "✘")
        lines.append(
            f"| {slug} | {meta.get('agent', '')} | {model} | {cond} | "
            f"{meta.get('isolation_level', NOT_REPORTED)} | "
            f"{_format_metric(meta.get('tokens'))} | "
            f"{_format_metric(meta.get('duration_ms'))} | {pre_label} |"
        )
    lines.append("")
    if any(u["meta"].get("isolation_level") == "subagent" for u in units):
        lines.extend(
            [
                "> 註：`subagent` 模式可能繼承主專案脈絡（如專案指引檔或已安裝 skill 清單），"
                "對照組非嚴格隔離。",
                "",
            ]
        )
    return lines


def _render_expectation_tables(
    cases: list[dict[str, Any]],
    models: list[str],
    grades_idx: dict[tuple[str, str, str], list[dict[str, Any]]],
) -> list[str]:
    lines = ["## 逐條準則比較", ""]
    for case in cases:
        slug = make_case_slug(case["id"], case.get("name"))
        headers = ["準則"]
        for model in models:
            headers.extend([f"{model} (with)", f"{model} (without)"])
        lines.extend(
            [
                f"### {slug}",
                "",
                "| " + " | ".join(headers) + " |",
                "| " + " | ".join("---" for _ in headers) + " |",
            ]
        )
        for exp_idx, exp in enumerate(case["expectations"]):
            row = [normalize_expectation_text(exp)]
            for model in models:
                for cond in ("with_skill", "without_skill"):
                    rows = grades_idx.get((slug, model, cond)) or []
                    raw = rows[exp_idx].get("mark", "未評") if exp_idx < len(rows) else "未評"
                    row.append(raw if raw in VALID_MARKS else "未評")
            lines.append("| " + " | ".join(row) + " |")
        lines.append("")
    return lines


def _render_blind_section(blind_data: dict[str, Any] | None) -> list[str]:
    if not blind_data or not blind_data.get("pairs"):
        return []
    lines = [
        "## 盲測比較（2× 位置對調）",
        "",
        "| 測項 | 配對 | A | B | Pass 1 (A,B) | Pass 2 (B,A) | 結果 | 備註 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for pair in blind_data["pairs"]:
        ab_win = str(pair.get("ab_winner", "tie"))
        ba_win = str(pair.get("ba_winner", "tie"))
        winner = aggregate_blind_pair(ab_win, ba_win)
        if winner == "A":
            outcome = f"A 勝（{pair.get('a_label', 'A')}）"
        elif winner == "B":
            outcome = f"B 勝（{pair.get('b_label', 'B')}）"
        else:
            outcome = "平"
        lines.append(
            f"| {pair.get('case_slug', '')} | {pair.get('kind', 'within-model')} | "
            f"{pair.get('a_label', 'A')} | {pair.get('b_label', 'B')} | "
            f"{ab_win} | {ba_win} | {outcome} | {pair.get('notes', '')} |"
        )
    lines.append("")
    return lines


def _render_attribution(shared: list[str], gaps: list[str]) -> list[str]:
    lines = ["## 失敗歸因摘要", "", "### 偏向規則寫得不夠清楚（所有受測模型共通）"]
    if shared:
        lines.extend(f"- {item}" for item in shared)
    else:
        lines.append("- （無共通失敗項）")
    lines.extend(["", "### 偏向模型能力上限（僅部分模型）"])
    if gaps:
        lines.extend(f"- {item}" for item in gaps)
    else:
        lines.append("- （無單一模型差異項）")
    lines.append("")
    return lines


def generate_report(
    run_dir: Path,
    evals_path: Path,
    output_path: Path | None = None,
    judge_model: str | None = None,
) -> str:
    """Build report.md from run artifacts without numeric total scores."""
    data = load_and_validate_evals(evals_path)
    cases = data["evals"]
    units = _collect_units(run_dir)
    precheck_idx = _index_precheck(_read_json_optional(run_dir / "precheck.json"))
    grades_idx = _index_grades(_read_json_optional(run_dir / "grades.json"))
    models = sorted({str(u["meta"].get("model", "default")) for u in units})

    lines = [f"# Skill Evaluation Report: {data['skill_name']}", ""]
    if is_same_family_judge(judge_model, models) and judge_model:
        fam = detect_model_family(judge_model)
        lines.extend(
            [
                f"> **⚠ 同源評審風險提醒**：評審模型 `{judge_model}` 與受測模型同屬 `{fam}` 家族。"
                "結果可能存在自我偏好偏誤，建議改用異源評審或進行人工覆核。",
                "",
            ]
        )

    overview_meta = {
        "skill_name": data["skill_name"],
        "case_count": len(cases),
        "models": models,
        "judge_model": judge_model,
    }
    lines.extend(_render_overview(overview_meta, units, precheck_idx))
    lines.extend(_render_expectation_tables(cases, models, grades_idx))
    lines.extend(_render_blind_section(_read_json_optional(run_dir / "blind.json")))
    lines.extend(
        _render_attribution(*_compute_attribution(cases, models, grades_idx, precheck_idx))
    )

    report_text = "\n".join(lines)
    (output_path or (run_dir / "report.md")).write_text(report_text, encoding="utf-8")
    return report_text


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a score-free Markdown evaluation report."
    )
    parser.add_argument("--evals", required=True)
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--output")
    parser.add_argument("--judge-model")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    target = resolve_output_target(args.output, args.run_dir, "report.md")
    try:
        generate_report(
            Path(args.run_dir).resolve(),
            Path(args.evals).resolve(),
            Path(args.output).resolve() if args.output else None,
            judge_model=args.judge_model,
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f"Report written to {target.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
