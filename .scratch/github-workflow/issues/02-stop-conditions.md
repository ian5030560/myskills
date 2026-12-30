# 02: 停下的條件

**What to build:** skill 在不該產生 CI workflow 的專案上會停下並說明原因，在只有部署類 workflow 的專案上照常新增而不動原檔，並在回報中提醒缺少的檢查。

**Blocked by:** 01

**Status:** ready-for-agent

- [x] 專案已有在 pull request 上跑任何一項檢查的 workflow：停下，說明它涵蓋哪些檢查，不修改也不另建
- [x] 專案一項檢查都沒有：停下說明，不產生空的 CI workflow
- [x] 專案只有部署或其他不在 PR 上跑檢查的 workflow：照常新增 CI workflow，不動原檔
- [x] 專案只有部分檢查（例如有測試、沒有 lint）：只為現有的檢查建立 job，不替專案新增工具，並在回報提醒缺少哪些
- [x] 實測：一個沒有任何檢查的公開 repo、一個已有 CI workflow 的公開 repo，都在暫存資料夾操作；結果記入結果紀錄

## Comments

2026-12-24 實作完成：
- 使用者決定：只有「會在 pull request 上跑檢查」的 workflow 才讓 skill 停下（第一項與第三項的文字、spec 的「停下的條件」已照此修改）。照字面「任何會跑檢查的 workflow」時，大多數部署 workflow 都有 build，會讓第三項幾乎不會發生；只在推 tag 時跑測試的 release workflow 也會讓 skill 停下，PR 反而沒有檢查。PR 觸發包括 `pull_request`、`pull_request_target`、`merge_group`，以及沒有限定在預設分支或 tag 的 `push`。透過 `make test`、`npm test` 這類 task runner 執行的檢查、檢查類的 action，以及 reusable workflow 都算檢查；讀不到的外部 reusable workflow 當作有跑檢查。
- 不在 PR 上跑的 workflow 裡的檢查與安裝指令，可當作第 1 層依據。
- 只有非檢查 workflow，且 `ci.yml` 已被占用時，新檔改叫 `checks.yml`，並在設計表標出檔名。
- 其他 CI 系統的設定（`.gitlab-ci.yml` 等）不會讓 skill 停下，仍當作第 1 層依據。
- 實測了 Spoon-Knife（一項檢查都沒有）和 is-plain-obj（已有 CI workflow），兩者都正確停下，結果記在 `benchmarks/create-ci-workflow/results.md` 第 2、3 節。「只有部署類 workflow」和「只有部分檢查」兩項只寫進規則還沒實測，留到 ticket 08 一起驗證。
