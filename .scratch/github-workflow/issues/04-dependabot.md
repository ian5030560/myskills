# 04: `dependabot.yml`

**What to build:** skill 在詢問那一輪問使用者要不要新增 `dependabot.yml`（預設要），讓 action 有自動升級的 PR；並正確處理已有設定檔或使用 Renovate 的專案。

**Blocked by:** 03

**Status:** ready-for-agent

- [x] 附一份內容固定的 `dependabot.yml` 資產：只管 GitHub Actions、每週檢查、新版發佈滿 7 天才升級、所有 action 的升級合併成一個 PR；`tests/test_skill_files.py` 仍全綠
- [x] 沒有 `dependabot.yml` 時，在詢問那一輪問要不要新增，建議答案是「要」
- [x] 已有 `dependabot.yml` 但缺 GitHub Actions 段落時，問要不要只補上那段，不動其他設定（只寫進規則，還沒實測）
- [x] 專案用 Renovate 時不問、不建立（只寫進規則，還沒實測）
- [x] 設計表列出是否處理 `dependabot.yml`
- [x] 使用者拒絕時，回報提醒 action 不會自動更新
- [x] 實測：新增與拒絕兩種情況各一次；結果記入結果紀錄

## Comments

2026-12-25 實作完成：
- `dependabot.yml` 的寫法（`cooldown.default-days`、`groups` 加 `patterns: ["*"]`）和 Renovate 設定檔的 14 個位置，都照 GitHub 與 Renovate 的官方文件。文件寫明 cooldown 支援 GitHub Actions；`groups` 沒有寫明是否適用 GitHub Actions，也沒有限制，要等第一次在 GitHub 上執行才能確認。
- 已有 GitHub Actions 段落的 `dependabot.yml` 不問、不改，在設計表註明。
- `references/design-rules.md` 不能直接寫資產的路徑（結構測試要求引用只有一層深），所以改稱「`SKILL.md` 指定的 Dependabot 資產」。
- 實測記在 `benchmarks/create-ci-workflow/results.md` 第 6、7 節。「只補段落」和「Renovate」兩種情況只寫進了規則，還沒實測。
- 給 ticket 07：專案原本的 workflow 用 commit hash（例如 itsdangerous 用 `gha-update`）時，新 workflow 用標籤會和原本的風格不一致。
- 給 ticket 05：預設的最新 Python（3.15）可能還沒有依賴套件的 wheel（例如 PyMuPDF）。
