# 08: monorepo、快取與 job 順序

**What to build:** skill 能為 monorepo 與一般 Node 專案產生正確的 CI workflow：每個子專案的每項檢查各一個 job、只在合適時開快取、只在必要時設定 job 先後。

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] monorepo 只產生一個 CI workflow，每個子專案的每項檢查各一個 job，每次全部執行
- [ ] 子專案多到執行時間會很長時，在設計表提醒，由使用者決定是否縮小範圍
- [ ] 有 lockfile 或依賴檔可當 key 時才開快取，否則不開
- [ ] 只有某項檢查需要另一項的產物時才設定先後，其餘平行執行
- [ ] 設計規則補上何時加快取、何時設定 job 先後的說明與例子
- [ ] 實測：一個 Node 專案與一個 monorepo（公開 repo，在暫存資料夾操作）；結果記入結果紀錄
