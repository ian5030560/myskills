#!/usr/bin/env bash
# Run evaluate-paper through `claude -p` on several models and save each run under
# test-papers/output/compare/<model>-<n>/ (run.json, time.txt; the model writes appraisal.md there).
# Run from the repo root. Then: python benchmarks/compare-models/check.py --dir test-papers/output/compare
#
# Usage: benchmarks/compare-models/run.sh [--models opus,sonnet,haiku] [--runs 1] [--pdf test-papers/cs.pdf]
#                                         [--question "..."] [--out test-papers/output/compare]
set -euo pipefail

models="opus,sonnet,haiku"
runs=1
pdf="test-papers/cs.pdf"
question="要怎麼處理影像在記憶系統中？（AI 代理的記憶系統裡，影像要怎麼存、怎麼整理、怎麼取回）"
out="test-papers/output/compare"

while [ $# -gt 0 ]; do
  case "$1" in
    --models) models="$2"; shift 2 ;;
    --runs) runs="$2"; shift 2 ;;
    --pdf) pdf="$2"; shift 2 ;;
    --question) question="$2"; shift 2 ;;
    --out) out="$2"; shift 2 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

export PYTHONUTF8=1
IFS=',' read -r -a model_list <<< "$models"

for model in "${model_list[@]}"; do
  for n in $(seq 1 "$runs"); do
    dir="$out/$model-$n"
    mkdir -p "$dir"
    # A rerun must not leave an earlier report behind for check.py to pass.
    rm -f "$dir/appraisal.md" "$dir/metrics.json" "$dir/run.json" "$dir/time.txt"
    prompt="請先讀 evaluate-paper/SKILL.md，並完全照它的步驟判讀 $pdf。
- 研究問題：$question
- 報告語言：中文
- 工作資料夾請用 $dir （metrics.json 與 appraisal.md 都放在這裡，不要用別的位置）
- 中途不要詢問我任何問題，直接做完。照 SKILL.md 步驟 7 在對話中顯示（最後一行給路徑並詢問是否存到 output-dir）。我不會回覆，所以不要存到 output-dir，問完就結束。
- 題名查詢若出現多個候選，選與 PDF 首頁 DOI 或版本最相符的那一筆，並在 appraisal.md 裡說明你怎麼選。"
    echo "=== $model run $n ==="
    start=$(date +%s)
    status=0
    # Models sometimes dump a long PDF's text with their own script and search it; SKILL.md
    # allows that, so the simple commands they use for it are allowed too. Bash(python:*)
    # already lets them run any code, so these add no new reach.
    claude -p "$prompt" --model "$model" --output-format json \
      --permission-mode acceptEdits \
      --allowedTools "Read" "Write" "Edit" "Glob" "Grep" "Bash(python:*)" "Bash(cd:*)" "PowerShell(python:*)" \
        "Bash(mkdir:*)" "Bash(cp:*)" "Bash(cat:*)" "Bash(ls:*)" "Bash(grep:*)" "Bash(sed:*)" \
        "Bash(head:*)" "Bash(tail:*)" "Bash(wc:*)" "Bash(which:*)" \
        "PowerShell(New-Item:*)" "PowerShell(Get-Command:*)" \
      --max-turns 60 < /dev/null > "$dir/run.json" || status=$?
    echo "$(( $(date +%s) - start )) 秒，結束碼 $status" | tee "$dir/time.txt"
  done
done

echo "完成。接著執行：python benchmarks/compare-models/check.py --dir $out"
