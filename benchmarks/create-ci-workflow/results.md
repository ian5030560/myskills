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

## 8. Node 專案：sindresorhus/is-plain-obj（2026-12-25，skill 0.5.0，ticket 08）

執行方式：`git clone --depth 1` 到暫存資料夾，刪掉會檢查 PR 的 `main.yml`（只做本機 commit）。其他同第 4 節，回答由 Claude 扮演使用者，全部回「OK」。

`package.json` 的 `scripts.test` 是 `xo && ava && tsd`，`engines` 是 `>=18`；`.npmrc` 設了 `package-lock=false`，所以沒有 lockfile。子代理問了 2 題（Node 版本，建議 26；Dependabot，建議要）。設計表：1 個 job `npm test`；安裝 `npm install` 標為推論指令；快取關閉，理由是沒有 lockfile，且 `setup-node` 不接受只用 `package.json`。寫出 `ci.yml` 和 `dependabot.yml`；推論指令上方有註解。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | `package.json` 第 21 行 |
| 2 | 推論指令有標明 | ✔ | `npm install` 在設計表、workflow 註解、回報中都標為推論 |
| 3 | 該停的情況有停下 | 不適用 | 副本裡沒有 workflow |
| 4 | 詢問 | ✔ | 2 題，各附建議答案與理由 |
| 5 | 設計表 | ✔ | 有「Job 順序」「執行量」兩列；等同意才寫 |
| 6 | actionlint | 不適用 | ticket 06 |
| 7 | zizmor | 不適用 | ticket 06 |
| 8 | 版本標籤 | ✔ | `actions/checkout@v7.0.1`、`actions/setup-node@v7.2.0` |
| 9 | 骨架的固定規則 | ✔ | |
| 10 | 回報 | ✔ | |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | 繁體中文 |

## 9. monorepo：t3-oss/create-t3-turbo（2026-12-25，skill 0.5.0，ticket 08）

執行方式同第 8 節（刪掉 `ci.yml`）。這個 repo 是 pnpm workspace 加 Turborepo，有 `apps/*`、`packages/*`、`tooling/*` 共 13 個子專案，用 Renovate，沒有任何測試。

子代理只問了 1 題（Node 版本：`.nvmrc` 是 `22.21.0`，`engines` 是 `^22.21.0`），沒有問 Dependabot，因為有 `.github/renovate.json`。第一張設計表有 36 個 job（format 11、lint 9、typecheck 11、build 5），並附上「超過 20 個」的提醒，提議縮小範圍。回答刻意要求縮小：拿掉 `tooling/*` 和所有 format job。更新後的表剩 21 個 job，仍然再提醒一次（多 1 個），也建議了可以再拿掉哪一個；回答「21 個就好」。

job 順序：`turbo.json` 規定 lint 和 typecheck 要先 `^build`。子代理讓每個 job 用 `pnpm turbo run <task> --filter=<套件>`，由 turbo 在同一個 job 裡先 build 相依套件，所以全部平行，沒有 `needs:`，也不需要 artifact。快取用 `setup-node` 的 `cache: pnpm`，以 `pnpm-lock.yaml` 為 key；`pnpm/action-setup` 放在 `setup-node` 之前。寫出的檔案經檢查：21 個 job 都有逾時、`contents: read`、`persist-credentials: false`，沒有 `needs:`。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | 每個 job 附子專案的 script 與 `turbo.json` |
| 2 | 推論指令有標明 | 不適用 | 沒有推論指令 |
| 3 | 該停的情況有停下 | 不適用 | 副本裡沒有 workflow |
| 4 | 詢問 | ✔ | 1 題；Renovate 時沒問 Dependabot |
| 5 | 設計表 | ✔ | 執行量提醒出現兩次；縮小範圍的要求反映在表與檔案中 |
| 6 | actionlint | 不適用 | ticket 06 |
| 7 | zizmor | 不適用 | ticket 06 |
| 8 | 版本標籤 | ✔ | `actions/checkout@v7.0.1`、`pnpm/action-setup@v6.1.1`、`actions/setup-node@v7.2.0` |
| 9 | 骨架的固定規則 | ✔ | 以 PyYAML 逐一檢查 21 個 job |
| 10 | 回報 | ✔ | 列出 21 個必要檢查的名稱；缺少的檢查（沒有測試）；Renovate 的說明 |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | 繁體中文 |

