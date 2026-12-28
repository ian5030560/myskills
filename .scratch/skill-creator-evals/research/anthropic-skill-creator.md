# Anthropic 官方 `skill-creator` 研究報告

調查日期：2026-12-28。只採用一手來源（`anthropics/skills` repo 的 `skills/skill-creator/` 原始碼，取得時該路徑最新 commit 為 `b9e19e6f44773509fbdd7001d77ff41a49a486c1`，commit 日期 `2026-04-20T21:38:16Z`）。

標示「未驗證」的項目為未直接讀取全文或未實測執行的部分。

---

## 0. 結論摘要

- `anthropics/skills` 內的 `skills/skill-creator/` 是一套完整的「建立、評測、最佳化 skill」工具組 [R1]：包含核心指南 `SKILL.md`（485 行）、3 個專用 subagent 指令（`grader.md`、`comparator.md`、`analyzer.md`）、JSON schema 規格、本機評測檢視器（`eval-viewer/`）、以及 8 個 Python 工具腳本（`scripts/`）。
- 核心評估迴圈是：定義 `evals/evals.json` → **同一回合並行**啟動 `with_skill` 與 baseline（`without_skill` 或 `old_skill`）→ 從任務通知即時擷取 `timing.json` → `grader` 產出 `grading.json` → `aggregate_benchmark.py` 彙整 `benchmark.json`/`benchmark.md` → `generate_review.py` 讓使用者人工檢視並寫入 `feedback.json` → 泛化改進 skill 並進入下一輪 `iteration-N` [R1][R2]。
- Description 觸發最佳化透過 `run_loop.py` 結合 `run_eval.py` 與 `improve_description.py`：預設以 60/40 分層切分 train/test（`holdout=0.4`），每題跑 3 次 `claude -p`，用 stream event 提早偵測 `Skill` 或 `Read` tool_use 是否命中暫存 command 檔；最佳化時遮蔽 test 分數（`blinded_history`），最後依 **test 分數** 挑出 `best_description` 以降低過擬合 [R6][R7][R8]。
- **Windows 相容性有明確地雷**：`scripts/run_eval.py` 使用 `select.select()` 讀取 `subprocess.PIPE`，在 Windows 上不支援 pipe（僅支援 socket），無法直接執行；多數腳本也未指定 `encoding="utf-8"`，在繁中 Windows（`cp950`）有解碼／編碼失敗風險；`eval-viewer/generate_review.py` 的 `_kill_port()` 呼叫 Unix `lsof`（但會優雅略過）[R4][R6][R12]。
- **對 `code-design`（純 Markdown＋漸進式揭露 `references/*.md`、無腳本）的適配度高但需微調**：其 frontmatter 完全符合 `quick_validate.py`；人工檢視＋blind comparator 特別適合設計審查這類偏主觀的 skill；`run_eval.py` 需先解決 Windows 相容問題，且評測 prompt 應要求 subagent 把回覆存進 `outputs/` 檔案以便檢視器與 grader 讀取。

---

## 1. Repository 與目錄結構

來源：`https://api.github.com/repos/anthropics/skills/git/trees/main?recursive=1`（路徑 `skills/skill-creator/`）[R13]。

