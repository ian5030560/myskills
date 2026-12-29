# 建構子注入＋Composition Root 的複雜度代價，與 Service Locator 的比較

調查日期：2026-12-26。研究問題（延伸自 [dependencies-testing-naming.md](dependencies-testing-naming.md) §1.2、§1.3、§1.6）：
1. 顯式建構子注入（Constructor Injection）＋ Composition Root（Mark Seemann 的做法）是否真的會增加實作複雜度（例如組裝樣板、建構子過度注入、跨層依賴傳遞）？
2. 一手權威來源（Mark Seemann、Martin Fowler、Miško Hevery / Google、Robert C. Martin、Alistair Cockburn、Go / Rust / Python 官方生態）如何評估 **Constructor Injection vs. Service Locator**，以及 **Pure DI（手動組裝）vs. DI 容器**？什麼時候 Service Locator 可以接受，什麼時候有害？

本文件延續 [dependencies-testing-naming.md](dependencies-testing-naming.md) 的格式與來源代號，已寫過的基本定義只連回去不重複：
- Composition Root [MS-CR]、易變依賴（Volatile Dependencies）[MS-VD]、建構子保持單純 [MS-ICS]、Dependency Rejection [MS-DR][MS-DR0] 與 Functional Core, Imperative Shell [FCIS]。
- Fowler 2004 的三種 DI 形式與 2015 年立場簡述 [FW-DI][FW-RMD]；Cockburn 的六角形架構 [HEX]；Google SWE 書的接縫與測試替身 [SWE-TD]。

本文件只採用作者本人、官方文件或出版社發布的一手來源；標示「未驗證」的內容沒有讀到這類來源。

---

## 0. 結論摘要

- **會不會增加複雜度？會，但要分清「哪一種複雜度」與「是不是誤用造成」**：
  - **真的會增加的複雜度**：組裝點（Composition Root）在物件圖變深時確實會出現顯著的**手動組裝樣板（wiring boilerplate）**，且強型別手動組裝（Pure DI）在修改底層建構子時會觸發組裝處的連動修改；Fowler 也指出控制反轉本身讓程式執行路徑較不直接、除錯成本上升 [FW-DI][MS-WDC][GO-WIRE]。
  - **多半是誤用或設計訊號，而非建構子注入本身的缺陷**：
    1. **「每一層都要一路傳遞底層依賴（reference passing）」**：Hevery 指出這是對 DI 的經典誤解——中間層只應接收自己的直接協作者，不應替下層轉傳底層依賴；真正負責把整棵物件圖接起來的是進入點／工廠／容器 [MH-REF]。
    2. **「建構子參數爆炸（Constructor Over-Injection）」**：Seemann 與 Hevery 都把這視為**單一職責原則（SRP）違規的早期警報**，不是建構子注入的缺點；解法是抽成 **Facade / Aggregate Service**，或把決策邏輯抽成不需要依賴的純函式 [MS-AGG][MH-CI][MS-DR]。
    3. **「把穩定依賴或值物件也拿去注入」**：注入只留給易變依賴／跨架構邊界的服務（Injectables），值物件與穩定協作者直接 `new`（Newables）[MS-VD][MH-WHEN][SWE-TD]。
- **Constructor Injection vs. Service Locator 的權威立場光譜**：
  - **嚴格反對派（Seemann、Hevery、Go / Rust 慣例）**：Service Locator 是反模式——它**隱藏依賴**、違反靜態型別語言的封裝（不透過 API 宣告前置條件）、把缺依賴錯誤從編譯期推遲到執行期，並在測試時迫使你建構整個「草堆（haystack）」才能讓被測物掏出那根針 [MS-SL][MS-SLE][MH-LOD]。Go 官方 `context` 文件明文禁止用 `context.Value` 傳遞可選參數／依賴，Rust Axum 官方文件亦以編譯期檢查的 `State` 取代執行期才報 500 的 `Extension` [GO-CTX][RS-AXUM]。
  - **務實／情境派（Fowler、Cockburn）**：兩者都達成了「設定與使用分離」 [FW-DI][AC-CR]。Fowler 2004 認為在**單一應用程式**中 Service Locator 行為較直接、略佔優勢，只有元件要跨多個應用程式重用時 DI 才明顯勝出；2015 年他承認 locator 會讓元件依賴 locator 本身，但仍不宣布唯一贏家，並指出實務上兩者常混用——**用 locator 取得入口的第一個服務，其餘由 DI 注入** [FW-DI][FW-RMD]。
