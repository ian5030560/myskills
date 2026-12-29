# 未驗證來源追蹤核對

調查日期：2026-12-26。本文件追蹤四份研究筆記中「未驗證／限制」章節裡，較有機會取得公開一手來源的項目：
- [class-and-function-design.md](class-and-function-design.md)
- [object-vs-function-and-splitting.md](object-vs-function-and-splitting.md)
- [dependencies-testing-naming.md](dependencies-testing-naming.md)
- [types-and-domain-modeling.md](types-and-domain-modeling.md)

本文件撰寫當下**未修改**上述四份檔案與 `design-rules*.md`（其中新驗證的項目已於 2026-12-26 後續依使用者要求回寫至 `class-and-function-design.md`、`object-vs-function-and-splitting.md` 與 `types-and-domain-modeling.md`）。只採用一手來源（作者本人網站／repo、官方文件與規格書、出版社正式試閱或頁面）；遇到 paywall、login wall、Cloudflare 機器人驗證或權限逾時一律停下並如實記錄，不繞過。引文一律很短，其餘都是改寫。

---

## 0. 結論摘要

| # | 項目 | 狀態 | 主要發現 |
|---|---|---|---|
| 1 | Parnas (1972) `[P]` | 被阻擋 | ACM Digital Library 回傳 HTTP 403 與 Cloudflare 機器人驗證（`Cf-Mitigated: challenge`），未繞過；亦未找到作者或所屬大學正式公開的全文副本 |
| 2 | Robert C. Martin (2000) `[DPDP]` | 仍未驗證 | 在 `cleancoder.com`、`blog.cleancoder.com`、`github.com/unclebob`、`butunclebob.com` 未找到 2000 年原文；無法以一手正式副本確認 SRP 是否缺席 |
| 3 | *Effective Java* Item 18 / 19 | 部分驗證 | 已透過 Joshua Bloch **官方 GitHub repo** 核對 `InstrumentedHashSet`、`ForwardingSet`、`InstrumentedSet`（Item 18）與 `Super`／`Sub`（Item 19）原始碼與頁碼註解；書中「同套件內繼承安全、跨套件危險」等文字細節仍未驗證 |
| 4 | Kent Beck 四條簡單設計規則 | 仍未驗證 | 未在 Beck 公開網站或 Substack 免費內容中找到他本人原文；目前仍僅能透過 Fowler 的整理 `[BDR]` 間接得知 *XP Explained* 第 1 版 pp. 57、109 的說法 |
| 5 | Rob Pike "Don't design with interfaces, discover them" | 仍未驗證 | 在 `go.dev`、`golang.org`、`github.com/golang`、`golang-nuts` 與 Pike 個人部落格皆未找到一手出處，搜尋結果全為二手轉述 |
| 6a | JLS SE 21 §14.11 / §15.28（switch 窮舉規則） | 已驗證 | 已直接下載 Oracle 官方 JLS SE 21 規格書，核對 §14.11.1.1、§14.11.2、§14.11.3、§15.28.1，補足 `types-and-domain-modeling.md` 僅引用 JEP 的限制 |
| 6b | Manning *DI Principles, Practices, and Patterns* 第 1 章試讀 | 仍未驗證 | 官方書頁舊網址回傳 404；搜尋確認第 1 章 §1.3 主題為 Stable vs. Volatile Dependencies，但未取得官方免費全文試讀 |
| 6c | InformIT *Refactoring* 第 1 版第 3 章試閱 PDF | 仍未驗證 | 本輪下載該 PDF 的權限提示逾時，未重試亦未以其他工具繞過；另注意 Rule of Three 位於第 2 章而非第 3 章 |
| 6d | Kevlin Henney 談命名（與 Belshee 續查） | 仍未驗證 | 未找到 Henney 本人公開文字文章，僅見演講影片與二手摘要；Belshee 維持既有狀態（第 1、5、7 篇已由 Wayback 驗證） |
| 6e | Jack Diederich "Stop Writing Classes" (PyCon US 2012) | 部分驗證 | 已直接讀取 PyVideo 官方頁面，核對活動、日期、YouTube 網址與官方摘要；頁面**無逐字稿**，演講中具體範例與規則仍未驗證 |

---

## 1. Parnas (1972) `[P]`

