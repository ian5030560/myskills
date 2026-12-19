import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "benchmarks" / "compare-models" / "check.py"

GOOD_REPORT = """# 範例論文 — 判讀報告
> 研究問題：範例

## 結論
**比較**：內容判斷第 2 項與第 3 項決定。

### 仍需確認
- 未取得：JIF 與 CiteScore。

## 文章身分卡
- 書目：範例

## 外部評估
### 檢查表
沒有適用的標準檢查表。
### 外部指標
- 撤稿：查無撤稿紀錄。

## 內容判斷
1. **來源與版本能否核對：ok。**
"""


GOOD_METRICS = {"retraction": {"status": "no_record_found", "failed_sources": [], "complete": True}}


def make_run(root, name, report=GOOD_REPORT, run_json=None, metrics=GOOD_METRICS):
    """metrics: a dict written as metrics.json, a str written verbatim, or None for no file."""
    run_dir = Path(root) / name
    run_dir.mkdir(parents=True, exist_ok=True)
    if report is not None:
        (run_dir / "appraisal.md").write_text(report, encoding="utf-8")
    if run_json is not None:
        (run_dir / "run.json").write_text(json.dumps(run_json), encoding="utf-8")
    if metrics is not None:
        text = metrics if isinstance(metrics, str) else json.dumps(metrics)
        (run_dir / "metrics.json").write_text(text, encoding="utf-8")
    return run_dir


def run_check(root, *args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--dir", str(root), *args],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )


@pytest.fixture
def compare_dir(tmp_path):
    return tmp_path
