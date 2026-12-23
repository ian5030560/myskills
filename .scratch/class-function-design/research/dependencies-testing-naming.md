# 依賴方向與可測試性；命名與註解作為設計的一部分

調查日期：2026-12-23。研究問題（第三輪延伸）：
1. 什麼時候注入依賴（dependency injection），什麼時候直接建構？依賴應該朝哪個方向？接縫（seam）要留在哪裡？「為了可測試性而加介面」該不該？
2. 名字應該表達什麼？取不出名字代表什麼？註解該記錄什麼、不該記錄什麼？

本文件延續 [class-and-function-design.md](class-and-function-design.md)（下稱「主文件」）與 [object-vs-function-and-splitting.md](object-vs-function-and-splitting.md)（下稱「第二份」）的格式與來源代號。以下內容已寫過，只連回去不重複：
- Martin 的 DIP（主文件 C7 [DPDP]）；Bernhardt 的 Functional Core, Imperative Shell（主文件 F13 [FCIS]）。
- Go Code Review Comments「不要為了 mock 在實作端定義介面」（第二份 §3.2 [GCR]）。
- Ousterhout 與 Martin 在註解上的分歧總結（主文件 §6 [DEB]）；Bloch「難以命名通常是壞徵兆」（主文件 C19 [BL-API]）；Go 的 getter 命名（主文件 C15 [EG]）。

本文件只補新的證據與決策規則。只採用作者本人、官方或出版社發布的來源；引文都很短，其餘是改寫。標示「未驗證」的內容沒有讀到這類來源。

---

## 0. 結論摘要

- **先分清「設定」與「使用」**：物件要用某個服務，不該自己決定用哪個實作；誰來組裝是另一件事（Fowler 2004 稱這是比「注入還是 Service Locator」更重要的原則 [FW-DI]）。組裝集中在應用程式進入點附近的一處（Composition Root [MS-CR]）。
- **依賴方向**：業務邏輯不依賴 UI、資料庫等外部裝置；應用程式以「埠」（port）定義它要的對話，外部技術以「轉接器」（adapter）接上 [HEX]。這和主文件 C7 的 DIP 指向同一方向。
- **注入還是直接建構**：直接 `new` 的東西是**值物件與穩定、快速、決定性的協作者**；要注入的是**跨越架構邊界的東西**（資料庫、網路、時間、外部服務）。Martin 的說法是「在架構邊界上 mock，不在邊界內」[UB-MOCK]；Google 的 SWE 書以「真實實作快、決定性、依賴簡單」為直接使用的條件 [SWE-TD]。
- **測試替身的優先順序**：真實實作 → fake → stub／mock [SWE-TD]；Fowler 自認是 classicist，「能用真物件就用」[FW-MAS]。過度 stub 與互動測試讓測試脆弱、與實作耦合 [SWE-TD][FW-MAS][KCD]。
- **函數式替代**：Seemann 認為依賴注入在函數式程式中不成立（依賴多半不純），改用「不純—純—不純」三明治，讓核心邏輯不需要依賴 [MS-DR]；這與 [FCIS] 一致。
- **命名**：名字表達用途與意圖，而非實作（PEP 8 的最高原則、Google C++ 風格指南）[PEP8][GC]。**取不出好名字是設計問題的徵兆**：Bloch、Fowler & Beck、Ousterhout 三方一致 [BL-API][SM][OU-CM16]。
- **註解**：記錄程式碼表達不了的東西——介面契約（前置／後置條件、副作用、單位、所有權）、設計理由（why）、不明顯的實作 [OU-CM][BL-API][GC]。不要重複程式碼 [OU-CM][GC]。若註解在掩飾難懂的程式碼，先重構 [SM]。
- **主要分歧**：Fowler 2004 偏好 Service Locator 用於單一應用 vs Seemann 稱它為反模式 [FW-DI][MS-SL]；Martin「mock 會逼出原本不存在的抽象（好事）」vs Ousterhout「mock 幾乎不改介面」、Go／Google「別為 mock 加介面、優先真實實作」[DEB][GCR][SWE-TD]；註解上 Martin「註解是失敗」vs Ousterhout「沒有註解就沒有抽象」[DEB]。

---

## 1. 依賴方向與可測試性

### 1.1 依賴該朝哪個方向？

| 規則 | 說明 | 來源 |
|---|---|---|
| 應用程式核心不依賴外部裝置 | Cockburn 的六角形架構要解決的問題是業務邏輯滲入 UI 程式碼、以及開發被綁在線上資料庫上；目標是應用程式能被使用者、程式、自動測試同樣地驅動，並能在沒有資料庫與裝置的情況下開發與測試 | [HEX] Intent、Motivation |
| 埠由應用程式的「目的」定義 | 埠是「一段有目的的對話」（a purposeful conversation）；每個外部裝置一個轉接器，負責把 API 轉成裝置需要的訊號 | [HEX] |
| 兩側不對稱 | 主要（驅動）側：使用者、測試框架驅動應用程式，自然的測試轉接器是 FIT 這類測試驅動器。次要（被驅動）側：應用程式驅動資料庫等，自然的替代品是 mock | [HEX] |
| 高層不依賴低層 | 主文件 C7（DIP） | 主文件 [DPDP] |

**判讀信號**：如果業務規則的測試必須啟動資料庫或 UI 才能跑，依賴方向就錯了——規則依賴了裝置。這是本研究對 [HEX] 的綜合。

### 1.2 誰來組裝？——設定與使用分離

