# awesome-copilot 六個 GitHub 相關 skill 研究（commit、Actions、issue）

調查日期：2026-12-20。目的：決定 myskills 要不要採用這些 skill 或其中的做法（commit 慣例、pytest／pylint 的 GitHub Actions CI、issue 處理）。

只採用一手來源。skills.sh 頁面只是目錄（六頁都回 200），內容一律讀 GitHub 上的原始檔。

## 來源

**skill 原始檔**：`github/awesome-copilot`，`main` 的 HEAD 是 `ccf3a00b8ff9e1f885aa0b6d6599d04ec11d226b`（2026-12-18T22:41:17Z），檔案都從 `https://raw.githubusercontent.com/github/awesome-copilot/ccf3a00b8ff9e1f885aa0b6d6599d04ec11d226b/skills/<name>/...` 讀取。repo 授權是 MIT（`gh api repos/github/awesome-copilot` → `license.spdx_id`）。

| skill | 最後修改的 commit（`gh api repos/github/awesome-copilot/commits?path=skills/<name>`） | 檔案 |
|---|---|---|
| git-commit | `a8940549dcf7`，2026-11-05，"fix(git-commit): check operation state and extra edits before staging" | `SKILL.md`（163 行） |
| create-github-action-workflow-specification | `caab1f623bb6`，2026-02-24，"Convert all prompts to skills and update plugin manifests" | `SKILL.md`（276 行） |
| github-actions-hardening | `df566343b3a6`，2026-06-16，"feat: add github-actions-hardening skill (#2002)" | `SKILL.md`（160 行）＋ `references/` 5 檔：`injection.md`、`permissions-and-tokens.md`、`report-format.md`、`supply-chain.md`、`triggers-and-privilege.md` |
| github-actions-efficiency | `12666c97ee0d`，2026-05-25，"2 new efficiency skills ... (#1766)" | `SKILL.md`（79 行）＋ `references/` 4 檔：`actions.md`、`patterns.md`、`reporting.md`、`review-rubric.md` |
| github-actions-runtime-upgrade-conventions | `128b0eda416c`，2026-06-19，"Add GitHub Actions runtime upgrade skill (#2016)" | `SKILL.md`（65 行） |
| github-issues | `d277f399dbe9`，2026-10-07，"Add a caution to the github-issues remove-all-labels reference" | `SKILL.md`（218 行）＋ `references/` 10 檔：`dependencies.md`、`images.md`、`issue-fields.md`、`issue-types.md`、`labels.md`、`milestones.md`、`projects.md`、`search.md`、`sub-issues.md`、`templates.md` |

六個 skill 都沒有 `scripts/` 或 `assets/`。

**用來查證的一手來源**（2026-12-20 讀取）：

