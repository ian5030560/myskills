# 02: 停下的條件

**What to build:** skill 在不該產生 CI workflow 的專案上會停下並說明原因，在只有部署類 workflow 的專案上照常新增而不動原檔，並在回報中提醒缺少的檢查。

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] 專案已有會跑任何一項檢查的 workflow：停下，說明它涵蓋哪些檢查，不修改也不另建
- [ ] 專案一項檢查都沒有：停下說明，不產生空的 CI workflow
- [ ] 專案只有部署或其他非檢查 workflow：照常新增 CI workflow，不動原檔
- [ ] 專案只有部分檢查（例如有測試、沒有 lint）：只為現有的檢查建立 job，不替專案新增工具，並在回報提醒缺少哪些
- [ ] 實測：一個沒有任何檢查的公開 repo、一個已有 CI workflow 的公開 repo，都在暫存資料夾操作；結果記入結果紀錄
