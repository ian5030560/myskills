# 何時用物件、何時用函式；何時拆出新類別、何時引入抽象

調查日期：2026-12-20；第三輪補充驗證 2026-12-23。研究問題（第二輪，收窄）：
1. 什麼時候該用物件（類別），什麼時候用函式？
2. 在物件導向設計中，什麼時候該引入抽象（介面、基底類別、多型），什麼時候該把類別的一部分拆成另一個物件？

語言特定的規則（命名、存取修飾、style guide）交給 linter，不在這裡討論。本文件延續 [class-and-function-design.md](class-and-function-design.md)（下稱「主文件」）的格式與來源代號；Parnas 的資訊隱藏、Ousterhout 的深模組與 classitis、SRP、組合優於繼承、Tell Don't Ask、貧血領域模型，主文件已寫過，這裡只連回去，不重複。

只採用作者本人、官方或出版社發布的來源。引文都很短，其餘是改寫。標示「未驗證」的內容沒有讀到這類來源。

---

## 0. 結論摘要

- **函式與物件不是好壞之分，而是在兩個維度上取捨：要容易加「新的資料種類」，還是容易加「新的操作」。** 物件（多型、每個變體一個類別）讓新增變體容易、新增操作困難；以資料型別加函式組織的程式碼則相反（Wadler 的表達問題、Krishnamurthi 等人 1998、Cook 2009）。先問「未來比較可能增加的是哪一種」。
- **純資料就用資料（值、record、map），不要包成物件**——除非有行為要跟著它（Hickey／Clojure、Bernhardt "Boundaries"）。但資料一旦反覆成群出現、開始吸引行為，就是抽出物件的時機（Fowler 的 Data Clump）。這兩派的界線在於「有沒有行為和不變式要守」。
- **只有一個公開方法加建構子的類別，多半該是函式**（Diederich PyCon 2012 摘要、Cannon 2017）。需要讓使用者在計算中途改寫行為、需要保存跨呼叫的狀態，才用類別。
- **拆出新類別的信號：** 幾個欄位總是一起出現、一起改變；一組函式都以同一份資料為參數；類別內有一個子集合的欄位與方法只彼此相關。**不拆的信號：** 拆完後兩邊必須同時讀才看得懂（糾纏）、新類別只是轉呼叫（淺）。Beck 的凝聚度定義是判準：會一起改變的東西放在一起。Ousterhout 的講義給了對稱的準則：共享資訊、同一件工作、重複模式 → 合在一起；沒有多少共享資訊、需要不同處理、通用與專屬 → 分開。Fowler & Beck 的 smell（Feature Envy、Data Clumps、Large Class、Divergent Change、Shotgun Surgery、Middle Man、Lazy Element）提供具體的觸發信號。
- **引入抽象的時機是「已經有第二個具體需求」，而不是「預期將來會有」。** YAGNI、Beck 的「最少元素」、Go 的「在有實際用途前不要定義介面」、Pike 對預先設計型別階層的批評，方向一致。抽象錯了比重複更貴；發現抽象錯了，就把它內聯回去再重新抽（Metz）。
- 主要分歧：Hickey／Clojure 認為「用物件處理資訊」本身是錯的；Fowler 認為只有資料沒有行為的類別是「貧血」、應該把行為搬進去。Metz 偏好容忍重複；Beck 的「無重複」排在「最少元素」之前。

---

## 1. 用函式，還是用物件？

### 1.1 核心框架：你要擴充的是哪個維度？

| 組織方式 | 新增一種資料變體 | 新增一種操作 | 來源 |
|---|---|---|---|
| 物件導向：每個變體一個類別，操作是各類別的方法 | 容易：加一個新的具體類別即可 | 困難：要改每個既有類別 | [KFF] The Object Oriented Approach 段 |
| 函數式：資料型別分成幾種情況，操作是對各情況分派的函式 | 困難：要改每個既有函式 | 容易：加一個新函式即可 | [KFF] The Functional Approach 段 |
| Visitor 模式 | 在物件導向語言中模擬函數式組織，所以有同樣的缺點 | 同左 | [KFF] |

- Wadler 1998 年把「兩個方向都要能擴充、不必重新編譯既有程式碼、且保持靜態型別安全」命名為**表達問題**（expression problem）[WAD]。KFF 提出 Extensible Visitor（Visitor 加 Factory Method）作為同時取得兩者的設計 [KFF]。
- Cook 把同一件事放在資料抽象的層次說明：抽象資料型別（ADT）方便新增**操作**，物件（他稱「程序式資料抽象」）方便新增**表示法**；他把這個對偶歸功於 Reynolds 1970 年代的論文 [COOK] §4.3 Extensibility Problem。

**實務判讀**：如果領域裡「種類」會不斷增加（各種付款方式、各種檔案格式、各種裝置），而操作相對固定，用物件與多型。如果種類固定、但要對它們做的分析或轉換會不斷增加（編譯器對語法樹的各種處理、報表），以資料加函式組織比較容易。這是本研究對上述來源的綜合，不是任何一位作者的原話。

