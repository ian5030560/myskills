# 「自建輕量評測 Skill 組合」可行性研究報告

調查日期：2026-12-31。

本報告以一手來源（`c:\myskills` 既有檔案與測試、GitHub repository 公開說明與文件、官方 CLI 文件與 arXiv 論文）為依據，評估自建一套結合 **編排層 + 評分與防偏誤層 + 報表層** 的輕量評測 skill 組合之可行性。凡未直接取得原始檔全文、或未在本機 Windows 環境實測之項目，皆明確標示為「未驗證」。

關聯既有研究：
- Anthropic 官方 `skill-creator`：[anthropic-skill-creator.md](file:///c:/myskills/.scratch/skill-creator-evals/research/anthropic-skill-creator.md)
- 熱門 Agent Skill 評測專案總覽：[popular-skill-eval-projects.md](file:///c:/myskills/.scratch/skill-creator-evals/research/popular-skill-eval-projects.md)

---

## 0. 結論摘要（Go / Conditional Go）

**整體結論：有條件可行（Conditional Go），但必須放棄「單靠 subagent 就能做到乾淨 baseline 隔離」的假設，並明確把「編排／執行」與「評審／報表」拆成可降級的兩條路徑。**

1. **架構合理且與 `c:\myskills` 高度相容**：
   - `c:\myskills` 已有 [code-design/evals.json](file:///c:/myskills/benchmarks/code-design/evals.json)、[compare-models/rubric.md](file:///c:/myskills/benchmarks/compare-models/rubric.md)、[check.py](file:///c:/myskills/benchmarks/compare-models/check.py) 與 [run.sh](file:///c:/myskills/benchmarks/compare-models/run.sh) 的雛形。自建 skill 能把這些分散的手動／bash 流程收斂成「由對話 agent 偵測環境後驅動」的統一入口，並完整沿用「只記 `✔`／`✘`／`部分`、不打總分」的報表慣例。
2. **三個最大的現實地雷**：
   - **Baseline 污染（最關鍵）**：在當前 agent 對話內開 subagent 跑 `without_skill`，極高機率仍會繼承專案層 `CLAUDE.md`／`AGENTS.md`、已探索的 skills 清單或 system prompt，導致 `without_skill` 偷看到規範而低估 skill 真正的增益（Δ）。真正乾淨的隔離必須靠**外部暫存空目錄 + CLI 隔離旗標**（如 `claude -p --setting-sources user --no-session-persistence --strict-mcp-config --disable-slash-commands`），且要注意 `--bare` 模式在 Claude Code 官方文件中**不讀取 `CLAUDE_CODE_OAUTH_TOKEN`**，僅支援 `ANTHROPIC_API_KEY`／`apiKeyHelper` [C3]。
   - **同一模型自評偏誤（Self-preference bias）**：若讓當前對話的 AI agent 同時當「考官」又當「其中一位選手」，根據 Panickssery et al. (2024) 研究，LLM 評審具備自我辨識與偏好自身輸出的線性相關 [P1]；Zheng et al. (2023) 亦證實位置偏誤（position bias）與冗長偏誤（verbosity bias）[P2]。`gcamilo/skill-eval` 的 **程式化預檢硬約束 + 成對位置對調盲測（position-swap debiasing）** 能有效抑制位置偏誤與幻覺，但**無法單獨消除同源模型偏好**，因此報表必須揭露 judge 與候選模型是否同源，並在跨模型比較時優先採用異源 judge 或保留人工覆核。
   - **成本／時間與 Windows 相容性**：加入 `2× position-swap` 後，LLM judge 呼叫數會隨 `N × M × R × 2` 線性放大；而在原生 Windows 環境，Anthropic `run_eval.py` 因 `select.select()` 讀取 `subprocess.PIPE` 無法執行 [L1]，且 PowerShell `>` 重導向會產生 UTF-16、終端預設編碼 `cp950` 易造成中文亂碼 [L3][L5]。
3. **規格合規門檻低但須提前避開保留字**：
   - 依 [tests/test_skill_files.py](file:///c:/myskills/tests/test_skill_files.py)，新 skill 的名稱不可包含 `claude` 或 `anthropic`、frontmatter 僅限 6 個欄位、`SKILL.md` 須 `< 500` 行、`references/` 與 `scripts/` 必須由 `SKILL.md` 直接引用（一層深度、無孤兒檔）[L7]。

---

## 1. 一手來源拆解：三個參考層的實際機制

### 1.1 編排層：Anthropic `skill-creator` + `danyuchn/model-bench-kit`

| 來源 | 核心流程與設計 | 可直接借鏡處 | 需避開／調整處 |
|---|---|---|---|
| Anthropic `skill-creator`（[anthropic-skill-creator.md](file:///c:/myskills/.scratch/skill-creator-evals/research/anthropic-skill-creator.md)） | `evals.json` → 同回合並行啟動 `with_skill` 與 baseline → 立即擷取任務通知中的 `total_tokens`/`duration_ms` → `grader.md` → `aggregate_benchmark.py` → `eval-viewer`（人工檢視）→ 泛化改進 [L1] | `with_skill` vs `without_skill`/`old_skill` 成對對照；即時記錄 `timing.json`；`comparator.md` 盲測概念；`quick_validate.py` frontmatter 規範 | `scripts/run_eval.py` 使用 `select.select()` 在 Windows 無法跑；`SKILL.md` 與 `aggregate_benchmark.py` 之間存在目錄結構不一致（`run-*` 子目錄 vs 直接放 `grading.json`）；多數腳本未強制 `encoding="utf-8"` [L1] |
| [`danyuchn/model-bench-kit`](https://github.com/danyuchn/model-bench-kit)（MIT／授權條款未驗證） | `SKILL.md` 九步流程：Step 0 Preflight（檢查 CLI 是否支援 `--model`、`--effort`、`--output-format json`）→ 1. 挖掘歷史紀錄 → 2. 挑 6–10 題 → 3. 先建 Fixture／陷阱／Answer Key → 4. Smoke Test（先跑 2 題抓權限錯誤）→ 5. Run Matrix → 6. Auto-grade + 強制人工覆核所有非完美 run → 7–8. 產出派工守則與重測觸發點 [G2] | **Step 0 Preflight 探測環境**、**Step 4 Smoke Test**、**跑前鎖定 Answer Key 與陷阱題**、**強制人工稽核所有非完美 run** | 原專案目的是跨模型分工與寫入 `routing-principles.md`，而非針對單一 `SKILL.md` 的 `with_skill`/`without_skill` 增量評測；`SKILL.md` 完整全文與其他檔案結構未直接讀取（細節未驗證） |

### 1.2 評分與防偏誤層：`gcamilo/skill-eval`

依據 [`gcamilo/skill-eval`](https://github.com/gcamilo/skill-eval) GitHub README 公開資訊 [G1]：
- **授權與依賴**：MIT License；Python 3.10+；**零 pip 依賴**（僅用標準庫 `urllib` 呼叫 API）；預設 judge 需設定 `GEMINI_API_KEY` 環境變數（與生成端 `claude` CLI 分離，天然降低同源偏好）；生成端使用 `claude` CLI（亦可手動預先產出輸出檔後只跑評分）[G1]。
- **程式化預檢硬約束（Programmatic Checkers → Constraint Injection）**：在呼叫 LLM judge 之前，先跑 regex／決定性檢查器，將客觀事實當成硬性上限或約束注入 judge prompt（例如：程式檢查出 0 個證據標記時，強制約束 judge 不得給對應的證據標記項超過門檻分數），防止 judge 產生幻覺或放水 [G1]。
- **3 層 Rubric 框架**：
  - Tier 1（Process Discipline）：衡量 skill 獨有的流程紀律（硬性閘門、證據標記、反方觀點等）。
  - Tier 2（Output Quality）：衡量一般好模型就能做到的輸出品質（結構、完整性、可執行性）。
  - Tier 3（Decision Quality）：反循環論證檢查（人類是否真會據此行動）。
- **成對位置對調盲測（Position-Swap Debiasing）**：每組 A/B 比較跑兩次，對調呈現順序（`(Skill, Baseline)` 與 `(Baseline, Skill)`）。兩次結果一致才計為勝／負，若結果隨順序翻轉（inconsistent），則視為平手（tie）或標記不一致 [G1]。
- **未驗證處**：本次未能直接讀取 `gcamilo/skill-eval` 內 `eval.py`／`judge.py` 的確切 Python 原始碼，因此其 CLI 參數細節、tie-breaking 程式碼分支與 Windows 編碼處理皆標示「未驗證」。

### 1.3 報表層：沿用 `c:\myskills` 既有慣例

對照 [benchmarks/code-design/README.md](file:///c:/myskills/benchmarks/code-design/README.md)、[evals.json](file:///c:/myskills/benchmarks/code-design/evals.json) 與 [benchmarks/compare-models/rubric.md](file:///c:/myskills/benchmarks/compare-models/rubric.md)、[check.py](file:///c:/myskills/benchmarks/compare-models/check.py) [L2][L3][L4][L5]：
- **不打總分**：只記 `✔`／`✘`／`部分`（或 `➖` 略過、`⚠` 警告），避免總分掩蓋關鍵失敗（如編造事實或違反硬性規則）。
- **失敗歸因二分法**：明確區分「**規則寫得不夠清楚**（要改 skill）」vs「**模型能力問題**（換模型或加護欄）」。
- **必記可觀測欄位**：
  - `expected_references` vs **實際讀取到的 `references/*.md`**（確認漸進式揭露是否命中、有沒有一口氣全讀）。
  - 機械預檢結果（字串／檔案／JSON 欄位／regex）。
  - 成本（`total_cost_usd` 或 tokens）、回合數（`num_turns`）、耗時（`duration_ms`／秒）。
  - `with_skill` vs `without_skill` 只有 `with_skill` 做對的條目（真正 skill 增益）。

---

## 2. 關鍵失敗模式與可行性風險分析

### 2.1 Baseline 污染問題（最關鍵風險）

若要驗證 skill 是否真的有效（skill lift Δ），`without_skill`（baseline）**絕對不能看到被測 skill 的內容、專案規則或過往對話**。以下是不同執行方式的污染風險矩陣：

| 執行環境／方式 | 可能的污染來源 | 實際隔離度 | 緩解方式 |
|---|---|---|---|
| 同對話直接角色扮演 | 前文已載入 skill、歷史結論、記憶 | **極差（不可用）** | 禁止使用；僅能當除錯 smoke test |
| 對話內開 `subagent`（在 `c:\myskills` 工作區） | 1. 宿主 agent 的 system prompt 仍可能注入 `CLAUDE.md`／`AGENTS.md`<br>2. `.agents/skills/`／`.claude/skills/` 自動探索清單會把目標 skill 的 `name` + `description` 暴露給 subagent<br>3. 子代理若具讀取工具，可能自行 glob／read repo 內的 `SKILL.md` | **中低（易隱性污染）** | **只能用於同設定比較或確認流程**。若要當 `without_skill`，至少必須：(a) 禁止讀目標 skill 目錄、(b) 在報表標註「`subagent 近似 baseline（非嚴格隔離）`」 |
| 獨立暫存空目錄 + `claude -p` | 預設仍可能載入使用者全域 `~/.claude/` 設定、專案 `.mcp.json`、內建/自訂 skills 與 session 記錄 | **高（搭配旗標）** | 切到空暫存目錄（如 `tmp/eval-isolated/`，無 `.git` 上層 repo 的 `CLAUDE.md`）並加上：<br>`--no-session-persistence`<br>`--setting-sources user`（或空值，視版本支援而定）<br>`--strict-mcp-config`<br>`--disable-slash-commands`<br>`--system-prompt "..."`（覆蓋預設）[C1][C2] |
| 獨立暫存空目錄 + `claude -p --bare` | 官方文件指出 `--bare` 會跳過 hooks、skills、plugins、MCP、與專案 `CLAUDE.md` [C2][C3]；**但 `--bare` 不讀 `CLAUDE_CODE_OAUTH_TOKEN`**，僅吃 `ANTHROPIC_API_KEY`／`apiKeyHelper` [C3] | **極高（需 API Key）** | 僅在有設定 API Key（走 API 計費而非訂閱制 OAuth）時使用；訂閱制使用者應改用上述組合旗標並驗證實際行為（未在本地實測） |
| 獨立暫存空目錄 + `codex exec` | 預設在非 git 目錄會被攔截；可能讀上層目錄的 `AGENTS.md` | **中高** | 在隔離目錄執行並加 `--ephemeral --sandbox read-only --skip-git-repo-check --json -o <file>` [O1][O2]；是否完全排除全域 `AGENTS.md`／skills **未驗證** |
| 獨立暫存空目錄 + `gemini -p` | 可能讀工作區 `GEMINI.md` 或全域設定 | **中（細節未驗證）** | 在隔離目錄執行 `-p ... --model ... --output-format json` [M1]；完全排除全域設定／skills 的旗標 **未驗證** |

> **關鍵提醒**：[benchmarks/compare-models/run.sh](file:///c:/myskills/benchmarks/compare-models/run.sh) 目前的 `claude -p` 呼叫**沒有**加上 `--no-session-persistence`、`--setting-sources` 或 `--strict-mcp-config` [L6]，因此在 `c:\myskills` 根目錄執行時，仍會自動載入專案規則與可用環境。若用於測 `without_skill`，必須另外啟動隔離參數與空目錄。

### 2.2 同一模型當考官又當選手（Self-preference & Judge Bias）

1. **自我偏好偏誤（Self-preference bias）**：
   - Panickssery et al. (2024, arXiv:2404.13076) 發現 LLM 評審能辨識自己產出的文本，且自我辨識能力與偏好自身輸出的程度呈線性相關 [P1]。
   - 在本設計中，若「當前對話的 AI agent（例如某個 Claude 或 Gemini 模型）」同時負責：
     - 產生 `with_skill`（或其中一個模型的輸出）
     - 又親自擔任 LLM judge 評比「自己 vs 其他模型」
     就極可能發生系統性偏袒自己。
2. **位置偏誤與冗長偏誤（Position & Verbosity bias）**：
   - Zheng et al. (2023, arXiv:2306.05685) 記錄了 LLM-as-a-Judge 明顯偏好放在第一個位置（或第二個位置，視模型而定）的回覆，以及偏好較長、格式華麗但實質未更優的回覆 [P2]。
3. **本組合的防偏誤設計能解決什麼、不能解決什麼**：
   - **能解決**：
     - **幻覺／放水** → 由「程式化機械預檢 → 硬約束注入 judge prompt」攔截（例如沒讀到 `expected_references`、或出現禁止用語 `未被撤稿`）。
     - **位置偏誤** → 由「匿名標籤 `Response A` / `Response B` + `2× position-swap` 兩次都贏才算贏，不一致記為 `平手/不一致`」攔截。
   - **不能完全解決**：
     - **同源偏好／語氣偏好** → 必須靠「**異源 judge**」（例如像 `gcamilo/skill-eval` 用 Gemini 評 Claude，或至少用不同模型家族／版本評分）＋「**報表強制標註 Judge 模型與是否與受測模型同源**」＋「**所有不一致或非完美結果交人工覆核**（沿用 `model-bench-kit` Step 6）」。

### 2.3 Token／時間／費用爆發計算

矩陣展開公式如下：

$$
\text{總執行次數} = N_{\text{cases}} \times M_{\text{models}} \times 2_{\text{with/without}} \times R_{\text{runs}}
$$

$$
\text{總 Judge 呼叫數（成對盲測）} = N_{\text{cases}} \times M_{\text{models}} \times R_{\text{runs}} \times 2_{\text{position-swap}}
$$

$$
\text{總呼叫數} = N \times M \times R \times 4
$$

*（若另外進行跨模型兩兩錦標賽，judge 次數還會再依 $\binom{M}{2}$ 成長，故 MVP 不建議做全模型 pairwise tournament。）*

以下為三種規模的估算範例（假設單次生成耗時約 30–90 秒，若未並行；Judge 單次耗時約 10–25 秒，實際費用依各模型費率與 prompt 長度而定，未在本機實測）：

| 規模情境 | $N$（題數） | $M$（模型數） | $R$（重複） | 生成次數 | Judge 次數 | 總呼叫數 | 循序耗時粗估（未計並行） |
|---|---:|---:|---:|---:|---:|---:|---:|
| **MVP 單模型快測**（如 `code-design` 抽 3 題） | 3 | 1 | 1 | 6 | 6 | **12** | 約 5–12 分鐘 |
| **單次改版回歸**（`code-design` 全 5 題、雙模型） | 5 | 2 | 1 | 20 | 20 | **40** | 約 15–35 分鐘 |
| **完整基準＋抗變異**（5 題、3 模型、跑 3 次） | 5 | 3 | 3 | 90 | 90 | **180** | 約 60–150 分鐘 |

> **控制建議**：
> 1. **先跑 Smoke Test**：依 `model-bench-kit` Step 4，任何矩陣開跑前先跑 1–2 題確認權限與輸出格式，避免 90 次全掛才發現環境錯。
> 2. **只有「機械預檢都過、但主觀表現有差異」的 pair 才送 position-swap judge**：若 `with_skill` 或 `without_skill` 連硬性規則都沒過，直接標 `✘` 不必浪費兩次 judge token。
> 3. **預設 `R = 1`**，僅在改版結論接近平手或需要跨模型比較穩定度時才升到 `R = 3`。

### 2.4 Windows 相容性與中文編碼陷阱

結合 [anthropic-skill-creator.md](file:///c:/myskills/.scratch/skill-creator-evals/research/anthropic-skill-creator.md) 與 `c:\myskills` 既有腳本的直接證據：

1. **`select.select()` 不支援 `subprocess.PIPE`（硬性阻礙）**：
   - Anthropic `scripts/run_eval.py` 在 Windows 原生 Python 會拋出 `OSError`（`WinError 10038`），必須改用 `threading.Thread` + `queue.Queue` 讀取 stdout/stderr，或改用 `asyncio`／`subprocess.run(..., timeout=...)` [L1]。
2. **繁體中文編碼地雷（`cp950` 與 UTF-16）**：
   - Python 腳本若未明確加上 `encoding="utf-8"`（且未設 `PYTHONUTF8=1`），讀取中文 prompt、Markdown 或輸出 `✔`／`✘`／`—` 時易觸發 `UnicodeEncodeError`／`UnicodeDecodeError` [L1]。
   - 在 Windows PowerShell 中使用 `>` 重導向 CLI 輸出（如 `claude -p ... > run.json`），會寫出 **UTF-16 檔案**；[benchmarks/compare-models/check.py](file:///c:/myskills/benchmarks/compare-models/check.py) 的 `read_run_json()` 已特地實作 BOM 偵測來兼容 UTF-16 與 UTF-8-SIG [L5]。
   - 新寫的執行器應改由 Python `subprocess.run(..., encoding="utf-8", capture_output=True)` 直接寫檔，徹底避開 PowerShell 重導向編碼問題。
3. **Bash-only 腳本無法在純 PowerShell 執行**：
   - [benchmarks/compare-models/run.sh](file:///c:/myskills/benchmarks/compare-models/run.sh) 依賴 bash（`set -euo pipefail`、`IFS=','`、`< /dev/null`、`tee`），若要原生支援 Windows，編排層的輔助腳本應統一寫成純 Python stdlib 腳本（零 pip 依賴）[L6]。
4. **Unix-only 輔助命令**：
   - Anthropic `eval-viewer/generate_review.py` 的 `_kill_port()` 呼叫 `lsof`（會捕捉錯誤略過但無法釋放 port）[L1]。
5. **平行程序啟動開銷**：
   - Windows 使用 `spawn` 而非 `fork`，`ProcessPoolExecutor` 啟動成本較高；對於 I/O 密集的 CLI 子程序呼叫，應優先使用 `ThreadPoolExecutor` 而非多進程。

### 2.5 跨 Agent／CLI 能力落差與降級模式

| 環境／CLI | 指定模型 | 回傳 tokens／耗時／成本 | `without_skill` 隔離能力 | 讀檔／Reference 軌跡可觀測性 | Windows 可用性與降級方案 |
|---|---|---|---|---|---|
| **Claude Code CLI** (`claude -p`) | ✔ `--model <alias>`（另支援 `--effort`）[G2][L6] | ✔ `--output-format json` 含 `total_cost_usd`、`num_turns`、`duration_ms` [L5] | 高（空目錄 + `--no-session-persistence --setting-sources user --strict-mcp-config --disable-slash-commands`；API key 模式可用 `--bare`）[C1][C2][C3] | ✔ `--output-format stream-json --verbose` 可捕捉 tool_use 讀檔紀錄 [L1] | 需 Python `subprocess` 封裝（避開 `select.select()` 與 PS `>` UTF-16） |
| **Codex CLI** (`codex exec`) | ✔ `--model` / `-m` [O1] | ⚠ 支援 `--json` JSONL 事件串流（確切欄位含 token/cost 否**未驗證**） | 中高（空目錄 + `--ephemeral --sandbox read-only --skip-git-repo-check`；全域設定排除**未驗證**）[O1][O2] | ⚠ 可由 `--json` 事件解析（細節**未驗證**） | 透過 `-o <file>` 取回最終訊息，避免解析混雜進度日誌 [O2] |
| **Gemini CLI** (`gemini -p`) | ✔ `--model` / `-m` [M1] | ✔ `--output-format json` 含 `response`、`stats`、`error` [M1] | 中（隔離旗標**未驗證**） | ⚠ 可用 `--output-format stream-json`（細節**未驗證**） | 亦適合當作 `gcamilo/skill-eval` 風格的異源 Judge [G1] |
| **Claude Code 內建 Subagent** | 部分（視環境設定；不保證與跨廠模型混跑） | ✔ 任務通知回傳 `total_tokens`、`duration_ms`（需即時擷取，不持久化）[L1] | **中低**（易受專案 `CLAUDE.md` 與 skills 清單污染） | ⚠ 視宿主工具是否提供 transcript | 當無外部 CLI 時的**降級模式**：僅用於快速迭代與草擬 rubric，報表須標註「近似 baseline」 |
| **Antigravity 對話環境** | 視 subagent 工具 `Model` 參數支援 | **未驗證**（標準回覆未統一提供精確 `total_cost_usd`） | **中低**（共享工作區時易見 repo 內 skills／規則） | 視 subagent 輸出與 transcript 紀錄 | 可擔任**總編排考官**（偵測可用 CLI → 派發 CLI 執行；無 CLI 時降級為手動/subagent） |

**降級策略（Fallback Ladder）**：
1. **Tier A（完整模式）**：外部 CLI 隔離目錄執行（如 `claude -p` / `codex exec` / `gemini -p`）+ Python 機械預檢 + 異源 LLM position-swap judge。
2. **Tier B（單廠模式）**：只有單一 CLI（例如僅有 `claude`），可做隔離 baseline 與機械預檢；judge 改用不同層級模型並明確標註「同廠 judge，可能存在同源偏好」。
3. **Tier C（無 CLI／純對話降級模式）**：產生可複製的獨立 prompt 檔與空目錄指南，或用 subagent 近似執行，跳過嚴格 A/B 宣稱，保留人工 `✔`／`✘`／`部分` 檢核表。

---

## 3. 與 `c:\myskills` 現有結構的整合與 Spec 合規性

### 3.1 `tests/test_skill_files.py` 硬性限制

若將本組合包裝為 `c:\myskills` 的正式頂層 skill（例如 `skill-evals/` 或 `eval-runner/`），必須通過 [tests/test_skill_files.py](file:///c:/myskills/tests/test_skill_files.py) 的所有檢查 [L7]：

| 檢查項目 | 規則細節 | 實作注意事項 |
|---|---|---|
| 資料夾與 `name` | 小寫英數與單一連字號，≤ 64 字元，須與資料夾名稱完全一致 | **不可包含保留字 `claude` 或 `anthropic`**（例如 `claude-eval` 會直接失敗） |
| Frontmatter 欄位 | 僅允許 `name`、`description`、`license`、`compatibility`、`metadata`、`allowed-tools` | 不可加 `user-invocable`、`version`（須放 `metadata.version` 且值為字串） |
| `description` | 非空字串，≤ 1024 字元，不含 XML 標籤 | 建議精簡寫明何時觸發與排除情境 |
| `SKILL.md` 行數 | **必須 `< 500` 行** | 編排邏輯、judge prompt 範本與報表格式應拆至 `references/` |
| 引用深度 | **僅限一層引用**：`references/*.md` 不可再引用其他 skill 檔案 | `judge-rubric.md` 等不可寫指向 `references/report-format.md` 的路徑或連結 |
| 無孤兒檔案 | `scripts/`、`references/`、`assets/` 下每個檔案都必須在 `SKILL.md` 中被提及 | 不得在 `references/` 放置未被 `SKILL.md` 索引的草稿檔 |

### 3.2 與現有 `benchmarks/` 目錄的整合方式

建議**不要**把 `benchmarks/` 裡既有各 skill 的測項搬進新 skill 資料夾（避免測試資料膨脹與違反孤兒檢查），而是保持：
- **新評測 skill**（工具層，如 `eval-skill/`）：
  - `SKILL.md`（工作流：Preflight → Smoke Test → Run Matrix → Mechanical Check → Position-Swap Judge → Report）
  - `references/judge-prompt.md`（匿名 A/B + 機械約束注入 + 位置對調規則）
  - `references/report-template.md`（`✔`／`✘`／`部分`、無總分、規則不清 vs 模型能力二分法、`references/*.md` 命中紀錄、成本表）
  - `references/isolation-profiles.md`（Claude / Codex / Gemini 各 CLI 的隔離旗標與降級條件）
  - `scripts/run_matrix.py`（純 Python stdlib，UTF-8、無 `select.select()`、支援 `--dry-run` 與 `--smoke`）
  - `scripts/check_and_judge.py`（讀取既有 `check.py` 類型的機械規則 + 選用 position-swap judge 呼叫）
- **既有 `benchmarks/<target-skill>/`**（資料層）：
  - 直接沿用現有 `evals.json`（含 `expected_references` 與 `expectations`）、`rubric.md` 與選用的 `check.py`，無須打掉重練。
  - 輸出結果統一寫進被 `.gitignore` 排除的暫存目錄（或 `.scratch/`），避免每次跑完弄髒 git working tree。

---

## 4. 未驗證／限制清單

- 未在本機實跑 `claude -p` 搭配 `--setting-sources`、`--strict-mcp-config`、`--disable-slash-commands`、`--bare` 的實際隔離效果與 CLI 版本需求。
- 未直接讀取 `gcamilo/skill-eval` 的 `eval.py`／`judge.py` 原始碼全文與 `danyuchn/model-bench-kit` 的 `SKILL.md` 全文（本報告引用自公開 README／搜尋索引摘要）。
- 未驗證 `codex exec` 的 `--json` JSONL 輸出是否包含精確 tokens／cost 欄位，也未驗證 `codex exec` 與 `gemini -p` 在空目錄下是否仍會載入全域設定檔或全域 skills。
- 未實測多模型矩陣在本機 Windows 網路環境與帳號額度下的實際耗時與費用。
- 未確認本 repo 後續是否計畫讓 `eval-skill` 支援 `trigger_evals.json`（觸發率最佳化需在隔離環境動態掛載單一 skill，複雜度明顯高於行為評測）。

---

## 5. MVP 建議範圍與 Go / No-Go 檢查表

### 5.1 先做什麼（MVP Scope，最小可用閉環）

1. **只接 1 個 CLI + 1 個目標 skill**：
   - 先用 `claude -p`（搭配 `subprocess.run(..., encoding="utf-8")`）跑 `benchmarks/code-design/evals.json`（預設 `--smoke` 先跑 1 題，全量也僅 5 題）。
   - 支援 `--dry-run` 印出完整展開矩陣、預計呼叫數與隔離旗標，讓使用者開跑前確認成本。
2. **先做「乾淨隔離 + 機械預檢 + 實際 `references/*.md` 讀取追蹤」**：
   - 每次 `without_skill` 自動建立暫存空目錄執行；從 `stream-json` 解析實際讀取的 `references/*.md` 列表。
   - 機械預檢直接輸出 `✔`／`✘`／`部分` JSON，並組裝成硬性約束文字區塊。
3. **輕量 Position-Swap Judge（選用開關 `--judge`）**：
   - 僅針對「雙方機械預檢皆無致命失敗」且「未跳過 judge」的 pair 執行 2 次對調盲測，兩次同向勝出才記勝，不一致記「平手／需人工覆核」。
   - 若使用者有 `GEMINI_API_KEY` 或 `gemini` CLI，預設優先異源評分；否則明示「同源 judge 警告」。
4. **單一 Markdown 報表（沿用 `myskills` 慣例）**：
   - 無總分表格（`✔`／`✘`／`部分`）、`references/*.md` 命中率、tokens／USD／耗時、以及「規則不清 vs 模型能力」的待人工填寫欄。

### 5.2 延後不做（Defer）

- 多模型兩兩錦標賽（pairwise tournament，$\binom{M}{2}$ 成本過高）。
- 全自動改寫 `SKILL.md` / `description` 的迭代迴圈（類似 `run_loop.py`）。
- 內建本機 HTTP 網頁檢視器（先用 Markdown 報表即可）。
- 多 CLI 全自動 adapter（MVP 先定義好介面與 `codex exec`／`gemini -p` 參考旗標，實測通過後再補 adapter）。

### 5.3 Go / No-Go 檢查表

在動手實作 MVP 前，先做 3 個 5 分鐘內的驗證：

- [ ] **隔離實測（Go 必要條件）**：在本機空暫存目錄跑一題 `claude -p --no-session-persistence --setting-sources user --strict-mcp-config --disable-slash-commands`，確認輸出中**完全未引用** `c:\myskills` 內 `code-design` 的專有術語或 `CLAUDE.md` 規則。
- [ ] **編碼實測（Go 必要條件）**：確認 Python `subprocess.run(..., encoding="utf-8", capture_output=True)` 在 Windows 下呼叫含繁體中文 prompt 的 CLI 不會出現 `cp950`／UTF-16 亂碼。
- [ ] **授權與計費確認**：確認要用訂閱制 OAuth（不可加 `--bare`）或 `ANTHROPIC_API_KEY`（可加 `--bare`），以及是否備有異源 judge（如 `gemini` CLI / `GEMINI_API_KEY`）。
- [ ] **Spec 預檢**：確認新 skill 目錄名不含 `claude`/`anthropic`、`SKILL.md` < 500 行且通過 `pytest tests/test_skill_files.py`。

---

## 6. 來源

### 本地一手來源
- [L1] [anthropic-skill-creator.md](file:///c:/myskills/.scratch/skill-creator-evals/research/anthropic-skill-creator.md)（Anthropic `skills/skill-creator` commit `b9e19e6f44773509fbdd7001d77ff41a49a486c1` 原始碼研究）
- [L2] [benchmarks/code-design/README.md](file:///c:/myskills/benchmarks/code-design/README.md)
- [L3] [benchmarks/code-design/evals.json](file:///c:/myskills/benchmarks/code-design/evals.json)
- [L4] [benchmarks/compare-models/rubric.md](file:///c:/myskills/benchmarks/compare-models/rubric.md)
- [L5] [benchmarks/compare-models/check.py](file:///c:/myskills/benchmarks/compare-models/check.py)
- [L6] [benchmarks/compare-models/run.sh](file:///c:/myskills/benchmarks/compare-models/run.sh)
- [L7] [tests/test_skill_files.py](file:///c:/myskills/tests/test_skill_files.py)

### 外部一手來源
- [G1] `gcamilo/skill-eval` GitHub Repository：https://github.com/gcamilo/skill-eval
- [G2] `danyuchn/model-bench-kit` GitHub Repository：https://github.com/danyuchn/model-bench-kit
- [C1] Claude Code CLI 文件（`-p` / `--setting-sources` / `--no-session-persistence` / `--strict-mcp-config`）：https://code.claude.com/docs/en/headless
- [C2] Claude Code CLI 旗標與 `--bare`／`--disable-slash-commands` 文件：https://code.claude.com/docs/en/cli-reference
- [C3] Claude Code 驗證與 `--bare` 不讀 `CLAUDE_CODE_OAUTH_TOKEN` 說明：https://code.claude.com/docs/en/authentication
- [O1] OpenAI Codex CLI `codex exec`（`--model` / `--sandbox` / `--ephemeral`）：https://developers.openai.com/codex/noninteractive
- [O2] OpenAI Codex CLI `--json` / `--output-last-message` / `--skip-git-repo-check`：https://github.com/openai/codex
- [M1] Gemini CLI Headless Mode（`-p` / `--model` / `--output-format json`）：https://geminicli.com/docs/cli/headless/
- [P1] Panickssery, A., Bowman, S. R., & Feng, S. (2024). *LLM Evaluators Recognize and Favor Their Own Generations*. https://arxiv.org/abs/2404.13076
- [P2] Zheng, L., et al. (2023). *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*. https://arxiv.org/abs/2306.05685