| 路徑 | 大小 (bytes) | 職責 |
|---|---:|---|
| `LICENSE.txt` | 11,345 | 授權條款檔案（未逐行讀取內容） |
| `SKILL.md` | 33,168 | 核心流程指南（485 行）：從意圖訪談、撰寫 skill、執行 evals、人工 review、迭代改進、blind comparison、description 最佳化到 Claude.ai / Cowork 環境差異 [R1] |
| `agents/grader.md` | 9,049 | 評分 subagent：逐條驗證 expectations、檢查輸出檔與 transcript、抽取並查核隱含 claims、對 evals 本身提出改進建議，輸出 `grading.json` [R3] |
| `agents/comparator.md` | 7,287 | 盲測 A/B 比較 subagent：在不知輸出所屬 skill 的情況下，依 Content（正確性／完整性／準確性）與 Structure（組織／格式／可用性）rubric 評分（1–5 換算 1–10），決定勝者 [R3b] |
| `agents/analyzer.md` | 10,376 | 事後分析 subagent：兩種模式—(1) 揭盲分析 A/B 勝負原因並產出 `analysis.json` 與改進建議；(2) 分析 `benchmark.json` 的跨 run／跨 assertion 變異與異常模式 [R3c] |
| `assets/eval_review.html` | 7,058 | Trigger eval set 人工審核模板（含 `__EVAL_DATA_PLACEHOLDER__`、`__SKILL_NAME_PLACEHOLDER__`、`__SKILL_DESCRIPTION_PLACEHOLDER__`），供匯出 `eval_set.json` [R1]（未直接讀取 HTML 內容） |
| `eval-viewer/generate_review.py` | 16,365 | Python stdlib HTTP 伺服器與靜態 HTML 產生器：掃描含 `outputs/` 的 run 目錄，將檔案／grading／previous iteration／benchmark 內嵌進 `viewer.html`，支援 `--static` 離線輸出 [R4] |
| `eval-viewer/viewer.html` | 44,998 | 評測檢視器前端模板（Outputs / Benchmark 兩分頁，未逐行讀取 HTML 內容） |
| `references/schemas.md` | 12,061 | 定義 `evals.json`、`history.json`、`grading.json`、`metrics.json`、`timing.json`、`benchmark.json`、`comparison.json`、`analysis.json` 八種 JSON schema [R2] |
| `scripts/__init__.py` | 0 | Python package 標記檔 |
| `scripts/aggregate_benchmark.py` | 14,386 | 讀取各 `grading.json`／`timing.json`，計算 mean / stddev / min / max 與 delta，產出 `benchmark.json` 與 `benchmark.md` [R5] |
| `scripts/generate_report.py` | 12,847 | 將 `run_loop.py` 輸出轉成視覺化 HTML 報告，區分 train/test 欄位與通過率 [R9] |
| `scripts/improve_description.py` | 11,116 | 依據 train 失敗案例與歷史嘗試，透過 `claude -p` stdin 呼叫模型產生新 description，並強制檢查 1024 字元上限 [R8] |
| `scripts/package_skill.py` | 4,234 | 呼叫 `quick_validate.py` 驗證後，將 skill 目錄打包為 `.skill` zip 檔，自動排除 `__pycache__`、`node_modules`、`*.pyc`、`.DS_Store` 與根目錄 `evals/` [R11] |
| `scripts/quick_validate.py` | 3,972 | 最小化 frontmatter 驗證器（需 PyYAML） [R10] |
| `scripts/run_eval.py` | 11,464 | 以暫存 `.claude/commands/` 檔案搭配 `claude -p --output-format stream-json` 並行測試 description 觸發率 [R6] |
| `scripts/run_loop.py` | 13,605 | 串聯 `run_eval.py` 與 `improve_description.py` 的迭代最佳化主迴圈（train/test 切分、即時 HTML 報告、選取最佳 test 分數） [R7] |
| `scripts/utils.py` | 1,661 | `parse_skill_md()` 共用解析函式（純文字解析 frontmatter 的 `name`、`description`，支援 YAML `>`/`|`/`>-`/`|-` 多行格式） [R12] |

---

## 2. 核心工作流（`SKILL.md`）與 Schema

### 2.1 建立與評估流程

1. **捕捉意圖與訪談（Capture Intent / Interview and Research）** [R1]：
   - 釐清 skill 要做的事、觸發時機、預期輸出格式，以及是否需要客觀測試案例（主觀型任務如寫作／設計可改以人工質性評估為主）。
   - 撰寫 `SKILL.md` 時強調 **漸進式揭露（Progressive Disclosure）**：
     - Metadata（`name` + `description`）：常駐 context（約 100 words）。
     - `SKILL.md` body：觸發後載入（建議 < 500 行）。
     - Bundled resources（`scripts/`、`references/`、`assets/`）：按需載入，大型 reference 檔（> 300 行）建議加目錄。
   - Description 建議寫得「稍微積極一點（a little bit pushy）」，因為目前 Claude 傾向低估觸發（undertrigger）[R1]。
