# 01: 最小可用版本：在 myskills 上產生 CI workflow

**What to build:** 開發者在 myskills 裡叫 AI「幫這個 repo 建 CI」，`create-ci-workflow` 就會從頭跑到尾：照依據的優先順序找出每項檢查，列出設計表等使用者同意，依骨架寫出 CI workflow，最後回報。這是整個 skill 的 tracer bullet，其他 tickets 都建立在它上面。這張只做最順的路徑：不詢問（用預設值）、不試跑、不處理 `dependabot.yml`、不跑 actionlint 或 zizmor。

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] repo 根目錄有 `create-ci-workflow` skill 資料夾：英文 `SKILL.md`、骨架資產、設計規則參考；description 寫明何時用、何時不用（發佈、部署、修改或審查既有 workflow）；不寫 `allowed-tools`
- [ ] `tests/test_skill_files.py` 全綠，且沒有修改這個測試
- [ ] 骨架只含共用的固定結構，不含任何語言的指令；保留 scientific-python/cookie（BSD-3-Clause）的版權與授權聲明
- [ ] 依據依序找：既有 CI 設定 → Makefile 或 package scripts → 給 AI 或開發者的說明文件 → 工具設定檔；只有工具設定檔時產生推論指令並標明；沒有依據的指令不寫
- [ ] 寫檔前列出設計表（觸發條件、各項檢查的指令與依據、runner 與語言版本、權限、固定 action 的方式），使用者同意前不寫任何檔案
- [ ] 產生的 workflow 做到骨架的固定規則：PR 與推送到預設分支觸發；頂層權限全關、每個 job 只讀 repo 內容；checkout 不保留 token；PR 舊執行會取消、預設分支不取消；每個 job 有逾時；不加路徑篩選；每項檢查一個 job
- [ ] action 用最新的完整版本標籤（`@vX.Y.Z`），以 `git ls-remote --tags` 查詢，寫檔後逐一核對標籤存在且為最新
- [ ] 回報寫了哪些檔案、每個指令的依據與推論指令、哪些已驗證與哪些沒有、使用者要自己做的事（例如把檢查設為合併的必要條件）；不 commit、不 push
- [ ] 回覆語言跟著對話
- [ ] 在 myskills 實測一次：分析找到四組 pytest 與四條 pylint 指令；沒有依賴檔所以不開快取
- [ ] 建立 `benchmarks/create-ci-workflow/` 的評分表（spec 的「測試點二」各項，只記 ✔／✘／部分）與結果紀錄，並記下這次實測