- **Pure DI（手動組裝）vs. DI 容器／程式碼產生**：
  - Seemann、Hevery、Go 團隊與 Robert C. Martin 都有共同警告：**不要為了用 DI 而引入重型執行期容器**。小型／中等專案優先用 **Pure DI（手動建構子串接）**，保留編譯期型別安全、生命週期透明、零魔術；只有在物件圖龐大、生命週期複雜（如 per-request 釋放）或跨大團隊需要一致慣例時，才引入**慣例優於設定（Convention over Configuration）的 DI 容器**或**編譯期程式碼產生器（如 Go Wire）**，且容器參考必須嚴格限制在 Composition Root 內 [MS-PDI][MS-WDC][MH-WHEN][UB-DII][GO-WIRE]。

---

## 1. 顯式建構子注入＋Composition Root 的真實複雜度成本

把「顯式建構子注入＋Composition Root」拆開檢視，哪些是真實成本、哪些是誤用造成的假性複雜度：

### 1.1 真實成本（一手來源明確承認）

| 成本項目 | 具體表現 | 來源 |
|---|---|---|
| **組裝樣板（Wiring Boilerplate）** | 物件圖深層巢狀時，Composition Root 裡會出現冗長的手動 `new A(new B(new C(...)))`；Go 官方部落格也指出，大型系統在 `main()` 裡依序手動初始化大量相依元件既繁瑣又對初始化順序敏感 | [MS-PDI][MS-WDC][GO-WIRE] |
| **重構時的組裝點連動修改** | 使用 Pure DI 時，底層建構子新增／移除傳遞依賴，必須手動更新 Composition Root 裡的呼叫（好處是編譯器立刻抓到；代價是樣板更新成本） | [MS-WDC][GO-WIRE] |
| **控制反轉的追蹤與除錯成本** | Fowler 提醒 IoC 本身有代價：程式行為的組裝被拉到外部，讀碼與除錯時較不直覺；使用前應證明它值得 | [FW-DI] |
| **執行期 DI 容器的魔術與學習曲線** | 若為了省樣板而引入執行期反射容器，卻又逐一手工 `Register<A, B>()`，Seemann 指出這會落入「兩頭皆輸」：既失去編譯期安全，又維持高維護成本與執行期設定錯誤；Martin 也警告重型 DI 框架容易滲入領域邏輯、掩蓋物件建立路徑 | [MS-WDC][UB-DII] |
| **動態語言中的邊際效益較低** | Google *Software Engineering at Google* 指出，在 Python、JavaScript 等動態語言中，測試可以直接 monkey-patch 或動態覆寫函式／方法，嚴格建構子注入的必要性低於靜態型別語言（但仍有助於邊界清晰） | [SWE-TD] |

### 1.2 常見誤解與設計訊號（並非建構子注入本身的缺陷）

| 常見抱怨 | 一手來源的診斷 | 來源 |
|---|---|---|
| **「每一層都要把 DB / Logger 一路傳下去（Reference Passing）」** | **誤解**。Hevery 在 *Dependency Injection Myth: Reference Passing* 明確指出：如果 `LoginPage` 用 `UserRepository`，而 `UserRepository` 需要 `Database`，你不應該把 `Database` 傳進 `LoginPage` 再轉交；`LoginPage` 只應接收已組裝好的 `UserRepository`，真正的組裝發生在進入點／工廠／容器。若真的被迫把依賴一路往下傳，通常是因為中間層自己在 `new` 下層物件（混合了物件建立與業務邏輯） | [MH-REF] |
| **「建構子動輒 6–10 個參數（Constructor Over-Injection）」** | **SRP 違規的症狀，而非 DI 的錯**。Seemann 與 Hevery 一致認為，建構子注入只是把原本隱藏在全域狀態／Service Locator 裡的耦合**攤在陽光下**；參數過多（Seemann 的經驗門檻約 3–4 個）代表該類別承擔了過多職責 | [MS-AGG][MH-CI] |
| **「連每個小物件都要注入，太囉嗦」** | **沒分清 Injectables 與 Newables**。Hevery 區分「服務／協作者（Injectables，需注入）」與「值物件／資料結構（Newables，直接 `new`）」；Seemann 區分「易變依賴（需注入）」與「穩定依賴（直接用）」 | [MH-WHEN][MS-VD] |
| **「每次呼叫函式都要帶一堆依賴參數」** | Fowler 2015 展示過把 `DataSource` 當作每次呼叫的函式參數確實會汙染呼叫端簽章，因此才進一步重構為 Service Locator 或把依賴綁定在物件建構／模組設定期（Dependency Injection） | [FW-RMD] |