- Fowler 2004 年的文章命名了「依賴注入」，並分出三種形式：建構子注入、setter 注入、介面注入 [FW-DI] Forms of Dependency Injection。他在結語建議預設用**建構子注入**，遇到問題再改 setter [FW-DI] Concluding Thoughts。
- 他認為真正重要的是「把服務的設定與使用分開」，這比選注入或 Service Locator 更重要 [FW-DI] Separating Configuration from Use。
- 他也提醒控制反轉（inversion of control）有代價，除錯時比較難懂；要用它就得證明值得，並說單一應用、少數類別時看不出注入器帶來什麼 [FW-DI]。
- Seemann 的 **Composition Root**：應用程式中（最好）唯一一處把模組組在一起的地方，盡量靠近進入點（如 `Main`）；**只有應用程式有 Composition Root，函式庫與框架沒有**；DI 容器只能在 Composition Root 被引用 [MS-CR]。

**判讀信號**：
- 類別內部 `new` 了一個會碰 I/O 的協作者 → 該協作者的選擇被埋在使用端，測試與替換都要改這個類別。改成從建構子傳入。
- 很多類別都在呼叫容器或 locator 取服務 → 組裝散在各處，違反 Composition Root。
- 函式庫要求呼叫者用特定 DI 容器 → 違反「只有應用程式有 Composition Root」[MS-CR]。

### 1.3 注入還是直接建構？

| 直接建構（或直接呼叫） | 注入（留接縫） | 來源 |
|---|---|---|
| 值物件、資料結構 | 資料庫、網路服務、檔案系統、時鐘、外部 API | [SWE-TD] Real Implementations；[UB-MOCK] |
| 真實實作快、決定性、依賴簡單 | 真實實作慢、不決定、或在測試中不可用 | [SWE-TD] |
| 同一個架構邊界內的協作者 | 跨越架構邊界的協作者 | [UB-MOCK] |
| 單一應用、部署變化少（直接寫程式碼組裝即可） | 要在多個應用中重用的元件 | [FW-DI] |
| 純邏輯（函數式核心） | 外殼中的 I/O | [MS-DR]、主文件 [FCIS] |

**哪些依賴算「要隔離的」**：Seemann 早年在 MSDN 部落格提出**易變依賴**（volatile dependencies）一詞，指需要設定執行環境的依賴（如資料庫）、仍在開發中的依賴、不容易取得的依賴（昂貴的第三方函式庫）、會帶來不確定性的依賴（亂數、目前時間）；單元測試要和這些隔離。相對地，標準函式庫中像 System.Xml 這類**穩定依賴**沒有隔離的必要；穩健且容易取得的第三方函式庫也可以算穩定 [MS-VD]。這給了「注入還是直接建構」一個可操作的判準：易變的注入，穩定的直接用。

**建構子只收依賴**：Seemann 的規則是注入用的建構子除了接收依賴之外不做別的事，理由是物件圖要能有效率地建立、依賴在建構時可能還沒初始化完成、以及單一職責 [MS-ICS]。

**函數式的另一條路——不要依賴（dependency rejection）**：Seemann 指出，依賴本質上多半不純；純函式不能呼叫不純函式，所以「注入依賴」在函數式設計裡會把一切變得不純。他的替代是讓函式只吃直接輸入、產生直接輸出：先在外層不純地收集資料，交給純函式，再把結果不純地執行出去（「三明治」）[MS-DR]。他也說這不是萬用解 [MS-DR]，而且並不否定 DI 在物件導向中是成熟的解耦與可測試手段 [MS-DR0]。

**判讀信號**：一個類別要注入四、五個依賴才能測，往往是決策邏輯和 I/O 混在一起；先試著把決策抽成純函式（只收值、回傳值），需要注入的依賴通常就少了。這是 [MS-DR] 與 [FCIS] 的綜合。

### 1.4 接縫（seam）要留在哪裡？

- Feathers 的定義：接縫是「不必在該處修改程式碼，就能改變程式行為的地方」；每個接縫有一個**啟用點**（enabling point），即決定用哪個行為的地方 [WELC] seqNum=3、[LS]。
- 三種接縫與啟用點 [WELC] seqNum=3：
  - 前置處理接縫（C/C++ 巨集）——啟用點是 `#define`。
  - 連結接縫（換 classpath、連結 stub 函式庫）——啟用點在程式碼之外（build 腳本、IDE 設定）。
  - 物件接縫（多型、覆寫、傳入不同物件）——啟用點是**物件被建立的地方或接收它的參數列**。
- 他的建議：物件導向語言中物件接縫通常是最好的選擇；前置處理與連結接縫不夠明顯、較難維護，只留給遍布各處、沒有更好辦法的依賴 [WELC] seqNum=3。
- Fowler 2024 補充：接縫除了測試，也能用於加觀測探針、逐步把行為導向新系統；在成熟的遺留系統中加入接縫可能要花幾個月，所以新系統一開始就該留好接縫 [LS]。
- Google SWE 書：測試替身需要程式碼被設計成可替換；DI 是製造接縫的常見手法；事後補可測試性可能需要大規模重構 [SWE-TD] Seams。

**判讀**：把接縫的啟用點放在建構子參數或函式參數上（物件接縫），而且放在**架構邊界**上（§1.1、§1.3），不要放在每個類別之間。

### 1.5 測試替身與「為可測試性加介面」：兩方的論點

Meszaros 的術語（經 Fowler 整理）：dummy（佔位）、fake（有可用實作但走捷徑，如記憶體資料庫）、stub（回傳罐頭答案）、spy（會記錄呼叫的 stub）、mock（預先寫好期待的呼叫規格）[FW-MAS]。狀態驗證檢查結果；行為驗證檢查呼叫 [FW-MAS]。

