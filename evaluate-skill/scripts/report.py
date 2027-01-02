"""Two-stage grading helpers, 2x position-swap aggregation, and score-free report."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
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
OPENROUTER_MODELS_URL = "https://openrouter.ai/api/v1/models"
_ONLINE_FAMILY_CACHE: dict[str, str] | None = None

_FAMILY_RULES = (
    ("anthropic", ("claude", "sonnet", "opus", "haiku")),
    ("openai", ("gpt", "codex")),
    ("google", ("gemini", "palm", "bard")),
    ("meta", ("llama",)),
    ("alibaba", ("qwen",)),
    ("deepseek", ("deepseek",)),
)


def _fetch_online_model_families(timeout: float = 3.0) -> dict[str, str]:
    """Fetch public keyless model-id -> provider-family mapping, or {} on error."""
    global _ONLINE_FAMILY_CACHE  # pylint: disable=global-statement
    if _ONLINE_FAMILY_CACHE is not None:
        return _ONLINE_FAMILY_CACHE
    mapping: dict[str, str] = {}
    try:
        req = urllib.request.Request(
            OPENROUTER_MODELS_URL,
            headers={"Accept": "application/json", "User-Agent": "evaluate-skill"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        items = payload.get("data") if isinstance(payload, dict) else None
        for item in items if isinstance(items, list) else ():
            if not isinstance(item, dict):
                continue
            model_id = str(item.get("id") or "").strip().lower()
            if "/" not in model_id:
                continue
            provider, short_name = model_id.split("/", 1)
            if provider:
                mapping[model_id] = provider
                mapping.setdefault(short_name, provider)
    except (OSError, TimeoutError, ValueError, TypeError, AttributeError, urllib.error.URLError):
        mapping = {}
    _ONLINE_FAMILY_CACHE = mapping
    return mapping


def detect_model_family(
    model_name: str,
    online_families: dict[str, str] | None = None,
) -> str:
    """Resolve model family online-first, falling back to local heuristic rules."""
    lower = model_name.strip().lower()
    if not lower or lower == "default":
        return "unknown"
    registry = _fetch_online_model_families() if online_families is None else online_families
    if lower in registry:
        return registry[lower]
    if "/" in lower:
        short_name = lower.split("/", 1)[1]
        if short_name in registry:
            return registry[short_name]
    if re.search(r"(^|[^a-z0-9])o\d+([^a-z0-9]|$)", lower):
        return "openai"
    for family, keywords in _FAMILY_RULES:
        for kw in keywords:
            if re.search(rf"(^|[^a-z0-9]){re.escape(kw)}([^a-z0-9]|$|\d)", lower):
                return family
    return "unknown"


def is_same_family_judge(
    judge_model: str | None,
    tested_models: list[str],
    online_families: dict[str, str] | None = None,
) -> bool:
    """Return True if judge_model belongs to the same family as any tested model."""
    if not judge_model:
        return False
    judge_family = detect_model_family(judge_model, online_families=online_families)
    if judge_family == "unknown":
        return False
    return any(
        detect_model_family(model, online_families=online_families) == judge_family
        for model in tested_models
    )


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
    raise ValueError(f"Invalid blind winner value: {winner!r}")


def aggregate_blind_pair(ab_winner: str, ba_winner: str) -> str:
    """Aggregate two position-swapped passes into canonical 'A', 'B', or 'tie'."""
    pass1 = _unswap_positional(ab_winner, swapped=False)
    pass2 = _unswap_positional(ba_winner, swapped=True)
    if pass1 == pass2 and pass1 in ("A", "B"):
        return pass1
    return "tie"


def _format_metric(value: Any) -> str:
    return NOT_REPORTED if value is None else str(value)


def _read_json_optional(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def _index_precheck(
    precheck_data: dict[str, Any] | None,
    alias_map: dict[str, str] | None = None,
) -> dict[tuple[str, str, str, str], dict[str, Any]]:
    indexed: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    if not precheck_data:
        return indexed
    aliases = alias_map or {}
    for unit in precheck_data.get("units") or []:
        raw_slug = str(unit.get("case_slug", ""))
        key = (
            aliases.get(raw_slug, raw_slug),
            str(unit.get("agent", "")),
            str(unit.get("model") or "default"),
            str(unit.get("condition", "")),
        )
        indexed[key] = unit
    return indexed


def _index_grades(
    grades_data: dict[str, Any] | None,
    alias_map: dict[str, str] | None = None,
) -> dict[tuple[str, str, str, str], list[dict[str, Any]]]:
    indexed: dict[tuple[str, str, str, str], list[dict[str, Any]]] = {}
    if not grades_data:
        return indexed
    aliases = alias_map or {}
    for entry in grades_data.get("entries") or []:
        raw_slug = str(entry.get("case_slug", ""))
        key = (
            aliases.get(raw_slug, raw_slug),
            str(entry.get("agent", "")),
            str(entry.get("model") or "default"),
            str(entry.get("condition", "")),
        )
        indexed[key] = list(entry.get("results") or [])
    return indexed


def _collect_units(run_dir: Path) -> list[dict[str, Any]]:
    units: list[dict[str, Any]] = []
    for meta_path in sorted(run_dir.rglob("meta.json")):
        unit_dir = meta_path.parent
        rel_dir = unit_dir.relative_to(run_dir)
        case_slug = rel_dir.parts[0] if rel_dir.parts else ""
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        units.append({"case_slug": case_slug, "rel_dir": rel_dir.as_posix(), "meta": meta})
    return units


def _record_issue(
    label: str,
    failing_models: list[str],
    evaluated_count: int,
    buckets: dict[str, list[str]],
    total_models: int,
) -> None:
    if not failing_models:
        return
    if evaluated_count <= 1:
        suffix = (
            f"（僅 1 組已評：{', '.join(failing_models)}）"
            if total_models > 1
            else f"（{', '.join(failing_models)}）"
        )
        buckets["single"].append(f"{label}{suffix}")
    elif len(failing_models) == evaluated_count:
        buckets["shared"].append(f"{label}（全部已評模型：{', '.join(failing_models)}）")
    else:
        buckets["gaps"].append(f"{label}（僅 {', '.join(failing_models)}）")


def _precheck_label(pre: dict[str, Any] | None) -> str:
    if pre is None:
        return "未執行"
    if not pre.get("passed"):
        return "✘"
    exp_refs = (pre.get("checks") or {}).get("expected_references") or {}
    if exp_refs.get("status") == "not_reported":
        return "未回傳"
    return "✔"


def _compute_attribution(
    cases: list[dict[str, Any]],
    agent_models: list[tuple[str, str]],
    grades_idx: dict[tuple[str, str, str, str], list[dict[str, Any]]],
    precheck_idx: dict[tuple[str, str, str, str], dict[str, Any]],
) -> dict[str, list[str]]:
    buckets: dict[str, list[str]] = {"shared": [], "gaps": [], "single": []}
    if not agent_models:
        return buckets

    total = len(agent_models)
    for case in cases:
        slug = make_case_slug(case["id"], case.get("name"))
        for exp_idx, exp in enumerate(case["expectations"]):
            evaluated = [
                (agent, model)
                for agent, model in agent_models
                if exp_idx < len(grades_idx.get((slug, agent, model, "with_skill")) or [])
                and grades_idx[(slug, agent, model, "with_skill")][exp_idx].get("mark")
                in VALID_MARKS
            ]
            failing = [
                f"{agent}/{model}"
                for agent, model in evaluated
                if grades_idx[(slug, agent, model, "with_skill")][exp_idx].get("mark")
                in ("✘", "部分")
            ]
            label = f"`{slug}` — {normalize_expectation_text(exp)}"
            _record_issue(label, failing, len(evaluated), buckets, total)

        pre_evaluated = [
            (agent, model)
            for agent, model in agent_models
            if (slug, agent, model, "with_skill") in precheck_idx
            and _precheck_label(precheck_idx[(slug, agent, model, "with_skill")]) != "未回傳"
        ]
        pre_failing = [
            f"{agent}/{model}"
            for agent, model in pre_evaluated
            if not precheck_idx[(slug, agent, model, "with_skill")].get("passed", True)
        ]
        _record_issue(
            f"`{slug}` — 機械預檢未通過", pre_failing, len(pre_evaluated), buckets, total
        )
    return buckets


def _collect_overview_notes(
    units: list[dict[str, Any]],
    precheck_idx: dict[tuple[str, str, str, str], dict[str, Any]],
) -> tuple[list[str], list[str]]:
    detail_lines: list[str] = []
    note_lines: list[str] = []
    for unit in units:
        meta = unit["meta"]
        prefix = (
            f"- `{unit['case_slug']}`（`{meta.get('agent', '')}/{meta.get('model', 'default')}` "
            f"/ `{meta.get('condition', '')}`）："
        )
        key = (
            unit["case_slug"],
            str(meta.get("agent", "")),
            str(meta.get("model", "default")),
            str(meta.get("condition", "")),
        )
        pre = precheck_idx.get(key)
        if pre is not None:
            for constraint in pre.get("hard_constraints") or []:
                detail_lines.append(f"{prefix}{constraint}")
            exp_refs = (pre.get("checks") or {}).get("expected_references") or {}
            if exp_refs.get("status") == "not_reported":
                detail_lines.append(f"{prefix}`references_read` 未回傳")
        extras: list[str] = []
        if meta.get("exit_code") not in (None, 0):
            extras.append(f"exit_code={meta.get('exit_code')}")
        notes = str(meta.get("notes") or "").strip()
        if notes:
            extras.append(notes)
        if extras:
            note_lines.append(f"{prefix}{'；'.join(extras)}")
    return detail_lines, note_lines


def _render_overview(
    meta_summary: dict[str, Any],
    units: list[dict[str, Any]],
    precheck_idx: dict[tuple[str, str, str, str], dict[str, Any]],
) -> list[str]:
    pair_labels: list[str] = [f"{a}/{m}" for a, m in meta_summary["agent_models"]]
    judge_model: str | None = meta_summary["judge_model"]
    iso_levels = sorted({_format_metric(u["meta"].get("isolation_level")) for u in units})
    skipped_slugs: list[str] = meta_summary.get("skipped_slugs") or []
    lines = [
        "## 執行總覽",
        "",
        f"- **目標 skill**：`{meta_summary['skill_name']}`",
        f"- **測項數量**：{meta_summary['case_count']}",
    ]
    if skipped_slugs:
        suffix = (
            f"（共 {len(skipped_slugs)} 項，已由 `--all-cases` 展開全表）"
            if meta_summary.get("all_cases")
            else f"（共 {len(skipped_slugs)} 項，預設略過展開；加上 `--all-cases` 可顯示全表）"
        )
        lines.append(f"- **未執行測項**：{', '.join(skipped_slugs)}{suffix}")
    lines.extend(
        [
            f"- **受測模型**：{', '.join(pair_labels) if pair_labels else '無'}",
            f"- **隔離等級**：{', '.join(iso_levels) if iso_levels else NOT_REPORTED}",
            f"- **評審模型**：{judge_model if judge_model else '未指定（僅機械預檢）'}",
            "- **計分原則**：只記 `✔`／`✘`／`部分`，不加總成數值總分。",
            "",
            "| 測項 | Agent | 模型 | 條件 | 隔離等級 | Tokens | 耗時 (ms) | 機械預檢 |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for unit in units:
        meta = unit["meta"]
        key = (
            unit["case_slug"],
            str(meta.get("agent", "")),
            str(meta.get("model", "default")),
            str(meta.get("condition", "")),
        )
        lines.append(
            f"| {key[0]} | {key[1]} | {key[2]} | {key[3]} | "
            f"{_format_metric(meta.get('isolation_level'))} | "
            f"{_format_metric(meta.get('tokens'))} | "
            f"{_format_metric(meta.get('duration_ms'))} | "
            f"{_precheck_label(precheck_idx.get(key))} |"
        )
    lines.append("")
    detail_lines, note_lines = _collect_overview_notes(units, precheck_idx)
    if detail_lines:
        lines.extend(["### 機械預檢明細", "", *detail_lines, ""])
    if note_lines:
        lines.extend(["### 執行異常與備註", "", *note_lines, ""])
    if any(u["meta"].get("isolation_level") == "subagent" for u in units):
        lines.extend(
            [
                "> 註：`subagent` 模式可能繼承主專案脈絡（如專案指引檔或已安裝 skill 清單），"
                "對照組非嚴格隔離。",
                "",
            ]
        )
    return lines


def _collect_case_highlights(
    slug: str,
    agent_models: list[tuple[str, str]],
    precheck_idx: dict[tuple[str, str, str, str], dict[str, Any]],
) -> list[str]:
    highlights: list[str] = []
    for agent, model in agent_models:
        for cond in ("with_skill", "without_skill"):
            pre = precheck_idx.get((slug, agent, model, cond))
            if not pre:
                continue
            for constraint in pre.get("hard_constraints") or []:
                highlights.append(f"`{agent}/{model}` `{cond}`：{constraint}")
            exp_refs = (pre.get("checks") or {}).get("expected_references") or {}
            if exp_refs.get("status") == "not_reported":
                highlights.append(f"`{agent}/{model}` `{cond}`：`references_read` 未回傳")
    return highlights


def _build_expectation_row(
    slug: str,
    exp_idx: int,
    exp_text: str,
    agent_models: list[tuple[str, str]],
    grades_idx: dict[tuple[str, str, str, str], list[dict[str, Any]]],
) -> tuple[list[str], list[str]]:
    row = [exp_text]
    evidence_lines: list[str] = []
    for agent, model in agent_models:
        for cond in ("with_skill", "without_skill"):
            rows = grades_idx.get((slug, agent, model, cond)) or []
            entry = rows[exp_idx] if exp_idx < len(rows) else {}
            raw = entry.get("mark", "未評")
            row.append(raw if raw in VALID_MARKS else "未評")
            ev = str(entry.get("evidence") or "").strip()
            if ev:
                evidence_lines.append(f"- `{agent}/{model}` / `{cond}` — {exp_text}：{ev}")
    return row, evidence_lines


def _render_single_case_table(
    case: dict[str, Any],
    agent_models: list[tuple[str, str]],
    grades_idx: dict[tuple[str, str, str, str], list[dict[str, Any]]],
    precheck_idx: dict[tuple[str, str, str, str], dict[str, Any]],
) -> list[str]:
    slug = make_case_slug(case["id"], case.get("name"))
    headers = ["準則"]
    for agent, model in agent_models:
        headers.extend([f"{agent}/{model} (with)", f"{agent}/{model} (without)"])
    lines = [f"### {slug}", ""]
    highlights = _collect_case_highlights(slug, agent_models, precheck_idx)
    if highlights:
        lines.extend([f"> 機械預檢重點：{'；'.join(highlights)}", ""])
    lines.extend(
        [
            "| " + " | ".join(headers) + " |",
            "| " + " | ".join("---" for _ in headers) + " |",
        ]
    )
    evidence_lines: list[str] = []
    for exp_idx, exp in enumerate(case["expectations"]):
        row, evs = _build_expectation_row(
            slug, exp_idx, normalize_expectation_text(exp), agent_models, grades_idx
        )
        lines.append("| " + " | ".join(row) + " |")
        evidence_lines.extend(evs)
    lines.append("")
    if evidence_lines:
        lines.extend(["**證據摘錄**", "", *evidence_lines, ""])
    return lines


def _render_expectation_tables(
    cases: list[dict[str, Any]],
    agent_models: list[tuple[str, str]],
    grades_idx: dict[tuple[str, str, str, str], list[dict[str, Any]]],
    precheck_idx: dict[tuple[str, str, str, str], dict[str, Any]],
) -> list[str]:
    lines = ["## 逐條準則比較", ""]
    for case in cases:
        lines.extend(_render_single_case_table(case, agent_models, grades_idx, precheck_idx))
    return lines


def _render_evidence_paths(
    run_dir: Path, units: list[dict[str, Any]], output_file: Path
) -> list[str]:
    base_dir = output_file.parent
    lines = ["## 證據路徑", ""]
    for name in ("precheck.json", "grades.json", "blind.json"):
        target = run_dir / name
        if target.is_file():
            rel = os.path.relpath(target, base_dir).replace("\\", "/")
            lines.append(f"- [`{name}`]({rel})")
    for unit in units:
        rel_dir = os.path.relpath(run_dir / unit["rel_dir"], base_dir).replace("\\", "/")
        meta = unit["meta"]
        label = (
            f"{unit['case_slug']} / {meta.get('agent', '')}/{meta.get('model', 'default')} "
            f"/ {meta.get('condition', '')}"
        )
        lines.append(
            f"- {label}：[`response.md`]({rel_dir}/response.md)、"
            f"[`meta.json`]({rel_dir}/meta.json)"
        )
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


def _render_attribution(buckets: dict[str, list[str]]) -> list[str]:
    lines = ["## 失敗歸因摘要", "", "### 偏向規則寫得不夠清楚（全部已評模型共通）"]
    if buckets["shared"]:
        lines.extend(f"- {item}" for item in buckets["shared"])
    else:
        lines.append("- （無共通失敗項）")
    lines.extend(["", "### 偏向模型能力上限（僅部分模型）"])
    if buckets["gaps"]:
        lines.extend(f"- {item}" for item in buckets["gaps"])
    else:
        lines.append("- （無單一模型差異項）")
    if buckets["single"]:
        lines.extend(["", "### 單一受測模型（無法區分規則或模型上限）"])
        lines.extend(f"- {item}" for item in buckets["single"])
    lines.append("")
    return lines


def _partition_cases(
    cases: list[dict[str, Any]], units: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[str]]:
    executed_slugs = {u["case_slug"] for u in units}
    executed_ids = {
        str(u["meta"].get("case_id")) for u in units if u["meta"].get("case_id") is not None
    }
    executed_cases: list[dict[str, Any]] = []
    skipped_slugs: list[str] = []
    for case in cases:
        slug = make_case_slug(case["id"], case.get("name"))
        if slug in executed_slugs or str(case["id"]) in executed_ids:
            executed_cases.append(case)
        else:
            skipped_slugs.append(slug)
    return executed_cases, skipped_slugs


def _build_slug_aliases(
    cases: list[dict[str, Any]], units: list[dict[str, Any]]
) -> dict[str, str]:
    id_to_slug = {str(c["id"]): make_case_slug(c["id"], c.get("name")) for c in cases}
    aliases: dict[str, str] = {}
    for unit in units:
        case_id = unit["meta"].get("case_id")
        if case_id is not None and str(case_id) in id_to_slug:
            canonical = id_to_slug[str(case_id)]
            if unit["case_slug"] != canonical:
                aliases[unit["case_slug"]] = canonical
                unit["case_slug"] = canonical
    return aliases


def _load_run_state(
    run_dir: Path, cases: list[dict[str, Any]]
) -> tuple[
    list[dict[str, Any]],
    dict[tuple[str, str, str, str], dict[str, Any]],
    dict[tuple[str, str, str, str], list[dict[str, Any]]],
]:
    units = _collect_units(run_dir)
    aliases = _build_slug_aliases(cases, units)
    precheck_idx = _index_precheck(_read_json_optional(run_dir / "precheck.json"), aliases)
    grades_idx = _index_grades(_read_json_optional(run_dir / "grades.json"), aliases)
    return units, precheck_idx, grades_idx


def generate_report(
    run_dir: Path,
    evals_path: Path,
    output_path: Path | None = None,
    judge_model: str | None = None,
    all_cases: bool = False,
) -> str:
    """Build report.md from run artifacts without numeric total scores."""
    data = load_and_validate_evals(evals_path)
    units, precheck_idx, grades_idx = _load_run_state(run_dir, data["evals"])
    agent_models = sorted(
        {(str(u["meta"].get("agent", "")), str(u["meta"].get("model", "default"))) for u in units}
    )
    executed_cases, skipped_slugs = _partition_cases(data["evals"], units)
    out_file = output_path or (run_dir / "report.md")

    lines = [f"# Skill Evaluation Report: {data['skill_name']}", ""]
    if judge_model and is_same_family_judge(judge_model, [m for _, m in agent_models]):
        lines.extend(
            [
                f"> **⚠ 同源評審風險提醒**：評審模型 `{judge_model}` 與受測模型同屬 "
                f"`{detect_model_family(judge_model)}` 家族。"
                "結果可能存在自我偏好偏誤，建議改用異源評審或進行人工覆核。",
                "",
            ]
        )

    lines.extend(
        _render_overview(
            {
                "skill_name": data["skill_name"],
                "case_count": len(data["evals"]),
                "skipped_slugs": skipped_slugs,
                "all_cases": all_cases,
                "agent_models": agent_models,
                "judge_model": judge_model,
            },
            units,
            precheck_idx,
        )
    )
    rendered_cases = data["evals"] if all_cases else executed_cases
    lines.extend(_render_expectation_tables(rendered_cases, agent_models, grades_idx, precheck_idx))
    lines.extend(_render_blind_section(_read_json_optional(run_dir / "blind.json")))
    lines.extend(
        _render_attribution(
            _compute_attribution(rendered_cases, agent_models, grades_idx, precheck_idx)
        )
    )
    lines.extend(_render_evidence_paths(run_dir, units, out_file))
    out_file.write_text("\n".join(lines), encoding="utf-8")
    return "\n".join(lines)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a score-free Markdown evaluation report."
    )
    parser.add_argument("--evals", required=True)
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--output")
    parser.add_argument("--judge-model")
    parser.add_argument(
        "--all-cases",
        action="store_true",
        help="Include unexecuted cases in expectation tables.",
    )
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
            all_cases=args.all_cases,
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f"Report written to {target.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