2. **建立測試案例（Test Cases）** [R1]：
   - 先寫 2–3 個真實感強的使用者 prompt 存入 `evals/evals.json`（先不含 assertions，等跑起來再補）。
3. **執行評估（同一回合並行）** [R1]：
   - 工作區放在 skill 目錄同層：`<skill-name>-workspace/iteration-<N>/`。
   - 每個測試案例**同一回合**啟動兩個 subagent：
     - `with_skill`：載入目標 skill，輸出存至 `with_skill/outputs/`。
     - baseline：新 skill 用 `without_skill/outputs/`（不給 skill）；改善既有 skill 則先 snapshot 舊版至 `<workspace>/skill-snapshot/`，存至 `old_skill/outputs/`。
   - 執行期間同步草擬 assertions，寫入 `eval_metadata.json` 與 `evals/evals.json`。
   - **即時記錄 `timing.json`**：subagent 完成通知內含 `total_tokens` 與 `duration_ms`，`SKILL.md` 強調這是唯一能取得該資料的時機，不會另外持久化 [R1][R2]。
4. **評分、彙整與檢視** [R1][R3][R3c][R4][R5]：
   - 依 `agents/grader.md` 評分並輸出 `grading.json`。可程式化的 assertion 建議直接寫腳本檢查。
   - 執行 `python -m scripts.aggregate_benchmark <workspace>/iteration-N --skill-name <name>` 產出 `benchmark.json` 與 `benchmark.md`。
   - 依 `agents/analyzer.md` 找出統計數字掩蓋的模式（永遠通過的無鑑別力 assertion、高變異 eval、時間／token 取捨）。
   - 啟動 `eval-viewer/generate_review.py`（第 2 輪起加 `--previous-workspace`；無顯示環境加 `--static <path>`）。
   - 提醒使用者在 Outputs / Benchmark 分頁審閱並提交 `feedback.json`。
5. **改進與迭代** [R1]：
   - 依據 `feedback.json` 進行**泛化改進**（避免只對單一範例過擬合、保持 prompt 精簡、解釋「為什麼」而非堆疊大寫 MUST、把多個 run 重複寫出的腳本抽進 `scripts/`）。
   - 必要時可啟用可選的 **Blind Comparison**（`agents/comparator.md` + `agents/analyzer.md`）做嚴格的 A/B 比較 [R1][R3b][R3c]。
6. **環境差異（`SKILL.md` 明列）** [R1]：
   - **Claude.ai**：無 subagents，改單線人工跑、略過 baseline 與 quantitative benchmark；無 `claude` CLI，略過 description 最佳化。
   - **Cowork**：有 subagents，但無瀏覽器顯示，必須使用 `generate_review.py --static`；`run_loop.py` / `run_eval.py` 可用（走 subprocess）。

### 2.2 Workspace 佈局與關鍵 JSON Schema 差異提醒

`SKILL.md` 描述的工作區結構 [R1]：

```text
<skill-name>-workspace/
├── skill-snapshot/                  # 改善既有 skill 時的舊版快照
├── feedback.json                    # eval-viewer 儲存的使用者回饋
└── iteration-N/
    ├── benchmark.json
    ├── benchmark.md
    └── eval-<descriptive-name>/
        ├── eval_metadata.json
        ├── with_skill/
        │   ├── outputs/
        │   ├── timing.json
        │   └── grading.json
        └── without_skill/           # 或 old_skill/
            ├── outputs/
            ├── timing.json
            └── grading.json
```

關鍵 schema 重點 [R2]：

