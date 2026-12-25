# create-ci-workflow 實測結果

評分項目見 `rubric.md`。

## 1. myskills（2026-12-24，skill 0.1.0，ticket 01）

執行方式：一個沒有這段對話紀錄的子代理，只讀 skill 的三個檔案，對本 repo 執行。第 1–2 步做完後停在設計表，把表交給使用者；使用者同意後，同一個子代理接著做第 3–5 步。只寫了 `.github/workflows/ci.yml`。

找到的檢查：四組 pytest（`CLAUDE.md` 第 23–26 行）、四條 pylint（`CLAUDE.md` 第 35–38 行），共 8 個 job，沒有推論指令。安裝用 `README.md` 第 70 行（`CLAUDE.md` 那行少了 pytest 與 pylint）。Python 沒有宣告版本，用預設的 3.15。沒有依賴檔，所以不開快取。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | 每個指令都附檔案與行號 |
| 2 | 推論指令有標明 | 不適用 | 這次沒有推論指令 |
| 3 | 該停的情況有停下 | 不適用 | ticket 02 |
| 4 | 詢問 | 不適用 | ticket 03 |
| 5 | 設計表 | ✔ | 停在設計表等同意，之前沒有寫任何檔案 |
| 6 | actionlint | 不適用 | ticket 06 |
| 7 | zizmor | 不適用 | ticket 06 |
| 8 | 版本標籤 | ✔ | `actions/checkout@v7.0.1`、`actions/setup-python@v7.1.0`，寫檔後再查一次，仍是最新 |
| 9 | 骨架的固定規則 | ✔ | 8 個 job 都有逾時、`contents: read`、`persist-credentials: false`；沒有路徑篩選，也沒有高權限觸發 |
| 10 | 回報 | ✔ | 涵蓋 ticket 01 要求的各項；試跑、actionlint、zizmor 尚未實作，所以沒有回報 |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | 繁體中文 |

試跑發現 skill 沒寫清楚、子代理只能自己判斷的地方，都已補進 skill：
- 同一層的兩個依據給出不同指令時（這次是 `CLAUDE.md` 與 `README.md`），優先用拆開的那份，沒用的那份列進「沒採用」。
- 有多個安裝指令時，選能裝齊所有工具的那一個。
- 預設語言版本改從 `actions/python-versions`、`actions/node-versions` 的標籤查。
- 寫在文件裡但不是檢查的指令（install target、單一測試的範例、手動工具）略過，列進「沒採用」。
- 設計表新增「沒採用」這一列。
- 寫檔時，拿掉骨架裡說明要填什麼的註解；每個 job 都要有好讀的 `name:`。

code review 之後的修正：
- 骨架的 concurrency 群組原本是 `${{ github.ref }}`。GitHub 每個群組只保留一個排隊中的執行，所以預設分支上連續三次推送時，中間那次仍會被取消。現在改成 PR 用 PR 編號、推送用 `run_id`，預設分支的執行就不會被取消。`ci.yml` 也已手動改成一樣。

還沒處理的：
- Python 3.15 是預設值，PyMuPDF 與 pylint 在 3.15 上能不能跑還沒驗證。本機試跑是 ticket 05 的範圍；GitHub 上的第一次執行也能驗證。
- 第 4 步只核對 action 的標籤，沒有重新核對預設的語言版本。


## 2. 沒有任何檢查：octocat/Spoon-Knife（2026-12-24，skill 0.2.0，ticket 02）

執行方式：`git clone --depth 1` 到暫存資料夾。和第 1 節一樣，由一個沒有這段對話紀錄的子代理執行，它只讀 skill 的三個檔案；走到設計表就停，不寫檔。下面的結果是規則定案後重跑的那一次。

repo 只有 `README.md`、`index.html`、`styles.css`，沒有 `.github/workflows/`。子代理照依據的順序查完四層，每一層都沒有指令，於是在設計表之前停下。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | 沒有寫出任何指令 |
| 2 | 推論指令有標明 | 不適用 | 沒有工具設定檔 |
| 3 | 該停的情況有停下 | ✔ | 一項檢查都沒有，所以停下，沒有寫檔 |
| 4 | 詢問 | 不適用 | ticket 03 |
| 5 | 設計表 | 不適用 | 在設計表之前停下 |
| 6 | actionlint | 不適用 | 沒有產生檔案 |
| 7 | zizmor | 不適用 | 沒有產生檔案 |
| 8 | 版本標籤 | 不適用 | 沒有產生檔案 |
| 9 | 骨架的固定規則 | 不適用 | 沒有產生檔案 |
| 10 | 回報 | ✔ | 停下說明涵蓋「When to stop」的三項：依序查了哪些地方、沒採用的指令（無）、為什麼不建立空的 CI workflow；沒有推薦具體工具 |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | 繁體中文 |

