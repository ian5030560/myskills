# 無頭模式下 shell 工具呼叫被 allowlist 擋掉：官方文件與第一方 skill 怎麼處理

調查日期：2026-12-14。只採用一手來源，並附網址：

- [P] Claude Code 權限：https://code.claude.com/docs/en/permissions
- [M] 權限模式：https://code.claude.com/docs/en/permission-modes
- [H] 無頭模式：https://code.claude.com/docs/en/headless
- [K] Hooks：https://code.claude.com/docs/en/hooks
- [T] 工具參考：https://code.claude.com/docs/en/tools-reference
- [CS] Claude Code skills：https://code.claude.com/docs/en/skills
- [AS] Agent Skills 規格：https://agentskills.io/specification
- [AU] Using scripts in skills：https://agentskills.io/skill-creation/using-scripts
- [AN] https://github.com/anthropics/skills/tree/main/skills（讀了 `pdf`、`webapp-testing`、`skill-creator` 三份 SKILL.md 的 raw 檔）

標示 UNVERIFIED 的是無法從一手來源確認的項目。

---

## 1. Bash 規則怎麼比對

- 規則比對的是整段命令文字，`*` 代表任意文字。`Bash(ls:*)` 與 `Bash(ls *)` 等價；`:*` 只在樣式結尾才有效。[P] Wildcard patterns
- `&&`、`||`、`;`、`|`、`|&`、`&`、換行都是分隔符，每個子命令都必須被允許，整段才不會跳提示。`safe-cmd *` 不會放行 `safe-cmd && other-cmd`。[P] Bash > Compound commands
- 會被剝掉再比對的前綴：`timeout`、`time`、`nice`、`nohup`、`stdbuf`、`command`、`builtin`。環境變數前綴：allow 規則只會跳過「已知安全」的變數，`NODE_ENV=test npm test` 可比對 `npm test *`；deny/ask 規則則跳過任何變數。[P] Bash > Wrappers
  - 推論：`export VAR=x && python ...` 會被拆成兩個子命令，`export` 不在唯讀集合也沒有 allow 規則，因此整段被拒。官方文件沒有逐字點名 `export`，所以「export 為什麼被拒」是推論（UNVERIFIED）。
  - 推論：自訂變數（例如 `OPENALEX_EMAIL=x python ...`）是否屬於「已知安全變數」，文件沒有列出清單（UNVERIFIED）。
- `cd` 進工作目錄內的路徑算唯讀，`cd packages/api && ls` 若各部分都合格就不跳提示。但 `cd` 加 `git`（換目錄時）、`cd` 加重新導向（無法判斷目標相對於哪個目錄，`/dev/null` 例外）會跳提示。[P] Read-only commands
- 重新導向：`> file`、`>> file`、`2> file` 會另外檢查目標是否符合 `Edit` 規則、受保護路徑與工作目錄；`Bash(git commit *)` 只放行命令，不放行目標。`2>&1` 與 `/dev/null` 不檢查。[P] Redirections
  - 這解釋 `python -I script.py ... > out.json` 被拒：python 命令本身即使符合 allow 規則，目標檔還要過 Edit 檢查。是否因此被拒取決於 Edit 規則與路徑（UNVERIFIED，文件沒有拿這個例子說明）。
- 子 shell、命令替換、`for` 迴圈本體：deny/ask 規則會看進去；allow 規則怎麼處理，文件沒有明講（UNVERIFIED）。[P] Compound commands
- 官方警告：「Bash permission patterns that try to constrain command arguments are fragile」。[P] Bash > Read-only commands 之後的 WARNING 區塊
- `Bash(command:rm *)` 這類針對 command 欄位的規則會被忽略並產生啟動警告。[P] 約第 161 行

## 2. 優先序、PowerShell、無頭模式

- 評估順序 deny → ask → allow，先中先贏；deny 不能被更窄的 allow 蓋掉。[P] Manage permissions
- 各層設定的規則會合併，任何一層 deny 即生效；`--allowedTools` 不能蓋掉 managed deny。[P] Settings precedence
- PowerShell 工具有自己的規則 `PowerShell(Get-ChildItem *)`，與 Bash 規則是分開的，語法形狀相同；比對時會先把別名正規化，並解析 AST；`|`、`;`（PowerShell 7+ 還有 `&&`、`||`）會拆成子命令，每個都要被允許。[P] PowerShell；[T] PowerShell tool
  - 所以 `--allowedTools "Bash(python:*)"` 完全不涵蓋 PowerShell 工具，這與 issue 裡「PowerShell 工具沒在 allowlist，連 bare `python path\script.py` 都被拒」一致。