**支持「為可測試性而解耦、引入抽象」**

| 論點 | 來源 |
|---|---|
| 可測試性需要解耦；測試需要某種 mock，而 mock 會逼出原本不存在的抽象，這是好事 | Martin，[DEB] Test-Driven Development |
| TDD 產生耦合較低的設計 | Martin，[DEB] |
| mockist 風格傾向角色介面（role interface）與 Tell Don't Ask；測試隔離好，bug 通常只讓含 bug 的單元的測試失敗 | [FW-MAS] Choosing Between the Differences |
| 主要（驅動）與次要（被驅動）側都要能換成測試替身，應用程式才能在完全隔離下開發 | [HEX] |
| 新系統一開始就要留接縫，事後補代價很高 | [LS][SWE-TD] |

**反對「只為測試加介面／過度 mock」**

| 論點 | 來源 |
|---|---|
| mock 幾乎從不改變介面；他懷疑「為可測試性設計會產生最好的設計」 | Ousterhout，[DEB] |
| 不要為了 mock 在實作端定義介面；用真實實作的公開 API 測 | 第二份 §3.2 [GCR] |
| 偏好真實勝於隔離：真實實作 → fake → stub／mock；過度 stub 讓測試不清楚、脆弱；互動測試盡量避免，只用於改變狀態的呼叫、或呼叫次數／順序本身重要時 | [SWE-TD] TL;DRs、Stubbing、Interaction Testing |
| mockist 測試與方法的實作更耦合，改變協作呼叫方式就壞 | [FW-MAS] |
| Fowler 本人是 classicist：能用真物件就用，看不出 mockist TDD 有令人信服的好處 | [FW-MAS] So should I be a classicist or a mockist? |
| mock 切斷了測試與真實世界的連結；只為了速度而 mock 不是好理由 | [KCD] |
| 過度 mock 讓測試難懂（要多寫告訴 mock 怎麼反應的程式碼）、難維護（把實作細節洩漏進測試）、保證變少（只在 mock 與真實實作行為完全一致時才成立）。過度 mock 的信號：mock 超過一兩個類別、一個 mock 規定超過一兩個方法的行為、讀測試時得在腦中逐步執行被測程式碼。真實依賴不能用時，先考慮封閉的本機伺服器（hermetic server）或 fake | [GTB-MOCK] |
| 只驗證「依序呼叫了哪些協作者」的測試是**變更偵測器**（change-detector test）：它只是把被測程式碼換個形式重寫一遍，任何改動都會讓它失敗，卻抓不到缺陷——價值是負的，應該重寫或刪除 | [GTB-CD] |
| 只為支援公開 API 而存在的實作細節類別，通常透過公開 API 測試即可；直接測它們讓重構時要改更多測試，也可能帶來虛假的信心。但類別很複雜、或透過公開 API 很難寫測試時，直接測仍有用 | [GTB-PUB] |
| Martin 自己也說：只在架構邊界上 mock，邊界內不 mock；mock 太多導致測試慢、脆弱、複雜，並產生過度抽象的介面——要 mock 得節制 | [UB-MOCK] |

**兩方的交集**：Martin 2014 [UB-MOCK]、Cockburn [HEX]、Google [SWE-TD] 其實都同意接縫和替身應該集中在**架構邊界**（資料庫、外部服務）；爭議在邊界**內部**——Martin 在 [DEB] 中認為 mock 推動的抽象是好的，Ousterhout、Go、Google 認為邊界內應用真實物件。這是本研究對上述來源的綜合。

**判讀信號（該加介面）**：已經有兩個實作（真實 + fake／測試替身）且它位於架構邊界；真實實作慢、不決定或在測試中不可用。
**判讀信號（不該加）**：介面只有一個實作、唯一的替身是測試裡的 mock，而且協作者是同一邊界內的純邏輯或值物件；測試主要在驗證「呼叫了哪個方法」而非結果。第二份 §3.2 的 Speculative Generality（唯一使用者是測試的類別）是同一症狀 [SM]。

### 1.6 Service Locator：注入的替代品？

- Fowler 2004：兩者都容易 stub，可測試性不是區分點；若服務很難 stub，問題在設計本身。對單一應用程式他認為 Service Locator 略佔優勢（行為比較直接）；元件要給多個應用使用時，注入比較好 [FW-DI] Service Locator vs Dependency Injection。
- Seemann 2010：Service Locator 是反模式，因為它**隱藏了類別的依賴**，讓錯誤從編譯期移到執行期；從 API 看不出類別需要什麼，也就看不出新增依賴是不是破壞性變更 [MS-SL]。
- Fowler 2015（他後來唯一再談到這個選擇的文字）：Service Locator 的缺點是元件必須知道 locator 怎麼運作，而移除這個依賴正是依賴注入的目的；但他仍不宣布贏家，說怎麼用要看情況，並指出兩者常一起用——用 locator 取得第一個服務，其餘透過注入設定 [FW-RMD]。2004 年那篇文章本身至今沒有修訂（修訂紀錄只到 2004-01-23）[FW-DI]。

---

## 2. 命名與註解作為設計的一部分

### 2.1 名字應該表達什麼？

