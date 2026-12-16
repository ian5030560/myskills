# 04: 端到端驗證：一篇 CS 論文與一篇 survey

**What to build:** 用 v2 skill 對兩篇真實論文各跑一次完整流程，確認產出的筆記符合設計。測試論文已放在專案根目錄的 `test-papers/`（已 gitignore）：`cs.pdf` 是雙欄 CS 論文，`survey.pdf` 是 systematic review。

**Blocked by:** 02

**Status:** superseded (closed)

- [ ] 兩篇都以 `test-papers/` 底下的路徑（例如 `test-papers/output/`）作為 `--output-dir`，產出物不進 git
- [ ] 對話語言為中文，兩份筆記都是繁中，術語第一次出現時寫成「譯名（English）」
- [ ] 骨架正確：介紹與結論的固定子章節、相關研究、方法、結果；沒有內容的區塊或子章節整個省略
- [ ] Abstract 沒有寫進筆記
- [ ] 相關研究附比較表，每一格都能在論文中找到出處
- [ ] 沒有捏造內容（例如論文沒有 pseudocode 或超參數表，筆記就不出現）
- [ ] 只放跟內容有關的圖，圖放在對應的子章節
- [ ] survey 的分類法與比較分別落在方法與結果
- [ ] 發現的問題記在本檔的 `## Comments`；需要修改規則時回頭修正 02 的產出
- [ ] 本檔、Comments 與其他 repo 文件都不寫出測試論文的標題、作者或來源，只用 `cs.pdf` / `survey.pdf` 指稱

## Comments

### 2026-11-11 — 第一次端到端執行

兩份筆記都產出在 `test-papers/output/{cs,survey}/notes.md`（gitignored）。

**驗收結果**

| 項目 | cs.pdf | survey.pdf |
|:---|:---|:---|
| 繁中、術語「譯名（English）」 | 部分符合（見發現 2） | 部分符合（見發現 2） |
| 骨架與固定子章節、空區塊省略 | ✅ 論文沒有限制與未來方向，兩個子章節已省略 | ✅ |
| Abstract 未寫入 | ✅ | ✅ |
| 相關研究比較表每格有出處 | ✅ | ✅ 有一格因論文未說明而留空 |
| 沒有捏造 | ✅ 研究問題由問題陳述改寫（規則 9） | ✅ 研究問題直接採用論文明列的 RQ1–5 |
| 只放與內容有關的圖 | ⚠️ 見發現 1 | ✅ 從 102 張中挑出 5 張 |
| survey 的分類法與比較落在方法與結果 | — | ✅ |

**發現：規則與骨架（屬於 02 的範圍，需要決定是否修改）**

1. **規則 6「每欄最佳值加粗」有歧義**：表格裡有參考列（例如 Human Agent 的分數高於所有方法），也有不代表好壞的欄位（平均幀數、論文數）。建議改成「只在表現類欄位、方法列之間加粗最佳值；人類或 oracle 等參考列不算」。
2. **規則 2 對專有名詞不實際**：論文自創的元件名稱（例如論文提出的 snapshot 類型、記憶檢索機制）自然寫法是保留英文、括號附中文，而不是「譯名（English）」。建議加上例外：論文自創的方法或元件名稱保留英文原名，可以括號附中文。
3. **章節對應表缺了 survey 常見的章節**：
   - Research Methodology（SLR 流程）→ 目前靠「其他」落到方法，建議明列。
   - Threats to Validity → 落到限制合理，建議明列。
   - Discussion 混合了分析與研究藍圖（roadmap）：表上寫 Discussion → 結果，但建議性的內容其實是未來方向。建議：Discussion 裡的建議或藍圖 → 未來方向。
4. **長論文沒有指引**：survey.pdf 的擷取結果有 215 KB，大約 3,900 行。完整讀完會吃掉大部分 context，這次只能挑讀各 RQ 的 Key Takeaways、Findings、Discussion 和 Conclusion。SKILL.md 可以補一條：長論文先讀章節結構與摘要框，再挑讀各章。
5. **出處資訊互相矛盾**：survey.pdf 的 ACM 範本留著 2018 的佔位年份，arXiv 標註是 2025。這次採用 arXiv 的資訊。屬於小問題，可以不處理。

**發現：擷取程式（不在本 spec 範圍，建議另開 ticket）**

6. 點陣圖被切成碎片：cs.pdf 的 Figure 1–3 各被切成約 4 塊，Figure 4 的折線圖被切成 24 塊。依規則 4，能放進筆記的只剩幾張片段圖。
7. 假圖片：cs.pdf 每一頁都輸出一張 `*_v01.png`，內容只是頁碼和下載浮水印；survey.pdf 大約有 70 張全黑的遮罩圖。
8. 標題偵測失效：兩篇都只偵測到 1 個 `#`，章節以「- Introduction」這種條列形式出現，章節編號也不見了。
9. 表格被攤平成連續文字（cs.pdf 的 Table 1 和 Table 3）；survey.pdf 有些段落的閱讀順序前後顛倒。

### 2026-11-11 — 規則修正

- 發現 1 → 已修改規則 6：只在有好壞之分的欄位加粗最佳值；沒有好壞之分的欄位或表格不加粗。
- 發現 2 → 已修改規則 2：論文自創的名稱（方法、元件、基準）保留英文，不附中文。
- 發現 3 → 已加入對應表：Research Methodology → 方法、Threats to Validity → 限制（不加註）。
- 參考列（human/oracle）不排除，照規則 6 處理。
- 發現 4、5 本次未處理；發現 6–9 屬擷取程式，留待另開 spec。

### 關閉（superseded）

這張 ticket 驗證的是舊流程（`extract.py`）。2026-11-11 的驗收表已記錄當時的結果，發現的問題交給 `pdf-extraction-redesign` 處理；新流程已在 `.scratch/pdf-extraction-redesign/issues/05-manual-e2e-on-test-papers.md` 用 `cs.pdf` 與 `survey.pdf` 重新跑過一次。上面未勾選的項目不再另外核對。
