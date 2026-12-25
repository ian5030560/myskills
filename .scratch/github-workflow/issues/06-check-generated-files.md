# 06: 檢查產生的檔案

**What to build:** skill 寫檔後用 actionlint 查語法、用 zizmor 查安全，並如實解讀結果；缺少工具時不擋住使用者。

**Blocked by:** 01

**Status:** ready-for-agent

- [x] 寫檔後執行 actionlint 與 zizmor，回報結果
- [x] 工具沒安裝時，先問要安裝還是暫時執行；被拒絕就略過，回報註明「未檢查」，不因此停下
- [x] 使用版本標籤時，zizmor 的 `unpinned-uses` 結果標為「已知，依設計採用標籤」，並說明取捨；其他結果照常回報
- [x] 不替專案新增 zizmor 或 actionlint 設定檔
- [ ] actionlint 或 zizmor 回報其他問題時，修正產生的檔案並重新檢查（只寫進規則，還沒實測：兩次試跑都沒有其他結果）
- [x] 實測：工具可用與工具被拒絕兩種情況；結果記入結果紀錄

## Comments

2026-12-25 實作完成（skill 0.7.0）：
- 第 6 步改名為「Verify and lint the written files」（不用「檢查」，因為詞彙表的「檢查」專指專案自己的指令）：先核對版本標籤，再跑 actionlint 和 zizmor。
- 工具沒裝時，在第 2 步問要安裝、臨時執行（`uvx --from actionlint-py actionlint`、`uvx zizmor`，或 Docker）還是略過，建議臨時執行。和安裝一樣需要明確回答。
- zizmor 一律加 `--offline`，因為線上稽核需要 GitHub token，而且檢查範圍超出寫出的檔案。exit 11–14 表示有結果，不是錯誤。
- actionlint 只檢查 workflow，因為它看不懂 Dependabot 設定。
- `unpinned-uses` 以外的結果都在寫出的檔案裡修正後重跑，最多三輪。修正會改到設計表的內容時，要先問使用者。
- 實測記在 `benchmarks/create-ci-workflow/results.md` 第 12 節（工具可用）和第 13 節（被拒絕）。rubric 第 6、7 項從這次起有效。
- 「修正並重新檢查」還沒有實測，所以那一格沒有打勾。
- 審查後：actionlint 的 exit 1 是有結果，不是工具錯誤；只修 skill 寫的那幾行，既有 `dependabot.yml` 裡使用者自己的設定只回報；使用者拒絕修正或三輪後仍未解決的結果照實列在回報的 Lint 項。
- 2026-12-26 實測 Docker 指令（Docker 28.5.1，Windows 11）：原本寫的 `-v "$PWD:/repo"` 在 Git Bash 失敗（`/repo` 被改寫成 `C:/Program Files/Git/repo`，exit 125；關掉路徑轉換後 `$PWD` 掛到空資料夾）。改用 `MSYS_NO_PATHCONV=1` 加 `$(pwd -W)` 後，兩個 image 都能跑，結果和 uvx 相同；PowerShell 的 `${PWD}` 直接可用。另外在副本裡故意加入 `${{ github.event.pull_request.title }}`，zizmor 報 `template-injection`，actionlint 報 untrusted expression、exit 1，證實 actionlint 的 exit 1 是有結果，不是工具錯誤。