### 1.2 物件與 ADT 不同：什麼時候要能「看到另一個值的內部」

- Cook：物件的定義性特徵是**自知原則**（autognostic principle）——物件只能透過其他物件的公開介面存取它們 [COOK] §3.3。ADT 則允許同時檢視多個值的內部表示 [COOK] §2.2。
- 他的結論 [COOK] §7：
  - 兩者都能實作沒有複雜方法的簡單抽象；物件可擴充，ADT 比較容易驗證。
  - 差異出現在**複雜操作**——比較、組合運算子這種要同時處理多個值的操作。物件介面能提供同樣的彈性，但常被迫在介面簡單與效率之間取捨；ADT 介面乾淨、可最佳化、可驗證，但不能混用或擴充。
  - 數學性的型別（數字、集合）通常有操作多個抽象值的複雜操作，最好用 ADT；檔案、裝置驅動、圖形物件等多半不需要最佳化的複雜操作，最好用物件。

**判讀信號**：如果某個操作需要同時讀兩個值的內部表示才能有效率地完成（如集合聯集、矩陣運算、相等比較），那是 ADT／資料加函式的信號；如果只需要問對方「你有沒有這個元素」，物件就夠。

### 1.3 用函式（與純資料）的信號

| 信號 | 說明 | 來源 |
|---|---|---|
| 類別只有建構子加一個方法 | PyCon 2012 官方摘要：只有兩個方法、其中一個是 `__init__` 的類別，可能本來就該是函式；演講主題是類別被過度使用 | [PYC] |
| 只是想要命名空間 | Cannon：Python 的模組就是命名空間，把操作相似物件的程式碼放進同一個模組即可，不需要類別 | [BC] |
| 只在計算的開頭或結尾做變化 | 包一層函式呼叫就能處理，不需要子類別覆寫 | [BC] |
| 演算法適用於任何符合條件的輸入 | 例：`heapq` 接受任何可變序列，而不是要求一個 heap 類別 | [BC] |
| 資料只是資訊 | Clojure rationale：可變的有狀態物件是「新的義大利麵程式碼」；Clojure 以不可變資料結構加大量函式表達程式，沒有自己的類別系統 [CLJ]。InfoQ 對 Hickey "Simple Made Easy" 的節目筆記：物件把狀態、身分、值交織在一起，而值與資料（map、陣列、集合）較簡單；不要用物件處理資訊 [SME]（節目筆記是 InfoQ 的轉述，見 §5） |
| 元件之間的邊界 | Bernhardt：用簡單的值（而非複雜物件）作為元件與子系統之間的邊界 [BND]；決策邏輯放在純函式核心 [FCIS] |

### 1.4 用物件（類別）的信號

| 信號 | 說明 | 來源 |
|---|---|---|
| 使用者需要在計算中途改寫行為 | Cannon：這正是子類別覆寫方法有用的地方；其他情況不必用類別 | [BC] |
| 需要多種可互換的實作（表示法） | 物件讓新增表示法容易（§1.1）；Cook 的例子是集合可以用不同表示法而互相模擬 | [COOK]、[KFF] |
| 一組函式都以同一份資料為第一個參數 | Fowler 目錄的 Combine Functions into Class 圖例：`base(reading)`、`taxableCharge(reading)`、`calculateBaseCharge(reading)` 變成 `Reading` 類別的方法。Fowler & Beck 在 Long Parameter List 一節說：幾個函式共用相同參數值時，用這個重構把共用值變成類別欄位；並指出這在函數式術語中相當於建立一組部分套用（partially applied）的函式 | [RC] combineFunctionsIntoClass；[SM] Long Parameter List |
| 一群值總是一起被傳遞 | Data Clump：兩三個總是一起出現的值（如 start／end）應該變成物件（如 range）；之後再找可以搬進這個新物件的行為，這才是有趣的部分 [DC]。書中的測試：刪掉其中一個值，剩下的還有意義嗎？沒有意義就表示它們該成為一個物件；用類別而不是單純的 record 結構，因為類別才能放行為；新物件之後要找 Feature Envy，把相關行為搬進來 [SM] Data Clumps | [DC]、[SM] |
| 同一個變更要在許多類別各改一點（Shotgun Surgery） | 把散落的邏輯集中：幾個函式操作相似資料時用 Combine Functions into Class；函式是在轉換或補充一份資料結構時用 Combine Functions into Transform；必要時先把分散的東西內聯成一大塊，再拆成合理的部分 | [SM] Shotgun Surgery |
| 資料有要守的不變式 | 主文件 C6：類別不變式約束所有方法；資料若有規則要守，就需要一個地方集中執行 | 主文件 [DBC] |
| 函式太長、局部變數太多，需要拆但又共用大量狀態 | Replace Function with Command 圖例：參數變成建構子存的欄位，局部變數變成欄位，主體移到 `execute()`；別名 Replace Method with Method Object；反向是 Replace Command with Function | [RC] replaceFunctionWithCommand |
| 只有資料沒有行為的類別 | Fowler 把 Data Class 列為 code smell：問問看哪些行為應該在這裡，然後搬進來 [CS]；書中說 Data Class 常表示行為放錯了地方：找出其他類別使用這些 getter/setter 的地方，把那段行為搬進來，搬不動整個函式就先抽出一部分。**例外**：承載某次函式呼叫結果的 record（例如 Split Phase 之後的中間資料結構）作為純資料類別是好的，它實際上不可變，欄位不需封裝 [SM] Data Class；見主文件 C9 貧血領域模型 | [CS]、[SM]、[ADM] |