| 規則 | 說明 | 來源 |
|---|---|---|
| 用途，不是實作 | PEP 8 命名一節的最高原則：對使用者可見的公開 API 名字應該 "reflect usage rather than implementation" | [PEP8] Naming Conventions > Overriding Principle |
| 目的或意圖 | Google C++ 風格指南：名字要讓新讀者看懂它的目的或意圖 | [GC] Choosing Names |
| 語意而非型別 | .NET：用有語意的名字而不是語言型別名，`GetLength` 優於 `GetInt` | [NET-NM] Avoiding Language-Specific Names |
| 說清楚做什麼、怎麼用 | Fowler & Beck：好名字讓人清楚知道函式、模組、變數、類別做什麼、怎麼用 | [SM] Mysterious Name |
| 在讀者心中建立畫面、精確 | Ousterhout：名字對系統複雜度有顯著影響；要精確具體、但不要太長；同一種東西用同一個名字，不同的東西不要共用名字 | [OU-NM] |
| API 是一門小語言 | Bloch：名字應大致不言自明；避免隱晦縮寫；一致（同一個詞同一個意思）、規律（對稱）；程式碼讀起來像文章 | [BL-API] slide 17 |
| 名字可以編碼語意代價 | Rust：`as_`（免費、借用）、`to_`（昂貴，可能配置記憶體）、`into_`（取得所有權）——名字本身告訴呼叫者成本與所有權 | [RNM] C-CONV |

**名字長度的分歧**：
- 長名字派：.NET「可讀性優先於簡短」（`CanScrollHorizontally` 優於 `ScrollableX`）、不要縮寫 [NET-NM]；Google「描述程度應與可見範圍成正比」、不必省水平空間 [GC]；Martin 偏好長的方法名，「名字比註解難忽略」[DEB] Comments。
- 短名字派：Effective Go「長名字不會自動變得更好讀」，有用的文件註解常比超長名字更有價值，`once.Do(setup)` 不會因為寫成 `DoOrWaitUntilDone` 而更好 [EG] Names；套件名是限定詞的一部分，所以是 `bufio.Reader` 而不是 `bufio.BufReader` [EG]；Ousterhout 認為長名字笨重，短名字加註解傳達得更好 [DEB] Comments。
- 共通點：都反對隱晦縮寫，都同意名字的長度應配合範圍（Google 明說 [GC]；Ousterhout 允許短迴圈用 `i` [OU-NM]）。

### 2.2 取不出名字代表什麼？

三個獨立的來源指向同一件事：

- Bloch：功能應該容易解釋；**難以命名通常是壞徵兆**；好名字驅動開發；要能拆分與合併模組 [BL-API] slide 13（主文件 C19 已引）。
- Fowler & Beck：想不出好名字常是更深層設計問題的徵兆；他們為一個難命名的東西掙扎時，常因此簡化了程式碼 [SM] Mysterious Name。
- Ousterhout 2015、2016 年講義在註解一節的紅旗中列出：很難為變數想出清楚簡單的名字 [OU-CM16]（2015 年版措辭相同 [OU-CM15]；2018 年的 comments 與 names 講義都沒有這一條 [OU-CM][OU-NM]）。同一份講義把「方法的文件必須寫出所有內部細節」與「類別的介面文件很長」也列為紅旗 [OU-CM16]。

**這指向哪種設計問題**（本研究對上述來源與第二份的綜合，不是任何來源的原話）：
- 函式名字裡必須用 And／Or 才說得清 → 做了不只一件事（主文件 C19 的「做一件事」）。
- 只取得出 `Manager`、`Helper`、`Util`、`Processor` 這類空泛名字 → 職責不明確，常是第二份 §2 的 Large Class 或分錯的類別。
- 名字只能描述「怎麼做」（`loopAndSetFlag`）而不是「做什麼」 → 抽象層級錯了，參照主文件 F1（意圖與實作分離）。
- 名字需要長段註解才說得清 → Ousterhout 的「介面文件很長」紅旗：介面太複雜、模組太淺 [OU-CM16]。

**命名作為過程（Belshee）**：Arlo Belshee 在自己公司 Deep Roots 網站的系列文章（2019-10，讀的是 Wayback Machine 存檔，原網址已 404）主張「命名就是設計」：一次想出好名字等於同時要決定程式該做什麼、哪些東西放在一起、用什麼抽象、意圖是什麼、副作用是什麼，所以很難；改成一步一步演進 [BEL-1]。步驟依序是：Missing（重要的東西沒有名字）→ Obvious Nonsense（明顯是佔位的名字，至少不誤導）→ Honest → Completely Honest（名字完整描述方法做的每件事）→ Does the Right Thing → Intent Revealing → Domain Abstraction [BEL-S]。和本研究的問題直接相關的兩步：
- **Does the Right Thing**：名字完整誠實之後，就能只看名字推理職責；從名字中找出和其他子句無關、或想封裝起來的子句，以抽出方法、引入參數物件、搬移方法、甚至引入新類別的方式拆開，並保持名字誠實——「不喜歡這個名字，就改變它做的事，好用另一個名字」[BEL-5]。例子是 `parseXmlAndStoreFlightToDatabaseAndLocalCacheAndShowOnScreenIfVisible()`，拆成「把 XML 轉成航班」與「處理航班」兩部分 [BEL-5]。
- **Domain Abstraction**：各名字都已表達意圖，但合起來是一團概念；這時找 Primitive Obsession（用低層概念描述高層領域，如把身分證號當 `String` 傳），補上缺的 Whole Value 類別。信號包括：一組類別彼此緊密依賴、對外連結很少；一個類別的多個方法都在用另一個類別的公開 getter；`Thing`／`ThingIsValid` 這種成對名字；重複的前綴或後綴；`-Manager` 這類雜物袋名字 [BEL-7]。

