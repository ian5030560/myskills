"""Mechanical checks of evaluate-paper reports produced by run.sh.

Usage: python check.py --dir test-papers/output/compare
Each sub-folder of --dir that holds an appraisal.md is one run.
"""
import argparse
import codecs
import json
import re
import sys
from pathlib import Path

LABELS = ("主報告", "背景", "比較", "暫不使用")


def read_text(path):
    return path.read_text(encoding="utf-8-sig")


def read_run_json(path):
    """Read claude's --output-format json file; UTF-16 files come from PowerShell's > redirect."""
    raw = path.read_bytes()
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return json.loads(raw.decode("utf-16"))
    return json.loads(raw.decode("utf-8-sig"))


def print_run_stats(run_dir):
    path = run_dir / "run.json"
    if not path.exists():
        return
    try:
        data = read_run_json(path)
    except (ValueError, OSError) as error:
        print(f"  run.json 無法讀取：{error}")
        return
    seconds = round(data.get("duration_ms", 0) / 1000)
    print(f"  成本 USD：{data.get('total_cost_usd')}  回合：{data.get('num_turns')}  耗時：{seconds} 秒")


def find_label(text):
    match = re.search(r"\*\*(" + "|".join(LABELS) + r")\*\*", text)
    return match.group(1) if match else None


def first_h2(text):
    match = re.search(r"(?m)^## (.+)$", text)
    return match.group(1) if match else ""


def check_report(text):
    """Return a list of (ok, message) pairs, one per rule that a plain text search can decide.

    Rule 4 (no scores) and the JIF wording of rule 8 are left to the skill's own self-check and
    the manual rubric: matching Chinese phrasing with regular expressions kept giving false alarms.
    """
    has_mcp = "來源：MCP" in text
    return [
        ("結論" in first_h2(text), "規則 1：第一個 ## 區段是結論"),
        ("仍需確認" in text, "規則 5：有「仍需確認」"),
        (not re.search(r"(?i)not retracted|沒有被撤稿|未被撤稿", text),
         "規則 8：撤稿用語（不寫「未被撤稿」）"),
        (has_mcp or "未取得" in text, "規則 9：缺的指標寫「未取得」"),
        (not re.search(r"(?m)^\| *#", text), "規則 12：沒有檢查表表格"),
        (not re.search(r"[\w.-]+@[\w-]+\.[\w.]+", text)
         and not re.search(r"(?i)mailto\s*[:=]\s*\S|api[_-]?key\s*[:=]\s*\S{8,}", text),
         "規則 16：沒有 email 或金鑰"),
    ]


def stopped_at_first_gate(label, text):
    """A short report (unrelated paper): 暫不使用 whose reason says it stopped at the first gate."""
    return label == "暫不使用" and "第一關" in text


def check_metrics(run_dir):
    """Return (state, message): state is ok, warn, fail or skip. metrics.json is the evidence."""
    path = run_dir / "metrics.json"
    if not path.exists():
        return "fail", "沒有 metrics.json（沒有取得指標與撤稿結果）"
    try:
        retraction = json.loads(path.read_text(encoding="utf-8-sig"))["retraction"]
        status = retraction["status"]
    except (ValueError, OSError, KeyError, TypeError) as error:
        return "fail", f"metrics.json 無法讀取或缺少撤稿結果：{error!r}"
    if status == "unknown":
        failed = "、".join(retraction.get("failed_sources", [])) or "不明"
        return "warn", f"撤稿狀態 unknown，查詢失敗的來源：{failed}"
    return "ok", f"撤稿狀態 {status}"


def print_metrics_result(run_dir, label, text):
    """Print the metrics line; return True when it counts as a failure."""
    if stopped_at_first_gate(label, text):
        print("  ➖ 指標與撤稿：報告停在第一關，不檢查")
        return False
    state, message = check_metrics(run_dir)
    mark = {"ok": "✔", "warn": "⚠", "fail": "✘"}[state]
    print(f"  {mark} 指標與撤稿：{message}")
    return state == "fail"


def model_of(run_name):
    """haiku-2 -> haiku; a name without a numeric suffix is its own model."""
    return re.sub(r"-\d+$", "", run_name)


def print_consistency(labels_by_run):
    by_model = {}
    for run_name, label in labels_by_run.items():
        by_model.setdefault(model_of(run_name), set()).add(label)
    print("=== 各模型標記是否一致 ===")
    for model, labels in sorted(by_model.items()):
        ordered = sorted(labels, key=lambda label: LABELS.index(label) if label else len(LABELS))
        joined = "、".join(label or "無標記" for label in ordered)
        state = "一致" if len(labels) == 1 else "不一致"
        print(f"  {model}：標記{state}（{joined}）")


def find_runs(root):
    """A run is a sub-folder with an appraisal.md or a run.json (a failed run has only run.json)."""
    return sorted(d for d in root.iterdir()
                  if d.is_dir() and ((d / "appraisal.md").exists() or (d / "run.json").exists()))


def check_run(run_dir):
    """Print one run's results; return (label, failed)."""
    print(f"=== {run_dir.name} ===")
    print_run_stats(run_dir)
    report = run_dir / "appraisal.md"
    if not report.exists():
        print("  ✘ 沒有 appraisal.md")
        return None, True
    text = read_text(report)
    label = find_label(text)
    print(f"  用途標記：{label or '無標記'}")
    failed = False
    for ok, message in [(label is not None, "規則 1：有用途標記")] + check_report(text):
        print(f"  {'✔' if ok else '✘'} {message}")
        failed = failed or not ok
    failed = print_metrics_result(run_dir, label, text) or failed
    return label, failed


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", required=True)
    args = parser.parse_args()
    runs = find_runs(Path(args.dir))
    if not runs:
        print(f"找不到任何執行結果（需要含 appraisal.md 或 run.json 的子資料夾）：{args.dir}")
        return 1
    failed = False
    labels_by_run = {}
    for run_dir in runs:
        label, run_failed = check_run(run_dir)
        labels_by_run[run_dir.name] = label
        failed = failed or run_failed
    print_consistency(labels_by_run)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
