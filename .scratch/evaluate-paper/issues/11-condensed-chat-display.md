# 11: 對話改顯示精簡版，完整報告只在 appraisal.md

**What to build:** 目前步驟 6 把完整報告寫進 `appraisal.md`，步驟 7 又在對話中顯示全文，同一份內容輸出兩次。改成對話只顯示精簡版，完整報告只在檔案裡。規格見 `.scratch/evaluate-paper/spec.md` 的 Implementation Decisions「報告格式與儲存」。

**Blocked by:** none

**Status:** done

- [x] `SKILL.md` 步驟 7：對話依序顯示結論（用途標記與理由）、一行「仍需確認 N 項，見報告檔」（沒有項目時明寫沒有）、文章身分卡、最後一行（檔案路徑與是否存到 `<output-dir>/<pdf-stem>/appraisal.md`；一開始就要求存檔時改給存檔位置）
- [x] 撤稿檢查失敗、不完整或未執行時，對話另外直接寫出（已撤稿的情況已由理由第一句涵蓋）
- [x] 第一關就停的短報告套用同一規則
- [x] 使用者要求時，在對話顯示全文
- [x] `references/report-format.md` 第 14 條配合調整：路徑與存檔詢問寫在對話文字裡
- [x] `appraisal.md` 的內容與版面不變
- [x] `benchmarks/compare-models/run.sh` 的提示詞拿掉「把報告全文顯示出來」
- [x] `README.md`、`CLAUDE.md` 的描述同步更新
- [x] `tests/test_skill_files.py` 與 `tests/compare_models/` 通過
- [x] 實跑一篇，確認對話只有精簡版、`appraisal.md` 仍是完整報告，結果記在本 ticket 的 Comments

## Comments

- GitHub：https://github.com/ian5030560/myskills/issues/3
- 不刪 `appraisal.md`：自我檢查只需改錯的段落，存檔是直接複製而不是重新產生，`check.py` 也靠它檢查規則。
- 取捨：「仍需確認」的內容不在對話裡，使用者可能沒開檔就引用結果；保留項數提示行來降低這個風險。

## 實跑結果（2026-12-26，haiku，`cs.pdf`）

- 六次實跑，`check.py` 只有一次失敗（第二輪第 2 份的規則 9：報告寫 `not obtained` 而不是「未取得」）。
- 第一版步驟 7 沒生效（對話仍列出全部「仍需確認」並多出指標段落）；收緊後對話改為項數行與身分卡，但有一次把項數行寫進 `appraisal.md`，再補「精簡版只用於回覆」。最後一次實跑的檔案版面正確。
- 未完全達成：haiku 在身分卡之後仍會多寫幾行（題名候選的選法、引用數、撤稿結果），有時在項數行後摘要幾項。`run.sh` 的提示詞要求「在報告中說明候選怎麼選」，可能是原因之一（推論，未驗證）。
- 沒有用 sonnet 或 opus 跑。

### 第二次收緊（同日）

- 步驟 7 補「回覆從第 1 塊開始、到第 5 塊結束，中間不加行」；`run.sh` 改要求在 `appraisal.md` 裡說明候選怎麼選。
- haiku 再跑三次（累計九次）：`check.py` 三次全過。兩次在身分卡與最後一行之間沒有多出內容，但身分卡裡多了「題名查詢」欄；一次仍在身分卡後多一段（檢核表、JIF 與 CiteScore）。
- 用途標記兩次「比較」、一次「背景」；步驟 5 本次沒有改。

### sonnet 驗證（同日）

- sonnet 跑兩次，`check.py` 全過，用途標記都是「比較」，約 0.66 美元。
- 兩次對話都是結論、項數行、身分卡、路徑與存檔詢問，沒有貼清單、檢核表、指標或內容判斷；`appraisal.md` 版面完整。
- 剩下的多餘內容各一句：一次在最後一行之後說明為何沒做題名查詢（回應 `run.sh` 提示詞的要求），一次在開頭說「報告已寫好」。以此認定驗收通過；haiku 的偏差見上。

