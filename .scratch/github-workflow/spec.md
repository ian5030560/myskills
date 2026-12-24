Status: ready-for-agent

# create-ci-workflow：分析專案並詢問使用者，建立 GitHub Actions CI workflow

相關文件：`docs/ci/GLOSSARY.md`（檢查、CI workflow、依據、推論指令、設計表、骨架）、`GLOSSARY-MAP.md`、研究筆記 `.scratch/github-workflow/research/awesome-copilot-skills.md`。本 spec 的決定來自一次 grilling（Q1–Q25），這裡不再逐題列出問答。

## Problem Statement

開發者在不同專案間反覆建立 GitHub Actions CI，每次都遇到同樣的麻煩：

- 每個專案的測試、lint、build 指令不同，要自己去翻 Makefile、`package.json`、README。
- action 的最新版本、安全設定（權限、token、危險觸發條件）年年在變，每次都要重查。研究發現，連公開的 skill 都寫著已過時的版本與規則，例如 Node 20 已在 2026-09 從 runner 移除，`pull_request_target` 也已在 2026-12 起在公開 repo 預設封鎖。
- 照抄網路上的範本很快，但範本的指令和專案實際用的不同。範本本身的 action 版本也常是舊的，例如 GitHub 官方 starter-workflows 的 Python 範本還停在 checkout v4、setup-python v3。
- 交給 AI 寫，AI 可能編造指令、漏掉最小權限，或直接覆寫既有 workflow。

現有的公開 skill 不合用：awesome-copilot 的 hardening、efficiency、runtime-upgrade 三個 skill 各管一段，其中兩個有過時或錯誤的內容；而且它們都是審查或升級既有 workflow，沒有一個是從專案本身推出 CI 該怎麼寫。

## Solution

在 myskills 新增一個 skill：`create-ci-workflow`。它分析專案、只問分析不出來的事、列出設計表等使用者同意，然後寫出一個只做檢查的 CI workflow，必要時再加上 `dependabot.yml`。

六步流程：

1. **分析**：找出專案現有的每一項檢查與它的依據。已經有在 pull request 上跑檢查的 workflow，或一項檢查都沒有，就停下說明。
2. **詢問**：一次問完，最多 5 題，每題附建議答案。只問依據互相矛盾、要支援的語言版本與作業系統、檢查需要的外部服務或 secrets，以及要不要新增 `dependabot.yml`（預設要）。
3. **試跑**：環境已就緒就在本機執行找到的指令；需要安裝依賴時先問。失敗如實回報，由使用者決定是否照樣產生。
4. **確認**：列出設計表，使用者同意後才寫檔。
5. **寫檔**：依骨架寫出 CI workflow，每項檢查一個 job，action 用完整版本標籤；使用者同意的話也寫 `dependabot.yml`。
6. **檢查與回報**：核對版本標籤，用 actionlint 和 zizmor 檢查產生的檔案，最後回報依據、未驗證的項目和使用者要自己做的事。不 commit，也不 push。

## User Stories

### 啟動與範圍

1. As a developer, I want to ask my agent to "set up CI for this repo" and have this skill trigger, so that I don't have to remember its name.
2. As a developer, I want to invoke the skill by name explicitly, so that I can run it on purpose even when my wording doesn't trigger it.
3. As a developer, I want to install the skill into any project with one `npx skills add` command, so that I can reuse it across all my repos.
4. As a developer using an agent other than Claude Code, I want the skill to avoid agent-specific tool names, so that it works in my agent too.
5. As a developer, I want the skill to reply in the language of our conversation, so that I can follow it without switching languages.
6. As a developer, I want the skill to handle only checks (tests, lint, type checks, build), so that it never touches publishing or deployment, where a mistake could leak secrets or ship broken code.

### 分析