- [CC] Conventional Commits 1.0.0：https://www.conventionalcommits.org/en/v1.0.0/
- [CL] commitlint `config-conventional` 原始碼：https://raw.githubusercontent.com/conventional-changelog/commitlint/master/%40commitlint/config-conventional/src/index.ts
- [GIT-RN] Git 2.56 release notes：https://raw.githubusercontent.com/git/git/master/Documentation/RelNotes/2.56.0.adoc；[GIT-ADD] https://raw.githubusercontent.com/git/git/master/Documentation/git-add.adoc；[GIT-TR] https://raw.githubusercontent.com/git/git/master/Documentation/config/trailer.adoc
- [SEC] Secure use reference：https://docs.github.com/en/actions/reference/security/secure-use
- [LOCK] Workflow dependency lockfiles：https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles
- [EV] Events that trigger workflows：https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
- [WS] Workflow syntax：https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax
- [CH-N20] Changelog 2025-09-19（含 editor's notes 到 2026-08-25）Deprecation of Node 20：https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- [CH-N20X] Changelog 2026-09-24 Node 20 is no longer available：https://github.blog/changelog/2026-09-24-node-20-is-no-longer-available-in-github-actions/
- [CH-PRT1] Changelog 2025-11-07 pull_request_target and environment branch protections changes：https://github.blog/changelog/2025-11-07-actions-pull_request_target-and-environment-branch-protections-changes/
- [CH-PRT2] Changelog 2026-06-18 Safer pull_request_target defaults for actions/checkout：https://github.blog/changelog/2026-06-18-safer-pull_request_target-defaults-for-github-actions-checkout
- [CH-PRT3] Changelog 2026-11-02 pull_request_target blocked by default December 2：https://github.blog/changelog/2026-11-02-pull_request_target-blocked-by-default-december-2
- [REST-ISS] REST Create an issue：https://docs.github.com/en/rest/issues/issues#create-an-issue
- [MCP] github/github-mcp-server README：https://raw.githubusercontent.com/github/github-mcp-server/main/README.md
- [NPM] npm registry `@modelcontextprotocol/server-github`：https://registry.npmjs.org/@modelcontextprotocol/server-github
- [SP] actions/setup-python README：https://raw.githubusercontent.com/actions/setup-python/main/README.md
- action tag ↔ SHA：`gh api repos/actions/<repo>/git/ref/tags/<tag>`、`gh api repos/actions/<repo>/releases/latest`
- [SPEC] Agent Skills 規格的整理：`.scratch/evaluate-paper/research/agent-skills-spec.md`（下文的「規則 #N」指那份表格）

標示「unconfirmed」的項目是推論或沒有查證到一手來源。

---

## 1. git-commit

**Frontmatter**：`name: git-commit`；`license: MIT`；`compatibility: 'Requires Git. The --resolved option of git add requires Git 2.56 or later. ...'`；`allowed-tools: shell(git:*)`；description 444 字元，寫了何時用（要 commit、拆 commit、`/commit`、conventional commit）和何時不用（只要訊息、push、PR、rebase、改歷史）。

**做什麼**（依 SKILL.md 的 Workflow）：

1. 先讀 repo 規則：commitlint 設定、`CONTRIBUTING.md`、`git log --oneline -10`；repo 規則和 skill 衝突時以 repo 為準。
2. `git status --porcelain`、`git diff --staged`、`git diff` 看改動；沒有改動就不做空 commit。
3. Staging 前先檢查有沒有進行中的操作（`MERGE_HEAD`、`CHERRY_PICK_HEAD`、`REVERT_HEAD`、未合併檔案、`git status --long`）。有的話不拆 commit、不 unstage；只自行解決 `UU`／`AA` 文字檔衝突（Git ≥ 2.56 用 `git add --resolved`，舊版用 `git diff --check` 確認沒有衝突標記再 `git add`），其他問使用者。沒有的話「一個邏輯改動一個 commit」，用 `git reset -q -- <path>` 和 `git add -- <path>` 調整；禁止 `git add -p`／`-i`（需要人互動）；不 commit `.env`、`credentials.json`、私鑰。
4. 從 diff 推 type、scope、summary。
5. 一般情況用多個 `-m`（每段一個），長訊息用 `git commit -F <file>`；merge／cherry-pick／revert 時用 `git commit --no-edit` 保留 Git 準備好的訊息。
6. `git log -1 --stat --first-parent`、`git status --porcelain` 確認。

安全規則：不改 git config；不用 `--no-verify`（除非使用者要求）；hook 失敗時修好重跑，不用 `--amend`；不 `reset --hard`、不 `rebase`；不 push（除非使用者要求），不 force push 預設分支。

訊息格式規則：summary 用祈使句、第一行 ≤ 72 字元、結尾不加句號；footer 用 `Token: value` 或 `Token #value`。type 表是 11 個：feat、fix、docs、style、refactor、perf、test、build、ci、chore、revert。

**查證**