這把 §2.2 的「取不出名字是設計信號」變成可操作的流程：名字裡出現多個不相關子句 → 拆職責（第二份 §2）；名字是原始型別描述領域概念 → 抽值物件（第二份 §2 的 Primitive Obsession）。

### 2.3 註解應該記錄什麼？

| 該寫 | 說明 | 來源 |
|---|---|---|
| 程式碼看不出來的事 | Ousterhout：註解應描述程式碼中不明顯的東西；設計者腦中的資訊無法全部乾淨地用程式碼表示 | [OU-CM] |
| 介面契約 | Bloch：每個類別、介面、方法、建構子、參數、例外都要文件化；類別寫「一個實例代表什麼」，方法寫與呼叫者的契約——前置條件、後置條件、副作用；參數寫單位、形式、所有權；狀態空間要非常仔細地寫 | [BL-API] slide 19 |
| 精確度（低層） | 確切意義、單位、邊界條件、null 的語意、記憶體所有權、不變式 | [OU-CM] |
| 直覺（高層） | 抽象、設計理由、如何選設定值 | [OU-CM] |
| 為什麼（why） | Fowler & Beck：註解適合記錄你為什麼這樣做，以及你不確定的地方 | [SM] Comments |
| 用法 vs 運作 | Google：宣告處的註解寫怎麼用（不明顯時），定義處寫怎麼運作；不要在定義處重複宣告的註解；棘手的程式碼前面要有註解；寫高層的理由，不要照字面描述程式碼 | [GC] Function Comments、Implementation Comments |
| 依賴關係 | 「改這裡就也要改那裡」這類跨處的關聯 | [OU-CM] |

| 不該寫 | 說明 | 來源 |
|---|---|---|
| 重複程式碼的內容 | Ousterhout 列出的第一大錯誤 | [OU-CM]；[GC] |
| 在介面註解裡描述實作 | 介面文件只寫使用者需要知道的東西 | [OU-CM] |
| 同一件事寫兩次 | 每件事只文件化一次，其他地方用參照；覆寫的方法不重複介面文件 | [OU-CM] |
| 用註解掩飾難懂的程式碼 | Fowler & Beck：註解本身不是壞味道，但常被當作除臭劑；想寫註解時，先試著重構到註解變多餘——用 Extract Function 命名一段程式碼、用 Change Function Declaration 改名、用 Introduce Assertion 表達狀態規則 | [SM] Comments |

**先寫註解作為設計工具**：Ousterhout 建議在寫方法本體前先寫類別註解與方法標頭，用來聚焦在抽象、調整 API；「為最簡單的文件設計 API」[OU-CM]。這與 §2.2 的信號相連：寫不出簡短的介面註解，就像取不出名字，是介面太複雜的徵兆。

### 2.4 Martin 與 Ousterhout 的分歧（補充主文件 §6）

主文件 §6 已記錄總結；這裡補上兩人在 [DEB] Comments 段的具體論點：

| 議題 | Martin | Ousterhout |
|---|---|---|
| 註解的地位 | *Clean Code*：註解永遠是失敗，是語言表達意圖的失敗 | 註解極為重要；沒有註解就不可能有抽象或模組化 |
| 註解會過時 | 不信任註解會被維護；註解是潛在的錯誤資訊，必須拿程式碼核對 | 信任註解；過時註解很少浪費他的時間 |
| 介面註解 | 對已熟悉系統的團隊，長的介面註解常是阻礙；命名良好的方法與參數就夠 | 方法需要標頭註解描述介面，包括副作用與限制 |
| 名字 vs 註解 | 私有的小範圍方法用長名字；名字比註解難忽略 | 長名字笨重；短名字加註解傳達得更好 |
| 實作註解 | 最好的註解告訴讀者令人意外、可核對的事 | 解釋程式碼在邏輯上「做什麼」，而非「怎麼做」 |
| 數量 | 對不必要的註解非常反感 | 同一段程式碼他會寫 5–10 倍的註解 |

**有共識的地方**：兩人都反對重複程式碼的註解、都同意令人困惑的註解是壞註解 [DEB]。Fowler & Beck 站在中間：註解不是壞味道，但先嘗試重構；記錄 why 是好註解 [SM]。Google 也類似：自我描述的程式碼不需要註解，但棘手處與理由要寫 [GC]。

---

## 3. 分歧

| 議題 | 一方 | 另一方 | 來源 |
|---|---|---|---|
| Service Locator | Fowler 2004：單一應用中略佔優勢；兩者一樣可測 | Seemann：反模式，隱藏依賴、錯誤延到執行期 | [FW-DI]；[MS-SL] |
| mock 推動的抽象 | Martin：mock 逼出原本不存在的抽象，帶來解耦 | Ousterhout：mock 幾乎不改介面；懷疑可測試性等於好設計 | [DEB] |
| classicist vs mockist | mockist：有趣行為的物件一律用 mock；測試隔離好 | Fowler、Google：能用真物件就用；mockist 測試與實作耦合 | [FW-MAS]；[SWE-TD] |
| DI 本身 | Fowler、Seemann（OO）：DI 是解耦與可測試的成熟手法 | Seemann（FP）：DI 在函數式中不成立，改用 dependency rejection | [FW-DI][MS-DR0]；[MS-DR] |
| 容器／控制反轉 | Seemann：容器只在 Composition Root 用 | Fowler：控制反轉要證明值得，簡單情況直接寫程式碼組裝更清楚 | [MS-CR]；[FW-DI] |
| 名字長度 | .NET、Google、Martin：可讀性優先於簡短 | Go、Ousterhout：長名字不自動更好讀；短名字加文件 | [NET-NM][GC][DEB]；[EG][DEB] |
| 註解 | Martin：註解是失敗 | Ousterhout：註解是抽象的一部分 | [DEB] |