- **`evals/evals.json`**：`skill_name`、`evals[]`（`id` 整數、`prompt`、`expected_output`、`files` 相對路徑陣列、`expectations` 可驗證陳述陣列）。
- **`grading.json`**：`expectations[]` **必須使用 `text`、`passed`、`evidence` 三個欄位**（檢視器硬性依賴）；另有 `summary`（`passed`/`failed`/`total`/`pass_rate`）、`execution_metrics`、`timing`、`claims`、`user_notes_summary`、`eval_feedback`（選用）。
- **`timing.json`**：`total_tokens`、`duration_ms`、`total_duration_seconds`（及選用的 executor/grader 起迄時間戳）。
- **`benchmark.json`**：`metadata`、`runs[]`（`eval_id`、`configuration` 須為 `"with_skill"`/`"without_skill"`、`run_number`、`result` 巢狀含 `pass_rate`/`passed`/`failed`/`total`/`time_seconds`/`tokens`/`tool_calls`/`errors`）、`run_summary`（各 config 的 `mean`/`stddev`/`min`/`max` 與 `delta` 字串）、`notes`。

> **一手原始碼中觀察到的不一致處（使用前需注意）：**
> 1. `SKILL.md` 寫 `eval_metadata.json` 用 `"assertions": []` [R1]，而 `references/schemas.md` 定義 `evals.json` 用 `"expectations": [...]` [R2]。
> 2. `scripts/aggregate_benchmark.py` 的 `load_run_results()` 只會掃描含有 **`run-*` 子目錄** 的 config 資料夾（例如 `eval-0/with_skill/run-1/grading.json`）[R5]，與 `SKILL.md` 範例中直接放在 `with_skill/grading.json` 的結構不同。
> 3. `aggregate_benchmark.py` 若 `timing.json` 缺少或 `total_duration_seconds == 0.0`，會改用 `metrics.json` 的 `output_chars` 充當 `tokens` [R5]；且 `metadata.runs_per_configuration` 在程式內寫死為 `3` [R5]。

---

## 3. 評測與 Description 觸發最佳化腳本

### 3.1 腳本機制總覽