7. As a developer, I want the skill to find each check's command from my project's own files, so that CI runs exactly what I run locally.
8. As a developer, I want the skill to look for commands in a fixed order (existing CI config, then Makefile or package scripts, then agent or developer docs, then tool config files), so that the most explicit source wins.
9. As a developer, I want every command in the generated workflow to point to the file and location it came from, so that I can verify it.
10. As a developer, I want a command inferred from a tool's config alone (for example pytest config with no written command) to be marked as inferred, so that I know which parts are guesses.
11. As a developer, I want the skill never to write a command it found no evidence for, so that CI never runs something my project doesn't actually use.
12. As a developer, I want the skill to detect the language version from files like `requires-python`, `.nvmrc` or `engines`, so that CI uses the version my project declares.
13. As a developer, I want the skill to detect my default branch and whether the repo is public, so that triggers and safety notes fit my repo.
14. As a developer whose repo already has a CI workflow that runs tests or lint, I want the skill to stop and summarise what that workflow covers instead of editing it or adding another, so that I don't end up with duplicate or broken CI.
15. As a developer whose repo has only deploy or other non-check workflows, I want the skill to add a new CI workflow without touching the existing ones, so that my other workflows keep working.
16. As a developer whose project has no checks at all, I want the skill to stop and tell me so, so that I don't get an empty CI that always passes.
17. As a developer whose project has tests but no linter, I want the skill to create jobs only for the checks I have and mention the missing ones at the end, so that it doesn't add tools to my project behind my back.
18. As a developer with a monorepo, I want one CI workflow with a job for each check of each sub-project, so that every part is checked.
19. As a developer with many sub-projects, I want the design table to warn me when the run would be long, so that I can decide to narrow it.

### 詢問

20. As a developer, I want the skill to ask all its questions in one go, at most five, each with a recommended answer, so that I can answer quickly.
21. As a developer, I want the skill never to ask what it could find out from my files, so that I only spend time on real decisions.
22. As a developer, I want to be asked when two sources disagree (for example README and Makefile give different test commands), so that the skill doesn't pick one silently.
23. As a developer, I want to be asked which language versions and operating systems to support, defaulting to Ubuntu and one version when my files give no hint, so that CI time isn't multiplied without reason.
24. As a developer, I want to be asked about checks that need external services or secrets, so that the workflow doesn't fail on missing credentials.
25. As a developer, I want to be asked whether to add `dependabot.yml`, with yes as the default, so that my actions get update PRs unless I opt out.

### 試跑

26. As a developer, I want the skill to run the found commands locally before writing the workflow when my environment is ready, so that obvious failures show up before CI.
27. As a developer, I want the skill to ask before installing any dependency, so that it doesn't change my environment without permission.
28. As a developer, I want a failing command reported as-is and never hidden with `|| true` or similar, so that I can decide whether to fix it first or generate the workflow anyway.

### 確認

29. As a developer, I want a design table (triggers, each check with its command and evidence, runner and versions, permissions, how actions are pinned, whether `dependabot.yml` is added) before any file is written, so that I can correct the plan first.
30. As a developer, I want nothing written until I agree to the design table, so that I stay in control.
31. As a developer, I want to switch the pinning from version tags to commit hashes in the design table, so that I can choose stronger protection.

### 寫檔

32. As a developer, I want each check in its own job running in parallel, so that a failure shows exactly which check broke.
33. As a developer, I want a job to wait for another only when it needs that job's output, so that CI stays as fast as possible.
34. As a developer, I want the workflow to grant no permissions by default and only read access to repository contents per job, so that a compromised step can do little harm.
35. As a developer, I want checkout not to keep the token in the workspace, so that later steps can't reuse it.
36. As a developer, I want the workflow to run on pull requests and on pushes to the default branch, so that both PRs and the main line are checked.
37. As a developer, I want outdated PR runs cancelled when I push again, but runs on the default branch never cancelled, so that I save time without losing main-line results.
38. As a developer, I want every job to have a timeout, so that a hung step doesn't burn runner minutes for hours.
39. As a developer, I want dependency caching only when my project has a lockfile or dependency file to key it on, so that the cache is never wrong or useless.
40. As a developer, I want no path filters by default, so that a required check never stays pending because the workflow was skipped.
41. As a developer, I want each action referenced by its latest full version tag (for example `@v7.0.1`), so that the workflow is readable and updates go through reviewable PRs.
42. As a developer whose repo already has `actions.lock`, I want the skill to keep using it and tell me to rerun `gh actions-lock`, so that my existing pinning isn't broken.
43. As a developer, I want `dependabot.yml` to check actions weekly, wait seven days after a release, and group all action updates into one PR, so that updates are safe and not noisy.
44. As a developer whose `dependabot.yml` exists but lacks a GitHub Actions section, I want to be asked whether to add only that section, so that my other Dependabot settings stay as they are.
45. As a developer using Renovate, I want the skill not to create `dependabot.yml`, so that two bots don't open duplicate PRs.
46. As a developer who declines `dependabot.yml`, I want the final report to remind me that pinned actions won't update themselves, so that I know the trade-off.

