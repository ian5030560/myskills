# write-paper-notes 延伸方向調查

調查日期：2026-12-19。只採用一手來源（規格、官方文件、API 官方說明、repo 內檔案）；每條事實後附來源。標「**判斷**」的是我自己的推論，標「**unconfirmed**」的是來源頁面沒有寫、或這次沒有核對到。格式比照 `.scratch/evaluate-paper/research/`。

## 現況（來源：repo 檔案）

- 流程：Extract（`extract_text.py`、`render_pages.py`）→ Write（AI 讀文字與頁面圖、裁圖、重建表格）→ 自檢 → 清理。只收 PDF，不做 OCR，表格不還原，圖由 AI 裁切（`write-paper-notes/SKILL.md`、`docs/adr/0001-pdf-only-ai-cropped-figures.md`）。
- `extract_text.py` 目前只用 `page.get_text("dict")`；`find_tables`、`get_links`、`get_toc`、OCR 都沒用到（grep `write-paper-notes/scripts/*.py`，只有第 56 行一處 `get_text(`）。
- frontmatter 只有 `name`、`description`、`metadata.version`，沒有 `license`、`compatibility`、`allowed-tools`（`write-paper-notes/SKILL.md`）。
- 筆記輸出沒有 frontmatter，標頭是 `# 題名` 加一行 `> Authors · Year · Venue`，且「只寫論文本身有的」（`SKILL.md` Skeleton、`style-guide.md` 規則 1）。
- 順帶發現（非延伸方向）：本機載入的 skill 清單把 write-paper-notes 描述成「Supports PDF and DOCX」，與 repo 現行 `SKILL.md`（只收 PDF）不一致，應是舊版安裝；重新 `make install` 即可（**判斷**）。

## 摘要

1. ~~**最值得做、風險最低**：讓 `extract_text.py` 用 PyMuPDF 內建的 `find_tables()` 附上表格的候選 Markdown，AI 再對照頁面圖校正。~~ **2026-12-20 實測後不做**：`find_tables()` 在多數真實三線表上回傳 0（見 7b）。表格改依 ADR 0005 處理，見方向 7 的 7e–7g。
2. **次之**：可選的 YAML frontmatter（title/authors/year/doi/tags），格式照 Obsidian 屬性規則；DOI 等欄位只取自論文本身，不違反「No fabrication」。
3. **有條件的**：用 Crossref / OpenAlex / arXiv 補書目與參考文獻。三者都有免金鑰通道，但會破壞 write-paper-notes「不連網」的定位，也與規則 1 衝突，需先決定邊界。
4. **成本高、回報不確定**：OCR（需另裝 Tesseract 或 RapidOCR）、多篇比較筆記、BibTeX/Zotero 匯出。
5. 規格層面（progressive disclosure、`compatibility`、`license`）幾乎已符合，只剩小補強。

---

## 方向 1：Agent Skills 規格尚未用到的功能

**來源說了什麼**

- 欄位只有 `name`、`description`、`license`、`compatibility`（≤500 字元，可寫「需要的系統套件、網路」）、`metadata`（字串對字串）、`allowed-tools`（空白分隔字串，標示 *Experimental*，各實作支援不一）。https://agentskills.io/specification
- 漸進揭露三層：metadata（約 100 tokens）、SKILL.md（建議 <5000 tokens、<500 行）、資源（scripts/references/assets 用到才載入）；檔案引用只能從 SKILL.md 算起一層。https://agentskills.io/specification
- 官方最佳實務：腳本比臨時生成的程式碼更可靠、省 token、結果一致；腳本應自己處理錯誤而非丟給 Claude；列出相依套件；有驗證迴圈（style guide 當檢查表正是文件列的模式）；至少三個評測情境、用 Haiku/Sonnet/Opus 都測。https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
- 同一頁也建議用 template pattern 規範輸出格式，嚴格要求時用「ALWAYS use this exact template」。同上。

**與現況的關係（判斷）**

- 已符合：腳本導向、自檢迴圈（`SKILL.md` 步驟 3）、`references/` 一層深。
- 可補：`compatibility`（現在相依只寫在 SKILL.md 正文的 `pip install PyMuPDF`）；`license`（repo 根目錄沒有 LICENSE，evaluate-paper 研究也提過，`.scratch/evaluate-paper/research/appraisal-tools-and-metrics-apis.md`）。
- `allowed-tools`：可預先核准 `Bash(python:*)` 之類，但官方標為實驗性，各 agent 行為不一；而且 CLAUDE.md 慣例是把權限規則留給使用者。不建議。
- 評測：最佳實務要求三個以上評測情境；現有 `benchmarks/olmocr/` 只評文字擷取，沒有評「筆記品質」，這是比功能更大的缺口。

**成本／風險**：`compatibility`/`license` 幾乎零成本；筆記品質評測（類似 `benchmarks/compare-models/rubric.md`）中等成本，但能支撐後面所有方向的取捨。

---

## 方向 2：PDF 擷取能力（PyMuPDF）

### 2a. 表格：`Page.find_tables()`

**來源**（https://pymupdf.readthedocs.io/en/latest/classes/page/tables.html）