| 腳本 | 運作方式 | 關鍵參數／預設值 |
|---|---|---|
| `scripts/run_eval.py` [R6] | 從 cwd 往上找 `.claude/` 作為 `project_root`；為每次查詢在 `.claude/commands/` 建立暫存檔 `<skill_name>-skill-<uuid8>.md`（內含 YAML block scalar description）；呼叫 `claude -p <query> --output-format stream-json --verbose --include-partial-messages`（移除環境變數 `CLAUDECODE` 以允許巢狀呼叫）；在 `stream_event` 提早偵測 `Skill` 或 `Read` tool_use 的參數是否含 `clean_name`，並保留 `assistant` message fallback；結束時於 `finally` kill 行程並刪除暫存檔 | `--num-workers 10`、`--timeout 30`、`--runs-per-query 3`、`--trigger-threshold 0.5`、`--model`（選用） |
| `scripts/run_loop.py` [R7] | 呼叫 `split_eval_set()` 依 `should_trigger` 分層切分 train/test（`seed=42`）；每輪並行評估 train+test 查詢、產出 live HTML 報告（`meta refresh` 5 秒）；若 train 全部通過或達 `max_iterations` 則停止；否則遮蔽所有 `test_*` 欄位（`blinded_history`）後呼叫 `improve_description()`；最後**以 test 分數最高者**（無 test 時用 train）作為 `best_description` | `--max-iterations 5`、`--holdout 0.4`、`--runs-per-query 3`、`--trigger-threshold 0.5`、`--model`（必填）、`--report auto|none|<path>`、`--results-dir` |
| `scripts/improve_description.py` [R8] | 組合 `current_description`、train 的 `FAILED TO TRIGGER` / `FALSE TRIGGERS`、歷史嘗試、`SKILL.md` 全文；明確要求模型**泛化而非列舉特例**、長度控制在 100–200 字且硬上限 1024 字元；透過 **stdin** 傳給 `claude -p --output-format text`；從 `<new_description>...</new_description>` 解析結果，若超過 1024 字元會自動再做一次單輪改寫縮短 | `--eval-results`、`--skill-path`、`--history`、`--model`（必填）、`timeout=300s` |
| `scripts/aggregate_benchmark.py` [R5] | 支援 `eval-*` 直接在目錄下或 `runs/eval-*` 兩種配置；動態探索含 `run-*` 的 config 目錄；計算樣本標準差（`n-1`）與前兩個 config 的 delta，輸出 `benchmark.json` 與 `benchmark.md` | `benchmark_dir`、`--skill-name`、`--skill-path`、`--output` |
| `scripts/quick_validate.py` [R10] | 檢查 `SKILL.md` 存在、YAML frontmatter 合法、僅允許 6 欄位（`name`/`description`/`license`/`allowed-tools`/`metadata`/`compatibility`）、`name` 為 kebab-case 且 ≤ 64 字元、`description` 不含 `<` `>` 且 ≤ 1024 字元、`compatibility` ≤ 500 字元 | `<skill_directory>` |
| `scripts/generate_report.py` [R9] | 將 `run_loop.py` JSON 轉為 HTML 表格（區分 positive/negative 與 train/test 色彩），預設引用 Google Fonts | `input`（檔案或 `-`）、`-o`/`--output`、`--skill-name` |
| `scripts/package_skill.py` [R11] | 打包前先呼叫 `validate_skill()`；產出 `<skill_name>.skill`（zip 格式），排除 `__pycache__`、`node_modules`、`*.pyc`、`.DS_Store` 與根目錄 `evals/` | `<skill-folder>` `[output-dir]` |
| `scripts/utils.py` [R12] | 純文字解析 `SKILL.md` frontmatter 的 `name` 與 `description`（不依賴 PyYAML） | 被 `run_eval.py`、`run_loop.py`、`improve_description.py` 匯入 |

### 3.2 Description 觸發通過判準

- 建議準備 **20 筆** 具真實細節的查詢：8–10 筆 `should_trigger: true`、8–10 筆 `should_trigger: false`（必須是「關鍵字重疊但實為鄰近領域」的 near-misses，而非明顯無關問題）[R1]。
- 判準（`scripts/run_eval.py:217-223`）[R6]：
  - `should_trigger == True`：`trigger_rate >= trigger_threshold`（預設 0.5，即 3 次至少觸發 2 次）為 PASS。
  - `should_trigger == False`：`trigger_rate < trigger_threshold`（預設 0.5，即 3 次最多觸發 1 次）為 PASS。
- 觸發機制註記（`SKILL.md`）[R1]：Claude 只有在認為自己無法直接用基本工具處理時才會查閱 skill；過於簡單的一步查詢（如「讀這個 PDF」）即使 description 吻合也可能不會觸發。

---

## 4. 相容性、環境需求與對 `code-design` 的適配度

### 4.1 執行前提

- **Python 3**（使用 `str | None` 等 3.10+ 型別標註）：核心評測與檢視器腳本（`run_eval.py`、`run_loop.py`、`aggregate_benchmark.py`、`generate_report.py`、`generate_review.py`）皆僅依賴 stdlib；`quick_validate.py` 與 `package_skill.py` 額外需要 **PyYAML**（`import yaml`）[R4][R5][R6][R7][R9][R10][R11]。
- **`claude` CLI 已登入**：`run_eval.py` 與 `improve_description.py` 直接呼叫 `claude -p` 沿用使用者既有驗證，無需另外設定 `ANTHROPIC_API_KEY` [R6][R8]。
- **Subagent 能力**：`with_skill` vs baseline 並行執行、grader、comparator、analyzer 皆假設執行環境支援 subagents [R1]。
- **模組執行方式**：因腳本內部使用 `from scripts.utils import ...` 等匯入，需在 `skills/skill-creator/` 目錄下以 `python -m scripts.<name>` 執行 [R1][R6][R7][R8][R11]。