---

## 2. Constructor Injection vs. Service Locator：一手權威比較

### 2.1 核心差異與兩種複雜度的交換

Cockburn（2023）把這場爭論放進一個更清晰的框架：DIP 是**編譯期**的程式碼相依方向原則；而 **Dependency Injection（外部推入）** 與 **Dependency Lookup / Service Locator（元件主動拉取）** 都是達成 **Configurable Receiver（可組態接收者）** 的**執行期**手段 [AC-CR]。Fowler（2004）同樣指出，兩者都達成了「設定與使用分離」，真正的差異在於複雜度被放在哪裡 [FW-DI]：

| 比較維度 | 顯式建構子注入（Constructor Injection） | Service Locator（含全域註冊表／容器查詢） | 來源 |
|---|---|---|---|
| **依賴可見性與封裝** | 依賴寫在建構子簽章上，公開 API 即完整前置條件；新增依賴即為編譯期可見的破壞性變更 | 依賴藏在方法實作內部，從公開簽章看不出類別需要什麼；Seemann（2015）指其根本問題是**破壞靜態型別語言的封裝** | [MS-SL][MS-SLE] |
| **錯誤發現時機** | 缺少或型別錯誤在**編譯期**失敗（使用 Pure DI 或編譯期產生器時） | 推遲到**執行期**（呼叫到該路徑查詢 locator 時才拋錯或回 500） | [MS-SL][MS-SLE][RS-AXUM] |
| **與架構基礎設施的耦合** | 業務類別完全不知道容器或組裝機制的存在，可直接跨應用重用 | 業務類別必須相依於 Locator API；若要抽成跨應用函式庫或獨立元件會造成負擔 | [FW-DI][FW-RMD][MS-CR] |
| **單元測試體驗** | 直接在測試裡傳入 fake / stub，不碰全域狀態；強制物件建構即完整、欄位可 `final`／不可變 | 測試前必須設定與清理全域／共用 locator 狀態；若傳入萬用 `Context`／Locator，會造成 Hevery 所說的「草堆找針（Needle in a Haystack）」——測試得先造出一整套假 context 讓被測物去撈 | [MH-CI][MH-LOD][FW-DI] |
| **單一應用內的直接性** | 需經過 Composition Root 組裝物件圖，物件圖大時有樣板成本 | Fowler 2004 認為在單一應用內呼叫 locator 的行為較直接，不必層層組裝 | [FW-DI] |
| **過度耦合的警訊** | 建構子參數一多立刻刺眼（強迫面對 SRP 問題） | 類別偷偷從 locator 拉 15 個服務也不會在簽章上顯現，容易養出上帝類別 | [MS-AGG][MH-CI] |

### 2.2 各權威與語言生態的立場彙整