- **狀態**：被阻擋（正式發布版無法自動讀取）／仍未驗證。
- **目標**：D. L. Parnas, "On the Criteria To Be Used in Decomposing Systems into Modules," *Communications of the ACM* 15(12), Dec. 1972, pp. 1053–1058, DOI `10.1145/361598.361623`。
- **核對結果**：
  - 直接請求 ACM Digital Library `https://dl.acm.org/doi/10.1145/361598.361623`，回傳 **HTTP 403 Forbidden**，標頭包含 `Server: cloudflare` 與 `Cf-Mitigated: challenge`（Cloudflare 機器人驗證）。依規則停止，不嘗試繞過。
  - 搜尋 McMaster University、University of Maryland、University of Limerick 等大學網域，僅看到書目引用或教授經歷頁面，以及 TU/e 課程網站的既有副本（非作者本人或出版社發布），未找到作者正式授權公開的全文 PDF。
- **結論**：`class-and-function-design.md` §2、§3 中依賴 `[P]` 的主張仍維持「未驗證」狀態；若需解除，須由使用者以瀏覽器開啟 ACM DL（或透過機構存取權限）手動核對。

---

## 2. Robert C. Martin (2000) `[DPDP]`

- **狀態**：仍未驗證。
- **目標**：確認 Martin 本人網站或 GitHub 是否發布或重印 2000 年論文 *Design Principles and Design Patterns*，尤其是確認 SRP 在 2000 年版本中是否缺席。
- **核對結果**：
  - 搜尋 `cleancoder.com`、`blog.cleancoder.com`、`github.com/unclebob`、`butunclebob.com`，未找到該篇 2000 年論文的作者自架原文或正式重新發布版。
  - 搜尋摘要中反而有多個**二手網站**錯誤聲稱 2000 年論文包含 SRP；這些不是一手來源，不採信。
  - Martin 本人 2014 年部落格文章 [SRP]（`class-and-function-design.md` 已引用）將 SRP 追溯至 Parnas (1972)、Dijkstra (1974) 與 Constantine／DeMarco／Page-Jones 的耦合與凝聚研究，但未提供 2000 年論文原文或目錄。
- **結論**：無法以正式發布的一手副本確認「SRP 不在 2000 年論文裡」；`[DPDP]` 仍維持「未驗證」。

---

## 3. *Effective Java* Item 18 / 19

- **狀態**：部分驗證（官方範例程式碼已驗證；書中文字細節仍未驗證）。
- **新驗證的一手來源**：Joshua Bloch **本人維護的官方 GitHub repository** [EJ-GH]（`https://github.com/jbloch/effective-java-3e-source-code`，README 註明 `# Effective Java, Third Edition` 並附 Pearson 官方書封）。
- **Item 18（Favor composition over inheritance）**：
  - `src/effectivejava/chapter4/item18/InstrumentedHashSet.java` [EJ-18-IHS]：
    - 頂端註解：`// Broken - Inappropriate use of inheritance! (Page 87)`。
    - 繼承 `HashSet<E>`，同時覆寫 `add(E e)` 與 `addAll(Collection<? extends E> c)` 並遞增 `addCount`、`main` 中呼叫 `s.addAll(List.of("Snap", "Crackle", "Pop"))`。
  - `src/effectivejava/chapter4/item18/ForwardingSet.java` [EJ-18-FS]：
    - 頂端註解：`// Reusable forwarding class (Page 90)`。
    - 實作 `Set<E>`，內部持有 `private final Set<E> s;`，將所有 `Set` 方法轉呼叫給 `s`。
  - `src/effectivejava/chapter4/item18/InstrumentedSet.java` [EJ-18-IS]：
    - 頂端註解：`// Wrapper class - uses composition in place of inheritance  (Page 90)`。
    - 繼承 `ForwardingSet<E>`，建構子收 `Set<E> s` 並呼叫 `super(s)`，僅覆寫 `add` 與 `addAll` 計數。
- **Item 19（Design and document for inheritance or else prohibit it）**：
  - `src/effectivejava/chapter4/item19/Super.java` [EJ-19-SUP]：
    - 頂端註解：`// Class whose constructor invokes an overridable method. NEVER DO THIS! (Page 95)`。
    - 建構子直接呼叫可被覆寫的 `overrideMe()`。
  - `src/effectivejava/chapter4/item19/Sub.java` [EJ-19-SUB]：
    - 頂端註解：`// Demonstration of what can go wrong when you override a method  called from constructor (Page 96)`。
    - 以 `private final Instant instant;` 在子類別建構子賦值，展示父類別建構子呼叫 `overrideMe()` 時尚未初始化的問題。
- **仍未驗證的部分**：
  - 搜尋 `informit.com`、`oracle.com/technical-resources`、`blogs.oracle.com`，仍無經出版社授權的 Item 18/19 文字節錄。
  - 書中關於「同套件內繼承安全、跨套件繼承具體類別危險」等散文敘述無法單靠 GitHub 範例程式碼證實，仍屬未驗證。

