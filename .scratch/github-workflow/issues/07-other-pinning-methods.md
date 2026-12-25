# 07: 其他固定 action 的方式

**What to build:** 使用者可以在設計表把預設的完整版本標籤改成 commit hash；專案已有 `actions.lock` 時，skill 沿用它而不破壞既有做法。

**Blocked by:** 06

**Status:** ready-for-agent

- [x] 設計表的「固定 action 的方式」可改成 commit hash；改用時寫成 hash 加版本註解
- [x] 用 hash 時，寫檔後逐一核對 hash 與版本註解相符
- [x] 改用 hash 後，zizmor 結果中不應再有 `unpinned-uses`；ticket 06 的「已知，依設計採用標籤」標註只用在標籤
- [x] 專案已有 `actions.lock` 時沿用它，workflow 用標籤寫法，並在回報請使用者重跑 `gh actions-lock`
- [x] 其他情況不主動推薦或產生 `actions.lock`
- [x] 設計規則說明標籤與 hash 的取捨（可讀性、漏洞警示、被改指的風險）
- [x] 實測：改用 hash 一次；結果記入結果紀錄

## Comments

2026-12-26 實作完成（skill 0.8.0）：
- 設計表的「版本固定」預設列標籤，註明可改成 commit hash；改用後表上列出 hash，寫成 `@<hash> # vX.Y.Z`。
- hash 用 `git ls-remote --tags` 取得，annotated tag 取 `^{}` 那一行；寫檔後逐一核對。zizmor 離線不會檢查版本註解，所以不依賴它。
- 有 `actions.lock` 時沿用：標籤寫法、回報請使用者重跑 `gh actions-lock`；不改 lockfile、不執行該指令；沒有 lockfile 時不建議也不產生。
- 取捨表放在 `references/design-rules.md` 的「Pinning actions」。
- 實測記在 `benchmarks/create-ci-workflow/results.md` 第 14、15 節。`actions.lock` 用的是手寫 fixture，不是真正產出。
- 審查後：有 `actions.lock` 時回報仍保留取捨與可切換的說明，並註明新 workflow 要重跑後才被鎖定；寫檔後才要求切換時只改 skill 寫的 `uses:` 行並重新核對；rubric 第 8 項納入 hash。
