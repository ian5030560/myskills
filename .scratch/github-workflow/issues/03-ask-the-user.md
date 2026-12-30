# 03: 詢問使用者

**What to build:** skill 在分析後、列設計表前，只針對分析不出來的事一次問完，每題附建議答案；使用者沒意見就用預設值。

**Blocked by:** 01

**Status:** ready-for-agent

- [x] 只問三類：依據互相矛盾（例如 README 與 Makefile 的測試指令不同）、要支援的語言版本與作業系統、檢查需要的外部服務或 secrets（外部服務與 secrets 只寫進規則，實測見 ticket 08）
- [x] 所有問題一次問完，最多 5 題（預留一題給 ticket 04 的 `dependabot.yml`），每題附建議答案
- [x] 不問分析得出來的事
- [x] 沒有版本或作業系統的線索時，預設 Ubuntu 加單一語言版本
- [x] 沒有需要問的事時，直接進入設計表（只寫進規則，實測見 ticket 08）
- [x] 回答反映在設計表與產生的 workflow 裡
- [x] 實測：至少一個有矛盾依據或多版本線索的專案；結果記入結果紀錄

## Comments

2026-12-25 實作完成：
- 每類最多問一題，所以這張只會有 3 題，加上 ticket 04 的 `dependabot.yml` 共 4 題，在 5 題以內。同一類有多項時（例如兩項檢查都有矛盾），併成一題，每項各附建議答案。
- 依據矛盾不再自動選：不論同層或跨層都要問，建議答案是依據順序在前的那個；同層時建議拆開的那份。ticket 01 留言提的事已處理。
- 語言版本只有在「單一版本檔」（`.python-version`、`.nvmrc` 等）存在、且沒有其他範圍或清單時才不問；只有範圍、清單或完全沒有時都要問，建議答案是 Ubuntu 加單一版本。使用者決定：完全沒宣告版本時也要問，讓使用者一定看到版本的選擇（spec 的「沒有線索時預設 Ubuntu 加單一語言版本」解讀為建議答案）。
- 版本或作業系統 matrix 只套在測試 job，其他檢查跑一次。
- 需要 secret 的檢查，建議答案是不放進 CI，因為從 fork 來的 PR 拿不到 secret。
- 實測中發現、順手補上的規則（不在本 ticket 的清單內）：`.readthedocs.yaml` 算第 1 層依據、`.devcontainer/` 的設定指令算第 3 層，依賴其他 CI 環境變數的指令略過；uv、pnpm 這類工具的 setup action 接在語言的 setup 之後。
- 實測記在 `benchmarks/create-ci-workflow/results.md` 第 4、5 節，回答由 Claude 扮演使用者。外部服務與 secrets、沒有問題時直接進設計表這兩項只寫進規則，還沒實測，留到 ticket 08。