| 權威／生態 | 立場摘要 | 來源 |
|---|---|---|
| **Mark Seemann** | Service Locator 是明確的反模式（隱藏依賴、破壞封裝、延後錯誤到執行期）。提倡 **Constructor Injection + Composition Root**，並將手動組裝正名為 **Pure DI**（取代帶有貶義的 Poor Man's DI）。DI 容器只在 Composition Root 內使用，且只在願意採用「慣例優於設定」時才划算 | [MS-SL][MS-SLE][MS-CR][MS-PDI][MS-WDC] |
| **Martin Fowler** | 2004 年認為「設定與使用分離」比選 DI 或 Service Locator 更重要；在單一應用內 Service Locator 略佔優勢，跨多應用重用元件則 DI 較佳；提醒 IoC 有除錯成本。2015 年補充 Service Locator 讓元件得知道 locator 運作方式，仍未宣告反模式，並指實務上常用 **Locator 拿第一個服務 + DI 組裝其餘** | [FW-DI][FW-RMD] |
| **Miško Hevery / Google** | 強烈支持建構子注入（保證完整初始化、不可變、防循環依賴），反對全域單例與萬用 Context / Service Locator（違反狄米特法則、導致測試草堆問題）。駁斥「DI 需要層層傳遞參考」的迷思。小型專案用手動 DI，中大型專案用自動 DI 框架（如 Guice / Dagger）降低樣板與統一團隊規範 | [MH-REF][MH-WHEN][MH-CI][MH-LOD][SWE-TD] |
| **Robert C. Martin** | 區分建築目標（DIP）與實作機制（DI）；DI 框架是好工具，但必須限制使用範圍（集中在 `Main`／組裝邊界），避免框架註解與設定滲入核心業務邏輯 | [UB-DII] |
| **Alistair Cockburn** | 釐清術語：DIP 是編譯期結構，DI（推）與 Dependency Lookup / Service Locator（拉）皆屬於執行期的 **Configurable Receiver** 模式，而真正的 IoC（回呼）與兩者無關；兩者在實務中亦可並存（如透過注入告知元件如何找到 locator） | [AC-CR] |
| **Go 官方生態** | 慣例為**顯式建構子函式（`NewX(...)`）＋ `main()` 手動組裝**。標準庫 `context` 明文規定「不要把 `Context` 存進 struct」、「`context.Value` 只用於跨行程／API 的請求範圍資料，**不可用來傳遞函式可選參數**」。當大型系統手動組裝樣板過重時，Go 團隊推出編譯期程式碼產生器 **Wire**，避免執行期反射容器的隱式錯誤 | [GO-CTX][GO-WIRE] |
| **Rust 生態（以 Axum 為代表）** | 慣例為透過建構子與 trait / 泛型做編譯期顯式組裝。主流框架 Axum 官方文件明確建議以**編譯期型別檢查的 `State`**（配合 `FromRef` 切分子狀態）傳遞應用級依賴（如 DB pool、設定），而非用執行期查找型別表、缺漏時才回 500 的 `Extension`（近似 Service Locator）；`Extension` 只留給 middleware 動態產生的請求級資料 | [RS-AXUM] |
| **Python 生態（以 FastAPI 與測試慣例為代表）** | 動態語言在測試時常可直接覆寫函式／屬性，降低全系統強制建構子注入的壓力 [SWE-TD]；而在 Web 應用層，FastAPI 以宣告式 `Depends(...)` 內建顯式依賴注入系統（依賴仍寫在函式參數簽章上，同時處理子依賴與 `yield` 清理），而非全域 locator 查找 | [SWE-TD][PY-FASTAPI] |

---

## 3. 緩解建構子注入複雜度的四種具體手法

如果你認同顯式依賴的好處，但實作上覺得「樣板太多、參數太長、Composition Root 太龐大」，一手來源給出的解法不是退回全域 Service Locator，而是依序採用以下四招：

1. **先砍掉不需要的依賴——函數式核心（Dependency Rejection / FCIS）**
   - 把決策與計算邏輯抽成純函式（只收值、回傳值），外殼（Imperative Shell）負責讀資料、呼叫純函式、寫出副作用 [MS-DR][FCIS]。
   - 依賴數量大幅下降後，建構子自然變短、Composition Root 物件圖也隨之變淺。
2. **只注入易變／跨邊界依賴（Injectables vs. Newables）**
   - 資料庫、網路、檔案系統、時鐘、外部 API → 建構子注入；值物件、純資料結構、快速且決定性的穩定協作者 → 直接 `new` [MS-VD][MH-WHEN][SWE-TD]。