### 1.5 這一題的分歧

- **資料與行為要不要放在一起。** Fowler：只有資料的類別是 smell，把行為搬進去 [CS][ADM]；但 Fowler & Beck 也承認，作為一次計算結果、實際上不可變的 record 可以是純資料 [SM] Data Class，這縮小了與 Hickey 的距離。Hickey／Clojure：資訊就該是資料，不要把它藏在物件裡，用大量函式操作少數資料結構 [CLJ][SME]。Bernhardt 是折衷：邊界與核心用值與純函式，狀態與 I/O 放外殼 [BND][FCIS]。
- 本研究的解讀：兩邊的分界在「資料是否有自己的不變式與行為」。若有（如帳戶餘額不能為負），Fowler 的方向較合適；若只是在元件間傳遞的資訊（如設定、請求、報表列），Hickey 的方向較合適。原文沒有直接回應對方。

---

## 2. 什麼時候拆出新類別？什麼時候留在原類別？

### 2.1 判準：凝聚與耦合

- Beck 對耦合的定義：兩個元素**相對於某個特定變更**是耦合的，如果改變其中一個就必須改變另一個；他追溯到 Yourdon 與 Constantine 對「變更傳染」的研究；耦合要針對特定變更來判斷——呼叫者依賴被呼叫函式的名字，但不依賴它主體的排版 [KB-COUP]。
- Beck 對凝聚的重點：把同時會改變的東西放在同一個地方 [KB-COH]。他在 *Tidy First?* 中把提高凝聚的做法圖示為「抽出一個凝聚的子元素」或「把不耦合的子元素移到別處」——後者只見於付費文章的標題與圖說，見 §5。
- 這與主文件的 SRP（「改變的理由」以人為單位）與 Parnas（以可能改變的設計決策為單位）是同一個問題的三個角度：**以「會一起改變」作為切分單位**。

### 2.2 拆出新類別的信號

| 信號 | 對應重構 | 來源 |
|---|---|---|
| 類別裡有一小群欄位與存取它們的方法只彼此相關（例：`Person` 裡的 `officeAreaCode`、`officeNumber`） | Extract Class：搬到新的 `TelephoneNumber`，原類別委派過去 | [RC] extractClass |
| 兩三個值總是一起被傳遞或一起出現 | Introduce Parameter Object（圖例：`amountInvoiced(startDate, endDate)` 等三個函式改收一個 `aDateRange`）；或 Extract Class、Preserve Whole Object；之後再把相關行為搬進去 | [DC]；[SM] Data Clumps；[RC] introduceParameterObject |
| 一個基本型別值開始帶著規則（格式、驗證、比較、單位） | Replace Primitive with Object（圖例：用字串比較 `"high"`／`"rush"` 的 priority 改成 `Priority` 物件的 `higherThan`；別名 Replace Data Value with Object、Replace Type Code with Class）。Primitive Obsession：錢、座標、範圍、電話號碼這類領域概念用原始數字或字串表示，會造成單位混用、重複的邊界檢查；若原始值是驅動條件分支的型別代碼，改成子類別再以多型取代條件 | [RC] replacePrimitiveWithObject；[SM] Primitive Obsession |
| 一個方法用另一個模組的資料比用自己的多（Feature Envy） | 把函式搬到它要的資料所在的模組（Move Function）；只有一部分如此就先抽出那部分再搬；用到多個模組時，搬到擁有最多它所用資料的那個。原則：會一起改變的東西放在一起。**例外**：Strategy、Visitor 等模式故意違反這條，以換取行為容易替換（對付 Divergent Change），代價是多一層間接 | [SM] Feature Envy |
| 類別欄位太多（Large Class） | 欄位太多的類別通常做太多事，重複程式碼隨之而來。把屬於一起的欄位（如存款金額與幣別）抽成元件；共同的名稱前後綴是線索；並非所有欄位都一直被用到時，可能有多個抽出機會；若客戶只用到類別的某個子集合，每個子集合都是獨立類別的候選。重構：Extract Class、Extract Superclass、Replace Type Code with Subclasses | [SM] Large Class |
| 同一個模組因多種不相關的理由被修改（Divergent Change） | 把不相關的情境（如資料庫存取與財務處理）分到各自的模組；情境邊界早期常看不清，可能要等加過幾種變化之後才明顯。重構：Split Phase、Move Function、Extract Function、Extract Class | [SM] Divergent Change |
| 會被不同的人、因不同理由要求修改 | 依 SRP 拆開 | 主文件 C1 [SRP] |