---

## 4. Kent Beck 的四條簡單設計規則

- **狀態**：仍未驗證（未取得 Beck 本人公開原文）。
- **核對結果**：
  - 搜尋 `kentbeck.com`、`newsletter.kentbeck.com`、`tidyfirst.substack.com`、`martinfowler.com`，未找到 Kent Beck 本人公開且免費可讀的原文版本。
  - 目前網路上最接近原典的公開整理仍是 Martin Fowler 的 `BeckDesignRules` [BDR]（`class-and-function-design.md` 已引用），其中轉述 *Extreme Programming Explained* 第 1 版 pp. 57 與 109 的兩版措辭（p. 57："Runs all the tests / Has no duplicated logic / States every intention important to the programmer / Has the fewest possible classes and methods"；p. 109："Passes the tests / Reveals intention / No duplication / Fewest elements"）。
- **結論**：未能直接核對 Beck 原書或公開文章；維持依賴 Fowler 的整理 `[BDR]`。

---

## 5. Rob Pike — "Don't design with interfaces, discover them"

- **狀態**：仍未驗證（找不到 Pike 本人一手出處）。
- **核對結果**：
  - 搜尋 `go.dev`、`golang.org`、`github.com/golang`、`groups.google.com/g/golang-nuts`、`commandcenter.blogspot.com` 以及出處關鍵字查詢。
  - **沒有**在官方 Go 部落格、`go.dev` 演講稿、Go GitHub issue、`golang-nuts` 討論串或 Pike 個人部落格找到這句話。
  - 搜尋結果全部來自二手部落格、教學網站（如 Medium、Dev.to、*100 Go Mistakes* 等），皆將這句話歸給 Pike 卻未附一手來源連結。
- **結論**：維持 `object-vs-function-and-splitting.md` §6 的判斷——不能將這句原話歸給 Rob Pike，正文中繼續不使用它。

---

## 6. 其他公開一手來源快速核對

### 6.1 Java Language Specification (JLS SE 21) — 已驗證

- **來源**：Oracle 官方發布的 *The Java Language Specification, Java SE 21 Edition* 第 14 章與第 15 章 [JLS21-14][JLS21-15]（HTTP 200 OK，直接下載檢查原文）。
- **核對重點**（補足 `types-and-domain-modeling.md` §1.4、§6 僅對照 JEP 441/440 而未對照 JLS 的限制）：
  - **§14.11.1.1 *Exhaustive Switch Blocks***：`switch` 表達式或 `switch` 陳述式的區塊在下列情況之一對選擇器運算式 `e` 窮舉：
    1. 有 `default` 標籤；
    2. 有 `case null, default` 標籤；
    3. 所有非守衛（unguarded）`case` 標籤中的常數與 pattern 集合 `P` 非空且覆蓋（covers）`e` 的型別 `T`。
    - 覆蓋規則涵蓋：`enum` 常數全部出現；`abstract sealed` 類別／介面的所有直接 permitted 子型別（泛型參數化後不可能為 `T` 子型別者可排除）；`record` pattern 各分量覆蓋對應分量型別；以及集合改寫與化簡規則（rewrites / reduces）。
  - **§14.11.2 *The Switch Block of a switch Statement***：定義 **enhanced switch statement**（選擇器型別非基本／包裝整數、`char`、`String`、`enum`，或含 `case` pattern／`null` 字面量），並明定若為 enhanced switch statement 則**必須窮舉**；為相容性，舊式非 enhanced switch statement 不強制窮舉。
  - **§15.28.1 *The Switch Block of a switch Expression***：明定 `switch` 表達式若非窮舉則為編譯期錯誤（"It is a compile-time error if a switch expression is not exhaustive (§14.11.1.1)."）。
  - **§14.11.3 *Execution of a switch Statement***：執行期若沒有任何 `switch` 標籤適用且選擇器值非 `null`，若是 enhanced switch statement，會丟出 `MatchException` 並以異常結束。

### 6.2 Manning *Dependency Injection Principles, Practices, and Patterns*（第 1 章）— 仍未驗證

- 直接請求 `https://www.manning.com/books/dependency-injection-principles-practices-and-patterns` 回傳 **HTTP 404**（`Manning | Page not found`）。
- 搜尋結果顯示第 1 章標題為 "The basics of Dependency Injection: What, why, and how"，§1.3 為 "What to inject and what not to inject (Stable Dependencies vs. Volatile Dependencies)"，但本輪未取得官方免費全文試讀（liveBook／PDF）。

### 6.3 InformIT *Refactoring* 第 1 版第 3 章試閱 PDF — 仍未驗證