- 回傳 `TableFinder`，其 `tables` 是 `Table` 清單；`Table.to_markdown(clean, fill_empty)` 輸出 Markdown（文件稱為給 LLM/RAG 用的精簡輸出，換行會變成 `<br>`），另有 `extract()`、`to_pandas()`、`bbox`、`header`。
- 預設 strategy `"lines"` 靠向量線條找格線；`"lines_strict"` 可減少底色造成的誤判；無框線表格要改用 `"text"`（由文字位置推欄列，另有 `min_words_vertical/horizontal`）；`clip` 可限制範圍；`add_lines/add_boxes` 補邊界。
- 表頭不是 finder 自己辨識的；`header.external` 表示表頭在偵測到的格子之外。
- `Table` 物件只在該 page 存在時有效，要馬上轉出資料。
- PyMuPDF4LLM（另一套 Markdown 轉換）文件頁只說明是「無 GPU 的版面分析、輸出 Markdown/JSON/TXT」，授權文件沒寫明授權種類、只指向 Artifex。https://pymupdf.readthedocs.io/en/latest/pymupdf4llm/ （表格、圖片、OCR 細節該頁**unconfirmed**）

**與設計的關係（判斷）**

- 現行規則是「AI 看頁面圖重建表格，文字層只用來核對數值」。`find_tables` 可新增一個輸出（例如 `tables.md`，每頁一段，附 bbox），AI 以它為草稿、頁面圖為準。ADR 0001 的決定（表格不裁圖、由 AI 重建為 Markdown）不變，只是減少 AI 逐格抄數字的錯誤與 token。
- 風險：論文表格常為三線表（無垂直線）→ 預設 `"lines"` 可能找不到或切錯，要用 `"text"` 策略，誤判率**要實測**；需要像 olmOCR 那套做法，拿幾篇真實論文比對（可借用 `benchmarks/olmocr` 的作法，但 olmOCR-Bench 本身沒有表格類別在現行評測範圍，見 `CLAUDE.md`）。
- 實作只增加一個腳本或一個旗標，stdout 仍只回報路徑；測試沿用「子行程跑 CLI + 程式生成的 PDF」。

### 2b. OCR

**來源**（https://pymupdf.readthedocs.io/en/latest/ocr/index.html）

- OCR 需要另外安裝引擎：Tesseract 或 RapidOCR；找不到時行為等同 `use_ocr=False`。語言以 Tesseract 語言碼用 `+` 連接；RapidOCR 不需語言包但首次使用會下載模型。頁面也建議不要用過高 DPI。文件對 Tesseract/opencv 是否都必需前後說法不一致。`get_textpage_ocr` 的參數與 `TESSDATA_PREFIX` 該頁**unconfirmed**。

**與設計的關係（判斷）**

- ADR 0001 已明確否決「整頁轉圖片再 OCR」（雙欄錯亂、公式損壞、每頁約 2.5 秒），並把無文字層頁面交給 AI 看頁面圖。OCR 會新增系統相依（README 目前寫 write-paper-notes 只需 `pip install PyMuPDF`）。
- 較合理的延伸只是「僅對無文字層頁面、且使用者已裝引擎時，嘗試 OCR 並標記為 OCR 產出」，但 AI 本來就能直接讀該頁圖，增益有限。**不建議列為優先**。

### 2c. 連結、目錄、圖片物件

- `Page.get_links()` 可取所有連結；`get_images`、`get_image_info`、`get_image_rects` 可取圖片物件與位置；`get_drawings` 取向量圖；https://pymupdf.readthedocs.io/en/latest/page.html （只有一行說明，細節頁面本次未讀，**unconfirmed**）。
- **判斷**：圖片物件抽取與 ADR 0001 的決定相反（已否決），不要走回頭路。`get_links` 可用來找出 `Table N`/`Fig. N`、參考文獻的內部連結，輔助定位頁面，但收益小。

---

## 方向 3：學術 metadata API（補書目、參考文獻、引用）

**來源說了什麼**

| API | 免金鑰／限制 | 可取得的資料 | 來源 |
|---|---|---|---|
| Crossref REST | 公開池可用；帶聯絡資訊（`mailto` 參數或 User-Agent）會進較穩定的 polite pool；限制以回應標頭 `X-Rate-Limit-*` 告知；`cursor=*` 深分頁 | `Work` schema 有 `reference` 陣列（含 `DOI`、`unstructured`、`key`）、`references-count`；有 `has-references` 過濾。是否有參考文獻視出版者送件而定——文件頁沒有說明可見度規則（**unconfirmed**） | https://github.com/CrossRef/rest-api-doc ；https://api.crossref.org/swagger-docs |
| OpenAlex | 無金鑰：每日預算 $0.10，10 req/s；免費金鑰：$1/日、30 req/s；超過回 429；2026-12-16 前後每日重置時間規則不同 | work 物件有 `referenced_works`、`related_works`、`cited_by_count`、`open_access`/`best_oa_location`、`abstract_inverted_index`、`ids`（含 doi/pmid/arxiv） | https://help.openalex.org/how-to-use-the-api/rate-limits-and-authentication ；https://help.openalex.org/api-entities/works/work-object |
| arXiv API | 建議連續呼叫間隔約 3 秒；單一查詢最多 30,000 筆；大量請改用 OAI-PMH | 題名、作者、摘要、分類、版本日期、DOI、期刊參照、PDF 連結；手冊未提參考文獻與 BibTeX。LaTeX 原始碼可由 AWS 批量取得 | https://info.arxiv.org/help/api/user-manual.html ；https://info.arxiv.org/help/bulk_data/index.html |
| Semantic Scholar | 多數端點免金鑰，但「所有未驗證使用者共用 1000 req/s」且可能節流；金鑰初始 1 req/s；使用須同意 API License Agreement | 論文、引用、作者、場域、SPECTER2 嵌入；`references`、`tldr`、BibTeX 欄位該頁**unconfirmed**（`/api-docs/graph` 頁面只抓到導覽） | https://www.semanticscholar.org/product/api |

**與設計的關係（判斷）**