有共識的地方：
- mock 與接縫集中在**架構邊界**（Martin 2014、Cockburn、Google）[UB-MOCK][HEX][SWE-TD]。
- 設定（組裝）與使用分離（Fowler、Seemann）[FW-DI][MS-CR]。
- 取不出名字是設計徵兆（Bloch、Fowler & Beck、Ousterhout）[BL-API][SM][OU-CM16]。
- 不寫重複程式碼的註解（所有來源）。

---

## 4. 決策清單

**依賴與可測試性**
1. 業務規則的測試需要啟動資料庫、網路或 UI 嗎？是 → 依賴方向錯了，讓核心只依賴它自己定義的埠 [HEX]、主文件 C7。
2. 這段決策邏輯能改寫成只收值、回傳值的純函式嗎？能 → 先這樣做，依賴就少了 [MS-DR][FCIS]。
3. 這個協作者是易變依賴（要設定環境、仍在開發、不易取得、不確定）或跨越架構邊界嗎？是 → 從建構子注入 [MS-VD][UB-MOCK][FW-DI]；否、而且快、決定性 → 直接建構 [SWE-TD]。
4. 組裝是否集中在進入點附近的一處？不是 → 移到 Composition Root；函式庫不要自帶 [MS-CR]。
5. 類別是否從 locator／容器取依賴？是 → 依賴被藏起來了，改成建構子參數 [MS-SL]。
6. 這個介面只有一個實作、唯一的替身是測試 mock、而且不在邊界上嗎？是 → 不要加，用真實實作測 [GCR][SWE-TD]。
7. 測試需要替身時，依序考慮：真實實作 → fake → stub／mock [SWE-TD]。
8. 測試主要在驗證「呼叫了什麼」嗎？是 → 可能是變更偵測器，改驗證狀態；互動測試只留給改變狀態的呼叫 [GTB-CD][SWE-TD][FW-MAS]。
8a. 一個測試 mock 了超過一兩個類別、或一個 mock 規定超過一兩個方法嗎？是 → 過度 mock，改用 fake 或封閉的本機伺服器 [GTB-MOCK]。
9. 接縫的啟用點是否明顯（建構子／參數），而不是藏在 build 設定或巨集裡？[WELC]

**命名**
10. 名字說的是用途與意圖，還是實作或型別？[PEP8][GC][NET-NM]
11. 名字是否需要 And／Or、或只取得出 `Manager`／`Util` 這類空泛詞？是 → 先把名字寫成完整誠實的長名字，再依其中不相關的子句拆職責 [BL-API][SM][BEL-5]。
11a. 名字是否用原始型別描述領域概念（`String ssn`、`Set<Card>`）？是 → 抽出值物件 [BEL-7]。
12. 同一個概念在系統中是否都用同一個詞，不同概念沒有共用名字？[OU-NM][BL-API]
13. 名字長度是否配合可見範圍？[GC][OU-NM]

**註解**
14. 公開的類別與方法有沒有寫契約：代表什麼、前置／後置條件、副作用、單位、所有權？[BL-API][OU-CM]
15. 這條註解是否只是重述程式碼？是 → 刪掉 [OU-CM][GC]。
16. 這條註解是否在解釋難懂的程式碼？是 → 先試 Extract Function／改名／Introduce Assertion，還需要的話再寫 [SM]。
17. 理由（why）、不明顯的限制、跨處的關聯有沒有寫下來？[OU-CM][SM][GC]
18. 介面註解寫不短嗎？是 → 介面可能太複雜 [OU-CM16]。

---

## 5. 未驗證／限制

已解決（2026-12-23 補充驗證）：
- **Google Testing Blog "Don't Overuse Mocks"**：先前用 WebFetch 只拿到留言；改用 curl 直接下載同一頁，讀到正文（Andrew Trenk, 2013-05-28），寫入 §1.5 [GTB-MOCK]。同時讀了相關的兩篇 Testing on the Toilet：Alex Eagle "Change-Detector Tests Considered Harmful"（2015-01-27）[GTB-CD]、Andrew Trenk "Prefer Testing Public APIs Over Implementation-Detail Classes"（2015-01）[GTB-PUB]。
- **Arlo Belshee 的 Naming as a Process**：原網址 404，改讀 Wayback Machine 上他公司網站 digdeeproots.com 的存檔（系列首頁、第 1、5、7 篇，2019-10），寫入 §2.2 [BEL-S][BEL-1][BEL-5][BEL-7]。第 2、3、4、6、8 篇只讀到系列列表頁的開頭摘要。
- **Ousterhout「取不出名字是紅旗」**：除 2016 年版外，2015 年 comments 講義也有同樣的句子 [OU-CM15]；2018 年的 names 講義全文已讀，確認沒有這一條（該講義標註「Reading: Chapter 12 of book」）。
- **Fowler 後來的立場**：2004 文章的修訂紀錄只到 2004-01-23，沒有後來的附註；找到他 2015 年 "Refactoring Module Dependencies" 再談兩者，寫入 §1.6 [FW-RMD]。**更正**：原本寫「本輪沒有找到他後來更新立場的文字」，現在有了——2015 年他承認 locator 讓元件得知道 locator 怎麼運作，但仍說要看情況，沒有改成反對 locator。martinfowler.com 上 2023 年的 "Dependency Composition" 是 Daniel Somerfield 寫的、不是 Fowler，未當作 Fowler 的觀點。
- **Seemann 的 DI 書的內容**：用他本人的部落格文章代替——"Volatile Dependencies"（他 2006 年的 MSDN 部落格，Microsoft Learn 封存）[MS-VD] 與 "Injection Constructors should be simple"（2011）[MS-ICS]，寫入 §1.3。
- **.NET 命名指南**：目前 learn.microsoft.com 上的版本（General Naming Conventions 頁更新於 2023-10-03，Naming Guidelines 總覽頁更新於 2022-10-04）仍是第 2 版（2008）的轉載，頁面自己註明第 3 版已全面改寫、內容可能過時。也就是說，網上的「現行版」與第 2 版轉載是同一份；本文件引用的規則沒有可對照的較新官方網頁版本。

