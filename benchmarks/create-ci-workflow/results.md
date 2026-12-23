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
