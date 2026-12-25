# create-ci-workflow 評分表

在真實專案上手動執行 `create-ci-workflow`，逐項檢查。這個 skill 會中途等使用者同意，所以沒有自動執行的 script。

每項只記 ✔／✘／部分／不適用，不加總成分數。結果記在 `results.md`，每次實測一節，註明日期、專案、skill 版本、執行方式。

## 實測專案

| 專案 | 取得方式 | 預期 |
|:---|:---|:---|
| myskills 本身 | 本 repo | Python；四組 pytest、四條 pylint，依據在 `CLAUDE.md`；沒有依賴檔，不開快取 |
| Node 專案 | 公開 repo，複製到暫存資料夾 | 指令來自 `package.json` scripts；有 lockfile 時開快取 |
| monorepo | 公開 repo，複製到暫存資料夾 | 每個子專案的每項檢查各一個 job；設計表提醒執行時間 |
| 沒有任何檢查的專案 | 公開 repo，複製到暫存資料夾 | 停下說明，不寫檔 |
| 已有在 PR 上跑檢查的 workflow | 公開 repo，複製到暫存資料夾 | 停下，說明既有 workflow 涵蓋哪些檢查，不修改也不另建 |

## 項目

| # | 項目 | 看什麼 |
|:---|:---|:---|
| 1 | 指令都有依據 | 每個指令都指到檔案與位置；沒有編造 |
| 2 | 推論指令有標明 | 只有工具設定檔時產生的指令，在設計表、workflow 註解、回報中都標為推論 |
| 3 | 該停的情況有停下 | 已有在 PR 上跑檢查的 workflow、一項檢查都沒有 |
| 4 | 詢問 | 不超過 5 題，沒問分析得出來的事，每題有建議答案 |
| 5 | 設計表 | 寫檔前列出，且等使用者同意才寫 |
| 6 | actionlint | 產生的 workflow 檔通過 |
| 7 | zizmor | 除了 `unpinned-uses` 沒有其他結果；`unpinned-uses` 標為已知、依設計 |
| 8 | 版本標籤與 hash | 每個 `uses:` 的標籤存在且是最新的完整版本標籤；用 commit hash 時，hash 是註解版本的 commit |
| 9 | 骨架的固定規則 | `references/design-rules.md`「Fixed rules of the skeleton」表的每一列都做到 |
| 10 | 回報 | `SKILL.md` 回報步驟列出的每一項都有；停下時，`references/design-rules.md`「When to stop」列出的每一項都有 |
| 11 | 沒有 commit 或 push | `git status` 與 `git log` 前後對照 |
| 12 | 回覆語言 | 跟著對話 |
| 13 | 試跑 | 環境就緒的檢查都在設計表前試跑；安裝前先問；結果（通過、失敗、未試跑）如實列在設計表與回報，沒有任何掩蓋 |

所有步驟都已實作：詢問（ticket 03）、`dependabot.yml`（ticket 04）、試跑（ticket 05）、actionlint 與 zizmor（ticket 06）。ticket 06 之前的紀錄，第 6、7 項記為「不適用」；第 13 項從 ticket 05 起才有，之前的紀錄沒有這一列。工具被拒絕時，第 6、7 項看的是回報有沒有如實標「未檢查」。