仍未驗證：
- **Feathers 的書其他章節**：依賴打破技術（Extract Interface、Parameterize Constructor 等，第 25 章）與第 4 章其餘內容只在書中。InformIT 書摘只有第 4 章部分內容；他 2002 年 Object Mentor 版 "Working Effectively with Legacy Code" PDF 的 Wayback 存檔，因 Internet Archive 的可用性 API 回傳「Temporarily Offline」沒能查到；他 NDC 2010 "The Deep Synergy Between Testability and Good Design" 只找到第三方轉述，未採用。需要：使用者自己的 *Working Effectively with Legacy Code* 第 4、25 章。
- **Kevlin Henney 談命名**：沒有找到他本人發布的文字。"Giving Code a Good Name"（.NET South West 2017）只有 SlideShare 投影片與聚會頁摘要，沒有讀；*97 Things* 的相關篇章在 O'Reilly 付費平台上。需要：使用者能讀的 *97 Things Every Programmer Should Know*，或他的演講錄影。
- **Ousterhout 書中的註解與命名章節**：*A Philosophy of Software Design* 的這幾章（第 1 版第 12–15 章；2018 年 names 講義指向第 12 章）作者與 Yaknyam Press 沒有發布摘錄，只在書中。講義已讀遍 2014–2018 年各版可取得的 comments／names 頁（2014、2017 年的這些網址只回傳課程首頁）。需要：使用者自己的 *A Philosophy of Software Design*（第 2 版）的註解與命名各章。
- **Seemann & van Deursen, *Dependency Injection Principles, Practices, and Patterns***：書中 Volatile／Stable Dependency 的確切定義、Constrained Construction、Bastard Injection 等反模式只在書中；Manning 的免費試讀章本輪沒有開啟。部落格版的定義 [MS-VD] 是 2006 年的早期說法。需要：使用者自己的書，或 Manning 網站上的第 1 章試讀。
- **Bloch 投影片** [BL-API] 讀的是 Google Research 發布的 PDF，以 PyMuPDF 抽出文字核對 slides 13、17、19；演講影片未看。
- **Google C++ 風格指南**只讀了 Choosing Names 與 Function／Implementation Comments；Google 其他語言的風格指南未逐一核對。
- **Effective Go** 頁面自述為 2009 年撰寫、不再積極更新。
- §1.1、§1.3、§1.5 的「判讀信號」與「兩方的交集」、§2.2 的「這指向哪種設計問題」與 Belshee 段末的連結，是本研究的綜合，不是任何單一來源的原話。

---

## 來源

前兩份文件的代號沿用：[DEB][DPDP][FCIS][BL-API][EG][PEP8][GC] 見主文件；[GCR][SM] 見第二份。以下只列本文件新增或用到新段落的來源。