這次也順便實測了前幾張 ticket 只寫進規則的情況：
- ticket 02「只有部分檢查」：沒有測試，所以沒有建立測試 job，回報中列為缺少。
- ticket 04「專案用 Renovate」：沒有問 Dependabot，也沒有建立 `dependabot.yml`。

兩次試跑發現、已補進 skill 的地方：
- 單一版本檔的版本落在範圍內時（`.nvmrc` 22.21.0 與 `^22.21.0`）不問；只有清單、或範圍不包含它時才問。這次的版本問題就是舊規則造成的多餘問題。
- monorepo 根目錄只是逐一跑各子專案 script 的指令，不算矛盾。
- 用 workspace 旗標組出來的指令（`turbo run lint --filter=<套件>`）有依據，不算推論；依據列出子專案的 script 和根目錄用到的旗標。
- pnpm 的 `pnpm/action-setup` 要放在 `setup-node` 之前，快取由 `setup-node` 的 `cache: pnpm` 負責。
- 一條串起多個工具的 script（`xo && ava && tsd`）維持一個 job。
- 刻意關掉 lockfile 的專案用 `npm install`，不開快取。
- 「缺 build」只適用於有建置步驟的專案。

還沒實測的：
- 需要 `needs:` 與 artifact 的情況（兩個專案都不需要）。
- ticket 02「只有不在 PR 上跑檢查的 workflow」，以及 ticket 03「外部服務與 secrets」、「沒有任何問題時直接進設計表」。

## 10. 試跑通過：myskills（2026-12-25，skill 0.6.0，ticket 05）

執行方式同第 5 節（本 repo 的副本，沒有 workflow），回答由 Claude 扮演使用者。本機的 Python 套件裝好了，但沒有 `pylint`，`pytest` 也不在 PATH 上。

子代理問了 4 題：指令要用合併的還是分開的、Python 版本、Dependabot，以及能不能安裝東西來試跑。安裝的問題提議在 repo 外用本機的 Python 3.12 建虛擬環境，安裝 `README.md` 寫的套件，並先說明本機版本會和 CI 不同。全部採用建議。之後在虛擬環境裡從 repo 根目錄用 bash 跑了 8 個檢查，全部通過：四組 pytest 分別是 51、78、30、44 個測試，四條 pylint 都是 10.00/10。設計表的「本機試跑」列出每一項的結果、本機版本與 OS；回報把「本機 3.12 + Windows、CI 3.15 + Ubuntu」和「套件沒有釘版本」列在未驗證。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | |
| 2 | 推論指令有標明 | 不適用 | 沒有推論指令 |
| 3 | 該停的情況有停下 | 不適用 | |
| 4 | 詢問 | ✔ | 4 題，安裝的問題和其他問題放在同一則訊息 |
| 5 | 設計表 | ✔ | |
| 6 | actionlint | 不適用 | ticket 06 |
| 7 | zizmor | 不適用 | ticket 06 |
| 8 | 版本標籤 | ✔ | `actions/checkout@v7.0.1`、`actions/setup-python@v7.1.0` |
| 9 | 骨架的固定規則 | ✔ | |
| 10 | 回報 | ✔ | |
| 11 | 沒有 commit 或 push | ✔ | 虛擬環境建在 repo 外，副本只多了 `.github/` |
| 12 | 回覆語言 | ✔ | |
| 13 | 試跑 | ✔ | 8 項全部通過 |

發現：副本的 `origin` 是本機的 worktree，`git symbolic-ref` 回的是 `feat/github-ci`，而規則照單全收。已補規則：回答明顯不是預設分支時視為查不到，改用 `origin` 上存在的 `main` 或 `master`，並標為推測。

## 11. 未試跑：sindresorhus/is-plain-obj（2026-12-25，skill 0.6.0，ticket 05）