| skill 的說法 | 結果 | 來源 |
|---|---|---|
| Conventional Commits 只定義 `feat`、`fix`，其他 type 不是規格強制 | 正確。規格說 "Additional types are not mandated"，並舉 build、chore、ci、docs、style、refactor、perf、test 為例 | [CC] |
| 其他 type 來自 `@commitlint/config-conventional` | 正確。它的 `type-enum` 正好是這 11 個 | [CL] |
| 破壞性改動用 `!`（緊接在 `:` 前）或 `BREAKING CHANGE:` footer；必須大寫；`BREAKING-CHANGE` 同義 | 正確 | [CC] |
| footer token 用 `-` 取代空白；分隔是 `: ` 或 ` #` | 正確 | [CC] |
| Git 只把 `Token: value` 當 trailer | 正確（預設）。`trailer.separators` 預設只認 `:`，可另外設定 | [GIT-TR] |
| `git add --resolved` 需要 Git 2.56 | 正確。2.56 release notes："'git add' has been taught a new '--resolved' option"；有殘留衝突標記時整個指令拒絕 stage | [GIT-RN]、[GIT-ADD] |
| 祈使句、72 字元、不加句號 | 規格沒有這些規定，是 skill 自己的慣例。commitlint `config-conventional` 的 header 上限是 100（不是 72），也禁止 subject 結尾加 `.` | [CC]、[CL] |

**規格相容性**：frontmatter 六個欄位都在允許範圍內（規則 #4）；`allowed-tools: shell(git:*)` 是字串（規則 #18），但 `shell(...)` 是 Copilot 的工具名稱寫法，Claude Code 用的是 `Bash(git:*)`——同一行在兩個代理裡意義不同（unconfirmed：沒有實際在 Claude Code 測試它會被忽略還是報錯）。只有單一檔案，不涉及引用深度。

## 2. create-github-action-workflow-specification

**Frontmatter**：只有 `name`、`description`（131 字元："Create a formal specification for an existing GitHub Actions CI/CD workflow, optimized for AI consumption and workflow maintenance."）。沒有 license、沒有「何時使用」。

**做什麼**：針對一個既有 workflow 檔，產生一份「與實作無關」的規格文件，存到 `/spec/spec-process-cicd-[workflow-name].md`。內嵌一份很長的模板：YAML frontmatter（title、version、owner: DevOps Team、tags）、Mermaid 流程圖、jobs 依賴表、功能／安全／效能需求矩陣（REQ-/SEC-/PERF- 編號）、輸入輸出契約、secrets、執行限制、錯誤處理、品質閘門、監控與告警、外部整合、稽核與治理、edge cases、驗證準則、變更管理、版本歷史。另有 7 步分析指示、Mermaid 寫法、「token 最佳化」建議（多用表格、條列）。

**不靠任何工具或指令**；沒有對 GitHub Actions 行為做具體技術主張，因此沒有可查證的事實。

**問題**：

- 正文第一行是 `${input:WorkflowFile}`——這是 VS Code prompt file 的變數語法，最後一次修改的 commit 訊息就是 "Convert all prompts to skills"，可見是 prompt 轉 skill 時留下的，在 skill 裡不會被代入（unconfirmed：依 commit 訊息推論）。
- 模板的大部分欄位（SLA、告警對象、secret 輪替、稽核保留）對單人小 repo 會變成空格子或編造的內容。

**規格相容性**：frontmatter 合規；description 沒寫「何時使用」，違反規則 #26（建議等級）。

## 3. github-actions-hardening

**Frontmatter**：只有 `name`、`description`（929 字元，接近 1024 上限；列了大量觸發語句）。

**做什麼**（依序七步）：