### 2.3 留在原類別（或合併回去）的信號

| 信號 | 說明 | 來源 |
|---|---|---|
| 拆出的類別只是轉呼叫 | Ousterhout 的紅旗：pass-through method；淺類別的學習成本可能高於它省下的 | 主文件 §3 [OU-MD] |
| 為了「類別要小」而拆 | Ousterhout 的 classitis；200–2000 行的類別都可以，深度才重要 | 主文件 §3 [OU-MD] |
| 拆完後要讀懂一邊必須同時讀另一邊 | 兩者糾纏，通常應合併；Ousterhout 在辯論中講的是方法，原則同樣適用於類別（本研究的延伸） | 主文件 F4 [DEB] |
| 拆出的類別不再負擔足夠的職責（Lazy Element） | 函式只是重述它的主體、類別只等於一個簡單函式——原本預期會長大但沒有、或重構後縮水——就該移除。重構：Inline Function、Inline Class、Collapse Hierarchy | [SM] Lazy Element；[RC] inlineClass |
| 類別的介面大半只是轉呼叫另一個類別（Middle Man） | 委派是封裝的一部分，但可能過頭；讓客戶直接跟真正做事的物件溝通（Remove Middle Man），少數無用的轉呼叫就內聯 | [SM] Middle Man |
| 改變總是同時發生在兩個類別 | 依 Beck 的凝聚定義，應放在一起 | [KB-COH] |
| 兩段程式碼共享資訊、做的是同一件工作的不同部分 | 見 §2.4 Ousterhout 的準則 | [OU-MD16] |

### 2.4 Ousterhout：何時合在一個類別，何時分開

Ousterhout 2016 年 CS190 講義有一節「When to bring things together into one class, when to separate?」[OU-MD16]，內容對應他書中第 9 章 *Better Together or Better Apart?* 的主題（書本身未讀，見 §6）：

- **合在一起，如果：**
  - 共享資訊——看到資訊洩漏時，試著把程式碼拉到一起；
  - 是相關的工作——在一個地方把整件事做完；
  - 有重複的模式；
  - 有需要以相同方式處理的情況（例如例外處理）。
  - 好處：消除依賴、消除冗餘。他的例子是 HTTP 請求的剖析被拆在兩個類別，導致請求被處理兩次。
- **分開，如果：**
  - 沒有多少共享資訊；
  - 真的需要被不同地對待；
  - 一邊是通用（多用途）的、另一邊是應用或功能專屬的——通用設施與功能專屬程式碼應分開。
- **長方法**：較短的方法通常較好，但只在能乾淨拆開時才拆；關鍵是各部分是否互相依賴；由相對獨立片段組成的長方法可以接受 [OU-MD16]（與主文件 F5 一致）。
- 2015 年講義另說：類別超過 2000 行時內部複雜度可能失控，看看能否乾淨地細分；呼叫堆疊非常深是拆過頭的紅旗 [OU-CX15]。

與 Fowler 的對照：Ousterhout 的「共享資訊就合併」與 Fowler & Beck 的 Feature Envy、Shotgun Surgery（「會一起改變的放在一起」）方向一致；Ousterhout 的「通用與專屬分開」與 Divergent Change（不相關的情境分開）方向一致。這是本研究的對照，兩位作者沒有互相引用。

---

## 3. 什麼時候引入抽象（介面、基底類別、多型）？

### 3.1 現在就引入的信號

| 信號 | 說明 | 來源 |
|---|---|---|
| 已經有兩個以上的具體實作，而且呼叫者不該知道是哪一個 | 物件導向的主要好處是新增表示法容易 [COOK][KFF]；Go：只為實作介面而存在的型別，只匯出介面 | 主文件 §3 [EG] |
| 同一個依型別分支的條件散在多處（Repeated Switches） | Replace Conditional with Polymorphism 圖例：依 `bird.type` 的 `switch` 變成每種鳥一個類別、各自有 `plumage` getter [RC]。Fowler & Beck：問題不是 switch 本身，而是**同樣的**分支邏輯重複出現在多處，每加一種情況就得找出並修改每一份；單一個 switch 不算 smell；他們並不主張把所有條件都換成多型 [SM] Repeated Switches | [RC] replaceConditionalWithPolymorphism；[SM] Repeated Switches |
| 使用端已經有實際的用例 | Go Code Review Comments：介面通常屬於**使用**該型別值的套件；實作端回傳具體型別；不要在有實際用例之前定義介面 | [GCR] Interfaces |
| 這個抽象能讓介面變簡單、模組變深 | 主文件 §3：Ousterhout 的「有點通用」原則；但不要實作超出當前需要的功能 | 主文件 [OU-MD] |
| 子型別真的可替換 | 繼承的正確性條件（LSP、DbC、is-a）見主文件 C4–C6、§4 | 主文件 [LW][DBC][BL-API] |