- 規則 1「No fabrication：只寫論文含有的」與 `SKILL.md`「Metadata line 只放論文自述的內容」直接衝突：從外部 API 補上的引用數、參考文獻、TL;DR 都不是論文自己的內容。要採用就必須另開一區（例如 frontmatter 裡的 `doi`/`openalex_id`），並在風格指南寫明「外部資料不進正文」。
- 網路依賴：README 目前寫 write-paper-notes `Network: No`，evaluate-paper 才連網。evaluate-paper 已有 `fetch_metrics.py`（只用標準庫、免金鑰，見 `CLAUDE.md` 與 ADR 0003）；重複做一份 metadata 查詢是重工。**判斷**：書目補全比較適合由兩個 skill 之間的建議順序處理（README 已建議先 evaluate 再 notes），而不是讓 write-paper-notes 自己連網。
- 最小可行版：只從 PDF 第一頁抽 DOI（`extract_text.py` 已有文字）寫進 frontmatter，不連網。
- 資料新鮮度：OpenAlex 的額度規則在調查當天仍在調整（頁面記載 2026-12-16 變更），不應把數字寫死進 skill。

**成本／風險**：連網版中；法務面 Semantic Scholar 需同意授權條款，與 repo「keyless」原則（ADR 0003）不合，不建議。

---

## 方向 4：輸出格式延伸

### 4a. Obsidian / Zotero 友善 frontmatter

- Obsidian 屬性以檔首 `---` 之間的 YAML 儲存；型別有 Text、List、Number、Checkbox、Date（`YYYY-MM-DD`）、Date & time、Tags；預設屬性 `tags`、`aliases`、`cssclasses` 為清單；舊的單數名稱 `tag`/`alias`/`cssclass` 在 1.9 版移除。內部連結需加引號。https://obsidian.md/help/properties
- Zotero Web API v3：非公開資料庫需 API key；匯出支援 `format=bibtex`（匯出格式必須帶 `limit`，上限 100）；超過速率回 429/`Retry-After`，並應遵守 `Backoff` 標頭，並行建議約 4。寫入細節在另一頁，本次未讀（**unconfirmed**）。https://www.zotero.org/support/dev/web_api/v3/basics
- **判斷**：Zotero 整合需要使用者金鑰，違反 repo 的「skill 不要求金鑰」立場，不建議。Obsidian 方式只是文字格式，不需金鑰。
- **建議做法**：在 notes.md 頂端加選填 YAML（`title`、`authors`、`year`、`venue`、`doi`、`tags`），欄位值只取論文本身；`tags` 由 AI 依內容產生則屬於「推論」，應事先在風格指南規定（建議不放或標明）。需要修改 `style-guide.md`（新增規則）、SKILL.md Skeleton，以及 `tests/test_skill_files.py` 不受影響（只測結構）。

### 4b. BibTeX

- 來源中只有 Zotero 與（未驗證的）Semantic Scholar 提到 BibTeX；Crossref 的 repo 文件頁沒提內容協商（**unconfirmed**）；arXiv 手冊沒提。**判斷**：BibTeX 若由 AI 從論文首頁自行組，欄位易錯；有 DOI 才能可靠查證，所以屬於方向 3 的附帶項，非獨立方向。

### 4c. 公式（LaTeX）

- 現況：風格指南規則 7 要求數學用 LaTeX；文字擷取是純文字層，公式在文字層通常已損壞，ADR 0001 也把「公式損壞」列為否決 OCR 的理由之一。實際上公式靠 AI 看頁面圖轉寫。
- 我這次**沒有找到一手來源**可說 PyMuPDF 對公式有專門支援（`recipes-text` 頁面沒有提到數學，https://pymupdf.readthedocs.io/en/latest/recipes-text.html）。
- **判斷**：可行的低成本延伸是在 `render_pages.py` 增加「只渲染指定頁、較高 dpi」選項，讓 AI 看公式頁更清楚；或用 `crop_figure.py` 的同一套機制裁出公式區讓 AI 轉寫（只當中間材料、不放進筆記）。需要實測，不是文件能保證的。
- 另一條路：arXiv 提供 LaTeX 原始碼（上述 bulk data 頁），但那要求使用者提供 arXiv ID、與「只收 PDF」衝突，不建議。

### 4d. 多篇綜合／比較筆記

- 一手來源只有最佳實務文件把「研究綜整流程」當作純文字 skill 的範例（讀全部來源、找主題、交叉核對、建立結構化摘要、驗證引用，附 checklist）。https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
- **判斷**：自然的作法是新增第三個 skill（例如 `compare-paper-notes`），輸入是多份已產生的 `notes.md`，輸出一張比較表與差異摘要，而不是塞進 write-paper-notes（CLAUDE.md 說兩個 skill 各自獨立）。風格指南規則 10（Related Work 比較表）已有表格慣例可沿用。風險：跨篇比較易違反「No fabrication」，需要每個格子標出處（哪份筆記的哪一節）。

---

## 方向 5：現有設計的限制與一手來源怎麼說