- 在 Windows 上，沒有 Git Bash 時 PowerShell 工具自動啟用，且「Claude treats PowerShell as the primary shell」；有 Git Bash 時 claude.ai 與 Console 帳號預設也開。可用 `CLAUDE_CODE_USE_POWERSHELL_TOOL=0` 關閉。[T] PowerShell tool > Availability
  - 在 Windows 上 deny 任何 Bash 規則會連帶關掉 PowerShell 工具（同一節）。
- `-p`：v2.1.302 以後沒設模式就從 Manual（default）開始，「Calls needing approval are denied unless you approve them with an allow rule, hook, `canUseTool` callback, or `--permission-prompt-tool`」。也就是不提示、直接拒絕。[M] Tool calls denied in `claude -p` and Agent SDK runs；[H] Auto-approve tools
- 模式：`acceptEdits` 自動放行檔案編輯與 `mkdir/touch/rm/rmdir/mv/cp/sed`，其他 shell 命令仍需規則；`dontAsk` 把會提示的全部拒絕（適合鎖死的 CI）；`auto` 由分類器審查；`bypassPermissions` 放行幾乎所有事，只建議用在隔離容器或 VM；`plan` 只讀加探索。[M] Permission mode descriptions；[H]
- `--permission-prompts none`（v2.1.259+）與設定 `permissions.denyInsteadOfPrompting`：沒有人能回答時直接拒絕並告訴模型「不要重試」。[H] Turn off permission prompts in unattended runs
  - 這與本案相關：模型是「被拒後換形狀重試」。文件說該旗標會讓 Claude 被告知別重試，但沒有保證模型一定照做（UNVERIFIED）。
- 拒絕紀錄：`--output-format stream-json` 時以 `permission_denied` 系統訊息呈現，最後的 result 訊息列出 `permission_denials`。[H] 同上。純 `json` 輸出是否也有 `permission_denials`，這頁沒寫（UNVERIFIED）；Agent SDK 的 result 訊息型別在 https://code.claude.com/docs/en/agent-sdk/typescript#sdkresultmessage（未讀）。
- 專案 `.claude/settings.json` 的 `permissions.allow` 只有在接受 workspace trust 後才生效；`-p` 不顯示信任對話框，所以專案層 allow 規則在從沒互動式信任過的資料夾裡不會生效。`deny`/`ask` 不受影響；`.claude/settings.local.json`（未被 git 追蹤時）不需要信任步驟。[P] Project allow rules and workspace trust
- 用 `--settings <檔案或 JSON>` 可在 `-p` 傳入設定。[H] bare 模式表格；`--bare` 仍會讀 settings 的權限規則。[H] Start faster with bare mode

## 3. `allowed-tools`（skill 前言欄位）

- Agent Skills 規格：「A space-separated string of tools that are pre-approved to run」，標為 Experimental，「Support for this field may vary between agent implementations」。範例 `Bash(git:*) Bash(jq:*) Read`。[AS] allowed-tools field
- Claude Code：接受空白或逗號分隔字串或 YAML 清單；它「pre-approves tools. It doesn't restrict them」；技能啟動時 Claude 可不經提示使用清單內工具。[CS] allowed-tools
  - 授權在主對話中「clears when you send a message after the turn that invokes the skill ends」；要整段 session 有效請用權限設定的 allow 規則。[CS]
  - 在 `-p` 也會套用：「Claude Code applies a project skill's `allowed-tools` even in a `-p` run in a folder you've never trusted」。[CS] Headless and trust 一節
  - 若 managed 設定 `allowManagedPermissionRulesOnly`，專案與個人 skill 的 `allowed-tools` 會被忽略；MCP skill 的也會被忽略。[CS]