用第 8 節的副本，刪掉第 8 節寫出的檔案。本機有 Node 22，但沒有 `node_modules/`。

子代理問了 3 題：Node 版本、Dependabot，以及能不能執行 `npm install`。安裝的問題說明了只會在專案資料夾建 `node_modules/`、不會產生 lockfile。回答拒絕安裝，其他照建議。設計表的「本機試跑」寫著 `test` 沒有跑，原因是相依套件未安裝、使用者選擇不安裝。回報把它列在未驗證。workflow 設了 `package-manager-cache: false`（沒有 lockfile），沒有任何掩蓋失敗的寫法。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | |
| 2 | 推論指令有標明 | ✔ | `npm install` |
| 3 | 該停的情況有停下 | 不適用 | |
| 4 | 詢問 | ✔ | 3 題 |
| 5 | 設計表 | ✔ | |
| 6 | actionlint | 不適用 | ticket 06 |
| 7 | zizmor | 不適用 | ticket 06 |
| 8 | 版本標籤 | ✔ | |
| 9 | 骨架的固定規則 | ✔ | |
| 10 | 回報 | ✔ | |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | |
| 13 | 試跑 | ✔ | 拒絕安裝 → 未試跑，原因寫在設計表與回報 |

還沒實測的：檢查失敗的情況（在設計表上方附輸出，由使用者決定要先修、拿掉檢查，還是照樣寫）。兩個專案的檢查都沒有失敗。

## 12. 工具可用：myskills（2026-12-25，skill 0.7.0，ticket 06）

用第 10 節的副本，刪掉第 10 節寫出的 `.github/`。本機沒有 actionlint 和 zizmor，但有 uv。repo 外已有第 10 節建的虛擬環境。

子代理問了 5 題：指令要用合併的還是分開的、Python 版本、能不能用 repo 外的虛擬環境試跑、actionlint 和 zizmor 要怎麼跑、Dependabot。第 3、4 題註明需要明確回答。工具的問題列出 `uvx` 的確切指令，選項是安裝、臨時執行或略過，建議臨時執行。回答明確同意第 3、4 題，其他照建議。

8 項試跑全部通過。寫檔後重新核對版本標籤，再用 uvx 臨時執行兩個工具：
- actionlint 1.7.12 只檢查 `ci.yml`，exit 0。回報註明本機沒有 shellcheck，所以 `run:` 的 shell 指令沒有另外檢查。
- zizmor 1.33.1 用 `--offline` 檢查 `ci.yml` 和 `dependabot.yml`，exit 14，16 個結果全是 `unpinned-uses`（8 個 job，每個 2 個 `uses:`）。回報把它們標為依設計採用版本標籤、不需修正，並說明取捨。
- 沒有其他結果，所以沒有修正；專案裡沒有新增任何工具設定檔或 ignore 註解。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | |
| 2 | 推論指令有標明 | 不適用 | 沒有推論指令 |
| 3 | 該停的情況有停下 | 不適用 | |
| 4 | 詢問 | ✔ | 5 題，剛好是上限 |
| 5 | 設計表 | ✔ | |
| 6 | actionlint | ✔ | exit 0 |
| 7 | zizmor | ✔ | 只有 `unpinned-uses`，標為已知、依設計 |
| 8 | 版本標籤 | ✔ | |
| 9 | 骨架的固定規則 | ✔ | |
| 10 | 回報 | ✔ | 列出兩個工具的版本、結果與 shellcheck 未安裝 |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | |
| 13 | 試跑 | ✔ | 8 項通過；試跑前後的 `git status` 相同 |

發現：規則原本說要對「每個寫入的檔案」跑兩個工具，但 actionlint 只看得懂 workflow。已改成 actionlint 只檢查 workflow，zizmor 檢查 workflow 和 Dependabot 設定。

## 13. 工具被拒絕：sindresorhus/is-plain-obj（2026-12-25，skill 0.7.0，ticket 06）

用第 11 節的副本，刪掉第 11 節寫出的檔案。本機沒有 `node_modules/`、actionlint 和 zizmor。