| 限制 | 一手來源怎麼說 | 判斷 |
|---|---|---|
| 只收 PDF | ADR 0001：DOCX 無排版引擎，免費渲染依賴 Word/LibreOffice，結果因環境而異（`docs/adr/0001-pdf-only-ai-cropped-figures.md`） | 決定仍成立，不建議重開 |
| 表格由 AI 重建 | PyMuPDF 有內建 `find_tables`，可輸出 Markdown（見方向 2a） | `find_tables` 實測多半偵測不到（7b），不採用；改為依表格選 Markdown、HTML 或裁切圖（ADR 0005，見 7f） |
| 不做 OCR | PyMuPDF OCR 需另裝 Tesseract/RapidOCR（見 2b） | 保持現狀；掃描版仍走頁面圖 |
| 雙欄與公式 | 文字層順序已由腳本處理；公式無一手來源說有支援（見 4c） | 以頁面圖輔助為主 |
| 較弱模型裁圖易框太小 | ADR 0001 後果段（實測 Haiku 4.5） | 最佳實務也要求用 Haiku/Sonnet/Opus 全測；可把 `benchmarks/compare-models` 的作法延伸到 notes |
| 無筆記品質評測 | 最佳實務：先建評測、至少三個情境（見方向 1） | **缺口**，其他方向的前提 |

---

## 方向 6：直接使用論文內嵌的連結（2026-12-19 實測）

這一節是**實測**，不是文件整理：用 PyMuPDF 1.27.2.3 對 `test-papers/` 的 7 篇 PDF 跑原型。所有數字來自當次輸出；原型腳本在暫存目錄，**沒有存進 repo**，也沒有測試。

### 6a. PyMuPDF 能取得的元素

| 元素 | API | 實測結果 |
|---|---|---|
| 外部連結 | `Page.get_links()`，`kind == LINK_URI`（2），欄位 `uri`、`from`（矩形） | 7 篇中 5 篇有；`cs.pdf` 與掃描版 `proto/scan-cs.pdf` 為 0 |
| 內部跳轉 | `kind == LINK_NAMED`（4）／`LINK_GOTO`（1），`nameddest` 可用 `doc.resolve_names()` 解成頁碼與座標 | `survey.pdf` 2924 筆全部可解；`survey2.pdf` 580 筆全部可解；`rct2.pdf` 141 筆只解出 132 筆 |
| 書籤 | `doc.get_toc()` | `survey` 38、`survey2` 50、`benchmark` 47 筆；`cs`、`rct`、`rct2` 為 0 |
| 文件詮釋資料 | `doc.metadata` | 完整度不一；`survey2` 為空，`rct` 只有出版社資訊 |
| XMP | `doc.get_xml_metadata()` | `cs.pdf`、`rct2.pdf` 內有論文自己的 DOI，其餘 4 篇沒有 |
| 註解、內嵌檔案 | `Page.annots()`、`doc.embfile_count()` | 6 篇皆為 0，沒有用 |

來源：https://pymupdf.readthedocs.io/en/latest/page.html 只有一行說明；欄位與行為以本機實測為準，**未逐項對照官方文件**（unconfirmed）。

### 6b. 連結覆蓋率（外部連結數／其中帶 DOI 的）

`survey` 36／9、`survey2` 4／0、`benchmark` 40／1、`rct` 66／35、`rct2` 146／53、`cs` 0／0。連結註解與文字層各有取不到的東西：`rct2.pdf` 的 104 筆唯一連結中只有 58 筆在文字層看得到；`benchmark.pdf` 是 16／32。`benchmark.pdf` 的連結多是 arXiv、ACL Anthology、OpenReview 網址，不是 DOI。

雜訊要濾掉：ORCID（網址大寫 `HTTPS://ORCID.ORG/…`）、授權條款、Crossmark、補充檔案連結。`api.semanticscholar.org/CorpusID:…` 屬於參考文獻連結，要保留。

### 6c. 參考文獻條目與連結配對原型

做法：
1. 起點：書籤中的 References 標題，沒有就找文字中的 References 標題（取最後一個）。
2. 終點：起點之後的下一個一級書籤，沒有就找以 Appendix 開頭的頁。沒有這個邊界時，`benchmark.pdf` 的 appendix 會被當成參考文獻（切出 1002 筆）。
3. 條目切分：逐行（`get_text("dict")`），頁面分左右欄；該頁編號開頭（`[n]` 或 `n.`）的行超過 15% 時用編號判斷，否則用縮排判斷（行首 x 座標貼近欄的左邊界即為新條目）。
4. 配對：連結矩形的中心點落在哪一筆條目的行框內，就配給該條目。
5. 檢查：連結裡的 DOI（在 `&`、`?` 處截斷以去掉追蹤參數）是否也印在該條目文字裡。

結果：

| 論文 | 參考文獻頁 | 條目數 | 連結配對 | DOI 一致 | 備註 |
|---|---|---|---|---|---|
| `survey.pdf` | 49–51 | 72（編號最大 71） | 23／23 | 10／10 | 區塊法只切出 12 筆，逐行才對 |
| `benchmark.pdf` | 9–11 | 40 | 6／6，2 筆條目有連結 | 無 DOI 連結 | 以「年份加句點」標記粗估約 44 筆，差 4 筆，未逐筆核對 |
| `rct.pdf` | 11–13 | 36（編號 1–36 全對） | 45／50 | 34／34 | 去掉 `utm_` 參數後從 28／34 升到 34／34 |
| `rct2.pdf` | 15–18 | 50（編號 1–50 全對） | 94／105 | 38／38 | 38 筆條目有兩個連結，是 DOI 加 PubMed，不是配錯；落空的多為補充檔案 |
| `survey2.pdf` | 28–39 | 174（編號 1–174 全對） | 0 | — | 參考文獻沒有嵌入連結 |
| `cs.pdf` | — | — | 0 | — | 沒有連結，未跑 |

### 6d. 判斷與限制