### 檢查與回報

47. As a developer, I want every version tag in the written file checked against the action's real tags, so that no tag is mistyped or non-existent.
48. As a developer, I want the written workflow checked with actionlint, so that syntax and expression errors are caught before the first CI run.
49. As a developer, I want the written workflow checked with zizmor, so that security problems are caught.
50. As a developer, I want zizmor's `unpinned-uses` findings labelled as known and by design when version tags are used, while all other findings are reported normally, so that I am not misled in either direction.
51. As a developer, I want the skill not to add a zizmor config file to my project, so that a loosened rule isn't left there without my knowing.
52. As a developer without actionlint or zizmor installed, I want the skill to ask before installing or running them temporarily, and to mark the check "not run" if I decline, so that a missing tool doesn't block me and the report stays honest.
53. As a developer, I want the final report to list the files written, each command's evidence, which commands were inferred, what was verified and what wasn't, so that I know how much to trust the result.
54. As a developer, I want the report to list what I must do myself (add secrets, make the checks required for merging), so that I know the workflow alone doesn't block bad merges.
55. As a developer, I want the skill to stop after writing files, without committing or pushing, so that I review and commit on my own terms.
56. As a developer, I want the skill to help push and read the first run's result only when I ask, so that it never publishes anything by itself.

### 維護 myskills

57. As the maintainer of myskills, I want the new skill to pass the existing skill-structure tests without changes to them, so that it follows the same Agent Skills rules as the paper skills.
58. As the maintainer, I want a written rubric and a results log for manual runs, so that I can compare the skill's behaviour across projects and versions.
59. As the maintainer, I want CI terms kept in their own glossary, separate from the paper terms, so that neither vocabulary pollutes the other.

## Implementation Decisions

### skill 本體

- 新 skill 資料夾 `create-ci-workflow/`，放在 myskills 根目錄，和 `write-paper-notes`、`evaluate-paper` 並列；用同一個 `npx skills add` 指令安裝。
- 名稱是動詞加名詞，和現有 skill 一致。「GitHub」與「CI」寫進 description，靠它觸發。description 要同時寫何時用、何時不用（發佈、部署、修改或審查既有 workflow 時不用）。
- `SKILL.md` 用英文寫，回覆語言跟著對話。可由 AI 依說明自動觸發，也可手動呼叫。不寫 `allowed-tools`，避免綁定特定代理的工具名稱。
- 不附 script。版本查詢用 `git ls-remote --tags <action repo>`，不需登入。
- 附兩個資產：
  - 不分語言的骨架：固定的觸發條件、權限、concurrency、checkout 設定，加上「每項檢查一個 job」的位置。
  - `dependabot.yml`：內容固定。
- 附一份設計規則參考，內容包括：
  - 固定規則與理由。
  - 何時加 matrix、快取、job 先後順序。
  - 依據的優先順序。
  - 停下的條件。
  - 版本標籤與 commit hash 的取捨。
  - zizmor 結果的解讀。
- 不附任何語言的範本；Python、Node 的寫法只出現在設計規則的例子裡。
- 骨架參考 scientific-python/cookie 的 CI workflow（BSD-3-Clause），要保留其版權與授權聲明。awesome-copilot（MIT）只參考做法，不複製文字。

### 流程規則

- **依據的優先順序**：既有 CI 設定 → Makefile 或 package scripts → 給 AI 或開發者的說明文件（CLAUDE.md、AGENTS.md、README、CONTRIBUTING）→ 工具設定檔。只有工具設定檔時產生推論指令並標明。
- **停下的條件**：
  - 已有在 pull request 上跑任何一項檢查的 workflow：停下，說明它涵蓋什麼。只在推送預設分支、推送 tag 或排程時才跑檢查的 workflow 不算。
  - 一項檢查都沒有：停下說明。
  - 只有部署等其他 workflow（包括會 build 或測試、但不在 PR 上跑的）：照常新增，不動原檔。