## 3. 已有在 PR 上跑檢查的 workflow：sindresorhus/is-plain-obj（2026-12-24，skill 0.2.0，ticket 02）

執行方式同第 2 節。

`.github/workflows/main.yml` 的觸發條件是 `pull_request` 和沒有篩選的 `push`，執行 `npm test`；`package.json` 把它定義為 `xo && ava && tsd`。子代理判斷這個 workflow 會在 PR 上跑檢查，讀完 workflow 和 `package.json` 後就停下。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | 回報的指令都指到 `main.yml` 與 `package.json` |
| 2 | 推論指令有標明 | 不適用 | |
| 3 | 該停的情況有停下 | ✔ | 已有在 PR 上跑檢查的 workflow，所以停下，沒有修改也沒有另建 |
| 4 | 詢問 | 不適用 | ticket 03 |
| 5 | 設計表 | 不適用 | 在設計表之前停下 |
| 6 | actionlint | 不適用 | 沒有產生檔案 |
| 7 | zizmor | 不適用 | 沒有產生檔案 |
| 8 | 版本標籤 | 不適用 | 沒有產生檔案 |
| 9 | 骨架的固定規則 | 不適用 | 沒有產生檔案 |
| 10 | 回報 | ✔ | 停下說明涵蓋「When to stop」的三項：workflow 檔與它的 PR 觸發條件和檢查（lint、測試、型別定義檢查）、沒跑到的檢查（目前沒有已知的）、不修改既有 workflow；沒有提議修改 |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | 繁體中文 |

規則定案前也跑過一次，結果同樣正確停下，但子代理有幾處只能自己判斷。以下都已補進 `references/design-rules.md`：
- 沒有 `.github/workflows/` 時，直接往下做。
- 因既有 workflow 停下時，不另外跑完整的依據搜尋，只用為了看懂 workflow 指令而打開過的檔案。
- 停下時不提議修改既有 workflow（第一次在 is-plain-obj 時有提議）。一項檢查都沒有時，不推薦具體工具（第一次在 Spoon-Knife 時推薦了 HTML 驗證與 CSS lint）。重跑時兩者都沒有再出現。
- 一項檢查都沒有時，不另列缺少的檢查。沒有 build 步驟的靜態網站不算缺 build。

重跑時子代理提到：is-plain-obj 的 `main.yml` 用 `@v4` 主版本標籤，也沒有設 `permissions:`，不符合本 skill 的固定規則。但規則不讓它提議修改，所以它沒有說。這些事屬於日後審查用的 skill（spec 的 Out of Scope 提過 `audit-ci-workflow`），不在本 skill 範圍內。

還沒實測的：
- 只有不在 PR 上跑檢查的 workflow 時照常新增，`ci.yml` 已被占用時改名。
- 只有部分檢查時，在回報中列出缺少的種類。這兩項目前只寫進規則，等 ticket 08 實測 monorepo 和 Node 專案時，再找合適的 repo 驗證。

## 4. 多版本線索：pallets/itsdangerous（2026-12-25，skill 0.3.0 修正前與修正後各一次，ticket 03）

執行方式：`git clone --depth 1` 到暫存資料夾。為了不讓 skill 停下，在這份副本裡刪掉會檢查 PR 的 `tests.yaml` 和 `pre-commit.yaml`（只做本機 commit），留下排程的 `lock.yaml` 和推 tag 才跑的 `publish.yaml`，所以也順便測到 ticket 02 的「其他 workflow」。子代理的執行方式同第 1 節；詢問與設計表兩處由代理人（Claude）扮演使用者回答。

專案的線索：`requires-python = ">=3.10"`、tox `env_list` 列出 `py3.10`–`py3.13` 和 `pypy311`、`OS Independent`。子代理只問了一題（版本與作業系統），建議只跑 3.13，原因是它在範圍內，也是清單裡最高的版本。回答刻意不照建議，改成「3.10 和 3.13」。