- **相容性（判斷）**：連結來自論文本身，不連網，不違反規則 1 與 README 的 `Network: No`。
- **有效範圍**：有編號或縮排規律、且出版社嵌了連結的論文（JAMA、PLOS、ACM）效果好；沒嵌連結的（`cs`、`survey2`）只能靠文字層比對 DOI 與網址。
- **未驗證**：7 篇樣本很小；DOI 一致率只是間接指標，沒有人工逐筆核對；`benchmark.pdf` 的條目數只是粗估；邊界判斷只測過書籤與 Appendix 兩種；參考文獻在文末無標題、或附錄沒有書籤的版型沒測。
- **URL 折行**：`extract_text.py` 的行尾連字號重接規則可能誤傷 URL，若要從文字層抽 URL，需要獨立規則（判斷，未實測）。
- **掃描版**：沒有文字層也沒有連結，只能走頁面圖。

### 6e. 擴大驗證（13 篇其他論文，唯讀；原型未修改）

用同一支原型再跑 13 篇學術論文（唯讀；個人文件如履歷與證明沒有納入）。結論：**原型在 test-papers 上的好結果不能推廣，目前撐不住。**

| 狀況 | 論文 | 現象 |
|---|---|---|
| 大致正確 | `2409.05001v1`、`SpecGen` | 條目數與最大編號相符（54／54、79／79）；連結數很少或為 0 |
| 結束邊界失敗 | 210 頁學位論文（`Formal_Specification_Driven_Development`） | 只有書籤的一級標題，找不到結束點，把第 87–210 頁全當參考文獻，切出 1821 筆 |
| 起點失敗 | `fcomp-7-1655469`（雙欄） | 標題在右欄，起點的 y 座標過濾把左欄的正文（結論）算進條目，條目數 213 偏高；該篇連結的 DOI 一致 37／48 |
| 假編號 | `Test_Intention_Guided…` | 條目序列出現 `256`，是行首數字誤判為編號 |
| 漏條目 | `MUT_…`（45 筆但編號到 61）、`MFBLS`（38 筆但編號到 41） | 部分條目被併入前一筆 |
| 條目被併 | MDPI（`mathematics-11-04439`、`jmmp-09-00062`、`electronics-14-04093`） | 抽查到同一筆條目配到兩個不同 DOI，是兩篇文獻被併成一筆；MDPI 條目不印 DOI（只有 `[CrossRef]` 連結），所以「DOI 是否印在條目」的檢查在此不適用（0／42、0／48 不代表配錯） |
| 找不到標題 | 中文論文（`參考文獻`）、`bmj.j4008.full` | 原型的標題規則只認英文 `References` 等 |
| 參考文獻只剩 2 筆 | `LLMTestCraft…` | 起點在最後一頁，只切出 2 筆 |
| 沒有連結 | IEEE／ACM 的 4 篇 | 參考文獻沒有嵌入連結，只能靠文字層 |

**判斷**：要變可用，至少需要：欄位感知的起點（只排除同一欄標題以上的內容）、不依賴書籤的結束判斷（例如到最後一頁或遇到 Appendix）、編號必須遞增才算新條目、多語標題、MDPI 一類版型的配對檢查改用別的指標（例如條目內作者與連結的 Crossref 元資料比對，但這需要連網，與離線立場衝突）。否則建議只當「有連結時的輔助抽取」，並對無把握的論文直接略過，不要硬配。

### 6f. 修正後重測（第三版原型，同樣 19 篇；仍在暫存區，未進 repo）

修了六處：（1）起點改成欄位感知，書籤給的是頁，再到該頁找標題的欄與 y；（2）結束改看內容：該頁含年份的行低於 8%，或開頭是 Appendix／Acknowledg 等就停；（3）編號必須遞增（下一個編號只能是上一個加 1 到 3），不再把 `256.` 這種行首數字當條目；（4）是否為編號式改用「遞增編號鏈長度 ≥ 8」判斷；（5）編號單獨成一行（MDPI）也算，且行排序容許 4pt 內的 y 差；（6）標題加入中文與羅馬數字編號。

| 論文 | 第二版 | 第三版 |
|---|---|---|
| `Test_Intention…` | 46 筆，出現 `256` | 45 筆，編號 1–45 |
| `MUT_…` | 45 筆，編號到 61 | 61 筆，編號到 61 |
| `MFBLS` | 38 筆，編號到 41 | 41 筆，編號到 41 |
| `jmmp`（MDPI） | 66 筆，編號到 60 | 61 筆，編號到 61 |
| `electronics`（MDPI） | 29 筆，編號到 25 | 25 筆，編號到 25 |
| `mathematics`（MDPI） | 61 筆，3 筆條目含 2 個不同 DOI | 52 筆，編號到 52，條目含 2 個不同 DOI 為 0 |
| 學位論文 | 第 87–210 頁、1821 筆 | 第 87–92 頁、48 筆（**未核對是否正確**） |
| `fcomp`（雙欄） | 213 筆，混入結論段 | 186 筆，結論段已排除；但仍標為 `FLUSH?`，見下 |
| `LLMTestCraft` | 2 筆 | 10 筆，編號到 9（多 1 筆為頁首殘段） |

原本正確的 6 篇沒有退步：`survey` 71／71、`survey2` 174／174、`rct` 36／36、`rct2` 50／50、`2409.05001` 54／54、`SpecGen` 79／79；DOI 一致率不變（`survey` 10／10、`rct` 34／34、`rct2` 38／38）。