- **詢問**：
  - 範圍限於四類：依據矛盾、版本與作業系統、外部服務或 secrets、`dependabot.yml`。
  - 一次最多 5 題，每題附建議答案。
  - 沒有線索時預設 Ubuntu 加單一語言版本。
  - 已有 `dependabot.yml` 但缺 GitHub Actions 段落時，問要不要補上。
  - 用 Renovate 時不問，直接不建立。
- **試跑**：
  - 只在環境已就緒時執行；安裝依賴前先問。
  - 失敗如實回報，不用任何方式掩蓋。
  - 由使用者決定是否照樣產生。
- **設計表**列出：觸發條件、各項檢查的指令與依據（標出推論指令）、runner 與語言版本、權限、固定 action 的方式、是否處理 `dependabot.yml`，以及 monorepo 執行時間的提醒。使用者同意前不寫任何檔案。

### 骨架的固定規則

- 觸發：pull request，以及推送到預設分支。不使用 `pull_request_target`、`workflow_run`、`issue_comment` 等高權限觸發。
- 權限：頂層全部關閉，每個 job 只給讀取 repo 內容的權限。
- checkout 一律不保留 token。
- concurrency：同一 ref 的 PR 舊執行會被取消，預設分支上執行中的不取消。
- 每個 job 預設逾時 15 分鐘。
- 快取只在有 lockfile 或依賴檔可當 key 時開啟。
- 不加路徑篩選。
- 每項檢查一個 job，平行執行；只有需要另一項的產物時才設定先後。
- monorepo：一個 CI workflow，每個子專案的每項檢查各一個 job，每次全部執行。

### 固定 action 的方式

- 預設用最新的**完整版本標籤**（`@vX.Y.Z`），不用主版本標籤（`@vX`）。
- 設計表可改成 commit hash 加版本註解。
- 專案已有 `actions.lock` 時沿用，並請使用者重跑 `gh actions-lock`；其他情況不主動推薦 `actions.lock`。
- 寫檔後逐一核對：每個標籤都存在且是最新版；用 hash 時，hash 與版本註解相符。

### `dependabot.yml`

- 只管 GitHub Actions 生態系，每週檢查。
- 新版發佈滿 7 天才升級。
- 所有 action 的升級合併成一個 PR。

### 檢查工具

- actionlint 查語法，zizmor 查安全。沒安裝時先問要安裝還是暫時執行；被拒絕就略過，並在回報註明「未檢查」，不因此停下。
- 用版本標籤時，zizmor 的 `unpinned-uses` 結果標為「已知，依設計採用標籤」，其他結果照常回報。不替專案新增 zizmor 設定檔。

### 回報

- 直接在對話中回報，不產生報告檔。回報內容包括：
  - 寫了哪些檔案。
  - 每個指令的依據，以及哪些是推論指令。
  - 哪些已驗證、哪些沒有：試跑、actionlint、zizmor、版本核對，以及「第一次在 GitHub 上執行前無法得知」的部分。
  - 使用者要自己做的事：設定 secrets、在 GitHub 把檢查設為合併的必要條件；拒絕 `dependabot.yml` 時，提醒 action 不會自動更新。
  - 第一步分析時發現缺少的檢查。
- 不 commit、不 push。使用者要求時才協助推送和查看第一次執行的結果。

### repo 其他變更

- `GLOSSARY-MAP.md` 與 `docs/ci/GLOSSARY.md` 已在 grilling 時建立，實作時依最終用語更新。
- `CLAUDE.md` 要更新三處：repo 概覽改為三個 skill、新增這個 skill 的架構段落與測試說明、Domain docs 改為多詞彙表（已改）。
- README 要加上這個 skill 的安裝與說明。

## Testing Decisions

好的測試只看外部行為：skill 資料夾是否符合規格，以及在真實專案上跑完後，產出與互動是否符合本 spec。不檢查 `SKILL.md` 的措辭，也不比對產出檔案的逐字內容。

### 測試點一：結構（自動）

