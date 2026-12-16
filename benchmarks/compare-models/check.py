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


def jif_misnamed(text):
    """2yr_mean_citedness must not be called plain JIF on the same line (rule 8).

    A line passes when at least one JIF on it is qualified (JIF 類、JIF 式、類 JIF、JIF-style)
    or follows a denial (不是 Clarivate 的 JIF、不可與 JIF 比較). Reports often name the real JIF
    plainly on the same line ("JIF 未取得，citedness 是 JIF 式數字，不是 JIF").
    """
    for line in text.splitlines():
        if "2yr_mean_citedness" not in line:
            continue
        mentions = list(re.finditer(r"(?<![\w-])JIF(?![-\w])", line))
        if mentions and not any(_jif_qualified(line, m) for m in mentions):
            return True
    return False


DENIAL_WINDOW = 30  # characters before a JIF where "不是 Clarivate 的 JIF" counts as a denial
QUALIFIER_WINDOW = 8  # characters after a JIF where a qualifier such as " 類數字" is looked for


def _jif_qualified(line, match):
    """True when this JIF is qualified (JIF 類/型/式, 類 JIF) or follows a denial (不是、不可)."""
    before = line[max(0, match.start() - DENIAL_WINDOW):match.start()]
    after = line[match.end():match.end() + QUALIFIER_WINDOW]
    return bool(re.match(r" ?[類型式]", after) or re.search(r"類 ?$|不是|不可|不能", before))


# Rule 4: a score or star rating given to the paper. "綜合分析" is not a score, and neither is
# "整體分數（Table 1–3）", which cites the paper's own results.
SCORE_PATTERN = (
    r"總分|[★☆]{2}|\d+\s*/\s*\d+\s*分"
    r"|(整體|綜合|品質|總體)(評)?分(?![析類別布層組歧配])(?!數?[（(])"
)


def check_report(text):
    """Return a list of (ok, message) pairs, one per mechanical rule."""
    has_mcp = "來源：MCP" in text
    return [
        ("結論" in first_h2(text), "規則 1：第一個 ## 區段是結論"),
        (not re.search(SCORE_PATTERN, text),
         "規則 4：沒有分數或星等"),
        ("仍需確認" in text, "規則 5：有「仍需確認」"),
        (not re.search(r"(?i)not retracted|沒有被撤稿|未被撤稿", text)
         and not jif_misnamed(text),
         "規則 8：指標用語（撤稿、JIF）"),
        (has_mcp or "未取得" in text, "規則 9：缺的指標寫「未取得」"),
        (not re.search(r"(?m)^\| *#", text), "規則 12：沒有檢查表表格"),
        (not re.search(r"[\w.-]+@[\w-]+\.[\w.]+", text)
         and not re.search(r"(?i)mailto\s*[:=]\s*\S|api[_-]?key\s*[:=]\s*\S{8,}", text),
         "規則 16：沒有 email 或金鑰"),
    ]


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