### 4.2 Windows 相容性地雷（依原始碼直接確認）

1. **硬性阻礙：`scripts/run_eval.py` 使用 `select.select()` 讀 pipe**（L11、L108–112）[R6]：
   - Windows 的 `select.select()` 僅支援 socket，不支援 `subprocess.PIPE`，執行時會拋出 `OSError`（`WinError 10038`）。必須在 WSL/Linux/macOS 執行，或改寫為 background thread / queue 讀 stdout 才能在原生 Windows 跑。
2. **編碼風險：普遍未指定 `encoding="utf-8"`** [R4][R5][R6][R7][R8][R9][R10][R12]：
   - 多處呼叫 `read_text()`、`write_text()`、`open()` 時未帶 `encoding="utf-8"`；在繁中 Windows（預設 `cp950`）遇到 `SKILL.md`、中文 prompt 或 `✓`/`✗`/`—` 等字元可能觸發 `UnicodeDecodeError`／`UnicodeEncodeError`（需設 `PYTHONUTF8=1` 或補上參數）。
3. **非致命：`eval-viewer/generate_review.py` 的 `_kill_port()` 呼叫 `lsof`**（L293）[R4]：
   - Windows 無 `lsof`，程式有捕捉 `FileNotFoundError` 並印出警告，不會崩潰，但不會自動釋放被佔用的 port 3117。
4. **文件指令為 POSIX shell 語法** [R1]：
   - `SKILL.md` 中的 `cp -r`、`nohup ... > /dev/null 2>&1 &`、`VIEWER_PID=$!`、`kill $VIEWER_PID`、`open /tmp/...` 在 Windows PowerShell 需改寫。
5. **平行程序額外開銷**：`run_eval.py` 預設 `ProcessPoolExecutor(max_workers=10)` [R6]，Windows 使用 `spawn` 模式啟動子程序成本高於 POSIX `fork`。

### 4.3 對 `myskills` 內 `code-design` 的適配度

`code-design` 目前為純 Markdown skill：`SKILL.md`（70 行，含 `name`、`description`、`license`、`metadata` 四個合法欄位）＋ 4 個漸進式揭露檔案（`references/dependencies.md`、`functions-and-errors.md`、`modules-and-abstraction.md`、`types-and-domain.md`），無 `scripts/`。

- **高度契合處**：
  - `quick_validate.py` 可直接通過 `code-design` frontmatter 檢查（未含 `user-invocable` 等 Claude Code 擴充欄位，符合 6 欄位規格）[R10]。
  - `SKILL.md` 明確區分「客觀可驗證」與「主觀品質」skill，建議不要強塞僵化 assertions，改以人工 review（`generate_review.py --static`）與 blind comparator（`agents/comparator.md`）評估，非常適合設計審查與架構重構建議這類任務 [R1][R3b]。
  - `code-design` 的 `description` 有明確的包含與排除邊界（排除 software testing strategies 與 language-specific linter formatting rules），非常適合用 20 題 near-miss trigger eval 來驗證是否會誤觸發 TDD／linter 問題。
- **需自行調整處**：
  - `code-design` 預設以對話回覆而非產出檔案，因此評測 prompt 需明示「將完整設計／審查報告存成 `outputs/review.md`」，`generate_review.py` 才能內嵌檢視。
  - 若要檢查漸進式揭露是否正確（有沒有讀到對應的 `references/*.md`），需在 grader assertions 裡檢查 **transcript**（`grader.md` 支援驗證 process claims）。
  - 若在 `code-design/evals/evals.json` 存放測試案例，`package_skill.py` 會自動排除根目錄 `evals/` [R11]，但本 repo 若採用 `npx skills add`／git 分發而非 `.skill` zip，則需另行確認分發時是否希望保留或排除 `evals/`。
  - 因 Windows 的 `select.select()` 限制，本機跑 `run_eval.py`／`run_loop.py` 需透過 WSL 或改寫 I/O 讀取方式。