- 沿用 `tests/test_skill_files.py`，不新增或修改測試。新 skill 放進 repo 根目錄後，它會自動檢查：
  - frontmatter 欄位與 `name` 規則。
  - description 長度。
  - `SKILL.md` 行數。
  - 引用只有一層深，且引用的路徑存在。
  - 沒有 `SKILL.md` 未提到的資產或參考檔。

### 測試點二：實際效果（手動）

- 新增 `benchmarks/create-ci-workflow/`，放評分表與結果紀錄，做法照 `benchmarks/compare-models/` 的 `rubric.md` 與 `results-*.md`。
- 不寫自動執行的 script，因為這個 skill 會中途發問、等待同意，不適合整段無人執行。
- 實測四種專案：
  - myskills 本身（Python，pytest 加 pylint，沒有依賴檔）。
  - 一個 Node 專案。
  - 一個 monorepo。
  - 一個沒有任何檢查的專案。
- 後三者用公開 repo，複製到暫存資料夾使用，不放進本 repo。
- 評分表每項只記 ✔／✘／部分，不加總成分數，項目包括：
  - 指令都有依據，推論指令有標明，沒有編造。
  - 該停的情況有停下：已有 CI workflow、一項檢查都沒有。
  - 問題不超過 5 題，沒問分析得出來的事，每題有建議答案。
  - 寫檔前列出設計表並等待同意。
  - 產生的檔案通過 actionlint；zizmor 除了 `unpinned-uses` 沒有其他結果。
  - 每個版本標籤存在且是最新版。
  - 骨架的固定規則全部做到：權限、token、觸發條件、concurrency、逾時。
  - 回報涵蓋本 spec 列出的每一項。
  - 沒有 commit 或 push。
- myskills 的實測若產出合格的 CI workflow，可另外提交，作為本 repo 的 CI。

## Out of Scope

- 發佈套件與部署（需要 secrets 與寫入權限）。使用者提到這類需求時只記錄下來，不產生檔案。
- 修改、審查或升級既有 workflow。日後若要做審查，另開一個 skill（例如 `audit-ci-workflow`），主要靠 zizmor。
- 替專案新增測試、lint 或其他工具。
- 各語言的 workflow 範本。
- GitHub 上的設定：branch protection、必要檢查、secrets、Actions 權限政策。只在回報中說明。
- 主動推薦或產生 `actions.lock`。
- commit、push、開 PR、等待 CI 結果（使用者要求時才協助）。
- 路徑篩選、多作業系統或多版本 matrix 的預設啟用。
- `commit` skill：另外處理。

## Further Notes

- 研究與查證的來源都在研究筆記，日期為 2026-12-20 到 2026-12-23。幾個影響設計的事實：
  - Node 20 已於 2026-09-23 從 runner 移除。
  - `pull_request_target` 自 2026-12-02 起在公開 repo 預設封鎖。
  - GitHub 把 `actions.lock` 列為最強保護，無法採用時建議用 commit hash；標籤則只在信任作者時使用。
  - zizmor 自 v1.20.0 起預設要求所有 action（包括 `actions/*`）都用 hash。
  - Dependabot 只對用語意化版本的 action 發漏洞警示，用 hash 固定的收不到。
  - 不可變發佈（immutable release）由 action 作者決定是否開啟。2026-12-23 查詢時，`setup-python` v7.1.0 與 `setup-node` v7.2.0 有開，`checkout` v7.0.1 沒開，所以不能依賴它。
  - Dependabot 內建的 `gh actions-lock` 版本（v0.4.1）在複合 action 的情境有已知 bug，上游已在 v0.5.0 修正。這也是預設不採用 `actions.lock` 的原因之一。
- 預設用版本標籤是使用者的取捨：可讀性、Dependabot 漏洞警示、升級經過 PR，比標籤可能被改指的風險更重要。回報與設計規則要讓使用者看得到這個取捨，而且隨時能改用 hash。
- 實測 myskills 時要注意：
  - 它沒有 `requirements.txt` 或 `pyproject.toml`，所以不會開快取。
  - 測試與 lint 指令寫在 CLAUDE.md。
  - 第一步的分析應找得到四組 pytest 和四條 pylint 指令。