1. 列出 `on:` 觸發，分信任等級：`push`、同 repo 的 `pull_request` 是可信；fork 的 `pull_request` 唯讀 token、無 secrets；`pull_request_target`、`workflow_run`、`issue_comment`、`issues` 被歸為「高權限且外人可觸發」。
2. 找 script injection：每個 `run:`、`github-script` 的 `script:`、自訂 action 的輸入裡的 `${{ }}`，若指向 issue/PR 標題、內文、分支名、commit 訊息等外人可控資料就是注入點；修法是先放進 `env:`，在 shell 用加引號的變數。
3. 高權限觸發若 checkout 並執行 fork 的程式碼 → CRITICAL；建議拆成「無權限 `pull_request` 跑程式碼＋有權限 `workflow_run` 只讀結果」兩個 workflow。
4. 稽核 `permissions:`：沒寫就 flag；建議頂層 `permissions: {}` 或 `contents: read`，再逐 job 授權。
5. `uses:`：第三方 action 必須釘 40 字元 SHA；`@main`／`@master` 列 HIGH；`actions/*` 未釘 SHA 列 LOW；SHA 後加 `# vX.Y.Z` 註解；用 Dependabot（`package-ecosystem: github-actions`）更新。
6. secrets 與輸出：不 echo、不 `set -x`；寫入 `$GITHUB_ENV`／`$GITHUB_OUTPUT` 的不可信多行資料要用隨機 delimiter；會跑不可信程式碼時 `actions/checkout` 設 `persist-credentials: false`。
7. 依 `references/report-format.md` 產報告：先列嚴重度統計表，按問題類型分組，每個 CRITICAL/HIGH 附修正前後 YAML，最後寫 "Review each change before committing. Nothing has been modified."——不自動改檔。

**查證**

| skill 的說法 | 結果 | 來源 |
|---|---|---|
| `${{ }}` 注入；用中介環境變數是建議做法 | 正確。官方說 "the preferred approach to handling untrusted input" 是用中介環境變數；更安全的是改用 JavaScript action 以參數接收 | [SEC] |
| fork 的 `pull_request`：唯讀 token、不傳 secrets | 正確 | [EV] |
| `workflow_run` 可以拿到 secrets 和寫入 token，即使前一個 workflow 沒有 | 正確 | [EV] |
| `pull_request_target` 危險、不可 checkout 不可信程式碼 | 正確，[SEC] 說 "Avoid using the pull_request_target workflow trigger if it's not necessary" | [SEC] |
| 信任矩陣把 `issue_comment`、`issues` 的 token 寫成 read/write、有 secrets | [EV] 對這兩個事件沒有說明 token 權限；實際取決於 repo 的預設 token 權限設定（unconfirmed：[EV] 與 `GITHUB_TOKEN` 概念頁都沒寫預設值） | [EV] |
| `pull_request_target` 會用 base repo 的 workflow 定義 | **過時**。2025-12-08 起，workflow 檔和 checkout commit 一律取自預設分支，不再是 PR 的 base 分支 | [CH-PRT1] |
| （未提及）`actions/checkout` 對 fork PR 的保護 | **缺漏**。checkout v7（以及 2026-07-20 起回推到浮動的 major tag）在 `pull_request_target` 和來源是 `pull_request*` 的 `workflow_run` 裡拒絕抓 fork PR 的 head/merge 程式碼，要用 `allow-unsafe-pr-checkout` 才能關掉；釘 SHA／minor／patch 的要自己升級 | [CH-PRT2] |
| （未提及）`pull_request_target` 在公開 repo 預設封鎖 | **缺漏**。2026-12-02 起，GitHub Free／Team／Enterprise Cloud 的公開 repo 預設封鎖 `pull_request_target`，除非 Actions event policy 明確允許；私有與 internal repo 不受影響 | [CH-PRT3] |
| 第三方 action 必須釘 SHA；tag 可被移動 | 正確但**不完整**。[SEC] 現在把「workflow dependency lockfile」列為最強保護、"supersedes SHA pinning for repositories that adopt it"；檔案是 `.github/workflows/actions.lock`，由 `gh actions-lock` 產生，涵蓋遞移依賴，並滿足「Require actions to be pinned to a full-length commit SHA」政策。skill 完全沒提 | [SEC]、[LOCK] |
| Dependabot 可更新 SHA pin | 部分正確。[SEC]：Dependabot version updates 會開 PR 更新 action；但 "Dependabot only creates alerts for vulnerable actions that use semantic versioning and will not create alerts for actions pinned to SHA values"——釘 SHA 會失去漏洞警示，skill 沒提 | [SEC] |
| `actions/*` 風險較低 | [SEC] 沒有特別區分 `actions/*`；信任建議適用所有 action（Marketplace 的 Verified creator 只是「useful signal」） | [SEC] |
| 公開 repo 不要用 self-hosted runner | 正確 | [SEC] |
| `permissions: {}` 全部關閉；只要設任一權限，其餘變 `none` | 正確 | [WS] |
| 兩段式 workflow 範例 | 範例的 `workflow_run` workflow 只給 `pull-requests: write`，卻用 `actions/download-artifact` 讀另一個 run 的 artifact；跨 run 下載通常還要 `actions: read` 和 `run-id`／`github-token` 輸入（unconfirmed：沒有讀 download-artifact README 查證） | — |

