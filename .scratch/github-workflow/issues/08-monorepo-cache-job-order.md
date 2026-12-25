# 08: monorepo、快取與 job 順序

**What to build:** skill 能為 monorepo 與一般 Node 專案產生正確的 CI workflow：每個子專案的每項檢查各一個 job、只在合適時開快取、只在必要時設定 job 先後。

**Blocked by:** 01

**Status:** ready-for-agent

- [x] monorepo 只產生一個 CI workflow，每個子專案的每項檢查各一個 job，每次全部執行
- [x] 子專案多到執行時間會很長時，在設計表提醒，由使用者決定是否縮小範圍
- [x] 有 lockfile 或依賴檔可當 key 時才開快取，否則不開
- [x] 只有某項檢查需要另一項的產物時才設定先後，其餘平行執行（需要 `needs:` 的情況只寫進規則，還沒實測）
- [x] 設計規則補上何時加快取、何時設定 job 先後的說明與例子
- [x] 實測：一個 Node 專案與一個 monorepo（公開 repo，在暫存資料夾操作）；結果記入結果紀錄

## Comments

2026-12-25 實作完成：
- 執行量的門檻定為每次 push 20 個 job run，理由是免費帳號同時最多跑 20 個 job，其餘排隊。
- 根目錄一次跑全部子專案的指令（`turbo run lint`），在子專案有自己的 script 時拆成每個子專案一個 job。
- 需要另一個 job 的產物時用 `needs:` 加 artifact；產物便宜時改在同一個 job 裡建置，維持平行。create-t3-turbo 就是後者：turbo 在每個 job 裡先 build 相依套件。
- Node 只有 lockfile 才開快取，因為 `setup-node` 不接受只用 `package.json`。
- 實測記在 `benchmarks/create-ci-workflow/results.md` 第 8、9 節。create-t3-turbo 也順便驗證了 ticket 02 的「只有部分檢查」和 ticket 04 的 Renovate。需要 `needs:` 的情況還沒實測。