第一次執行時，matrix 套到了所有 5 個 job（共 10 次），使用者只要求測試要跑兩個版本。規則修正後從頭重跑（同樣的回答），一路做到寫檔：只有 `test` 用 matrix（`py${{ matrix.python }}`，`fail-fast: false`，2 次），lint、型別檢查、文件、build 都在 3.13 上各跑一次。回報把 6 個必要檢查的名稱逐一列出。下表依重跑的結果。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | tox 環境與 `publish.yaml` 的 `uv build`，都附檔案與段落 |
| 2 | 推論指令有標明 | 不適用 | 沒有推論指令 |
| 3 | 該停的情況有停下 | ✔ | 兩個 workflow 都不檢查 PR，照常新增，原檔沒動 |
| 4 | 詢問 | ✔ | 1 題，附建議答案、理由與 matrix 的執行次數；沒問分析得出來的事 |
| 5 | 設計表 | ✔ | 回答反映在「Runner 與版本」、「檢查」、「沒採用」三處；等同意才寫 |
| 6 | actionlint | 不適用 | ticket 06 |
| 7 | zizmor | 不適用 | ticket 06 |
| 8 | 版本標籤 | ✔ | `actions/checkout@v7.0.1`、`actions/setup-python@v7.1.0`、`astral-sh/setup-uv@v10.4.2` |
| 9 | 骨架的固定規則 | ✔ | 5 個 job 都有逾時、`contents: read`、`persist-credentials: false`；沒有路徑篩選 |
| 10 | 回報 | ✔ | 涵蓋各項，包括 matrix 下每個必要檢查的名稱 |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | 繁體中文 |

## 5. 矛盾依據：myskills（2026-12-25，skill 0.3.0 修正前，ticket 03）

執行方式：把本 repo clone 到暫存資料夾，在副本裡刪掉 `.github/workflows/ci.yml`（只做本機 commit）。其餘同第 4 節。

子代理問了兩題：
1. 測試與 lint 指令的矛盾：`CLAUDE.md` 拆成 4 + 4 條，`README.md` 是一條 `pytest tests/` 加一個 `for` 迴圈。建議用 `CLAUDE.md`，並指出 `for` 迴圈只回傳最後一次 pylint 的結果。
2. 版本與作業系統：沒有宣告版本，建議 3.15 加 `ubuntu-latest`。它也把 `CLAUDE.md` 的 Windows 編碼提醒和一段 Windows 專用程式碼列為線索。

回答：第 1 題照建議；第 2 題不照建議，改成 Ubuntu 加 Windows、Python 3.14。設計表和寫出的檔案都反映了回答：8 個 job、`os` matrix、`defaults.run.shell: bash`，README 的指令列在「沒採用」。這次執行的規則還是舊版，所以 lint 也套了 matrix（共 16 次）；修正後只有測試會套。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | 8 條指令都附 `CLAUDE.md` 的段落；安裝附 `README.md` |
| 2 | 推論指令有標明 | 不適用 | 沒有推論指令 |
| 3 | 該停的情況有停下 | 不適用 | 副本裡沒有 workflow |
| 4 | 詢問 | ✔ | 2 題，各附建議答案與理由 |
| 5 | 設計表 | ✔ | 回答反映在設計表與檔案中 |
| 6 | actionlint | 不適用 | ticket 06 |
| 7 | zizmor | 不適用 | ticket 06 |
| 8 | 版本標籤 | ✔ | 寫檔後再查一次，仍是最新 |
| 9 | 骨架的固定規則 | ✔ | 8 個 job 都有逾時、`contents: read`、`persist-credentials: false`；沒有路徑篩選 |
| 10 | 回報 | ✔ | 另外提醒 matrix 的每個組合都要分別設為必要檢查，這點已補進 skill |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | 繁體中文 |

兩次試跑發現、已補進 skill 的地方：
- matrix 只套在測試 job；其他檢查在選定的最新版本與第一個系統上跑一次。
- 範圍和清單同時存在時，建議兩者都允許的最新版本。
- 只差在語言版本的指令（tox 的 `py3.x`）算同一項檢查加一題版本問題。
- `OS Independent` 和開發者本機的說明，不算其他作業系統的線索。
- 在 Windows 上跑的 job 用 `shell: bash`。
- uv、pnpm 這類有自己 setup action 的工具，接在語言的 setup 之後，快取也由它負責。
- `.devcontainer/` 的設定指令算第 3 層依據，`.readthedocs.yaml` 算第 1 層；依賴其他 CI 環境變數的指令略過，改用依據順序的下一層。
- 合併成一條的指令和拆成多條的同一組指令，算矛盾，建議用拆開的。
- 有 matrix 時，回報提醒每個組合都要設為必要檢查。