### 4.4 安全性與信任考量

- **無自動執行隱藏腳本**：`skill-creator` 不會自動執行被測 skill 內的腳本；但評測執行時 subagent 會依任務需求執行工具。
- **修改工作區 `.claude/commands/`**：`run_eval.py` 會在偵測到的專案根目錄 `.claude/commands/` 動態寫入並刪除暫存 `.md` 檔案；若行程被強制終止可能殘留檔案，污染後續觸發列表 [R6]。
- **高成本／配額消耗**：`run_loop.py` 預設 20 題 × `runs_per_query=3` × 最多 5 輪，最多可觸發 **300 次** `claude -p` 呼叫（並以 10 workers 並行），且 `CLAUDECODE` 被移除以繞過巢狀防呆 [R6][R7]。
- **資料外送範圍**：`improve_description.py` 會把整份 `SKILL.md` 內容與 eval 查詢結果透過 stdin 傳給 `claude -p` [R8]。
- **本機 HTTP 伺服器**：`eval-viewer/generate_review.py` 綁定 `127.0.0.1`（預設 port `3117`），僅服務本機並寫入 `feedback.json`，未開放對外網卡 [R4]。
- **外部靜態資源**：`generate_report.py` 產生的 HTML 報告引用 Google Fonts（`fonts.googleapis.com`／`fonts.gstatic.com`），瀏覽器開啟時會有外部請求 [R9]。

---

## 未驗證／限制

- 未實際安裝並執行 `run_eval.py`、`run_loop.py`、`aggregate_benchmark.py` 或 `generate_review.py`（本報告基於原始碼靜態閱讀；Windows `select.select()` 錯誤為依原始碼與 Python／Windows 文件特性判斷，未在本機實跑重現）。
- 未直接讀取 `LICENSE.txt`、`assets/eval_review.html`、`eval-viewer/viewer.html` 完整內容。
- 未直接抓取 Anthropic 官方部落格文章全文（搜尋時發現 Claude blog 2026 年 3 月有《Improving skill-creator: Test, measure, and refine Agent Skills》相關條目，但本次僅能取得搜尋摘要，依一手來源原則未將其細節納入技術結論）。

---

## 來源

- [R1] `skills/skill-creator/SKILL.md`（commit `b9e19e6f44773509fbdd7001d77ff41a49a486c1`）：https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/SKILL.md
- [R2] `skills/skill-creator/references/schemas.md`：https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/references/schemas.md
- [R3] `skills/skill-creator/agents/grader.md`：https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/agents/grader.md
- [R3b] `skills/skill-creator/agents/comparator.md`：https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/agents/comparator.md
- [R3c] `skills/skill-creator/agents/analyzer.md`：https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/agents/analyzer.md
- [R4] `skills/skill-creator/eval-viewer/generate_review.py`：https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/eval-viewer/generate_review.py
- [R5] `skills/skill-creator/scripts/aggregate_benchmark.py`：https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/scripts/aggregate_benchmark.py
- [R6] `skills/skill-creator/scripts/run_eval.py`：https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/scripts/run_eval.py
- [R7] `skills/skill-creator/scripts/run_loop.py`：https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/scripts/run_loop.py
- [R8] `skills/skill-creator/scripts/improve_description.py`：https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/scripts/improve_description.py
- [R9] `skills/skill-creator/scripts/generate_report.py`：https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/scripts/generate_report.py
- [R10] `skills/skill-creator/scripts/quick_validate.py`：https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/scripts/quick_validate.py
- [R11] `skills/skill-creator/scripts/package_skill.py`：https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/scripts/package_skill.py
- [R12] `skills/skill-creator/scripts/utils.py`：https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/scripts/utils.py
- [R13] GitHub Repo Tree API（`anthropics/skills` `main`）：https://api.github.com/repos/anthropics/skills/git/trees/main?recursive=1