**規格相容性**：frontmatter 合規；description 929 字元，在 1024 內但很長。`references/permissions-and-tokens.md` 又引用了 `triggers-and-privilege.md`，違反「引用只有一層深」（規則 #23，建議等級）。

## 4. github-actions-efficiency

**Frontmatter**：只有 `name`、`description`（92 字元："Audit GitHub Actions workflow efficiency and recommend fixes to reduce CI minutes and costs."，沒寫何時用）。

**做什麼**：

1. 量測：`rg` 搜 workflow 裡的 `on:`、`concurrency:`、`paths:`、`matrix:`、`cache:`；`gh run list --limit 10`；`gh run view --log-failed`。沒有 shell／`gh` 時請使用者貼檔案，並在回答開頭標「Static-only analysis」。沒有 workflow 時先讀 `references/actions.md` 定 baseline。
2. 五條護欄：不隱藏必要驗證；沒有理由不減少平行度（且新 critical path ≤ 原本 1.25 倍）；只保留有明確承諾的 matrix 維度；會寫回分支的 job（formatter、bot）改用 opt-in 觸發；repo YAML 與 org 設定的建議分開。
3. 從六個候選（lockfile 為 key 的依賴快取、`concurrency` 取消、去除重複 workflow、縮小觸發、縮小 matrix、平行化）挑有證據且過護欄的，最多 3 個，按「每次省下分鐘 × 每日次數」排序。
4. 有 `gh` 就在非保護分支實推驗證 path gating 和取消；不能驗證要明說。
5. 輸出：浪費來源、建議修正、驗證、影響（預期 vs 實測，PR wall-clock 與 runner 總時間分開）。

**查證**

| skill 的說法 | 結果 | 來源 |
|---|---|---|
| `concurrency` + `cancel-in-progress: true` 取消舊 run | 正確。預設只取消 pending；`cancel-in-progress: true` 才會取消執行中的 | [WS] |
| `patterns.md` 的 group `${{ github.workflow }}-${{ github.ref }}` + `cancel-in-progress: true` | 可用，但會連 `main` 上的 run 也取消。官方範例用 `cancel-in-progress: ${{ !contains(github.ref, 'release/')}}` 保護 release 分支 | [WS] |
| 「新分支的第一次 push 不能當乾淨的 path-ignore 測試」 | 與官方一致：新分支 push 的 diff 是「two-dot diff against the parent of the ancestor of the deepest commit pushed」，不是對預設分支比較。另外 push 超過 1,000 個 commit 或 diff 超過 3,000 個檔案時 paths 過濾可能失效 | [WS] |
| `patterns.md` 用 `actions/cache@v4` | 與 hardening skill 的「釘 SHA」矛盾；而且 cache 最新是 v6.1.0（2026-06-26） | `gh api repos/actions/cache/releases/latest` |

**規格相容性**：frontmatter 合規；description 沒寫何時用（規則 #26）。`SKILL.md` 用 `./references/...` 連結，路徑寫法正確。

## 5. github-actions-runtime-upgrade-conventions

**Frontmatter**：只有 `name`、`description`（148 字元）。