### 3.2 還不要引入的信號

| 信號 | 說明 | 來源 |
|---|---|---|
| 抽象只是為了「將來可能需要」 | YAGNI：預先建造的功能有建造、延遲、背負（複雜度讓其他修改變難）、修補四種成本；YAGNI 不適用於重構與維持程式碼健康，也不適用於不增加複雜度的準備 | [YAGNI] |
| 為彈性而加的架構元素 | Beck 的第四條「最少元素」：不服務前三條規則的東西都該移除；Fowler 指出，為未來需求加入的彈性通常讓系統更難改、實際上更不彈性 | [BDR] |
| 已經存在、但沒人用的抽象（Speculative Generality） | Fowler & Beck：為預期需求加的掛鉤與特例讓程式更難懂、更難維護；只有真的被用到才值得保留。做事不多的抽象類別用 Collapse Hierarchy；不必要的委派用 Inline Function／Inline Class；為沒發生的變化加的參數用 Change Function Declaration 移除；唯一使用者是測試的函式或類別，刪掉測試再刪掉程式碼 | [SM] Speculative Generality |
| 子類別不用父類別的大部分東西（Refused Bequest） | 多數情況太輕微、不值得處理；但子類別重用行為卻拒絕父類別的**介面**時就是明確問題，這時不要調整階層，改用委派（Replace Subclass／Superclass with Delegate） | [SM] Refused Bequest |
| 型別階層需要在一開始就設計好 | Pike：型別階層必須早早設計、事後難改，因而鼓勵過度設計與「以防萬一」的層次；Go 改用隱式滿足、通常只有一個方法的小介面，讓程式「隨成長調整」 | [SPL] Composition not inheritance |
| 唯一理由是為了 mock | Go Code Review Comments：不要為了 mock 在實作端定義介面；讓 API 可以用真實實作的公開 API 來測試 | [GCR] |
| 現有的重複只有兩處、而且還不確定是否真的是同一件事 | Metz：重複遠比錯誤的抽象便宜 | [MTZ] |

### 3.3 抽象錯了怎麼辦

Metz 描述錯誤抽象的形成過程：看到重複就抽出抽象；新需求「幾乎」符合，於是加參數與條件分支；更多需求加入更多參數與條件，直到沒人看得懂。人們不願回頭，部分原因是沉沒成本。她的處方：把抽象內聯回每個呼叫端，依各呼叫端傳入的參數刪掉用不到的分支，等舊抽象消失後，再依當前需求重新找出重複、重新抽象 [MTZ]。

信號：一個共用函式或基底類別的參數裡出現「模式旗標」、內部出現依呼叫者而異的條件分支——這和主文件 F8（不要用 bool 參數傳遞語意）指向同一個症狀。

---

## 4. 分歧

| 議題 | 一方 | 另一方 | 來源 |
|---|---|---|---|
| 資訊該不該包成物件 | Hickey／Clojure：不要用物件處理資訊；資料就是資料 | Fowler：只有資料沒有行為的類別是 smell，應搬入行為 | [CLJ][SME]；[CS][ADM] |
| 類別的門檻 | Diederich／Cannon：類別被過度使用；能用函式或模組就不用類別 | Fowler：一組共用資料的函式應合成類別；Data Clump 應變成物件 | [PYC][BC]；[RC][DC] |
| 重複 vs 抽象 | Metz：寧可重複，也不要錯誤的抽象 | Beck 的規則把「無重複」排在「最少元素」之前（依 Fowler 的整理）；Fowler 指出第二、三條的順序常有爭論 | [MTZ]；[BDR] |
| 何時設計抽象 | Pike／Go：不要預先設計型別階層，介面由使用端在需要時定義 | Ousterhout：設計時就要讓模組「有點通用」，並至少做兩個設計比較 | [SPL][GCR]；主文件 [OU-MD] |
| 小類別 | Ousterhout：classitis，深度比大小重要 | Martin（主文件 §6）：偏好小單位、寧可多拆 | 主文件 [OU-MD][DEB] |
| 行為該放在資料旁邊嗎 | Fowler & Beck（Feature Envy）：會一起改變的放在一起，函式搬到它要的資料旁 | 同一節自己承認的例外：Strategy、Visitor 刻意把行為與資料分開，以換取行為可替換，代價是多一層間接 | [SM] Feature Envy |