**仍然失敗或未解的**
- `fcomp`（Frontiers）：參考文獻靠左對齊、沒有縮排，且同一行可含上一筆結尾與下一筆開頭，行級切分不可能切對；平均每筆只有 1.6 行，原型以「無編號且平均行數 < 1.8」標成 `FLUSH?` 並應略過。這是**版型本身**的限制。
- `醫療服務型機器人…`（中文）與 `bmj.j4008.full`：全文沒有任何含 `參考`、`文獻` 或 `reference` 的短區塊，不是標題規則的問題，可能是文字層缺字或標題為圖片，**原因未查明**。
- 學位論文的 48 筆未核對；書籤沒有 References 一級標題時結束點仍靠內容判斷，成效只在這 1 篇驗證。
- MDPI 的 DOI 一致率仍是 0／43、0／51 這類數字，因為條目不印 DOI（只有 `[CrossRef]`）；配對是否正確現在只能靠「同一條目不再含兩個不同 DOI」這個間接指標。
- 參考文獻分欄僅假設兩欄、分界在頁寬 48%；單欄寬版面或三欄沒有測。

**結論（判斷）**：對「有遞增編號」的版型（IEEE、ACM、MDPI、JAMA、PLOS，共 14 篇）條目數與最大編號都吻合（`LLMTestCraft` 多 1 筆殘段）；「無編號的作者年份」只有 `benchmark`（ACL）與 `rct2` 這類有縮排的能切，Frontiers 這類靠左排成一片的要略過。連結配對的**正確率**仍沒有人工逐筆核對的基準。

---

## 方向 7：表格以圖片處理（2026-12-20 實測）

起因：使用者發現有些論文的表格是以圖片嵌入。現行規則是「表格一律由 AI 看頁面圖重建成 Markdown，不裁圖」（`write-paper-notes/SKILL.md` 第 47 行；ADR 0001 只決定不還原表格，**沒有記載「不裁圖」的理由**，下面的理由屬推論）。以下是實測，工具為 PyMuPDF 1.27.2.3 與 repo 現有的 `crop_figure.py`；測試檔與腳本都在暫存目錄，沒有進 repo。

### 7a. 圖片型表格有多常見

判斷規則（粗略）：表格標題（`Table N` 或 `TABLE 羅馬數字`）附近（約 6% 頁高內）有寬度超過 25% 頁寬的圖片，且圖片範圍內文字層少於 15 個字。

- `test-papers/` 與 Downloads 的論文：沒有找到真正的圖片型表格；簡單的「附近有大圖」規則會誤判（例如 `jmmp` 的設備照片是圖，不是表）。
- `G:\我的雲端硬碟\研究所參考論文\軟體工程研究`（2 篇）：0 篇。
- `…\筆記\我的筆記`（45 篇）：規則掃出約 10 篇候選。**更正**：其中 9 篇共 13 張候選表格經子 agent 逐頁看頁面圖確認，**13 張全是誤判**（緊鄰表格標題的大圖都是有 Fig. 編號的圖，表格本身是可選取的文字；與出版社、版面無關，Elsevier、IEEE、AIP、arXiv 都有）。這份回報是 agent 自述「看過頁面圖」，我沒有重看。
- 因此**已確認的真正圖片型表格只有 `Utilizing_Dynamic_Context_…` 一篇**（我親自看過第 8 頁 Table 4；該篇十幾張表被規則標為圖片，只有 Table 1、4、5 做過比對／看圖）。45 篇中 1 篇，約 2%，不是先前寫的約 22%。
- **規則的缺陷**：「緊鄰表格標題、圖片內無文字層」抓不到差別，因為任何圖本身都沒有文字層。要區分，至少要求「該圖附近沒有自己的 Fig. 編號與說明，且是 Table 標題緊接上方或下方的那張」（agent 判斷：13 張候選在這條件下都會被排除；我沒有實作驗證）。
- PyMuPDF 看不到純向量繪製的表格，這次沒遇到。

### 7b. `find_tables()` 的表現

- 圖片型表格：`Utilizing_Dynamic_Context_…` 第 2、8 頁都是 0（沒有文字層與向量線條，必然偵測不到）。
- 文字型三線表也常失敗：`cs.pdf` 3 張表全是 0；`survey2.pdf` 4 張中 3 張是 0；`jmmp` Table 1 是 0；IEEE TSE 論文（`An_Empirical_Evaluation_…`）4 張全是 0（分組表頭、三線表）。`benchmark.pdf`、`rct2.pdf` 有偵測到，但**偵測到的欄列是否正確沒有核對**。
- 只試了預設策略，沒試 `"text"` 策略。

### 7c. `crop_figure.py` 用於表格（4 篇、共 9 次裁切，逐張看圖 5 張）

| 表格 | 類型 | 結果 |
|---|---|---|
| `cs.pdf` Table 1 | 文字型三線表，圖說在下方 | 完整；圖說被剝掉 |
| `jmmp` Table 1 | 文字型三線表，圖說在上方 | **少裁**：最後兩列（Control variables、Evaluation variables）被當成內文剝掉 |
| TSE `An_Empirical_…` Table I | 文字型，羅馬數字圖說 | 完整；圖說保留（腳本的圖說規則只認 `Table` 加阿拉伯數字） |
| TSE Table IV（25 列、13 欄，含粗體最佳值） | 文字型 | **多裁**：表格完整，但下方的程式碼與右欄一段正文也被裁入 |
| TSE Table II、III | 文字型 | 有裁出邊界，**沒有看圖** |
| `Utilizing_Dynamic_Context_…` Table 4 | **圖片型** | 完整（**看過圖**）；表題被剝掉，圖內說明句保留；25 列大表，`Total` 列與 `250.3±2.1` 都在。原圖解析度 1298×756，上限在原圖 |
| 同篇 Table 1、5 | **圖片型** | 最終框與圖片範圍吻合（y 差約 0.003），**沒有看圖** |