**做什麼**：處理 workflow log 裡的 action runtime 棄用警告（例如 Node.js）。規則：升到相容的最新 major；釘完整 SHA，不留 `@v4`／`@main`；一次升一個 action（或一組緊密相關的）一個 commit；保持行為不變。優先檢查 `actions/*`，特別是 `actions/setup-*`。驗證清單：workflow 仍可解析、觸發與權限不變、重跑受影響的 workflow、確認 release／artifact 產出、看 log 有沒有新的棄用警告。PR 說明要列 from→to、不能升 major 的原因、重跑了哪些 workflow。

**查證**

| skill 的說法 | 結果 | 來源 |
|---|---|---|
| 範例 `actions/checkout@8ade135a41bc03ea155e62e844d188df1ea18608 # v4.3.1` | **錯誤**。這個 SHA 是 `v4.1.0`（2023-09-22）；`v4.3.1` 是 `34e114876b0b11c390a56381ad16ebd13914f8d5` | `gh api repos/actions/checkout/git/ref/tags/v4.1.0`、`.../v4.3.1` |
| 範例 `actions/setup-node@60edb5dd545a775178f52524783378180af0d1f8 # v4.0.4` | **錯誤**。這個 SHA 對應的 tag 是 `v4.0.2`；`v4.0.4` 是 `0a44ba7841725637a19e28fa30b79a866c81b0a6` | `gh api repos/actions/setup-node/tags`、`.../git/ref/tags/v4.0.4` |
| 範例本身 | 一個教人處理 runtime 棄用的 skill，範例卻是 v4（Node 20 時代）的 action。現在 checkout 最新 v7.0.1、setup-node v7.2.0、setup-python v7.1.0，`action.yml` 的 `runs.using` 是 `node24` | `gh api repos/actions/<repo>/releases/latest`；`actions/checkout`、`actions/setup-python` 的 `action.yml` |
| 背景：Node 20 棄用 | 時程：2025-09-19 公告；2026-06-16 起預設 Node 24；2026-09-23 移除 Node 20，`ACTIONS_ALLOW_USE_UNSECURE_NODE_VERSION` 不再能用；可用 `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24=true` 提前測試。Node 24 不支援 macOS ≤ 13.4 與 ARM32 self-hosted runner。skill 沒有提這些日期與變數 | [CH-N20]、[CH-N20X] |
| 「一個 action 一個 commit」 | 這是 skill 自己的慣例，不是官方規定 | — |

skill 名稱說 "conventions"，「Actions We Track in This Repo」一節像是從某個 repo 的內部指引搬來的（unconfirmed）。

**規格相容性**：frontmatter 合規；只有單一檔案。

## 6. github-issues

**Frontmatter**：只有 `name`、`description`（687 字元，列了大量觸發語句）。

**做什麼**：建立、更新、查詢 GitHub issue。讀用 MCP 工具（`mcp__github__issue_read`、`list_issues`、`search_issues`、`projects_list/get/write`），寫用 `gh api`（REST）。流程：判斷動作 → 收集 repo 的 labels／milestones → 套 `references/templates.md` 的 Bug／Feature／Task 模板 → 執行 → 回報 issue URL。建議優先用 issue type 而不是 label 分類；標題 < 72 字元、有 type 時不要加 `[Bug]` 前綴；更新前先讀現況。延伸功能（進階搜尋、sub-issue、milestone、label 管理、dependencies、issue types GraphQL、Projects V2、issue fields、圖片）各放一個 reference 檔。範例直接寫 `repos/github/awesome-copilot/issues`。

**查證**