有共識的地方：Ousterhout 的 pass-through method 紅旗與 Fowler & Beck 的 Middle Man、Lazy Element 都說「只轉呼叫、不增加東西的元素應移除」[OU-MD][SM]；Ousterhout 的「共享資訊就合併」與 Fowler & Beck 的 Feature Envy／Shotgun Surgery 都說「會一起改變的放在一起」[OU-MD16][SM]。

雙方的共通點：所有來源都同意，**抽象或拆分的價值在於減少修改時需要知道的東西**；只是 Go／YAGNI／Metz 認為要等證據出現，Ousterhout 認為可以在設計時就預先做出「有點通用」的判斷。

---

## 5. 決策清單

**函式還是物件？**
1. 未來比較可能新增的是「種類」還是「操作」？種類 → 物件與多型；操作 → 資料加函式 [KFF][COOK][WAD]。
2. 有沒有要守的不變式或與資料綁在一起的行為？沒有 → 純資料（值、record）加函式 [CLJ][BND]；有 → 類別 [DC][CS]。
3. 類別是不是只有建構子加一個方法？是 → 改成函式 [PYC][BC]。
4. 是否只為了分組？用模組 [BC]。
5. 是否需要讓使用者在中途改寫行為，或需要多種可互換的實作？是 → 類別 [BC][COOK]。
6. 某個操作是否必須同時看兩個值的內部？是 → ADT／資料加函式較合適 [COOK]。

**拆出新類別？**
7. 是否有幾個欄位總是一起出現、一起改變？刪掉其中一個，其他的還有意義嗎？沒有 → 抽成新物件，再找可以搬過去的行為 [DC][SM]。
8. 一組函式是否都以同一份資料為參數？→ 合成類別 [RC][SM]。
9. 某個方法是不是一直在讀別的物件的資料？→ 搬過去 [SM]。
10. 類別是否因多種不相關的理由被修改、或客戶只用到它的某個子集合？→ 依理由或子集合拆開 [SM][SRP]。
11. 兩段程式碼共享資訊、或是同一件工作的兩半嗎？是 → 合在一起；沒有多少共享資訊、或一邊通用一邊專屬 → 分開 [OU-MD16]。
12. 拆出去之後，兩邊是否還得一起讀、一起改？是 → 不要拆，或合併回去 [KB-COH]、主文件 [DEB]。
13. 新類別是否只轉呼叫、或只等於一個簡單函式？是 → 不要拆，或內聯回去 [OU-MD][SM]。

**引入抽象？**
14. 現在是否已有第二個具體實作或實際的使用端？沒有 → 先不要 [GCR][YAGNI]。
15. 介面是由使用端定義，還是實作端預先定義？優先使用端 [GCR]。
16. 同樣的型別分支是否重複出現在多處？是 → 多型；只有一處 → 留著 switch [SM]。
17. 現有的抽象是否只有測試在用、或參數是為沒發生的變化而加？是 → 移除 [SM]。
18. 抽象的參數或分支是否開始依呼叫者而異？是 → 考慮內聯回去重來 [MTZ]。
19. 若用繼承，子型別真的可替換嗎？子類別是否拒絕父類別的介面？是 → 改用委派 [SM]；另見主文件 §4。

---

## 6. 未驗證／限制

已解決（2026-12-23 第三輪）：
- **code smell 的定義與處理方式**：已用出版社 InformIT（Pearson）發布的《Refactoring》第 2 版第 3 章摘錄 [SM] 核對（Fowler & Beck 合著，共 24 頁，每頁一個 smell）。Feature Envy、Data Clumps、Primitive Obsession、Large Class、Data Class、Divergent Change、Shotgun Surgery、Repeated Switches、Lazy Element、Speculative Generality、Middle Man、Refused Bequest、Long Parameter List 已寫入 §1.4、§2.2、§2.3、§3。**更正與補充**：Data Class 原本只寫「把行為搬進來」，書中另有例外——承載一次計算結果、實際上不可變的 record 可以是純資料；Repeated Switches 補上「單一 switch 不算問題，他們不主張消滅所有條件」。
- **Introduce Parameter Object、Replace Primitive with Object 目錄頁**：已讀，補上圖例與別名。
- **Ousterhout 何時合併、何時分開**：已用他本人 2016 年 CS190 講義的「When to bring things together into one class, when to separate?」一節 [OU-MD16] 與 2015 年 Complexity 講義 [OU-CX15] 核對，寫入 §2.4。原本 §2.3 說「他的課程講義中也沒有同名主題」，**此說法錯誤，已更正**：2016 年講義有同主題的一節（標題不同）。