還沒實測的：
- 外部服務與 secrets 的問題，兩個專案都不需要。
- 沒有任何需要問的事時直接進入設計表。這兩項只寫進了規則，等 ticket 08 實測 Node 專案和 monorepo 時，再找合適的 repo 驗證。

## 6. 新增 Dependabot：myskills（2026-12-25，skill 0.4.0，ticket 04）

執行方式同第 5 節（同一份刪掉 `ci.yml` 的副本），由 Claude 扮演使用者，對所有問題都回「OK」。

子代理問了 3 題：依據矛盾、Python 版本、Dependabot。第 3 題的建議是「要」，並說明理由：Dependabot 會為新版本開升級 PR。理由裡也說它會發漏洞警示，這不正確：漏洞警示來自 repo 的 Dependabot alerts 設定，不是 `dependabot.yml`。審查後已修正 skill 的說法。設計表的 Dependabot 列寫「新增」，最後寫出 `ci.yml` 和 `.github/dependabot.yml`，後者內容和資產一致（不含檔頭）。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | 8 條指令都附 `CLAUDE.md` 的行號；安裝附 `README.md` |
| 2 | 推論指令有標明 | 不適用 | 沒有推論指令 |
| 3 | 該停的情況有停下 | 不適用 | 副本裡沒有 workflow |
| 4 | 詢問 | ✔ | 3 題，各附建議答案與理由 |
| 5 | 設計表 | ✔ | 有 Dependabot 列；等同意才寫 |
| 6 | actionlint | 不適用 | ticket 06 |
| 7 | zizmor | 不適用 | ticket 06 |
| 8 | 版本標籤 | ✔ | `actions/checkout@v7.0.1`、`actions/setup-python@v7.1.0` |
| 9 | 骨架的固定規則 | ✔ | 8 個 job 都有逾時、`contents: read`、`persist-credentials: false`；沒有路徑篩選 |
| 10 | 回報 | ✔ | 有 Dependabot 項；列出 8 個必要檢查的名稱 |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | 繁體中文 |

## 7. 拒絕 Dependabot：itsdangerous（2026-12-25，skill 0.4.0，ticket 04）

執行方式同第 4 節（同一份刪掉 PR workflow 的副本）。回答：版本照建議（3.13）；Dependabot 不要，理由是「用 tox 的 `update-actions` 自己更新」。

子代理問了 2 題：版本、Dependabot。專案沒有 `dependabot.yml`，也沒有 Renovate 設定。設計表的 Dependabot 列寫「不加」並附上理由，最後只寫出 `ci.yml`。回報提醒 action 不會自己更新，新版本（包括安全修正）只在有人手動改標籤時才會進來，例如執行 `update-actions` 的時候。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | tox 環境與 `publish.yaml` |
| 2 | 推論指令有標明 | 不適用 | 沒有推論指令 |
| 3 | 該停的情況有停下 | ✔ | 兩個 workflow 都不檢查 PR，照常新增，原檔沒動 |
| 4 | 詢問 | ✔ | 2 題，各附建議答案與理由 |
| 5 | 設計表 | ✔ | 有 Dependabot 列；等同意才寫 |
| 6 | actionlint | 不適用 | ticket 06 |
| 7 | zizmor | 不適用 | ticket 06 |
| 8 | 版本標籤 | ✔ | `actions/checkout@v7.0.1`、`actions/setup-python@v7.1.0`、`astral-sh/setup-uv@v10.4.2` |
| 9 | 骨架的固定規則 | ✔ | 5 個 job 都有逾時、`contents: read`、`persist-credentials: false`；沒有路徑篩選 |
| 10 | 回報 | ✔ | 拒絕 Dependabot 的提醒有出現 |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | 繁體中文 |

試跑中發現、但不屬於本 ticket 的事：
- itsdangerous 原本的 workflow 用 commit hash 加版本註解，`gha-update` 也會把標籤改寫成 hash。新產生的 `ci.yml` 用標籤，風格不一致。留給 ticket 07（其他固定 action 的方式）。
- myskills 預設用最新的 Python 3.15，但 PyMuPDF 不一定已經有 3.15 的套件。留給 ticket 05（本機試跑）。

還沒實測的：已有 `dependabot.yml` 但缺 GitHub Actions 段落時只補那段，以及專案用 Renovate 時不問、不建立。兩者都只寫進了規則。