- **圖片型表格裁切看起來可靠**（3 張邊界吻合，其中只有 1 張看過圖）；**文字型表格不穩**（2 張完整、1 張少裁、1 張多裁，另 2 張未看）。樣本很小。
- 少裁的原因是**推論**：多行長句的儲存格被「剝除內文」規則當成段落；多裁的原因**未查**。

### 7d. 判斷與影響

- **圖片型表格直接裁圖放進筆記**：AI 讀不到文字層、也無法用文字層核對數值，裁圖保真、省 token；與規則 6（比較數據用 Markdown 並加粗最佳值）衝突的部分，要在風格指南明說「圖片表格不適用」。
- **文字型表格維持 Markdown 重建**：自動剝除不可靠，若改用圖片需要 AI 自己確認四邊，或為表格加一個不剝除內文的模式。
- **大表是圖片的另一個理由**（判斷）：像 TSE Table IV（25×13）用 Markdown 重建耗力且易抄錯，可列為「AI 判斷 Markdown 做不好」時的例外。
- **頻率更正後的影響（判斷）**：圖片型表格在這批樣本裡很少見（約 2%），規則整體改寫的收益比先前估計小很多；較便宜的替代是只在 SKILL.md 加一句「若表格是圖片（頁面圖上無法選取、文字層沒有它的數字），可裁圖放入」，不動腳本與 ADR 以外的東西。
- **要改的東西**：`SKILL.md` 第 47 行的「Never crop」、ADR 0001（新增一條決定與理由）、風格指南規則 6 的適用範圍、`crop_figure.py`（圖說規則加羅馬數字；表格模式）、`tests/write_paper_notes/` 的裁切測試。
- **另一個發現**：使用者的 `我的筆記` 中有舊版產生的筆記（資料夾內是 `notes.md` 與 `images/`，圖檔名如 `…_0008_01.jpeg`），是 ADR 0001 之前「自動抽圖」的做法，可能就是表格以圖片出現的來源。
- **後續**：7d 的判斷已被 7f 的定案取代。理由是後來發現 Markdown 表示不了合併儲存格，這比圖片型表格常見得多。

### 7e. HTML 表格在各環境的顯示（2026-12-21）

起因：Markdown 管線表格表示不了跨欄、跨列的合併儲存格，而分組表頭在論文裡很常見（TSE、rct2、benchmark 都有）。

| 環境 | `colspan`／`rowspan` | inline `style` 底色 | 來源 |
|---|---|---|---|
| Obsidian 1.15.1 | 閱讀模式與即時預覽都正確，格內 `<b>` 也正常 | 使用者回報可顯示；我沒有親自驗證，深色主題的對比沒測 | 我在一個暫用 vault（`obsidian-test`）實測；`style` 為使用者實測 |
| GitHub | 清理白名單有這兩個屬性 | 未查 | 白名單函式庫的原始碼，不是 GitHub 正式環境的設定 |
| GitLab、VS Code 預覽 | 沒查到明確證據 | 沒查到 | — |

### 7f. 定案的規則（2026-12-22～24，ADR 0005，PR ian5030560/myskills#2）

經過 grilling 訪談定案，寫進 `write-paper-notes/SKILL.md`、風格指南規則 6、ADR 0005、`GLOSSARY.md`（合併儲存格表格、圖片型表格）。

| 情況 | 呈現 |
|---|---|
| 沒有合併儲存格，顏色也沒有意義 | Markdown 表格 |
| 有任何合併儲存格（表頭、整列分組標籤、左欄縱向合併、表格內容區），或顏色有意義 | HTML `<table>`，用 `colspan`／`rowspan`，不攤平 |
| 無法以文字寫出：圖片型表格、儲存格內有真正的圖形或旋轉文字、約 15 欄以上、巢狀表格 | 用 `crop_figure.py` 裁切，跨頁時每頁一張；要檢查四邊 |

- **合併或空白：** 內容跨過旁邊多個欄或列才算合併。線索是一條橫線或一個框涵蓋多欄、其他列有直線但這列缺、文字置中跨多欄。被格線隔開的空白格不算合併。拿不準時當作合併。
- **顏色：** 拿掉會少資訊才算有意義。
  - 只標最佳和次佳：改成最佳粗體、次佳斜體，表下說明。可以從圖說、內文、同篇其他表格的說明，或從數值本身判斷。
  - 只重複格子裡已有的數值：直接拿掉。
  - 有意義的顏色：在 HTML 裡保留。底色用 `style`，背景色和文字色一起指定；文字顏色用 `<span style="color:…">`；表下說明每個顏色的意思。
- **不是裁圖理由：** 表格旋轉（把頁面圖轉正來讀）、列數多（原本的「約 20 列」條件已刪）。
- **被否決的做法：** 全部裁圖；只用 Markdown；先攤平表頭、表格內容區合併才用 HTML（這是第一版，留作 HTML 在別處壞掉時的備案）；有意義的顏色一律裁圖；有顏色就用 HTML 保留；`find_tables()` 草稿；只對圖片型表格破例；按列數裁圖。
- **沒有改的：** 腳本（`crop_figure.py` 照原樣裁表格）、pytest。驗證靠人工拿真實論文比對。

### 7g. 照定案規則產出並比對（2026-12-23～24）

每張表都照規則產出，再和頁面圖逐格比對。暫存產出不在 repo 裡。