- 內附 script：可用 `${CLAUDE_SKILL_DIR}` 在 SKILL.md 內文與 `allowed-tools` 兩處使用同一個變數，例如 `allowed-tools: Bash("${CLAUDE_SKILL_DIR}/scripts/render.sh" *)`，官方稱這樣可讓 skill 不經提示執行內附 script。[CS] ${CLAUDE_SKILL_DIR}
  - 注意範例是直接執行 script（可執行檔），不是 `python script.py`；`Bash(python *)` 要寫成本案用的形狀。`${CLAUDE_SKILL_DIR}` 替換後的 Windows 路徑（反斜線、空白）能否被規則正確比對，文件沒有說（UNVERIFIED，要實測）。
- `allowed-tools` 對本案的限制：只有 skill 被調用時才授權，且列出的規則仍然逐子命令比對，所以 `export ... && python ...`、`> out.json` 等形狀問題不會因此消失。

## 4. 第一方 skill 怎麼寫 script 呼叫

- Agent Skills 官方指南：用「relative paths from the skill directory root」，「The agent resolves these paths automatically — no absolute paths needed」，範例 `bash scripts/validate.sh "$INPUT_FILE"`、`python3 scripts/process.py --input results.json`。[AU] Referencing scripts from SKILL.md
- 同指南的設計建議：資料走 stdout、診斷走 stderr；提供 `--output FILE` 旗標「write output to FILE instead of stdout」；輸出太大時要求 `--output` 旗標指向檔案或 `-`。輸入全部走旗標、環境變數或 stdin。[AU] Designing scripts for agentic use
- anthropics/skills：
  - `webapp-testing` 寫 `python scripts/with_server.py --server "npm run dev" --port 5173 -- python your_automation.py`，相對路徑、沒有環境變數、沒有重新導向，並要求「Always run scripts with `--help` first」。https://raw.githubusercontent.com/anthropics/skills/main/skills/webapp-testing/SKILL.md
  - `skill-creator` 寫 `python -m scripts.aggregate_benchmark ...`、`python -m scripts.package_skill ...`，相對路徑。https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/SKILL.md
  - `pdf` 沒有 script 呼叫，只有 `pdftotext input.pdf output.txt`、`qpdf ... -- merged.pdf` 這類以參數指定輸出檔的形狀，沒有 `>`。https://raw.githubusercontent.com/anthropics/skills/main/skills/pdf/SKILL.md
  - 三份的前言都沒有 `allowed-tools`，也都沒提到 Windows。（這三份我讀過；其餘 skill 未讀，UNVERIFIED）
  - 結論：第一方 skill 沒有針對「被前綴規則擋」做任何處理，只是剛好用相對路徑、單一命令、輸出檔以參數指定，因此天然符合前綴規則。這是觀察，不是文件宣稱的設計理由。
- Claude Code 的 `!` 注入命令：skill 內 `` !`command` `` 在模型看到內容前執行，結果取代佔位符；受權限規則檢查，沒有解析成 allow 的命令會中止 skill，要靠 `allowed-tools` 預先核准。可用 `shell: powershell` 指定 shell。[CS] Inline command injection；`shell` field
  - 這是「不讓模型決定命令形狀」的官方機制：命令形狀由 SKILL.md 作者固定。限制：它在 skill 載入時跑，需要的參數（如 DOI）必須在那時已知，例如來自 `$ARGUMENTS`（變數替換細節 UNVERIFIED，未讀完 [CS] 後 11,582 字元）。

## 5. 文件列出的替代做法

- PreToolUse hook：回傳 `permissionDecision: "allow"` 可跳過提示，但 deny/ask 規則仍照常評估；`updatedInput` 可改寫整個輸入；多個 hook 優先序 deny > defer > ask > allow。[K] PreToolUse decision control；[P] Precedence among rules, hooks
  - 官方明文用法：「The hook can deny the call, but staying silent doesn't approve it」，沒輸出等於交給一般流程。[K] Deny example
  - hook 的 `if` 欄位用同一套權限規則語法，但「best-effort」，官方建議強制 allow/deny 要用權限系統。[K] The `if` field
  - Windows 上要匹配 `Bash|PowerShell`，只匹配 `Bash` 不夠。[T] PowerShell tool > Relation
  - 專案 `.claude/settings.json` 的 hook 在 `-p` 會執行（沒有 `--bare` 時，即使資料夾未信任）。[H] bare 模式警告區塊。hook 在 `--bare` 或透過 `--settings` 傳入時不會跑。[H]
