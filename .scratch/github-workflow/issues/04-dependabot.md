# 04: `dependabot.yml`

**What to build:** skill 在詢問那一輪問使用者要不要新增 `dependabot.yml`（預設要），讓 action 有自動升級的 PR；並正確處理已有設定檔或使用 Renovate 的專案。

**Blocked by:** 03

**Status:** ready-for-agent

- [ ] 附一份內容固定的 `dependabot.yml` 資產：只管 GitHub Actions、每週檢查、新版發佈滿 7 天才升級、所有 action 的升級合併成一個 PR；`tests/test_skill_files.py` 仍全綠
- [ ] 沒有 `dependabot.yml` 時，在詢問那一輪問要不要新增，建議答案是「要」
- [ ] 已有 `dependabot.yml` 但缺 GitHub Actions 段落時，問要不要只補上那段，不動其他設定
- [ ] 專案用 Renovate 時不問、不建立
- [ ] 設計表列出是否處理 `dependabot.yml`
- [ ] 使用者拒絕時，回報提醒 action 不會自動更新
- [ ] 實測：新增與拒絕兩種情況各一次；結果記入結果紀錄