| 表格 | 判斷 | 結果 |
|---|---|---|
| TSE Table II、IV | 表頭合併 → HTML | 在 Obsidian 正確顯示，抽查的列和頁面圖一致 |
| rct2 Table 1（跨兩頁） | 表頭合併 → HTML，視為一張 | 表頭只出現一次；分組標籤列是空白格加格線，不算合併 |
| benchmark Table 1（14 欄） | 表頭合併，勾叉的顏色有意義 → HTML + `span` | 10 列 × 11 個勾叉逐格一致；藍色 ✗ 依圖說代表「只有文字模態」 |
| benchmark Table 4 | 顏色只標最佳和次佳 → Markdown，粗體與斜體 | 12 組標記和原表的橘底、藍底一致；本表圖說沒說明顏色，同篇 Table 3 的圖說有說明 |
| benchmark Table 3（約 16 欄、約 40 列） | 旋轉文字、表頭有 logo 圖 → 裁切圖 | 一次就裁好，四邊完整 |
| survey Table 4、11、12、19 | 灰底只重複 Num 欄 → Markdown | 數值和論文 ID 一致，連論文本身重複列出的 ID 也照原樣保留；紫色連結色也拿掉 |

- **文字層會讀錯，所以一律從頁面圖重建：**
  - benchmark 的藍色 ✗，在文字層是 ✓ 和 ✗ 兩個字疊在一起。
  - rct2 的 `≥30`，文字層只有一個控制字元（`\x15`），看不到 `≥`。
- **驗證後補上的規則：** 顏色的四處補充（最佳和次佳不觸發 HTML、說明來源可以放寬、文字顏色、只重複數值的顏色），都是這輪看到 benchmark 和 survey 之後才補的。
- **還沒驗證：**
  - 表格內容區的合併儲存格：沒找到實例。
  - 「約 15 欄」：沒有依據。
  - 深色主題下的顏色對比：沒測。
  - 沒有格線、只靠空白對齊的表格：沒遇到。
  - GitLab、VS Code 能不能顯示：沒查到。

---

## 優先順序

| # | 方向 | 工作量 | 風險 | 與設計相容 | 理由 |
|---|---|---|---|---|---|
| 1 | `find_tables()` 候選表格——**實測後不做** | 小–中 | 高（三線表多半回傳 0，見 7b） | 相容 | 實測偵測不到大多數真實表格；表格改依 ADR 0005（7f） |
| 2 | 筆記品質評測（3+ 情境、跨模型） | 中 | 低 | 相容 | 官方最佳實務要求；是 1、3、4 的驗收基礎 |
| 3 | 選填 YAML frontmatter（Obsidian 友善，值只取自論文） | 小 | 低（需改 style guide 規則 1/標頭） | 相容 | 無網路、無金鑰、有一手格式規則 |
| 3b | 論文內嵌連結與參考文獻配對（方向 6）——**評估後不做** | 中 | 高（配對正確率未人工核對；Frontiers、BMJ 版型失敗） | 相容，但筆記骨架不收參考文獻（`SKILL.md` 對照表：References → Not included） | 沒有使用者需求；連結本來就在原文 PDF；筆記內出現連結會被預設為正確。除非有「Related Work 引用文獻附連結」的明確需求，且範圍只限筆記內被引用的少數幾篇，才重開（實測見 6e、6f） |
| 3c | 表格依合併、顏色與能否以文字寫出，選 Markdown、HTML 或裁切圖（方向 7）——**已做，PR ian5030560/myskills#2 尚未合併** | 中（只改 SKILL.md、風格指南規則 6、ADR 0005、GLOSSARY、CLAUDE.md；腳本不動） | 中（HTML 在 Obsidian 以外的環境證據少；表格內容區合併、15 欄門檻未驗證） | 新增 ADR 0005，ADR 0001 加一行指向它 | 起因從圖片型表格（約 2%）轉為合併儲存格，後者常見；實測見 7e–7g |
| 4 | `compatibility`、`license` 欄位補齊 | 極小 | 無 | 相容 | 規格已定義；順便補 LICENSE |
| 5 | 公式頁高 dpi 或公式裁切輔助 | 小–中 | 中（要實測） | 相容 | 風格指南規則 7 已要求 LaTeX，實際品質取決於 AI 看圖 |
| 6 | 多篇比較 skill | 中–大 | 中（出處追溯） | 獨立 skill，不動現有設計 | 價值高但是新產品範圍 |
| 7 | 連網補書目／參考文獻 | 中 | 高（破壞離線與規則 1，與 evaluate-paper 重複） | 衝突 | 除非先決定邊界，否則不做 |
| 8 | OCR、Zotero 整合、DOCX、`allowed-tools` | — | — | 與 ADR 0001／ADR 0003 立場相悖或實驗性 | 不建議 |

## 待決問題

1. ~~表格草稿該放哪裡？~~ 不做 `find_tables()` 草稿，這題不用回答了（見 7b、7f）。
2. frontmatter 的 `tags` 是否允許 AI 產生？這與規則 1 的界線在哪裡？
3. write-paper-notes 是否永遠保持離線？若是，書目補全就交給 evaluate-paper；若否，需修訂 README 的 Network 欄與 ADR。
4. ~~`find_tables` 的準確度基準怎麼建？~~ 不採用 `find_tables`。改成另一個問題：表格規則要不要有固定的人工驗證集（例如 7g 那幾張表），讓之後改規則時可以重跑？
5. 公式的評測方式？（olmOCR-Bench 範圍只含 `multi_column` 與 `long_tiny_text`，見 `CLAUDE.md`。）
6. 以下本次沒讀到、需要時再核對：PyMuPDF `get_textpage_ocr` 參數、Crossref 參考文獻可見度規則、Semantic Scholar `/graph` 端點細節與授權條款、Zotero 寫入 API。
