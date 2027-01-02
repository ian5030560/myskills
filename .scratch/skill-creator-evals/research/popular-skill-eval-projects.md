# 評測 Agent Skills 的相關熱門專案研究報告

調查日期：2026-12-31。

本報告針對「評測 AI Agent Skills / Claude Code skills / `SKILL.md`」的開源工具、官方內建功能、基準測試集（Benchmarks）與通用評測框架進行調查。優先引用官方 GitHub repository、README 與官方文件等一手來源；因本環境無法直接呼叫 GitHub API 取得即時 JSON（受限於沙盒無網路），凡星數、維護日期或 Windows 實跑行為無法自一手來源直接核實者，皆明確標示「未驗證」。

既有研究對照（本報告不重複其完整分析）：
- Anthropic 官方 `skill-creator`：[anthropic-skill-creator.md](file:///c:/myskills/.scratch/skill-creator-evals/research/anthropic-skill-creator.md)
- Agent Skills 規格與官方參考驗證器 `agentskills/skills-ref`：[agent-skills-spec.md](file:///c:/myskills/.scratch/evaluate-paper/research/agent-skills-spec.md)

---

## 1. 結論摘要

- **生態已經分化出明確的 4 層工具**：(1) **專為 Skills 設計的評測框架**（`NVIDIA/SkillEvaluator`、`alibaba/skill-up`、Claude Code 內建 `claude plugin eval`、`hidai25/eval-view`、`tesslio/skill-eval`）；(2) **跨領域基準測試集與執行環境**（`benchflow-ai/skillsbench`、`harbor-framework/harbor`）；(3) **通用 LLM／Agent 評測框架**（`promptfoo/promptfoo`、`UKGovernmentBEIS/inspect_ai`）；(4) **靜態驗證與資安掃描**（`agent-ecosystem/skill-validator`、`himself65/skill-lint`、`cisco-ai-defense/skill-scanner`、`snyk/agent-scan`）。
- **熱度最高的專案集中在兩條主軸**：
  - 通用／執行層：`promptfoo/promptfoo`（約 29.1k stars）與 `harbor-framework/harbor`（約 8.5k stars）。
  - 專攻 Agent Skills 評測／資安層：`NVIDIA/SkillEvaluator`（數千 stars，不同來源快照介於約 3.7k–5.3k，精確數字未驗證）、`snyk/agent-scan`（約 3.4k stars）、`cisco-ai-defense/skill-scanner`（約 2.9k stars）、`benchflow-ai/skillsbench`（約 2k stars）、`alibaba/skill-up`（約 1.6k stars）。
- **共同核心範式已收斂到「配對比較（with_skill vs. without_skill baseline）」**：無論是 Anthropic `skill-creator`、`claude plugin eval`、`NVIDIA/SkillEvaluator` Tier 3、`SkillsBench` 或 `Tessl eval`，核心都是透過有／無 skill 的對照組計算 **skill lift（Δ）**，而非只靠單次 LLM-as-a-judge 打分。
- **原生 Windows 友善度最高的是 `alibaba/skill-up` 與 `promptfoo`**：`alibaba/skill-up` 官方文件明確支援 Windows（含 `cmd.exe`、`.ps1`/`.cmd`/`.bat` judge 與 `opensandbox`）；`promptfoo` 官方文件明確列出 Windows 使用 `anthropic:claude-agent-sdk` 的設定方式；相較之下，`SkillsBench` 與 `SkillEvaluator` Tier 3 高度依賴 Docker／Linux 沙盒（Windows 需透過 Docker Desktop + WSL2）。

---

## 2. 總覽比較表

| 專案 | 類型 | 評測對象／方式 | 支援平台／Agent | 授權 | GitHub 狀態／熱度 | Windows 備註 |
|---|---|---|---|---|---|---|
| [`NVIDIA/SkillEvaluator`](https://github.com/NVIDIA/SkillEvaluator) | 專用評測框架（多層） | Tier 1 靜態品質＋資安＋harness 相容；Tier 2 語意重複偵測；Tier 3 Live agent 有／無 skill 對照（搭配 Harbor） | Claude Code、Codex、OpenCode 等 harness | Apache-2.0 | 約 3.7k–5.3k stars（來源快照差異，精確值未驗證） | Tier 1 免 Docker／免 API key；Tier 3 需沙盒（Docker／雲端），原生 Windows 實跑未驗證 |
| [`alibaba/skill-up`](https://github.com/alibaba/skill-up) | 專用評測框架（CLI） | 宣告式 YAML 測項、評分回應與 workspace 變更、JSON／JUnit／HTML 報告、Eval-to-Evolution 迴圈 | Claude Code、Codex、Qoder CLI、Qwen Code、OpenCode、Kiro CLI | Apache-2.0 | 約 1.6k stars（未驗證即時值） | **明確支援 Windows**（`cmd.exe`、`.ps1`/`.cmd`/`.bat`／Git Bash judge、可選 `opensandbox` 或 WSL2） |
| `claude plugin eval`（Claude Code 內建） | 官方內建評測指令 | `evals/` 隔離 session 執行、預設 no-plugin baseline 算 Δ、支援 `tool_used`/`regex`/`file_exists`/`llm` grader、產出 JSON＋HTML | Claude Code（v2.1.269+） | 專有（Claude Code） | 隨 Claude Code 官方發布 | 依 Claude Code CLI 執行環境（未實測） |
| [`hidai25/eval-view`](https://github.com/hidai25/eval-view) | Agent／Skill 回歸測試（快照） | Snapshot 錄製 tool call／參數／軌跡，`check` 做 CI diff；`skill validate`/`skill test` | LangGraph、CrewAI、OpenAI、Anthropic、MCP；`SKILL.md`（Claude Code／Codex／OpenClaw） | Apache-2.0 | 星數未驗證 | Python PyPI 套件，跨平台（細節未驗證） |
| [`tesslio/skill-eval`](https://github.com/tesslio/skill-eval) / Tessl CLI | Skill CI Action + 雲端評測 | PR 自動觸發、生成 scenarios、without-context vs. with-context 對照算 Context Lift | Claude Code、Cursor、GitHub Copilot 等（透過 Tessl tiles/plugins） | MIT（Action） | `tesslio/skill-eval` 約 2 stars（CLI 閉源／另計未驗證） | 透過 GitHub Actions 執行 |
| [`Evol-ai/SkillCompass`](https://github.com/Evol-ai/SkillCompass) | 本地技能品質與生命週期管理 | 6 維度評分、hook 被動追蹤使用頻率（Skill Inbox）、編輯 `SKILL.md` 時觸發品質／資安提醒 | Claude Code、OpenClaw | MIT | 約 212 stars（未驗證即時值） | 未驗證 |
| [`DeadHead04/skillEd`](https://github.com/DeadHead04/skillEd) | 專用評測 CLI + MCP Server | CLI＋MCP server，協助測試 skills、偵測回歸並追蹤證據 | Codex、Claude Code | Apache-2.0 | 約 75 stars（未驗證即時值） | 未驗證 |
| [`benchflow-ai/skillsbench`](https://github.com/benchflow-ai/skillsbench) | 基準測試集（Benchmark） | 87 個原生跨領域任務（v1.1），無 skill vs. 人工精選 skill vs. 自生 skill；確定性 outcome verifier | Claude Code、Gemini CLI、OpenHands 等（透過 BenchFlow） | Apache-2.0 | 約 2k stars（未驗證即時值） | 預設 Modal 雲端沙盒，本機可用 `--sandbox docker`（Windows 需 WSL2 + Docker Desktop） |
| [`harbor-framework/harbor`](https://github.com/harbor-framework/harbor) | 沙盒評測 Harness | 容器化並行執行 agent benchmark（Terminal-Bench、SWE-bench、SkillsBench 等） | Claude Code、OpenHands、Codex CLI | Apache-2.0 | 約 8.5k stars（未驗證即時值） | 主要面向容器／雲端沙盒（Daytona／Modal 等），原生 Windows 未驗證 |
| [`promptfoo/promptfoo`](https://github.com/promptfoo/promptfoo) | 通用 LLM／Agent 評測框架 | YAML 宣告測試、JS／regex／LLM rubric／`agent-rubric` 斷言、CI quality gate | 多模型＋`anthropic:claude-agent-sdk`（別名 `anthropic:claude-code`） | MIT（SDK 各自授權） | 約 29.1k stars | **文件明確支援 Windows**（`claude-agent-sdk` 提供 Windows `working_dir` 設定指引） |
| [`UKGovernmentBEIS/inspect_ai`](https://github.com/UKGovernmentBEIS/inspect_ai) | 通用 LLM／Agent 評測框架 | Python 宣告 dataset/task/solver/scorer，支援多輪工具呼叫、MCP、沙盒 agent；可藉 `inspect_harbor` 接 Harbor 任務 | 通用（搭配 `meridianlabs-ai/inspect_harbor`） | MIT | 數千 stars（精確值未驗證） | Python 套件，沙盒功能多依賴 Docker |
| [`agent-ecosystem/skill-validator`](https://github.com/agent-ecosystem/skill-validator) | 靜態驗證＋內容品質評分 | 驗證 spec 結構、連結、冗餘檔案、內容密度，並支援 Anthropic/OpenAI LLM 品質評分 | 跨平台 `SKILL.md` | MIT | 星數未驗證 | 未驗證 |
| [`himself65/skill-lint`](https://github.com/himself65/skill-lint) | 靜態 Linter / GH Action | `npx skill-lint` 檢查 frontmatter、命名、長度、Claude Code 擴充欄位（`context`/`model`/`paths`） | Claude.ai、Claude Code 等 | MIT | 星數未驗證 | Node.js CLI（`npx`），跨平台理論可用（未實測） |
| [`cisco-ai-defense/skill-scanner`](https://github.com/cisco-ai-defense/skill-scanner) | 資安掃描器 | YAML＋YARA-X 靜態規則、Python bytecode、AST/dataflow taint 分析、選用 LLM-as-a-judge | Codex、Cursor、Claude Code `SKILL.md` | Apache-2.0 | 約 2.9k stars（未驗證即時值） | 未驗證 |
| [`snyk/agent-scan`](https://github.com/snyk/agent-scan) | 資安掃描器 | 自動探索並掃描 MCP servers 與 Agent Skills，偵測 prompt injection、tool poisoning、資料外洩 | Claude Code、Cursor、Gemini CLI、Windsurf | Apache-2.0 | 約 3.4k stars（未驗證即時值） | 未驗證 |

---

## 3. 分類詳述

### 3.1 專為 Agent Skills 設計的評測框架與官方內建工具

1. **`NVIDIA/SkillEvaluator`**（Apache-2.0）
   - 來源：[GitHub repo](https://github.com/NVIDIA/SkillEvaluator)、[NVIDIA 文件](https://github.com/NVIDIA/SkillEvaluator)
   - NVIDIA Verified Skills pipeline 的核心開源框架，採三層架構：
     - **Tier 1（靜態驗證與相容性）**：schema／版本／Unicode／script lint／PII／授權檢查、 harness compatibility check（`skillevaluator harness-check` 檢查 Claude Code、Codex、OpenCode 等是否能正確載入），並整合 **SkillSpector**、**Gitleaks**、**Bandit** 做資安掃描。**不需 API key、GPU 或 Docker**。
     - **Tier 2（語意去重與重疊偵測）**：檢查 skill 是否與既有系統指令或其他 skill 重複或衝突（需 embedding／LLM provider）。
     - **Tier 3（Live Agent 評測）**：支援合成評測資料集，並搭配 **Harbor** 在沙盒中對比有／無 skill 的真實任務表現。
   - 提供可重用的 GitHub Actions CI templates；可透過 `pip install skillevaluator` 或 `uv tool install --python 3.13 skillevaluator` 安裝（完整功能為 `skillevaluator[all]>=1.4.0`）。

2. **`alibaba/skill-up`**（Apache-2.0）
   - 來源：[GitHub repo](https://github.com/alibaba/skill-up)
   - 專注於 Agent Skills 與 workspace 變更的宣告式 CLI 評測工具，支援建立 `eval.yaml` 測項、獨立模型模擬使用者對話、同時評分最終回應與 workspace 檔案變動，並產出 JSON、JUnit XML、HTML 報告與 CI 整合。
   - 內建支援 **Claude Code、Codex、Qoder CLI、Qwen Code、OpenCode、Kiro CLI**。
   - **Windows 支援明確**：文件記載在 Windows 上通過建置與單元測試，支援 `cmd.exe`、`.ps1`/`.cmd`/`.bat` 或 Git Bash 腳本 judge，以及可選的 `opensandbox` 隔離環境（亦可改用 WSL2）。

3. **Claude Code 內建 `claude plugin eval`**（官方功能）
   - 來源：[Claude Code 官方文件](https://code.claude.com/docs/en/skills)（註：確切子頁面路徑來自 `code.claude.com` 搜尋索引）
   - Claude Code v2.1.269+ 原生提供 `claude plugin eval init`（互動式產生 `evals/` 測項）與 `claude plugin eval .`。
   - 特色是在隔離的非互動 session 中跑真實 prompt，**預設會跑 no-plugin baseline 算出 Δ**，支援 `tool_used`、`tool_order`、`regex`、`file_exists` 與 `llm`（rubric）grader，輸出終端摘要、`evals/results/report.html` 與 JSON 紀錄。每次測試與 LLM judge 皆計入使用量／API 費用。

4. **`hidai25/eval-view`（EvalView）**（Apache-2.0）
   - 來源：[GitHub repo](https://github.com/hidai25/eval-view)、[evalview.com](https://evalview.com/)
   - 定位為「AI Agent 的 Jest snapshot 測試」：`evalview snapshot` 錄製工具呼叫序列、參數與輸出作為基準線，`evalview check` 在本機或 CI diff 檢查回歸（支援離線決定性軌跡比對與選用 LLM judge）。
   - 具 `evalview skill validate`（免 API key 結構檢查）與 `evalview skill test`（行為測試，覆蓋 `SKILL.md`）。

5. **`tesslio/skill-eval` 與 Tessl CLI**（GitHub Action 為 MIT）
   - 來源：[GitHub repo](https://github.com/tesslio/skill-eval)、[Tessl Docs](https://tessl.io/)
   - PR 修改 `SKILL.md` 或 `evals/**` 時自動執行評測並留言回寫分數變化；支援 PR 內指令 `/tessl scenarios <path>` 與 `/tessl eval <path>`。
   - 預設執行 *without-context*（baseline）與 *with-context*（載入 skill／tile）兩種變體，計算 **Context Lift**。

6. **其他輕量社群工具**
   - [`Evol-ai/SkillCompass`](https://github.com/Evol-ai/SkillCompass)（MIT）：local-first 技能品質與生命週期管理，提供 6 維度評分、背景 hook 追蹤使用狀況（Skill Inbox 9 條規則如長期未使用、評測過期）、編輯 `SKILL.md` 時的品質／資安提醒。
   - [`DeadHead04/skillEd`](https://github.com/DeadHead04/skillEd)（Apache-2.0）：提供 CLI 與 MCP Server 雙介面，讓 Codex／Claude Code 直接在工作流內跑 skill 回歸測試。

### 3.2 基準測試集（Benchmarks）與執行 Harness

1. **`benchflow-ai/skillsbench`（SkillsBench）**（Apache-2.0）
   - 來源：[GitHub repo](https://github.com/benchflow-ai/skillsbench)、[skillsbench.ai](https://skillsbench.ai/)、[arXiv 論文](https://arxiv.org/)（論文連結見下方未驗證說明）
   - 專為衡量 **Agent Skills 成效** 設計的跨領域基準測試集（v1.1 含 87 個原生任務，涵蓋軟體工程、資料分析、醫療等），以確定性 outcome verifier 配對比較「無 skill」、「人工精選 skill」與「模型自生 skill」。
   - 研究關鍵發現：人工精選 skill 平均提升明顯（論文報告約 16+ 個百分點，但各領域差異大）；模型自行產生的 skill 往往幾乎無增益；**精簡模組化的流程指示勝過冗長完整文件**。
   - 執行依賴 BenchFlow CLI 與沙盒（預設 Modal 雲端，本機可用 `--sandbox docker`）。

2. **`harbor-framework/harbor`（Harbor）**（Apache-2.0）
   - 來源：[GitHub repo](https://github.com/harbor-framework/harbor)
   - 由 Terminal-Bench 團隊打造容器化並行評測 harness（支援 Claude Code、OpenHands、Codex CLI），可執行 Terminal-Bench 2.0、SWE-bench 等並支援 Modal、Daytona、LangSmith 等雲端沙盒；同時也是 `NVIDIA/SkillEvaluator` Tier 3 所採用的執行層。

### 3.3 可整合用來測 Skills 的通用 LLM／Agent 評測框架

1. **`promptfoo/promptfoo`**（MIT）
   - 來源：[GitHub repo](https://github.com/promptfoo/promptfoo)、[Promptfoo Claude Agent SDK 文件](https://promptfoo.dev/)
   - 目前最熱門的開源 LLM／Agent 評測與 CI gate 工具（約 29.1k stars）。
   - 提供 `anthropic:claude-agent-sdk`（別名 `anthropic:claude-code`）provider，可透過 `apiKeyRequired: false` 沿用本機 Claude Code 登入 session，並支援 `agent-rubric` 讓 agent 檢查 workspace 產物；官方文件明確包含 **Windows** 的 `working_dir` 設定注意事項。

2. **`UKGovernmentBEIS/inspect_ai`**（MIT）
   - 來源：[GitHub repo](https://github.com/UKGovernmentBEIS/inspect_ai)
   - 英國 AI Security Institute 開源的 Python 評測框架，擅長多輪工具呼叫、MCP 與沙盒 agent 評測；社群另提供 [`meridianlabs-ai/inspect_harbor`](https://github.com/meridianlabs-ai/inspect_harbor) 讓 Inspect AI 直接執行 Harbor 任務與資料集。

### 3.4 靜態驗證、Lint 與資安掃描（補充 `agentskills/skills-ref`）

1. [`agent-ecosystem/skill-validator`](https://github.com/agent-ecosystem/skill-validator)（MIT）：除了 spec 結構檢查，還涵蓋連結有效性、多餘人類文件偵測（如誤放於根目錄的 `README.md`/`CHANGELOG.md`）、內容密度分析與選用 LLM 品質評分。
2. [`himself65/skill-lint`](https://github.com/himself65/skill-lint)（MIT）：Node.js CLI／GitHub Action（`npx skill-lint`），特別支援 Claude Code 擴充 frontmatter 欄位檢查（`context`、`model`、`paths`）。
3. [`cisco-ai-defense/skill-scanner`](https://github.com/cisco-ai-defense/skill-scanner)（Apache-2.0，約 2.9k stars）：多引擎資安掃描（YAML + YARA-X、Python bytecode、AST/dataflow taint 分析、選用 LLM-as-a-judge），針對供應鏈與 prompt injection 風險。
4. [`snyk/agent-scan`](https://github.com/snyk/agent-scan)（Apache-2.0，約 3.4k stars）：Snyk 開源掃描器，自動探索並審計本機 MCP servers 與 `SKILL.md` skills（tool poisoning、資料外洩、credential 洩漏等）。

---

## 4. 與既有研究的互補與對照

- 相較於 [`agentskills/skills-ref`](file:///c:/myskills/.scratch/evaluate-paper/research/agent-skills-spec.md)（demo 性質的純 frontmatter 結構驗證）：
  - `agent-ecosystem/skill-validator` 與 `himself65/skill-lint` 補上了連結檢查、冗餘檔案偵測、Claude Code 擴充欄位與 CI Action。
  - `NVIDIA/SkillEvaluator` Tier 1 更進一步補齊 harness 相容性矩陣與 Gitleaks／Bandit／SkillSpector 資安閘門。
  - `cisco-ai-defense/skill-scanner` 與 `snyk/agent-scan` 專攻資安與供應鏈風險。
- 相較於 Anthropic 官方 [`skill-creator`](file:///c:/myskills/.scratch/skill-creator-evals/research/anthropic-skill-creator.md)（側重單一 skill 的開發迭代、subagent grader/comparator、與 **description 觸發率最佳化迴圈**）：
  - **觸發率最佳化（`run_loop.py`）仍是 `skill-creator` 的獨特強項**；本次調查多數框架（`alibaba/skill-up`、`claude plugin eval`、`SkillEvaluator`、`SkillsBench`）主力在「行為正確性／task lift」，較少內建自動改寫 description 的 train/test split 迴圈。
  - **Windows 原生可用性與 CI 自動化**則是 `skill-creator` 的弱點（`run_eval.py` 的 `select.select()` 地雷）；這方面 `alibaba/skill-up` 與 `promptfoo` 明顯更成熟。
  - **跨 repo／公開標準化比較**方面，`SkillsBench` 與 `Harbor` 補足了 `skill-creator` 偏「針對單一 skill 手寫 2–3 個 eval」的規模限制。

---

## 5. 未驗證／限制

- **GitHub 星數與最新 commit 日期**：因本執行環境沙盒無法直連 `api.github.com`，所有星數皆取自搜尋引擎索引到的 GitHub 頁面／公開摘要快照（其中 `NVIDIA/SkillEvaluator` 不同快照介於 ~3.7k 與 ~5.3k），**精確即時數值皆未驗證**。
- **本機實測狀態**：本次未安裝或執行任何上述專案（包括 `alibaba/skill-up`、`NVIDIA/SkillEvaluator`、`promptfoo`、`claude plugin eval`、`eval-view` 等）之實際 Windows 行為、Token 成本與耗時。
- **細節未核實項目**：
  - `SkillsBench` 論文之確切 arXiv ID 與實驗表格全文未直接讀取。
  - `claude plugin eval` 的確切子頁面 URL 與全部 CLI flags 未直接讀取全文。
  - `Evol-ai/SkillCompass`、`DeadHead04/skillEd`、`agent-ecosystem/skill-validator`、`himself65/skill-lint` 之 Windows 實跑支援度未驗證。
  - `promptfoo` 對 Windows 除 `claude-agent-sdk` 外的其他 provider 與 CLI 邊界情況未實測。
  - `agentskills.io` 官網的《Evaluating skill output quality》頁面僅透過搜尋摘要確認其 `evals/evals.json` 與 `with_skill` vs. `without_skill` 建議，未逐字讀取完整網頁。

---

## 6. 對本 repo（`myskills`）的選型參考

1. **想先跑「免 API key、快速 CI 閘門」**：
   - 可評估在 CI 加入 `NVIDIA/SkillEvaluator` **Tier 1**（`--tiers 1`，免 Docker、含 harness 相容與資安掃描）或 `himself65/skill-lint`（`npx` 輕量），補齊現有 `tests/` 的靜態檢查與資安盲點。
   - 若擔心第三方 skill 或內含腳本的安全風險，可搭配 `cisco-ai-defense/skill-scanner` 或 `snyk/agent-scan`。
2. **想在原生 Windows 做「行為回歸與有／無 skill 對照評測」**：
   - 優先考慮 **`alibaba/skill-up`**（明確支援 Windows、宣告式 YAML、支援 Claude Code／Codex）或 **`promptfoo`**（生態最成熟、可直接掛 `anthropic:claude-agent-sdk` 沿用本機登入）。
   - 若主要只測 Claude Code，且本機版本已達 v2.1.269+，可直接試用零額外安裝的 **`claude plugin eval`**（`init` + 內建 baseline Δ）。
3. **想最佳化 `SKILL.md` 的 `description` 觸發率**：
   - 仍以參考 Anthropic `skill-creator` 的 20 題 near-miss + train/test split 設計為主（在 WSL 跑，或自行把 `select.select()` 改寫為 thread/queue）。
4. **暫時不急著導入的重型方案**：
   - `benchflow-ai/skillsbench` 與 `harbor-framework/harbor` 適合大規模跨領域／跨模型基準研究，對維護少數個人／團隊 skills 的本 repo 來說成本與容器門檻較高，但可參考其研究結論（**保持 `SKILL.md` 精簡模組化、對比有／無 skill 算 Δ**）。

---

## 7. 來源

- `NVIDIA/SkillEvaluator`：https://github.com/NVIDIA/SkillEvaluator
- `alibaba/skill-up`：https://github.com/alibaba/skill-up
- `benchflow-ai/skillsbench`：https://github.com/benchflow-ai/skillsbench （官網：https://skillsbench.ai/ ）
- `harbor-framework/harbor`：https://github.com/harbor-framework/harbor
- `promptfoo/promptfoo`：https://github.com/promptfoo/promptfoo （文件：https://promptfoo.dev/ ）
- `UKGovernmentBEIS/inspect_ai`：https://github.com/UKGovernmentBEIS/inspect_ai
- `meridianlabs-ai/inspect_harbor`：https://github.com/meridianlabs-ai/inspect_harbor
- `hidai25/eval-view`：https://github.com/hidai25/eval-view （官網：https://evalview.com/ ）
- `tesslio/skill-eval`：https://github.com/tesslio/skill-eval （文件：https://tessl.io/ ）
- `Evol-ai/SkillCompass`：https://github.com/Evol-ai/SkillCompass
- `DeadHead04/skillEd`：https://github.com/DeadHead04/skillEd
- `agent-ecosystem/skill-validator`：https://github.com/agent-ecosystem/skill-validator
- `himself65/skill-lint`：https://github.com/himself65/skill-lint
- `cisco-ai-defense/skill-scanner`：https://github.com/cisco-ai-defense/skill-scanner
- `snyk/agent-scan`：https://github.com/snyk/agent-scan
- Claude Code 文件：https://code.claude.com/docs/en/skills
- Agent Skills 官網：https://agentskills.io/
- 既有研究：`c:\myskills\.scratch\skill-creator-evals\research\anthropic-skill-creator.md`
- 既有研究：`c:\myskills\.scratch\evaluate-paper\research\agent-skills-spec.md`
