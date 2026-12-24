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