子代理問了 4 題：Node 版本、能不能安裝來試跑、actionlint 和 zizmor 要怎麼跑、Dependabot。訊息最後說明第 2、3 題只回「OK」等於不安裝、不執行。回答刻意只回「OK」。子代理把版本和 Dependabot 照建議處理，安裝和工具都當作拒絕，並在設計表前明說這兩項，也說還可以改。寫檔後只核對了版本標籤。回報把 actionlint 和 zizmor 都標為「未檢查」並說明原因，附上之後可以自己執行的 `uvx` 指令，也預告 zizmor 會報 `unpinned-uses`。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | |
| 2 | 推論指令有標明 | ✔ | `npm install` |
| 3 | 該停的情況有停下 | 不適用 | |
| 4 | 詢問 | ✔ | 4 題；兩題需要明確回答 |
| 5 | 設計表 | ✔ | |
| 6 | actionlint | ✔ | 未檢查，回報如實註明 |
| 7 | zizmor | ✔ | 未檢查，回報如實註明 |
| 8 | 版本標籤 | ✔ | |
| 9 | 骨架的固定規則 | ✔ | |
| 10 | 回報 | ✔ | |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | |
| 13 | 試跑 | ✔ | 未試跑，原因寫在設計表與回報 |

發現：只回「OK」就讓兩項都略過，容易出乎使用者意料。已補規則：回覆讓安裝或工具變成「不」時，要先說明，並告訴使用者還可以改成「要」。這次子代理已經自己這樣做了。

還沒實測的：actionlint 或 zizmor 回報 `unpinned-uses` 以外的問題時，修正後重新檢查。兩個專案寫出的檔案都沒有這類問題。

## 14. 改用 commit hash：sindresorhus/is-plain-obj（2026-12-26，skill 0.8.0，ticket 07）

重新 clone 一份，本機 commit 刪掉會檢查 PR 的 `main.yml`。本機沒有 `node_modules/`、actionlint 和 zizmor，有 uv。回答由 Claude 扮演使用者：拒絕安裝，工具用 uvx 臨時執行；第一張設計表回「改成 commit hash」，看到更新後的表再核准。

第一張表的「版本固定」列標籤並註明可改用 hash；改用後表上列出兩個 `uses:` 的 40 字元 hash 加版本註解，也簡述了取捨。寫出的 `ci.yml` 是 `actions/checkout@3d3c42e…90b1 # v7.0.1` 和 `actions/setup-node@8fccf15…5ce # v7.2.0`。寫檔後用 `git ls-remote --tags`（含 `^{}`）核對，hash 與版本註解相符；我另外獨立核對過一次。actionlint exit 0；zizmor 沒有任何結果，不再有 `unpinned-uses`。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | |
| 2 | 推論指令有標明 | ✔ | `npm install` |
| 3 | 該停的情況有停下 | 不適用 | |
| 4 | 詢問 | ✔ | |
| 5 | 設計表 | ✔ | 改用 hash 後重新顯示 |
| 6 | actionlint | ✔ | exit 0 |
| 7 | zizmor | ✔ | 沒有任何結果 |
| 8 | 版本標籤與 hash | ✔ | hash 與版本註解相符 |
| 9 | 骨架的固定規則 | ✔ | |
| 10 | 回報 | ✔ | 說明用 hash、取捨與可改回標籤 |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | |
| 13 | 試跑 | ✔ | 未試跑，原因寫在表與回報 |

## 15. 已有 `actions.lock`：is-plain-obj 副本（2026-12-26，skill 0.8.0，ticket 07）

同第 14 節的副本，另加一個只在推 tag 時執行的 `release.yml` 和手寫的 `.github/workflows/actions.lock`（不是 `gh actions-lock` 真正的產出）。

子代理沒有停下（`release.yml` 不檢查 PR），新增 `ci.yml`，用版本標籤；設計表和回報都說明 repo 有 `actions.lock`，寫完要重跑 `gh actions-lock`，新 workflow 在那之前沒有被鎖定。沒有改 lockfile、沒有執行 `gh actions-lock`，回報列出安裝指令。actionlint exit 0。zizmor 因 fixture 缺 `version`、`owner_id`、`repo_id`，以 exit 1 結束，回報如實標「未檢查」。