- 目標：`https://www.informit.com/content/images/9780201485677/samplepages/9780201485677.pdf`。
- 本輪請求下載該檔案時，權限提示等待逾時，依規則未重試、亦未改用其他方式繞過。
- 備註：*Refactoring* 第 2 版第 3 章摘錄 `[SM]` 在 `object-vs-function-and-splitting.md` 已核對完畢；而 Rule of Three 位於第 2 章（Principles in Refactoring），不在第 3 章試閱內。

### 6.4 Kevlin Henney 與 Arlo Belshee（命名）— 仍未驗證

- **Kevlin Henney**：搜尋 `curbralan.com`、`kevlinhenney.com`、`accu.org`，未找到 Henney 本人公開且免費可讀的命名文字文章；`"Giving Code a Good Name"` 相關結果為 YouTube 演講影片與第三方摘要，*97 Things* 則位於 O'Reilly 付費平台。
- **Arlo Belshee**：維持 `dependencies-testing-naming.md` §5 既有狀態（已透過 Wayback Machine 核對系列首頁與第 1、5、7 篇；第 2、3、4、6、8 篇仍未讀全文）。

### 6.5 Jack Diederich "Stop Writing Classes" (PyCon US 2012) — 部分驗證

- **來源**：PyVideo 官方歸檔頁面 [PYVID]（`https://pyvideo.org/pycon-us-2012/stop-writing-classes.html`，直接下載讀取）。
- **已驗證資訊**：
  - 講者：Jack Diederich；活動：PyCon US 2012；日期：2012-03-09；語言：English。
  - 影片連結：`https://www.youtube.com/watch?v=o9pEzgHorH0`。
  - 官方摘要："Classes are great but they are also overused. This talk will describe examples of class overuse taken from real world code and refactor the unnecessary classes, exceptions, and modules out of them."
- **仍未驗證**：PyVideo 頁面**不包含逐字稿**，因此演講內的具體重構範例與口頭規則（例如「只有兩個方法且其中一個是 `__init__`」的精確措辭）仍需觀看影片或取得官方字幕才能核對。

---

## 來源

- [EJ-GH] J. Bloch, *effective-java-3e-source-code* 官方 GitHub repository：https://github.com/jbloch/effective-java-3e-source-code
- [EJ-18-IHS] 同上，`InstrumentedHashSet.java`（標註 Page 87）：https://github.com/jbloch/effective-java-3e-source-code/blob/master/src/effectivejava/chapter4/item18/InstrumentedHashSet.java
- [EJ-18-FS] 同上，`ForwardingSet.java`（標註 Page 90）：https://github.com/jbloch/effective-java-3e-source-code/blob/master/src/effectivejava/chapter4/item18/ForwardingSet.java
- [EJ-18-IS] 同上，`InstrumentedSet.java`（標註 Page 90）：https://github.com/jbloch/effective-java-3e-source-code/blob/master/src/effectivejava/chapter4/item18/InstrumentedSet.java
- [EJ-19-SUP] 同上，`Super.java`（標註 Page 95）：https://github.com/jbloch/effective-java-3e-source-code/blob/master/src/effectivejava/chapter4/item19/Super.java
- [EJ-19-SUB] 同上，`Sub.java`（標註 Page 96）：https://github.com/jbloch/effective-java-3e-source-code/blob/master/src/effectivejava/chapter4/item19/Sub.java
- [JLS21-14] Oracle, *The Java Language Specification, Java SE 21 Edition*, Chapter 14（§14.11.1.1、§14.11.2、§14.11.3）：https://docs.oracle.com/javase/specs/jls/se21/html/jls-14.html
- [JLS21-15] Oracle, *The Java Language Specification, Java SE 21 Edition*, Chapter 15（§15.28.1）：https://docs.oracle.com/javase/specs/jls/se21/html/jls-15.html
- [PYVID] PyVideo.org, "Stop Writing Classes"（Jack Diederich, PyCon US 2012）：https://pyvideo.org/pycon-us-2012/stop-writing-classes.html
- [BDR]（沿用 `class-and-function-design.md`）M. Fowler, "BeckDesignRules"：https://martinfowler.com/bliki/BeckDesignRules.html
- [SRP]（沿用 `class-and-function-design.md`）R. C. Martin, "The Single Responsibility Principle," The Clean Code Blog, 2014-05-08：https://blog.cleancoder.com/uncle-bob/2014/05/08/SingleReponsibilityPrinciple.html
- [P]（被阻擋／未驗證）ACM Digital Library, DOI `10.1145/361598.361623`：https://dl.acm.org/doi/10.1145/361598.361623
