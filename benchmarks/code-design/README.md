# code-design 評估案例集（輕量 A/B 與觸發測試）

參考 Anthropic 官方 `skill-creator` 的評估設計理念（`with_skill` vs `without_skill` 對照、明確的 `expectations`、`should_trigger` / `should_not_trigger` 觸發測試），專為 [`code-design`](../../code-design/SKILL.md) 建立的手動／半自動基準案例。

## 檔案說明

- [`evals.json`](evals.json)：5 題結構設計與審查案例（涵蓋 Mode 1、Mode 2、4 份 `references/*.md`、`ADR 0006` 關鍵取捨與 1 題超範圍負例）。
- [`trigger_evals.json`](trigger_evals.json)：12 題觸發率測試問句（6 題應觸發、6 題不應觸發，包含 TDD／mock／linter 等近鄰排除題）。

## 怎麼跑（零額外安裝）

### 1. A/B 對照（`with_skill` vs `without_skill`）
對 `evals.json` 中每一題，開兩個**全新乾淨對話**（或兩個空白上下文子代理）：

- **Baseline（`without_skill`）**：直接貼上 `prompt`，不提 `code-design`。
- **With Skill（`with_skill`）**：在 `prompt` 前面加上：「請先讀 `code-design/SKILL.md`，並完全依它的流程與按需載入規則回答。」

### 2. 怎麼評分（只記 `✔`／`✘`／`部分`，不打總分）
對照 `evals.json` 的每題檢查三件事：

1. **按需載入準確度**：`with_skill` 的 tool call 是否讀到 `expected_references` 列出的參考檔，且沒有一次把 4 份全讀進來？
2. **Expectations 達成差異**：逐條比較 `with_skill` 與 `without_skill`——重點是看**哪些條目只有 `with_skill` 做對**（skill 真正帶來的增益）。
3. **詞彙與範圍紀律**：是否一致使用 `GLOSSARY.md` 的詞彙、並避免混入 TDD／mock／formatter 建議？

### 3. 觸發測試（`trigger_evals.json`）
在已啟用 `code-design` 的環境中，開乾淨對話分別輸入這 12 句問句，確認：
- `should_trigger: true` 的 6 句是否穩定載入 `code-design`
- `should_trigger: false` 的 6 句（特別是 TDD、mock、ruff/prettier）是否不會誤觸發

> **Windows 備註：** 若日後要改用 Anthropic 官方 `skill-creator` 的 `scripts/run_eval.py` 自動跑觸發測試，該腳本在 `subprocess.PIPE` 上使用 `select.select()`，在原生 Windows Python 無法直接執行，需透過 WSL 或改寫 stdout 讀取方式（詳見 `.scratch/skill-creator-evals/research/anthropic-skill-creator.md`）。