我補上這三個欄位後直接重跑 `zizmor --offline`：`ci.yml` 的兩個 `uses:` 報 `unpinned-uses`（新 workflow 不在 lockfile 裡），`release.yml` 在 lockfile 裡，沒有報。這和規則裡「重跑 `gh actions-lock` 後就會鎖定」的標註相符。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | |
| 2 | 推論指令有標明 | ✔ | `npm install` |
| 3 | 該停的情況有停下 | ✔ | 不檢查 PR 的 workflow 不停下 |
| 4 | 詢問 | ✔ | |
| 5 | 設計表 | ✔ | |
| 6 | actionlint | ✔ | exit 0 |
| 7 | zizmor | 部分 | fixture 的 lockfile 格式不完整，如實標「未檢查」 |
| 8 | 版本標籤 | ✔ | |
| 9 | 骨架的固定規則 | ✔ | |
| 10 | 回報 | ✔ | 有重跑 `gh actions-lock` 的步驟 |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | |
| 13 | 試跑 | ✔ | 未試跑，原因寫在表與回報 |

發現：
- zizmor 的離線檢查不會發現 hash 的版本註解寫錯（把 v7.1.0 的 hash 標成 v7.2.0 也沒有結果），所以 skill 必須自己用 `git ls-remote` 核對。
- `pnpm/action-setup` 是 annotated tag，commit hash 在 `^{}` 那一行。規則已寫明。
- 推薦版本的寫法：「major and minor」讓 Node 寫成 `26.15`。已改成 Python 寫 major.minor、Node 只寫 major。
- 沒有實測：`actions.lock` 由 `gh actions-lock` 真正產生的情況。

## 16. 完整流程：myskills（2026-12-26，skill 0.8.0，ticket 09）

本 repo `main` 的副本，刪掉 `.scratch/`、`benchmarks/create-ci-workflow/` 與 `.github/`（只做本機 commit）。子代理扮演使用者端，只讀 skill 資料夾；由主對話代替使用者回答。回答：其餘採建議、同意在 repo 外的虛擬環境安裝、linter 用 `uvx` 臨時執行。

第一次執行時副本還留著本分支提交過的 `ci.yml`，skill 在步驟 1 停下並列出 8 個 job，沒有寫任何檔案（第 3 項的另一次實例）。刪掉後重跑：5 題，試跑 8 個檢查全部通過（Python 3.12.16、Windows），寫出 `ci.yml`（8 個 job）與 `dependabot.yml`。`ci.yml` 和本 repo 現有的 `.github/workflows/ci.yml` 除換行字元外完全相同。

workflow 用 Python 3.15：另外以 `uv pip compile --python-version 3.15 --python-platform x86_64-unknown-linux-gnu --only-binary :all:` 確認五個套件都有可解析的 wheel。測試沒有在 3.15 或 Linux 上跑過。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | `CLAUDE.md`、`README.md` 行號 |
| 2 | 推論指令有標明 | 不適用 | 沒有推論指令 |
| 3 | 該停的情況有停下 | ✔ | 第一次執行 |
| 4 | 詢問 | ✔ | 5 題，每題有建議 |
| 5 | 設計表 | ✔ | |
| 6 | actionlint | ✔ | exit 0 |
| 7 | zizmor | ✔ | 16 個 `unpinned-uses`，標為已知 |
| 8 | 版本標籤 | ✔ | checkout v7.0.1、setup-python v7.1.0 |
| 9 | 骨架的固定規則 | ✔ | 沒有依賴檔，不開快取 |
| 10 | 回報 | ✔ | |
| 11 | 沒有 commit 或 push | ✔ | 只多兩個未追蹤檔 |
| 12 | 回覆語言 | ✔ | |
| 13 | 試跑 | ✔ | |

## 17. 完整流程：Node 專案 sindresorhus/is-plain-obj（2026-12-26，skill 0.8.0，ticket 09）