3. **建構子超過 3–4 個依賴時——重構為 Facade / Aggregate Service**
   - 不要把一堆無關依賴硬塞進「參數物件（Parameter Object）」敷衍了事；Seemann 建議把一組高內聚的協作行為封裝成新的領域抽象（**Facade / Aggregate Service**），把 SRP 違規轉化為清晰的領域概念 [MS-AGG]。
4. **控管 Composition Root 本身的規模——拆解、慣例或編譯期產生**
   - **中小型系統（Pure DI）**：Composition Root 不必擠在一個巨型函式裡，可拆成多個本地 helper 方法／builder／類別組裝子圖，並盡量讓 Composition Root 保持線性（循環複雜度趨近 1，不塞業務分支）[MS-PDI][MS-CR]。不要跨不同應用程式「重用」Composition Root，因為各應用的組裝需求終將分歧 [MS-CR]。
   - **大型系統／複雜生命週期**：當手動組裝樣板真的成為瓶頸，改用**編譯期 DI 產生器**（如 Go Wire、Java Dagger）或**採行「慣例優於設定」的 DI 容器**，且嚴格把容器 API 鎖在 Composition Root 內，**絕不**讓業務類別反向呼叫容器（否則容器就退化成 Service Locator）[MS-WDC][MH-WHEN][GO-WIRE]。

---

## 4. 什麼時候 Service Locator 可以接受？什麼時候有害？

綜合 Fowler、Seemann、Hevery 與 Rust/Go 官方實務，決策邊界如下：

**應該避免（有害）的情況：**
- **核心業務邏輯與領域服務內部**：隱藏前置條件、破壞封裝、讓單元測試與重構風險大增 [MS-SL][MS-SLE][MH-LOD]。
- **可重用函式庫與跨應用模組**：強迫呼叫端綁定特定 locator 或容器，違反「只有應用程式有 Composition Root」[FW-DI][MS-CR]。
- **靜態型別系統本可保證安全處**：例如把 DB pool、設定物件塞進 `context.Value` 或 `axum::Extension`，平白放棄編譯期檢查 [GO-CTX][RS-AXUM]。

**可以接受（或務實妥協）的邊界情況：**
- **進入點／邊界交接（Bootstrap 第一個服務）**：Fowler 2015 指出實務上常在框架或入口邊界用一次 locator 取得頂層服務，再由 DI 組裝整個子樹——這本質上等同於把 locator 限制在 Composition Root [FW-RMD][MS-CR]。
- **既有框架限制（無法控制建構子）**：某些舊框架只支援無參數建構子或生命週期回呼，無法直接做建構子注入時，僅在該薄薄的框架轉接層（Adapter）解析一次服務，立刻委派給採建構子注入的核心類別。
- **請求級、由中介層動態產生的資料**：例如 HTTP middleware 產生的 trace ID、已驗證使用者資訊（Go `context.Value`、Rust Axum `Extension` 的官方明訂適用範圍），但這類資料是**請求資料**，不是應用程式的服務依賴 [GO-CTX][RS-AXUM]。
- **極小型、短命或高度封閉的單一應用**：依 Fowler 2004 的務實觀點，若不追求跨應用重用、且團隊明確接受執行期檢查的代價，單一應用內簡單的 locator 確實可省去前期組裝結構——但這仍應作為有意識的權衡，而非大型長期維護系統的預設值 [FW-DI]。

---

## 5. 未驗證／限制

