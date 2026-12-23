# 07: 其他固定 action 的方式

**What to build:** 使用者可以在設計表把預設的完整版本標籤改成 commit hash；專案已有 `actions.lock` 時，skill 沿用它而不破壞既有做法。

**Blocked by:** 06

**Status:** ready-for-agent

- [ ] 設計表的「固定 action 的方式」可改成 commit hash；改用時寫成 hash 加版本註解
- [ ] 用 hash 時，寫檔後逐一核對 hash 與版本註解相符
- [ ] 改用 hash 後，zizmor 結果中不應再有 `unpinned-uses`；ticket 06 的「已知，依設計採用標籤」標註只用在標籤
- [ ] 專案已有 `actions.lock` 時沿用它，workflow 用標籤寫法，並在回報請使用者重跑 `gh actions-lock`
- [ ] 其他情況不主動推薦或產生 `actions.lock`
- [ ] 設計規則說明標籤與 hash 的取捨（可讀性、漏洞警示、被改指的風險）
- [ ] 實測：改用 hash 一次；結果記入結果紀錄