仍未驗證：
- **各重構手法本身的「動機」段落**：《Refactoring》第 2 版第 6–12 章（重構目錄）的動機說明只在書與付費線上版中；refactoring.com 只有圖例，InformIT 沒有發布這幾章的摘錄。因此 Combine Functions into Class 與 Combine Functions into Transform 的完整取捨、Replace Function with Command 何時使用，只寫了第 3 章提到的部分（Shotgun Surgery、Long Parameter List 兩節）。需要：使用者自己的《Refactoring》第 2 版，Combine Functions into Class、Combine Functions into Transform、Replace Function with Command、Replace Conditional with Polymorphism（p.272）各節的 Motivation。InformIT 第 1 版產品頁另有含第 3 章的試閱 PDF（https://www.informit.com/content/images/9780201485677/samplepages/9780201485677.pdf），本輪沒有開啟；第 2 版摘錄已足夠。
- **Ousterhout 書第 9 章 *Better Together or Better Apart?* 的原文**：作者與 Yaknyam Press 沒有發布這章的摘錄；2019–2024 年的 CS190 講義已改成以書為教材的討論與練習，不再有獨立的模組設計講義（2024 年的 APOSD 討論頁只列主題標題，沒有這章）。§2.4 依據的是 2015、2016 年講義，書中的確切措辭、各小節（搜尋結果顯示的目錄有「Bring together if information is shared」「…if it will simplify the interface」「…to eliminate duplication」等，但來源是非官方的轉載網站，未採用）以及第二版是否修改未核對。需要：使用者自己的 *A Philosophy of Software Design*（第 2 版）第 9 章。
- **Rule of Three**（Don Roberts，經 Fowler《Refactoring》流傳）：martinfowler.com 沒有對應頁面，第 3 章摘錄中也沒有；只見於維基百科與部落格，未寫入正文。需要：使用者自己的《Refactoring》第 2 章（Principles in Refactoring）。
- **"Don't design with interfaces, discover them"**：本輪再查仍**找不到 Pike 本人的文字**。不在 go-proverbs.github.io 列出的 19 條 Go Proverbs 中；不在他的 SPLASH 2012 講稿 [SPL]；golang-nuts 的相關討論串（如 "Origin of Go's interface design"）中沒有他這樣說；*100 Go Mistakes* 的網站版只標「Rob Pike」而不附出處；其他都是部落格轉述。Wayback Machine 上的 Google+ 存檔與 Twitter／X 無法以本工具讀取。因此這句話**不能歸給 Pike**，本文件也沒有在正文中使用它。Pike 本人公開表達過的相近立場是：型別階層需早早設計而鼓勵過度設計，Go 以隱式滿足的小介面讓程式隨成長調整 [SPL]，以及「介面越大，抽象越弱」[GP]。2026-12-23 以瀏覽器人工查 Wayback Machine：Pike 的 Google+ 帳號是 plus.google.com/101960720994009339267（存檔頁標題 "Rob Pike - Google+"）；CDX 列出約 20 個存檔網址（個人頁、/about、/posts 與十幾篇單篇貼文）。已搜尋的只有 /posts 唯一一份存檔（2013-05-23，涵蓋 2012-10-17 到 2013-05-21 的貼文），沒有這句話。其餘存檔（各年份的個人頁、單篇貼文）因 Internet Archive 回傳 503「Temporarily Offline」沒能讀完。之後要續查：等 Internet Archive 恢復後，用 CDX（`/cdx/search/cdx?url=plus.google.com/101960720994009339267*`）列出全部存檔，逐篇搜尋 "design with interfaces"、"discover"。
- **Hickey "Simple Made Easy"**：InfoQ 沒有官方逐字稿；引用的是 InfoQ 自己寫的節目筆記，是轉述而非 Hickey 原話。Clojure rationale [CLJ] 是 Hickey 本人的文字。
- **Diederich "Stop Writing Classes"**：除 PyCon 官方議程頁外，2026-12-26 已核對 PyVideo 官方歸檔頁面 [PYVID]（確認日期 2012-03-09、YouTube 連結與官方摘要；詳見 [unverified-sources-followup.md](unverified-sources-followup.md)）；頁面無逐字稿，影片內容未看，演講中的具體例子與規則仍未驗證。
- **Brett Cannon 的文章** [BC] 是 Python 核心開發者在 Microsoft Python 部落格上的個人建議，不是 Python 官方規範；Python 官方文件中沒有找到關於「函式還是類別」的指引。
- **Beck 的凝聚與耦合文章**是付費內容，只讀到公開預覽；「抽出凝聚子元素或把不耦合的子元素移走」只見於付費文章的標題與圖說。*Tidy First?* 與 *Implementation Patterns* 未讀。
- **Cook 2009** 讀的是作者 UT Austin 網頁上 Drafts 目錄的 PDF，內含 ACM OOPSLA 2009 版權聲明；未與 ACM Digital Library 的正式版逐字比對。
- **KFF 1998** 讀的是作者 Krishnamurthi 在 Brown 大學網頁上的版本；Springer 版為正式版本，排版可能不同。
- §1.1 的「實務判讀」、§1.5 與 §4 的解讀是本研究的綜合，不是任何來源的原話。

