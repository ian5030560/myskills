# 09: 文件與四種專案的完整實測

**What to build:** 所有功能完成後，repo 文件反映新的 skill，並在四種專案上各跑一輪完整流程，確認整個 skill 合乎 spec。

**Blocked by:** 02, 03, 04, 05, 06, 07, 08

**Status:** ready-for-agent

- [ ] `CLAUDE.md` 更新：repo 概覽改為三個 skill、新增 `create-ci-workflow` 的架構段落與 `benchmarks/create-ci-workflow/` 的說明
- [ ] README 加上這個 skill 的安裝方式與簡介
- [ ] CI 詞彙表依最終實作更新用語，`GLOSSARY-MAP.md` 正確指向
- [ ] 四種專案各跑一輪完整流程：myskills、一個 Node 專案、一個 monorepo、一個沒有任何檢查的專案；評分表每項都有記錄，寫入結果紀錄
- [ ] 評分表中的 ✘ 都已修正，或在結果紀錄說明為何保留
- [ ] `tests/test_skill_files.py` 全綠
- [ ] myskills 的產出若合格，另外提交作為本 repo 的 CI（提交前依 CLAUDE.md 先確認提交安排）