| skill 的說法 | 結果 | 來源 |
|---|---|---|
| 用 `@modelcontextprotocol/server-github` MCP server | **過時**。npm 上最後版本 2025.4.8 已標 "Archived and unmaintained; no security guarantees"。skill 實際用的工具名（`issue_read`、`issue_write`、`sub_issue_write`、`list_issue_types`）屬於 `github/github-mcp-server` | [NPM]、[MCP] |
| REST 建 issue 可帶 `type`（issue type 名稱） | 正確；`type`、`labels`、`assignees`、`milestone` 只有有 push 權限的人能設，否則**靜默丟棄** | [REST-ISS] |
| `dependencies.md`：「No MCP tools exist for dependencies」 | **過時**。github-mcp-server 現在有 `issue_dependency_read`／`issue_dependency_write`（README 註明仍有 feature gate） | [MCP] |
| `issue-types.md` 用 `mcp__github__create_issue`，SKILL.md 用 `issue_write` | 內部不一致；現行 server 是 `issue_write` | [MCP] |
| `issue-types.md`：GraphQL 一律要 `GraphQL-Features: issue_types` header | unconfirmed，沒有查到一手來源 | — |
| issue fields「private preview」 | unconfirmed | — |

**規格相容性**：frontmatter 合規；10 個 reference 都從 SKILL.md 直接連結（一層）。

---

## 7. 橫向整理：已查證的 GitHub Actions／commit 事實

**Commit**

- Conventional Commits 只規定 `feat`、`fix`；其他 type 允許但不強制。scope 是括號裡描述程式碼區塊的名詞。`!` 緊接在 `:` 前；`BREAKING CHANGE` footer 必須大寫，`BREAKING-CHANGE` 同義；除此之外大小寫不敏感。規格沒有規定祈使句或行長。[CC]
- commitlint `config-conventional`：11 個 type、header ≤ 100、type 小寫、subject 不以 `.` 結尾、subject 不可用 sentence/start/pascal/upper case。[CL]（這是針對英文；中文 subject 不受大小寫規則影響。）
- Git trailer 預設只認 `:` 分隔。[GIT-TR]

**Actions 安全**

- 不可信輸入用中介環境變數，不直接 `${{ }}` 進 `run:`。[SEC]
- 最強的供應鏈保護是 workflow dependency lockfile（`.github/workflows/actions.lock`，`gh actions-lock` 產生，涵蓋遞移依賴，不涵蓋 reusable workflow 的 `jobs.<id>.uses`）；沒採用時才是釘完整 SHA。[SEC]、[LOCK]
- 釘 SHA 的 action 不會收到 Dependabot 漏洞警示（只有 semver 的會）；Dependabot version updates 仍會開 PR 更新。[SEC]
- `GITHUB_TOKEN` 建議預設只給 contents 讀取，再逐 job 提升；設任一權限其餘變 `none`；`permissions: {}` 全關。[SEC]、[WS]
- fork 的 `pull_request`：唯讀 token、無 secrets。`workflow_run`：有 secrets 與寫入 token。[EV]
- `pull_request_target`：2025-12-08 起 workflow 與 checkout commit 一律取自預設分支 [CH-PRT1]；checkout v7（及回推的浮動 major tag）拒絕在其中抓 fork 程式碼 [CH-PRT2]；2026-12-02 起公開 repo 預設封鎖 [CH-PRT3]。
- 公開 repo 幾乎不該用 self-hosted runner。[SEC]

**Actions 效率與 runtime**

- `concurrency` 預設取消 pending；`cancel-in-progress: true` 才取消執行中的。[WS]
- `paths` 過濾：push > 1,000 commits 一律執行；diff > 3,000 檔可能漏判；新分支 push 的 diff 基準特殊。[WS]
- Node 20 已於 2026-09-23 從 runner 移除；JavaScript action 一律跑 Node 24。[CH-N20X]
- 目前最新：checkout v7.0.1（`3d3c42e5aac5ba805825da76410c181273ba90b1`）、setup-python v7.1.0（`6d4fd22b20465ccc0f7354476588e8df7c9ca0e0`）、cache v6.1.0、upload-artifact v7.0.2、download-artifact v8.0.2。（`gh api repos/actions/<repo>/releases/latest` 與 `git/ref/tags/<tag>`，2026-12-20）
- `actions/setup-python` 內建 `cache: 'pip'`，會找 `requirements.txt` 或 `pyproject.toml` 的 hash 當 key；可用 `cache-dependency-path` 指定其他檔案。[SP]

---

## 8. 和 myskills 的關係

**適用**