---

## 來源

本文件新增：
- [WAD] P. Wadler, "The Expression Problem," email to the java-genericity mailing list, 1998-11-12（作者網頁）：https://homepages.inf.ed.ac.uk/wadler/papers/expression/expression.txt
- [KFF] S. Krishnamurthi, M. Felleisen, D. P. Friedman, "Synthesizing Object-Oriented and Functional Design to Promote Re-Use," ECOOP 1998, LNCS 1445, pp. 91–113（作者網頁版本）：https://cs.brown.edu/people/sk/Publications/Papers/Published/kff-synth-fp-oo/paper.pdf ；正式版 DOI 10.1007/BFb0054088
- [COOK] W. R. Cook, "On Understanding Data Abstraction, Revisited," OOPSLA 2009（作者網頁）：https://www.cs.utexas.edu/~wcook/Drafts/2009/essay.pdf （§2.2、§3.3、§4.3、§7）
- [CLJ] R. Hickey, "Clojure Rationale"：https://clojure.org/about/rationale
- [SME] InfoQ, "Simple Made Easy"（Rich Hickey, Strange Loop 2011-10-20；引用的是 InfoQ 的節目筆記）：https://www.infoq.com/presentations/Simple-Made-Easy/
- [BND] G. Bernhardt, "Boundaries," SCNA 2012（Destroy All Software 演講頁）：https://www.destroyallsoftware.com/talks/boundaries
- [PYC] PyCon US 2012, "Stop Writing Classes"（Jack Diederich，2012-03-09；官方議程頁的摘要與說明）：https://us.pycon.org/2012/schedule/presentation/352/
- [PYVID] PyVideo.org, "Stop Writing Classes"（Jack Diederich, PyCon US 2012；含官方摘要與影片連結，無逐字稿）：https://pyvideo.org/pycon-us-2012/stop-writing-classes.html
- [BC] B. Cannon, "Idiomatic Python: functions versus classes," Microsoft Python Blog, 2017-09-29：https://devblogs.microsoft.com/python/idiomatic-python-functions-versus-classes
- [RC] M. Fowler, Refactoring catalog（各頁只有圖例與交叉參照）：https://refactoring.com/catalog/ ——extractClass、inlineClass、combineFunctionsIntoClass、replaceFunctionWithCommand、introduceParameterObject、replacePrimitiveWithObject、replaceConditionalWithPolymorphism（例：https://refactoring.com/catalog/extractClass.html）
- [SM] M. Fowler with K. Beck, "When to Start Refactoring Code—and When to Stop"（《Refactoring》第 2 版第 3 章 Bad Smells in Code 的摘錄，InformIT／Pearson 發布，24 頁，每頁一個 smell；以 `&seqNum=N` 翻頁，本文用到 4、7、8、9、10、11、12、14、15、18、20、22、23 頁）：https://www.informit.com/articles/article.aspx?p=2952392
- [OU-MD16] J. Ousterhout, CS 190 "Modular Design" 講義（Spring 2016；"When to bring things together into one class, when to separate?"、"Are long methods OK?"）：https://web.stanford.edu/~ouster/cgi-bin/cs190-spring16/lecture.php?topic=modularDesign
- [OU-CX15] J. Ousterhout, CS 190 "Managing Complexity" 講義（Spring 2015；"Classes Should be Thick"）：https://web.stanford.edu/~ouster/cgi-bin/cs190-spring15/lecture.php?topic=complexity
- [DC] M. Fowler, "DataClump," 2006-01-05：https://martinfowler.com/bliki/DataClump.html
- [CS] M. Fowler, "CodeSmell," 2006-02-09：https://martinfowler.com/bliki/CodeSmell.html
- [YAGNI] M. Fowler, "Yagni," 2015-05-26：https://martinfowler.com/bliki/Yagni.html
- [MTZ] S. Metz, "The Wrong Abstraction," 2016-01-20：https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction
- [GCR] Go Wiki, "Go Code Review Comments" — Interfaces：https://go.dev/wiki/CodeReviewComments
- [SPL] R. Pike, "Go at Google: Language Design in the Service of Software Engineering," SPLASH 2012（go.dev 官方講稿）：https://go.dev/talks/2012/splash.article （Composition not inheritance）
- [KB-COUP] K. Beck, "Coupling," *Software Design: Tidy First?*, 2022-10-18（只讀到公開預覽）：https://newsletter.kentbeck.com/p/coupling
- [KB-COH] K. Beck, "Cohesion," *Software Design: Tidy First?*, 2022-11-01（只讀到公開預覽）：https://newsletter.kentbeck.com/p/cohesion

沿用主文件（定義見 [class-and-function-design.md](class-and-function-design.md) 的來源清單）：[OU-MD]、[DEB]、[SRP]、[ADM]、[BDR]、[FCIS]、[EG]、[GP]、[DBC]、[LW]、[BL-API]。