- **透過 `search_web` 摘要核對、未逐字下載全文的來源**：本輪對 Seemann 的四篇部落格文章（[MS-PDI][MS-WDC][MS-AGG][MS-SLE]）、Hevery 的四篇 Google Testing Blog 文章（[MH-REF][MH-WHEN][MH-CI][MH-LOD]）、Robert C. Martin 的 [UB-DII]、Cockburn 的 [AC-CR]、Go Blog [GO-WIRE]、Axum 文件 [RS-AXUM] 與 FastAPI 文件 [PY-FASTAPI]，係透過搜尋引擎對官方／作者原站內容的檢索與摘要交叉核對，未以終端機直接下載全文 HTML/PDF 逐字校對（沙盒預設無對外網路）。已引用之網址與核心論點均經原站網域核對，並避免臆測未驗證的逐字引文。
- **Eric Evans（*Domain-Driven Design*）**：未找到 Eric Evans 本人公開於網路上專門比較 Constructor Injection 與 Service Locator 的一手文章或書摘；DDD 社群雖普遍偏好顯式依賴注入以保持領域模型純淨，但該共識多見於二手討論與其他作者著作，故本文件未將其歸為 Eric Evans 本人的一手主張。需要：使用者自己的 *Domain-Driven Design* 原書核對 Repository / Service 取得章節。
- **Seemann & van Deursen, *Dependency Injection Principles, Practices, and Patterns***（Manning）：書中對 Pure DI 規模上限、Ambient Context、Service Locator 變體與 Composition Root 拆解的完整範例位於付費章節，本文件以 Seemann 本人公開於 `blog.ploeh.dk` 的一手文章代替。

---

## 6. 來源

沿用 [dependencies-testing-naming.md](dependencies-testing-naming.md) 的代號：[FW-DI]、[FW-RMD]、[MS-CR]、[MS-SL]、[MS-VD]、[MS-ICS]、[MS-DR0]、[MS-DR]、[SWE-TD]、[HEX]、[FCIS]、[DPDP]。以下列本文件新增的一手來源：

- [MS-PDI] M. Seemann, "Pure DI," ploeh blog, 2014-06-10：https://blog.ploeh.dk/2014/06/10/pure-di/
- [MS-WDC] M. Seemann, "When to use a DI Container," ploeh blog, 2012-11-06：https://blog.ploeh.dk/2012/11/06/WhentouseaDIContainer/
- [MS-AGG] M. Seemann, "Refactoring to Aggregate Services," ploeh blog, 2010-02-02：https://blog.ploeh.dk/2010/02/02/RefactoringtoAggregateServices/
- [MS-SLE] M. Seemann, "Service Locator violates encapsulation," ploeh blog, 2015-10-26：https://blog.ploeh.dk/2015/10/26/service-locator-violates-encapsulation/
- [MH-REF] M. Hevery, "Dependency Injection Myth: Reference Passing," Google Testing Blog, 2008-10：https://testing.googleblog.com/2008/10/dependency-injection-myth-reference.html
- [MH-WHEN] M. Hevery, "When to use Dependency Injection," Google Testing Blog, 2009-01：https://testing.googleblog.com/2009/01/when-to-use-dependency-injection.html
- [MH-CI] M. Hevery, "Constructor Injection vs. Setter Injection," Google Testing Blog, 2009-02：https://testing.googleblog.com/2009/02/constructor-injection-vs-setter-injection.html
- [MH-LOD] M. Hevery, "Breaking the Law of Demeter is Like Looking for a Needle in the Haystack," Google Testing Blog, 2008-07：https://testing.googleblog.com/2008/07/breaking-law-of-demeter-is-like-looking.html
- [UB-DII] R. C. Martin, "Dependency Injection Inversion," The Clean Code Blog, 2010-01-17：https://blog.cleancoder.com/uncle-bob/2010/01/17/DependencyInjectionInversion.html
- [AC-CR] A. Cockburn, "Discussion of Dependency Inversion, Dependency Injection, Dependency Lookup, Configurable Receiver and Inversion of Control," 2023（作者網站 PDF）：https://alistaircockburn.com/Discussion%20of%20dependency%20inversion%20etc.pdf
- [GO-CTX] Go Standard Library Documentation, `package context`：https://pkg.go.dev/context
- [GO-WIRE] R. van Gent, "Compile-time Dependency Injection With Go Cloud's Wire," The Go Blog, 2018-10-09：https://go.dev/blog/wire
- [RS-AXUM] `axum` Official Documentation（docs.rs）, "Sharing state with handlers"（`extract::State` vs `Extension`）：https://docs.rs/axum/latest/axum/#sharing-state-with-handlers
- [PY-FASTAPI] FastAPI Official Documentation, "Dependencies — First Steps"：https://fastapi.tiangolo.com/tutorial/dependencies/