- MCP 工具：allow 規則寫 `mcp__<server>__<tool>` 或 `mcp__<server>__*`。[P] MCP；MCP 規則不能帶括號參數。[P] 約第 141 行。要把 `fetch_metrics.py` 包成 MCP server 需要自己寫 server，文件沒有「把 script 包成 MCP」的專章，這一條只是組合以上事實（UNVERIFIED）。
- 包成單一入口：文件沒有專門寫法。唯一相關的官方建議是把複雜命令移進 script（「A one-off command works well when you're invoking a tool with a few flags. When a command grows complex enough ... a tested script in `scripts/` is more reliable」）。[AU] Tips for one-off commands
- 沙箱：OS 層強制，與命令文字無關，但「isn't a security boundary」，且 Windows 的 PowerShell 工具不支援沙箱。[P] Bash rule limits；[T] PowerShell tool > Preview limitations

---

## What this means for evaluate-paper

依證據強度與風險排序：

1. **SKILL.md 把命令形狀固定成「單一、相對路徑、無前綴、無重新導向」，並要求輸出用 script 自己的旗標寫檔。**
   - 證據：每個子命令都得被允許（[P] Compound commands）；重新導向目標另外檢查（[P] Redirections）；第一方 skill 與 [AU] 都用相對路徑加單一命令加 `--output FILE`。
   - 做法：給 `fetch_metrics.py` 加 `--output <path>`（或沿用現有路徑）；環境需求寫進 script 內部，不要叫模型 `export`；不要寫 `cd`、`&&`、`>`、`2>&1`、`;`。
   - 風險：低。模型仍可能自己組合別的形狀，所以只能降低機率，不是保證；`--help` 先行（[webapp-testing]）也能減少亂試。

2. **評估時用 `--settings` 或使用者層設定把 allow 規則涵蓋 Windows 實際會用到的工具：`Bash(python *)` 加 `PowerShell(python *)`，或用 `CLAUDE_CODE_USE_POWERSHELL_TOOL=0` 讓模型只剩 Bash。**
   - 證據：PowerShell 有獨立規則、且 Windows 上它是主要 shell（[T] PowerShell tool；[P] PowerShell）。
   - 風險：低到中。關閉 PowerShell 的環境變數是否也讓 Bash 在沒有 Git Bash 的機器上無法用，要看使用者環境（[T] 寫 Windows 沒有 Git Bash 時 PowerShell 才是自動啟用的那個，UNVERIFIED 關掉之後的行為）。專案層 `.claude/settings.json` 的 allow 在 `-p` 未必生效（[P] workspace trust），所以比較測試（`benchmarks/compare-models/run.sh`）建議用 `--settings` 或 `settings.local.json`。

3. **在 SKILL.md 的 `allowed-tools` 加 `Bash(python *)`（或改成 `${CLAUDE_SKILL_DIR}` 形式）。**
   - 證據：[CS] 說 `-p` 也套用；[AS] 範例；但標為 Experimental，且只在 skill 啟動後有效。
   - 風險：中。本 repo 的 `tests/test_skill_files.py` 允許 `allowed-tools`，但規格說各 agent 支援不一；`python` 前綴很寬（任何 python 命令都被放行），比 `fetch_metrics.py` 單一路徑寬鬆。不能解決形狀問題，只能解決「沒有任何規則」的問題。

4. **PreToolUse hook 專門放行 `fetch_metrics.py`（只供比較測試用，不隨 skill 分發）。**
   - 證據：[K] 的 `allow` 與 `if` 規則；[P] 說 hook 不繞過 deny/ask。
   - 風險：中。skill 無法自帶 hook 到使用者環境（本 repo 靠 `npx skills add` 分發，hook 需要寫進使用者設定，這是違背最小侵入的做法）；Windows 要匹配 `Bash|PowerShell`；`if` 是 best-effort。只適合 `compare-models/run.sh` 這類自己控制設定的場合。

5. **（不建議先做）把 script 包成 MCP 工具。**
   - 證據：規則寫法有文件（[P] MCP），但包裝方式沒有第一方指引。
   - 風險：高。需要維護一個 server，也違背 ADR 0003「keyless script」的簡單性；而且使用者自己的 MCP（keyed metrics）已經是另一條路，會混淆。

**建議順序**：先做 1（零成本、可測），再用 2 修 `compare-models/run.sh` 的 `--allowedTools`；3 視需要；4、5 先不做。