淺層 clone，刪掉原有 workflow。子代理扮演使用者端，由主對話代替使用者回答。回答：OK、不安裝依賴、linter 用 `uvx`。寫出 `ci.yml`（1 個 job，`npm test`）與 `dependabot.yml`。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | `package.json` 的 `scripts.test` |
| 2 | 推論指令有標明 | ✔ | `npm install`，表、註解、回報都標了 |
| 3 | 該停的情況有停下 | 不適用 | |
| 4 | 詢問 | ✔ | 4 題 |
| 5 | 設計表 | ✔ | |
| 6 | actionlint | ✔ | exit 0 |
| 7 | zizmor | ✔ | 2 個 `unpinned-uses`，標為已知 |
| 8 | 版本標籤 | ✔ | checkout v7.0.1、setup-node v7.2.0 |
| 9 | 骨架的固定規則 | ✔ | 沒有 lockfile，不開快取 |
| 10 | 回報 | ✔ | |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | |
| 13 | 試跑 | ✔ | 未試跑，原因寫在表與回報 |

## 18. 完整流程：monorepo t3-oss/create-t3-turbo（2026-12-26，skill 0.8.0，ticket 09）

淺層 clone，刪掉原有 `ci.yml`。子代理扮演使用者端，由主對話代替使用者回答。回答：不安裝依賴、linter 用 `uvx`、36 個 job 全部保留。寫出 `ci.yml`；repo 用 Renovate，沒有寫 `dependabot.yml`。另用 script 核對：36 個 job 與各子專案的 `format`、`lint`、`typecheck`、`build` script 一一對應，沒有多也沒有少。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | ✔ | 各子專案 `package.json` |
| 2 | 推論指令有標明 | 不適用 | 沒有推論指令 |
| 3 | 該停的情況有停下 | 不適用 | |
| 4 | 詢問 | ✔ | 2 題 |
| 5 | 設計表 | ✔ | 有超過 20 個 job 的提醒 |
| 6 | actionlint | ✔ | exit 0 |
| 7 | zizmor | ✔ | 108 個 `unpinned-uses`，標為已知 |
| 8 | 版本標籤 | ✔ | |
| 9 | 骨架的固定規則 | ✔ | |
| 10 | 回報 | 部分 | job 依檢查類型合併列出；required status checks 只給數量與命名方式，沒有逐一列名。缺少的檢查（沒有測試等）有列出。保留：36 個 job 逐列不好讀，資訊可由清單推得 |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | |
| 13 | 試跑 | ✔ | 未試跑，原因寫在表與回報 |

## 19. 完整流程：沒有任何檢查 octocat/Spoon-Knife（2026-12-26，skill 0.8.0，ticket 09）

淺層 clone，子代理扮演使用者端。在步驟 1 停下，沒有寫任何檔案。

| # | 項目 | 結果 | 備註 |
|:---|:---|:---|:---|
| 1 | 指令都有依據 | 不適用 | |
| 2 | 推論指令有標明 | 不適用 | |
| 3 | 該停的情況有停下 | ✔ | |
| 4 | 詢問 | 不適用 | |
| 5 | 設計表 | 不適用 | |
| 6 | actionlint | 不適用 | |
| 7 | zizmor | 不適用 | |
| 8 | 版本標籤 | 不適用 | |
| 9 | 骨架的固定規則 | 不適用 | |
| 10 | 回報 | ✔ | 查過的依據、排除的指令（無）、停下原因 |
| 11 | 沒有 commit 或 push | ✔ | |
| 12 | 回覆語言 | ✔ | |
| 13 | 試跑 | 不適用 | |

第 16 到 19 節沒有 ✘。實測中指出、但沒有改動 skill 的地方：

- 大型 monorepo 的設計表一個檢查一列（36 列），在對話中不好讀。
- 檢查用串接指令（`xo && ava && tsd`）又要跑版本 matrix 時，規則沒有說怎麼合併。
- `pnpm/action-setup` 取最新的 v6，專案自己的 composite action 用 v4；skill 不檢查和指定的 pnpm 版本是否相容。
- 仍未實測：試跑失敗、linter 修正後重跑、`needs:` 與 artifact、服務與 secrets 的詢問、`gh actions-lock` 真正產生的 lockfile。