- **CI 骨架**：一個 `pull_request` + `push` 觸發的 workflow，跑 `pytest tests/...` 四組與 CLAUDE.md 裡的四條 `pylint ... --rcfile=.pylintrc`。依 [SEC]／[WS]：頂層 `permissions: contents: read`（或 `{}` 再逐 job 給），`actions/checkout` 加 `persist-credentials: false`，action 釘 SHA 加版本註解（或改用 `actions.lock`），加 `concurrency` 取消同分支舊 run。這些都只動 repo YAML，不需要 secrets。
- **快取**：repo 沒有 `requirements.txt` 也沒有 `pyproject.toml`（依賴只寫在 CLAUDE.md 的 `pip install PyMuPDF Pillow PyYAML`）。要用 setup-python 的 `cache: 'pip'`，得先加一個依賴檔，或用 `cache-dependency-path` 指到某個存在的檔案 [SP]。三個套件安裝很快，快取的收益可能不大（unconfirmed，沒有量測）。
- **paths 過濾**：可以讓只改 `.scratch/`、`docs/`、`GLOSSARY.md` 的 push 不跑 CI；但 `tests/test_skill_files.py` 會檢查 `SKILL.md` 和 `references/`，所以 skill 資料夾裡的 Markdown 改動仍要觸發。
- **安全審查**：hardening skill 的七步和報告格式可以拿來審自己寫的第一個 workflow，但要自行補上它缺的三件事：`actions.lock`、`pull_request_target` 的三次規則變動、釘 SHA 會失去 Dependabot 漏洞警示。這個 repo 不需要 `pull_request_target`、`workflow_run`、`issue_comment`，最單純的作法是根本不用這些觸發。
- **git-commit 的 staging 安全檢查**（進行中操作、不用 `add -p`、不 commit secrets、hook 失敗不 `--amend`）與這個 repo 的作法相容。它第一步就是「讀 repo 規則、以 repo 為準」，`git log` 會讀到繁體中文的 Conventional Commits，type 表也與現有 commit（`docs`、`refactor`、`chore`）一致。

**不適用或要調整**

- **git-commit 會直接 commit**，沒有「先給使用者看拆分與訊息，等確認」這一步；CLAUDE.md 要求每次 commit 前都要確認。若要採用，必須在那一步加上確認。它的「祈使句」「72 字元」是針對英文寫的。
- **create-github-action-workflow-specification**：模板是給有 DevOps 團隊的企業流程，對單人 repo 太重；這個 repo 的 spec 已經放在 `.scratch/<feature>/spec.md`，格式不同。正文還留著 `${input:WorkflowFile}`。
- **github-actions-efficiency**：是給已有 workflow、CI 分鐘數成本明顯的 repo 用的；這裡還沒有任何 workflow，只有「先定 baseline、別過早加 matrix」那段有用。
- **github-actions-runtime-upgrade-conventions**：還沒有 workflow，用不到；而且兩個範例 SHA 和版本註解對不上。內容（升到最新 major、釘 SHA、看 log 的棄用警告）用 Dependabot 的 `github-actions` ecosystem 就能取代大半。
- **github-issues**：這個 repo 的 issue 是 `.scratch/<feature>/` 底下的 Markdown 檔（見 `docs/agents/issue-tracker.md`），不用 GitHub Issues，所以整個 skill 都不適用。

**對自己寫 skill 的借鏡**

- git-commit 是六個裡唯一寫了 `license`、`compatibility`、description 同時寫「何時用」和「何時不用」的，可當 frontmatter 範本。
- 其他五個的 description 有兩個沒寫何時用、兩個接近上限（hardening 929 字元）；hardening 有一個 reference 引用另一個 reference。這些都會被 `tests/test_skill_files.py` 的對應規則（若有實作）或 [SPEC] 規則 #23、#26 挑出來。
- awesome-copilot 是 MIT 授權，若要改寫採用需保留版權與授權聲明（MIT 的一般條件；unconfirmed：沒有讀 repo 的 LICENSE 全文）。