- [FW-DI] M. Fowler, "Inversion of Control Containers and the Dependency Injection pattern," 2004-01-23：https://martinfowler.com/articles/injection.html （Forms of Dependency Injection；Service Locator vs Dependency Injection；Separating Configuration from Use；Concluding Thoughts）
- [FW-MAS] M. Fowler, "Mocks Aren't Stubs," 2007-01-02（初版 2004-07-08）：https://martinfowler.com/articles/mocksArentStubs.html
- [HEX] A. Cockburn, "Hexagonal Architecture," HaT Technical Report 2005.02, 2005-09-04（作者網站）：https://alistair.cockburn.us/hexagonal-architecture/
- [WELC] M. Feathers, "Testing Effectively With Legacy Code"（*Working Effectively with Legacy Code* 書摘，InformIT／Pearson, 2005-01-21；seqNum=2、3）：https://www.informit.com/articles/article.aspx?p=359417&seqNum=2 ；https://www.informit.com/articles/article.aspx?p=359417&seqNum=3
- [LS] M. Fowler, "Legacy Seam," 2024-01-04：https://martinfowler.com/bliki/LegacySeam.html
- [MS-CR] M. Seemann, "Composition Root," 2011-07-28：https://blog.ploeh.dk/2011/07/28/CompositionRoot/
- [MS-SL] M. Seemann, "Service Locator is an Anti-Pattern," 2010-02-03：https://blog.ploeh.dk/2010/02/03/ServiceLocatorisanAnti-Pattern/
- [MS-DR0] M. Seemann, "From dependency injection to dependency rejection," 2017-01-27：https://blog.ploeh.dk/2017/01/27/from-dependency-injection-to-dependency-rejection/
- [MS-DR] M. Seemann, "Dependency rejection," 2017-02-02：https://blog.ploeh.dk/2017/02/02/dependency-rejection/
- [SWE-TD] A. Trenk & D. Bly, "Test Doubles," *Software Engineering at Google* 第 13 章（Google 透過 abseil.io 免費發布）：https://abseil.io/resources/swe-book/html/ch13.html
- [UB-MOCK] R. C. Martin, "When to Mock," The Clean Code Blog, 2014-05-10：https://blog.cleancoder.com/uncle-bob/2014/05/10/WhenToMock.html
- [KCD] K. C. Dodds, "The Merits of Mocking," 2018-11-05：https://kentcdodds.com/blog/the-merits-of-mocking
- [GTB-MOCK] A. Trenk, "Testing on the Toilet: Don't Overuse Mocks," Google Testing Blog, 2013-05-28（以 curl 讀取正文）：https://testing.googleblog.com/2013/05/testing-on-toilet-dont-overuse-mocks.html
- [GTB-CD] A. Eagle, "Testing on the Toilet: Change-Detector Tests Considered Harmful," Google Testing Blog, 2015-01-27：https://testing.googleblog.com/2015/01/testing-on-toilet-change-detector-tests.html
- [GTB-PUB] A. Trenk, "Testing on the Toilet: Prefer Testing Public APIs Over Implementation-Detail Classes," Google Testing Blog, 2015-01：https://testing.googleblog.com/2015/01/testing-on-toilet-prefer-testing-public.html
- [FW-RMD] M. Fowler, "Refactoring Module Dependencies," 2015-10-13：https://martinfowler.com/articles/refactoring-dependencies.html
- [MS-VD] M. Seemann, "Volatile Dependencies," ploeh blog（MSDN，約 2006 年；Microsoft Learn 封存）：https://learn.microsoft.com/en-us/archive/blogs/ploeh/volatile-dependencies
- [MS-ICS] M. Seemann, "Injection Constructors should be simple," 2011-03-03：https://blog.ploeh.dk/2011/03/03/InjectionConstructorsshouldbesimple/
- [BEL-S] A. Belshee, "Naming as a Process" 系列列表頁，Deep Roots（Wayback 存檔 2020-10-31）：http://web.archive.org/web/20201031050757/https://www.digdeeproots.com/articles/on/naming-as-a-process/
- [BEL-1] A. Belshee, "Naming as a Process (Article 1)," Deep Roots, 2019-10-17（Wayback 存檔）：http://web.archive.org/web/2020/https://www.digdeeproots.com/articles/naming-as-a-process/
- [BEL-5] A. Belshee, "Get to Does the Right Thing (Article 5)," Deep Roots, 2019-10-13（Wayback 存檔）：http://web.archive.org/web/2020/https://www.digdeeproots.com/articles/get-to-does-the-right-thing/
- [BEL-7] A. Belshee, "Get to Domain Abstraction (Article 7)," Deep Roots, 2019-10-11（Wayback 存檔）：http://web.archive.org/web/2020/https://www.digdeeproots.com/articles/get-to-domain-abstraction/
- [DEB] Ousterhout & Martin（主文件）——本文件用到 Comments、Test-Driven Development 兩段（含 100,000 字元之後的 TDD 討論）。
- [OU-CM] J. Ousterhout, CS 190 "Comments" 講義（Winter 2018）：https://web.stanford.edu/~ouster/cgi-bin/cs190-winter18/lecture.php?topic=comments
- [OU-CM15] J. Ousterhout, CS 190 "Comments" 講義（Spring 2015；含同樣的命名紅旗）：https://web.stanford.edu/~ouster/cgi-bin/cs190-spring15/lecture.php?topic=comments
- [OU-CM16] J. Ousterhout, CS 190 "Comments" 講義（Spring 2016；含命名紅旗）：https://web.stanford.edu/~ouster/cgi-bin/cs190-spring16/lecture.php?topic=comments
- [OU-NM] J. Ousterhout, CS 190 "Names" 講義（Winter 2018）：https://web.stanford.edu/~ouster/cgi-bin/cs190-winter18/lecture.php?topic=names
- [BL-API]（主文件）——本文件用到 slides 13（API Should Do One Thing）、17（Names Matter）、19（Document Religiously）。
- [SM]（第二份）——本文件用到 Mysterious Name（seqNum=1）與 Comments（seqNum=24）：https://www.informit.com/articles/article.aspx?p=2952392&seqNum=1 ；https://www.informit.com/articles/article.aspx?p=2952392&seqNum=24
- [THT] M. Fowler, "TwoHardThings," 2009-07-14（最後修訂 2021）：https://martinfowler.com/bliki/TwoHardThings.html ——Phil Karlton 的「快取失效與命名」；Fowler 找不到令他滿意的原始出處，最早的網路紀錄是 Tim Bray 的部落格（約 1996–97 年聽到）。本文件只作背景，未用於規則。
- [PEP8]（主文件）——本文件用到 Naming Conventions > Overriding Principle、Public and Internal Interfaces。
- [EG]（主文件）——本文件用到 Names、Package names、Interface names。
- [RNM] Rust API Guidelines, "Naming"：https://rust-lang.github.io/api-guidelines/naming.html （C-CASE、C-CONV、C-GETTER、C-ITER、C-WORD-ORDER）
- [NET-NM] Microsoft, Framework Design Guidelines — General Naming Conventions（轉載自 Cwalina & Abrams 第 2 版，2008；頁面更新於 2023-10-03，仍是第 2 版內容）：https://learn.microsoft.com/en-us/dotnet/standard/design-guidelines/general-naming-conventions ；總覽：https://learn.microsoft.com/en-us/dotnet/standard/design-guidelines/naming-guidelines
- [GC]（主文件）——本文件用到 Naming > Choosing Names、Comments > Function Comments、Implementation Comments。
