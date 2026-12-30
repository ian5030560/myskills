# 類別與函式設計：一手來源研究

調查日期：2026-12-20。研究問題：程式設計中，要怎麼設計類別（class）與函式（function）。

只採用一手來源：原作者自己的論文、書中原文、課程講義、部落格，以及語言官方文件與風格指南。每條主張後面用 `[代號]` 標出出處，代號對照見文末「來源」。標示「未驗證」的項目，是沒有讀到原文、只看到二手轉述的內容。引文一律很短，其餘都是改寫。

---

## 0. 一句話總結

多數權威都同意一個核心：**模組（類別、函式、套件）存在的目的，是把「可能改變的設計決策」藏起來，讓使用者只需要知道一個比實作簡單得多的介面**（Parnas 1972 的 information hiding；Ousterhout 的 deep module）。分歧集中在「要拆多細」：Martin 偏向非常短的函式、寧可多拆；Ousterhout 認為過度拆分會產生淺（shallow）而互相糾纏的方法。

---

## 1. 函式設計原則

| # | 原則 | 內容（改寫） | 來源 |
|---|------|------|------|
| F1 | 意圖與實作分離 | 一段程式碼若要花力氣才看得懂它「在做什麼」，就抽成一個以那個「做什麼」命名的函式。Fowler 認為判斷長度的依據是這個分離，而不是行數 | [FL] FunctionLength（2016-11-30） |
| F2 | Extract Function / Inline Function 互為反向 | 抽出函式是可逆的；抽錯了可以用 Inline Function 收回 | [EF] refactoring.com catalog |
| F3 | Martin：函式要很短、只做一件事 | Martin 在與 Ousterhout 的辯論中說他「強烈建議非常短的函式」；判斷「一件事」的測試是：若能從中**有意義地**再抽出一個函式（抽出的部分能取一個描述性名字、且做的事比原函式少），原函式就做了不只一件事。他承認會過度拆分，但寧可偏向多拆，不好再 inline 回去 | [DEB] Method Length 段 |
| F4 | Ousterhout：方法要「深」，不要為了短而拆 | 拆分的標準是「拆完後讀者需要知道的資訊有沒有變少」。如果讀懂一個方法必須同時讀另一個，兩者就是「糾纏」（conjoined/entangled）的，通常應該合併。他認為「One Thing」規則太模糊、缺乏護欄 | [DEB] Method Length 段 |
| F5 | 長方法可以接受 | 由相對獨立片段組成的長方法沒問題；只有能乾淨拆開時才拆 | [OU-MD] CS190 Modular Design 講義 |
| F6 | Google C++：約 40 行時想一想 | 偏好小而專注的函式；超過約 40 行時，思考能否在不傷害結構的前提下拆開。沒有硬性上限 | [GC] Write Short Functions |
| F7 | 用回傳值，不用輸出參數 | Google C++：偏好回傳值勝過 output parameter。Rust API Guidelines C-NO-OUT：回傳結果，不用 out 參數。.NET：避免 `out`/`ref` 參數 | [GC] Inputs and Outputs；[RA] C-NO-OUT；[NP] Parameter Passing |
| F8 | 不要用 bool 參數傳遞語意 | .NET：若會有兩個以上 Boolean 參數，改用 enum；除非確定永遠只有兩種值，否則不用 Boolean。Rust C-CUSTOM-TYPE：用自訂型別而不是 `bool`/`Option` 表達參數意義 | [NP] Choosing Between Enum and Boolean；[RA] C-CUSTOM-TYPE |
| F9 | 參數型別取最少衍生（least derived） | 只需要列舉就收 `IEnumerable`，不要收 `ArrayList`/`IList`。Rust C-GENERIC 同理：用泛型減少對參數型別的假設 | [NP]；[RA] C-GENERIC |
| F10 | 驗證引數 | .NET：所有公開／protected 成員都要驗證引數（驗證可以放在較低層的私有函式，但整個對外表面都要檢查）；注意可變引數在驗證後可能被改。Rust C-VALIDATE 同 | [NP] Validating Arguments；[RA] C-VALIDATE |
| F11 | 命令與查詢分離（CQS） | Meyer 自己的講稿：「Asking a question shouldn't change the answer」；命令（procedure）做事但不回傳結果，查詢（function 或 attribute）回傳結果但不改狀態。他明說這條原則排除了「用函式做輸入」的常見寫法（如 C 的 `getint`），Eiffel 的替代是先呼叫命令 `io.read_integer`、再讀查詢 `io.last_integer`；他把 CQS 列為讓介面清楚易懂的簡單性原則，背後理由是指涉透明（referential transparency）。Fowler 指出 Meyer 嚴格執行，但他自己會在 `pop` 這類情況破例 | [MEY] slides 7、25–26、27、29；[CQS] Fowler bliki |
| F12 | 回傳一致 | PEP 8：一個函式的 return 要嘛全部回傳運算式，要嘛全部不回傳 | [PEP8] Programming Recommendations |
| F13 | 函數式核心、命令式外殼 | Bernhardt：把決策邏輯寫成純函式的核心（好測、通常不需 test double），外面包一層處理 stdin/stdout、資料庫、網路的命令式外殼，外殼盡量沒有條件分支 | [FCIS] Destroy All Software 2012-07-12 |
| F14 | 預設值與多載 | Google C++：多載只在各版本沒有語意差異、讀者不需知道選中哪個時才用；預設引數只在值永遠相同時用，virtual 函式禁用 | [GC] Function Overloading / Default Arguments |
| F15 | 公開中間結果 | Rust C-INTERMEDIATE：把中間結果公開，讓呼叫者避免重複計算；C-CALLER-CONTROL：讓呼叫者決定資料在哪裡被複製 | [RA] |
| F16 | 參數少、順序一致、不回傳 null | Bloch：三個以下參數最理想；一長串同型別參數容易被呼叫者調換順序而仍能編譯；縮短的方法是拆方法或建立參數輔助類別。各方法間參數順序要一致。回傳空陣列／空集合，不要回傳 null。輸入參數優先用介面型別；不要用字串代替更合適的型別 | [BL-API] slides 33–36 |
| F17 | 不要讓客戶做模組能做的事；最少驚訝 | Bloch：減少呼叫端的樣板程式碼；API 的行為不應讓使用者意外，值得多花實作成本甚至犧牲效能；錯誤要盡早回報（編譯期最好，執行期則在第一個錯誤呼叫時），方法應具失敗原子性（failure-atomic） | [BL-API] slides 28–30 |

---

## 2. 類別設計原則

| # | 原則 | 內容（改寫） | 來源 |
|---|------|------|------|
| C1 | 單一職責原則（SRP） | Martin 2014 的定義：每個模組應該只有一個改變的理由。他特別說明「理由」指的是**人**——一個人或一群緊密相關的人、代表一個業務功能；目的是讓 A 群人要求的修改不會弄壞 B 群人依賴的東西 | [SRP] Clean Code Blog 2014-05-08 |
| C2 | SRP 不在 2000 年原始論文裡 | Martin 2000 年的 *Design Principles and Design Patterns* 列出 OCP、LSP、DIP、ISP 與六條套件原則，全文搜尋不到 Single Responsibility。SOLID 中的 S 是後來才加入的（依未驗證副本，見 §8） | [DPDP] 全文 |
| C3 | 開放封閉原則（OCP） | 「模組應對擴充開放、對修改封閉」；Martin 稱它是 OO 設計原則中最重要的一條，並註明源自 Meyer | [DPDP] OCP 段 |
| C4 | Liskov 替換原則（LSP） | Martin 的版本：子類別應可替換其基底類別，源自 Liskov 與 Meyer 的 Design by Contract。原始定義（Subtype Requirement）：若某性質對型別 T 的物件可證明成立，對 T 的子型別 S 的物件也應成立。Liskov & Wing 特別強調，只看方法簽章的 contra/covariance 不夠：stack 與 queue 都有 put/get，簽章上互為子型別，但行為完全不能互換 | [DPDP] LSP 段；[LW] §1, p.1812 |
| C5 | 子型別要保住不變式與歷史性質 | Liskov & Wing：除了單一方法呼叫的行為，還要保住與程式無關的性質——不變式（invariant，所有狀態都成立）與歷史性質（history property，所有狀態序列都成立），例如 bag 的上限不可改變。這對共享可變物件特別重要 | [LW] §1 |
| C6 | 契約式設計與子類別 | Meyer/Eiffel：前置條件是呼叫者的義務、後置條件是提供者的保證，類別不變式約束所有方法。子類別重定義方法時是「轉包者」：前置條件只能維持或放寬，後置條件只能維持或加強；反過來就是「不誠實的轉包」 | [DBC] Eiffel DbC introduction |
| C7 | 依賴反轉原則（DIP） | 依賴抽象，不依賴具體；Martin 稱 OCP 是目標、DIP 是主要機制 | [DPDP] DIP 段 |
| C8 | 介面隔離原則（ISP） | 多個針對特定客戶的介面，好過一個通用的大介面 | [DPDP] ISP 段 |
| C9 | 把行為放在資料旁邊 | Fowler：只有 getter/setter、邏輯全在 service 的「貧血領域模型」（Anemic Domain Model）是反模式，等於披著物件外衣的程序式設計；service layer 應該薄、只做協調 | [ADM] 2003-11-25 |
| C10 | Tell, Don't Ask（有保留） | 告訴物件去做事，而不是把資料問出來在外面決定；原出自 Hunt & Thomas。Fowler 自己**不用**這條，擔心人們變成要消滅所有查詢方法的「GetterEradicator」；他認為提供資訊的物件常常協作得很好 | [TDA] Fowler bliki |
| C11 | 迪米特法則（Law of Demeter） | 「只跟你的朋友說話」；1987 年秋由 Ian Holland 在 Northeastern 提出 [LOD]。1988 年 OOPSLA 原始定義（§3）：對所有類別 C 與附屬於 C 的所有方法 M，M 送訊息的對象必須是「M 的引數類別（包括 C 本身）」或「C 的實例變數類別」所關聯類別的實例；M 建立的物件、M 呼叫的函式或方法回傳的物件、全域變數中的物件，都視為 M 的引數。目的：修改類別結構時只需檢查 C 與其子類別的方法；寫方法時需要知道的型別變少。它禁止巢狀呼叫回傳「非實例變數物件」的 accessor，但允許巢狀呼叫建構函式。論文也說這條法則要搭配三個限制才能確保好風格：少重複程式碼、少方法參數、每個類別少方法 | [LHR88] §3 p.325、§4 pp.325–326；[LOD] |
| C12 | 預設不公開 | PEP 8：拿不準就選非公開，之後改成公開容易，反過來難。Rust C-STRUCT-PRIVATE：struct 欄位設為私有。Bloch：類別與成員盡可能私有；公開類別不應有公開欄位（常數除外）；這樣能最大化資訊隱藏，讓模組可以各自被使用、理解、建置、測試、除錯（對應 Effective Java 第 3 版 Item 15、16）。Bloch 在 2008 年訪談中把「Minimize the accessibility」列為他最喜歡的規則之一，說它源自 Parnas，是超越特定語言的基本原則 | [PEP8] Designing for Inheritance；[RA]；[BL-API] slide 16；[BL-QA]；[EJ-TOC] |
| C13 | 簡單資料屬性直接公開（Python） | PEP 8：簡單的資料屬性直接公開，不要寫 accessor；之後需要行為再改成 property（Python 讓這個改變很容易）；昂貴的運算不要做成 property | [PEP8] Designing for Inheritance |
| C14 | 被動資料用 struct，其他用 class | Google C++：struct 只給承載資料的被動物件，其他一律 class，拿不準就用 class | [GC] Structs vs. Classes |
| C15 | Getter 命名 | Go：getter 叫 `Owner` 而不是 `GetOwner`，setter 叫 `SetOwner` | [EG] Names > Getters |
| C16 | 讓零值有用 | Go 諺語：Make the zero value useful | [GP] |
| C17 | 函式有明確接收者就做成方法；建構子用 `new` | Rust C-METHOD、C-CTOR；複雜值提供 builder（C-BUILDER）；用 newtype 區分同底層型別的值（C-NEWTYPE） | [RA] |
| C18 | 不可變性 | Bloch：除非有好理由，類別應該不可變——簡單、執行緒安全、可重用，代價是每個值一個物件；若必須可變，狀態空間要小且定義清楚，明確說明何時可以呼叫哪個方法（反例 `Date`、`Calendar`）。2008 年訪談：不可變物件只有一個狀態，可以自由共享、不需同步；做不到就盡量減少可變的部分（對應 Effective Java 第 3 版 Item 17） | [BL-API] slide 24；[BL-QA]；[EJ-TOC] |
| C19 | API 要小、做一件事 | Bloch：API 應該只做一件事並做好；難以命名通常是壞徵兆；拿不準就先不放（之後能加，但永遠不能移除）；概念重量比程式量重要；實作細節（磁碟／網路格式、例外）不能洩漏到 API | [BL-API] slides 13–15 |

---

## 3. 模組／介面深度與資訊隱藏

**Parnas（1972）的準則（依未驗證副本，見 §8）。** Parnas 比較兩種切法：依處理流程（flowchart）的步驟切模組，與依「困難或可能改變的設計決策」切模組。結論是幾乎總是不該從流程圖開始拆分；應該先列出困難或可能改變的設計決策，每個模組設計成對其他模組隱藏一個這樣的決策。因為設計決策跨越執行時序，模組通常不會對應到處理步驟 [P] Conclusion, p.1058。他也指出階層結構與「乾淨」的拆分是兩個獨立的性質 [P] p.1058。

**Ousterhout 的 deep / shallow。**
- 模組 = 介面（別人必須知道的）+ 實作。介面應比實作簡單得多，實作的改變才不會外溢 [OU-MD]。
- **深類別**：小介面、大量功能，例如 Unix 檔案 I/O 的幾個系統呼叫（open/read/write/seek/close）涵蓋各種裝置與檔案類型。**淺類別**：介面相對於提供的功能太複雜，例如鏈結串列——學會用它的成本可能高於它省下的 [OU-MD]。
- 「大小沒那麼重要」，200–2000 行的類別都可以，重要的是深度 [OU-MD]。
- **Classitis**：過度追求小類別，每個類別只加一點點功能，導致一堆淺類別；他以 Java 函式庫（Java I/O）為反例 [OU-MD]。
- 資訊隱藏是他眼中「軟體設計中最重要的單一觀念」；反面是**資訊洩漏**（實作細節出現在介面或後門依賴中）。用了 class 不保證有隱藏——私有變數也會洩漏 [OU-MD]。
- **時序拆分（temporal decomposition）**——依執行順序安排程式結構——是資訊洩漏最常見的原因之一，解法是把相關知識集中到一處 [OU-MD]。這與 Parnas 反對依流程圖拆分是同一個論點。
- **通用 vs 特化**：類別做得「有點通用」——滿足當前需求，但介面設計成也能用在別處——介面會更簡單、更深；但不要實作超出當前需要的功能 [OU-MD]。課程 2021 年版與書的第二版第 6 章標題為 "General-Purpose Modules are Deeper" [OU-BOOK]。
- **不同層，不同抽象**；紅旗：**pass-through method**（只轉呼叫、不增加抽象的方法）[OU-MD]。
- **把複雜度往下拉**（Martyr Principle）：讓少數模組開發者受苦，而不是成千上萬的使用者；簡單的 API 比簡單的實作更重要；常見情況要容易，使用者不必知道罕用功能 [OU-MD]。
- 實踐方法：同一個設計做兩次（design it twice）再比較，留意紅旗，透過 code review 修正 [OU-MD]。

**語言官方對「介面要小」的說法。**
- Go：一兩個方法的介面很常見，命名為方法名加 -er（`Reader`、`Writer`）[EG] Interfaces；Rob Pike 的 Go 諺語：介面越大，抽象越弱；`interface{}` 什麼都沒說 [GP]。
- Go *Generality*：如果某型別只為實作某介面而存在，就只匯出介面、建構子回傳介面值（如 `crc32.NewIEEE` 回傳 `hash.Hash32`）[EG] Generality。
- Martin ISP：多個客戶專屬介面好過一個通用介面 [DPDP]。

> 注意：Ousterhout 的「通用介面較深」與 Martin 的「多個客戶專屬介面好過一個通用介面」字面上方向相反，但談的是不同層次：前者是單一模組的介面不要為某個呼叫者量身訂做特殊方法；後者是不要強迫客戶依賴他們用不到的方法。兩份原文都沒有直接回應對方這一點，這是本研究的解讀。

---

## 4. 繼承 vs 組合

- **GoF**：「針對介面寫程式，而非針對實作」與「優先使用物件組合而非類別繼承」。Gamma 本人在 2005 年 Artima 訪談第 III 部確認這兩條原則出自 GoF 書的導論（訪問者 Venners 的說法，Gamma 沒有異議）[GAM]：
  - 只依賴介面，就與實作解耦；但「public」不等於「已發布」（published）——公開的東西不一定是你承諾給外界的介面。在 Java 中替介面加方法會弄壞既有實作者，所以抽象類別有時比較容易演進。
  - 繼承脆弱，因為子類別很容易對父類別的上下文做出假設；組合是把小物件插進大物件的「黑箱重用」。他稱 Strategy 模式是組合優於繼承的「原型範例」，並說十年後他仍認為這條原則成立。
  - 書中的確切頁碼**仍未驗證**（見 §8）。
- **Bloch（Effective Java 第 3 版 Item 18、19 的內容）**，依據 Bloch 本人的 Google Tech Talk 投影片 [BL-API] 與 2008 年 Oracle 訪談 [BL-QA]：
  - 子類別化意味著可替換（他直接引用 Liskov）；只有存在 is-a 關係時才繼承，否則用組合 [BL-API] slide 25。
  - 公開類別不應為了實作方便去繼承另一個公開類別；他舉的反例是 `Properties extends Hashtable`、`Stack extends Vector`，正例是 `Set extends Collection` [BL-API] slide 25。
  - 繼承破壞封裝（他引 Snyder 1986）：子類別對父類別的實作細節敏感。若允許繼承，要寫文件說明「自我使用」——方法之間如何互相呼叫；保守策略是所有具體類別都設為 `final`（正例 `AbstractSet`、`AbstractMap`）[BL-API] slide 26。
  - 書中的條目標題：Item 18「Favor composition over inheritance」、Item 19「Design and document for inheritance or else prohibit it」[EJ-TOC]。
  - 先前版本曾引用 EPFL 課程網站上的 Item 18 掃描檔；那不是出版社或作者發布的來源，已移除。原先依據它寫的「同套件內繼承安全、跨套件繼承具體類別危險」「forwarding 類別」等細節，Bloch 的投影片只涵蓋其中的 is-a 判斷、破壞封裝、文件化自我使用三點；其餘細節中，`InstrumentedHashSet`（p.87）、`ForwardingSet`／`InstrumentedSet`（p.90）以及 Item 19 的 `Super`／`Sub`（建構子呼叫可覆寫方法，pp.95–96）已於 2026-12-26 透過 Bloch 官方 GitHub repo [EJ-GH] 核對原始碼；「同套件內繼承安全、跨套件繼承具體類別危險」等散文敘述仍未驗證（見 §8）。
- **Google C++**：組合通常比繼承更合適；用繼承就用 public；區分介面繼承（純抽象基底類別）與實作繼承，不要濫用實作繼承 [GC] Inheritance。
- **Go**：沒有子類別化，只有嵌入（embedding）；被嵌入型別的方法被呼叫時，接收者是內部型別而不是外部型別，這是它與子類別化的重要差異 [EG] Embedding。
- **PEP 8**：不想被子類別撞名的屬性用雙底線（name mangling），主要用在設計來被繼承的類別 [PEP8]。
- **Meyer**：在同一份講稿中把繼承定義為「is-a」關係，並以「買還是繼承？」（buy or inherit）的問題討論何時該用客戶關係而非繼承 [MEY] slide 30。
- **LSP / DbC 是使用繼承時的正確性條件**：見 C4–C6。Bloch 的 is-a 測試（他自己也標注 Liskov）、Liskov 的行為子型別、Meyer 的轉包規則，是同一件事的三種講法——只有行為可替換時才繼承。

---

## 5. 錯誤處理

**Ousterhout：減少必須處理例外的地方** [OU-EX]；2015 年版講義內容相同，另外補充：丟例外前先想清楚呼叫者會怎麼處理，想像不出來就重新考慮這個錯誤 [OU-EH15]。
- 例外是複雜度與 bug 的主要來源：打斷正常控制流、難以復原與測試、很少觸發所以觸發時可能不正常運作；程式設計師還常常防禦性地亂丟例外、把問題往上推。
- 核心目標：減少必須處理例外的地方。
- 技巧：
  1. **Define errors out of existence**：重新定義操作語意，讓錯誤情況不存在（例：Tcl 刪除變數、Windows 刪除檔案、Java substring 的邊界檢查）。
  2. **Mask**：自動復原，不往外報。
  3. **Aggregate／collapse**：用同一段程式碼處理多種情況——提升（promotion，例：RAMCloud 把多種例外都當成伺服器當機）、延後報告（例：RPC 錯誤在 wait 時才報，不在 send 時）、依處理方式分組讓每類例外只在一處處理。好處是剩下的處理程式碼常被執行，因此會被測試到。
  4. **Crash**：沒有可行的復原方式時（例：malloc 記憶體耗盡）直接 panic，或丟一個只在最上層處理的 unchecked exception。
- 若必須報告：依呼叫者行為選擇——呼叫者幾乎總是需要這個資訊就用回傳值；呼叫者幾乎總是無法復原就用 unchecked exception。例外丟得越遠越好用；例外要帶具體的診斷資訊。
- 「Solve, don't punt」：能在模組內處理就處理，不要把例外推給呼叫者 [OU-MD]。

**其他權威。**
- PEP 20：錯誤不應默默被忽略，除非明確選擇忽略 [PEP20]。PEP 8：自訂例外繼承 `Exception` 而非 `BaseException` [PEP8]。
- Go：錯誤是值（`error` 介面）；錯誤字串要標出來源（操作或套件名前綴）；丟棄錯誤回傳值是「terrible practice」[EG] Errors。Go 諺語：不只是檢查錯誤，要優雅地處理它們 [GP]。
- .NET：驗證失敗丟 `ArgumentException` 或其子類；null 不被支援時丟 `ArgumentNullException`；不要用 `Enum.IsDefined` 做範圍檢查 [NP]。
- Meyer DbC：前置條件是呼叫者的責任，提供者可以假設它成立；斷言可在執行期監控 [DBC]。
- Bloch：用例外表示例外狀況，不要逼客戶用例外做流程控制；不要回傳需要特殊處理的值（回傳空集合而非 null）；錯誤要盡早回報 [BL-API] slides 30、36、38。

> 張力：Ousterhout 的 "define errors out of existence" 與 PEP 20 的 "Errors should never pass silently" 表面上衝突。Ousterhout 的講義把它定位為「重新定義語意，讓那個情況不再是錯誤」，而不是吞掉錯誤；講義同樣列出真正無法處理時要 crash 或報告。兩者不矛盾，但前者需要判斷哪些情況可以合法地重新定義。

---

## 6. 不同權威之間的分歧

| 議題 | 一方 | 另一方 | 來源 |
|------|------|--------|------|
| 函式長度／拆分 | Martin：非常短的函式；「One Thing」；寧可多拆 | Ousterhout：拆分要以減少讀者負擔為準；糾纏的方法應合併；「One Thing」在很多情況下是錯的；長方法若由獨立片段組成可以接受 | [DEB] Method Length；[OU-MD] |
| 中間立場 | Fowler：依「意圖 vs 實作」決定，不看行數 | Google：約 40 行時考慮拆，無硬上限 | [FL]；[GC] |
| 類別大小 | 一般教學（Ousterhout 引述）：類別要小 | Ousterhout：classitis；200–2000 行沒問題，深度才重要 | [OU-MD] |
| 註解 | Martin：對不必要的註解非常反感，偏好好名字 | Ousterhout：註解極其重要，是抽象的一部分，記錄程式碼無法表達的資訊 | [DEB] Comments |
| TDD | Martin：每個人本來就一行一行寫程式，一次一個測試不會妨礙設計；TDD 文獻強烈反對延後重構，重構過程本身會帶出設計洞見；設計思考可以在寫任何測試前進行；不重視設計的人用什麼紀律都不會設計 | Ousterhout：TDD 的單位是單一測試，但設計發生在類別與方法層次，所以 TDD 是一種極端的戰術式（tactical）程式設計；它保證開發者一開始寫出壞程式碼，而能運作的程式碼很難丟掉；他提出替代做法「bundling」——先設計、再寫一批程式碼、再為這批寫單元測試 | [DEB] Test-Driven Development |
| TDD 的共識 | 兩人都同意：單元測試不可或缺（尤其為了放心重構）；TDD 可以產出好設計；重構永遠需要；設計先於寫程式；兩種做法的最佳情況結果與測試覆蓋率相近 | 仍有分歧：TDD 是否打擊設計、兩種做法的平均與最差結果誰好；Martin 認為 TDD 因為較早發現問題可能稍微更有生產力 | [DEB] Test-Driven Development |
| 結語 | Martin：不同意 Ousterhout 的結論，但已把他的一些想法和這場討論納入 *Clean Code* 第二版 | Ousterhout：*Clean Code* 的核心問題是沒有聚焦在真正重要的事、沒有平衡設計取捨（過度拆分方法、拒絕英文註解、把測試當開發的基本單位） | [DEB] Closing Remarks |
| CQS | Meyer：嚴格分離，連「用函式讀輸入」也排除，改成先呼叫命令再讀查詢 | Fowler：盡量遵守，但 `pop` 這類例外有用 | [MEY]；[CQS] |
| Tell, Don't Ask | Hunt & Thomas：告訴物件做事 | Fowler：不用這條，擔心消滅所有查詢方法；資料與行為放一起只是眾多取捨之一（還有分層） | [TDA] |
| Accessor | Bloch：公開類別不應有公開欄位（常數除外）；書中為 Item 16 | PEP 8：簡單資料屬性直接公開，需要時再改 property（Python 的 property 讓這個改變不影響呼叫端，所以兩者的前提不同）；Go：getter 不加 Get | [BL-API] slide 16；[EJ-TOC]；[PEP8]；[EG] |
| 介面通用性 | Ousterhout：有點通用的介面較深 | Martin ISP：客戶專屬的小介面好過通用大介面（層次不同，見 §3 注意） | [OU-MD]；[DPDP] |
| 重用 vs 依賴 | 一般 DRY／Beck 的「無重複」 | Go 諺語：一點複製好過一點依賴 | [BDR]；[GP] |

雙方的共識（[DEB]）：模組化的價值在於減少程式設計師需要同時記住的東西；過度拆分是可能的，且 *Clean Code* 第一版對如何辨識它幾乎沒有指引。

---

## 7. 實務檢查清單

設計一個**函式**時：
1. 名字能不能說出「做什麼」而不必看實作？說不出來，通常是職責不清 [FL]。
2. 要讀懂它，是否必須同時讀另一個函式？是的話，考慮合併或重新切分 [DEB]。
3. 拆出去的部分是否能獨立命名、且比原函式做得少？不行就別拆 [DEB]。
4. 是否用回傳值而非輸出參數 [GC][RA][NP]？
5. 有沒有 bool 旗標參數？換成 enum 或自訂型別 [NP][RA]。
6. 參數型別是否是「最少衍生」、能滿足需求的最抽象型別 [NP][RA]？
7. 是否同時改狀態又回傳值？若可以，拆成命令與查詢 [MEY][CQS]。
8. 有副作用（I/O、資料庫、網路）的程式碼，能否推到外殼，讓決策邏輯成為純函式 [FCIS]？
9. 對外公開的函式是否驗證引數、盡早回報錯誤 [NP][RA][BL-API]？
10. 參數是否三個以內？有沒有一串同型別、容易被調換的參數 [BL-API]？
11. 是否回傳 null 或其他需要呼叫者特別處理的值？改回傳空集合等 [BL-API]。
12. 方法體內是否透過一連串呼叫深入別的物件的內部結構？只對自己的欄位、參數、自己建立的物件送訊息 [LHR88]。

設計一個**類別／模組**時：
1. 它隱藏了哪一個「可能改變的設計決策」？說不出來，可能是依流程步驟切出來的 [P][OU-MD]。
2. 介面相對實作夠不夠簡單？有沒有 pass-through 方法 [OU-MD]？
3. 是否有實作細節洩漏到介面（包括透過時序依賴）[OU-MD]？
4. 常見用法是否簡單？複雜度是否往下拉進模組內，而不是推給呼叫者 [OU-MD]？
5. 誰會要求它改變？若是兩群不同的人，考慮拆開 [SRP]。
6. 資料與操作它的行為是否放在一起？還是只是 getter/setter 的袋子 [ADM]？
7. 欄位與成員是否預設不公開？公開類別有沒有公開欄位 [PEP8][RA][BL-API]？
8. 能不能做成不可變？不行的話，狀態空間是否小且定義清楚 [BL-API][BL-QA]？
9. 要繼承嗎？先問「每個 B 真的都是 A 嗎？」，再問父類別是否為擴充而設計並寫明自我使用；否則用組合 [BL-API][GAM][GC]。
10. 子類別是否只放寬前置條件、只加強後置條件，並保住父類別的不變式與歷史性質 [DBC][LW]？
11. 介面是否小到客戶不必依賴用不到的方法？拿不準的功能先不放 [DPDP][EG][GP][BL-API]？
12. 錯誤：能否重新定義語意讓錯誤消失？能否在模組內遮蔽？剩下的錯誤是否集中在少數地方處理 [OU-EX]？
13. 至少做兩個設計比較過了嗎 [OU-MD]？

---

## 8. 未驗證／限制

已解決（2026-12-20 第二輪）：
- Ousterhout 的 deep module、資訊隱藏、define errors out of existence：已用他本人發布的 Stanford 課程講義（2018 Modular Design、2018 Exception Handling、2015 Error Handling）核對，內容一致。
- Effective Java Items 15、16、17、19 的內容：已用 Bloch 本人的投影片 [BL-API]（Google Research 發布）與 Oracle 官方訪談 [BL-QA] 核對。
- Meyer 的 CQS：已用 Meyer 本人的 ADFOCS 2003 講稿 [MEY] 核對。
- Law of Demeter：已用 Lieberherr、Holland、Riel 1988 年 OOPSLA 原論文 [LHR88]（作者所屬大學網站上的 ACM 版本）核對，並據此**更正**了 C11：先前引用 Guo 等人 2011 年 WCRE 論文重述的類別形式（該引用已從來源清單移除）漏了「M 呼叫的函式或方法回傳的物件」與「全域變數物件」也算作引數，也漏了論文附帶的三個限制。
- [DEB] TDD 段落：已讀完全文（字元 100,000 到結尾），§6 的 TDD 與結語列已補齊。

已部分解決（2026-12-26 追蹤核對，詳見 [unverified-sources-followup.md](unverified-sources-followup.md)）：
- **Effective Java Item 18／19 範例程式碼**：已透過 Joshua Bloch 官方 GitHub repo [EJ-GH] 核對 `InstrumentedHashSet`（p.87）、`ForwardingSet`／`InstrumentedSet`（p.90）與 Item 19 的 `Super`／`Sub`（pp.95–96）。

仍未驗證：
- **Ousterhout 書本原文**：作者與出版社（Yaknyam Press）沒有發布免費摘錄；書頁 [OU-BOOK] 只列版本資訊。本文件的 Ousterhout 主張都來自他的講義與辯論，書中的確切措辭與章節編號（除第 6 章標題外）、第二版新增內容沒有核對。Talks at Google 的演講沒有官方逐字稿。
- **GoF 兩條原則的頁碼（p.18、p.20）**：原則本身與「出自導論」已由 Gamma 訪談 [GAM] 確認；頁碼仍只見於 Citizendium／Wikipedia。Google Books 預覽遇到 CAPTCHA，沒有繞過；InformIT 與 O'Reilly 的官方試閱不含第 1 章或拒絕自動讀取。
- **Effective Java 書中的散文細節**：先前引用的 Item 18 掃描檔放在 EPFL 課程網站，不是出版社或作者發布的，已移除。Oracle Java Magazine 經出版社授權改寫的 Item 18／19 文章（2022）現在回傳 404。範例程式碼雖已由官方 repo [EJ-GH] 確認，但書中的「同套件內繼承安全、跨套件危險」等散文敘述仍未驗證；條目編號與標題只從 InformIT 目錄確認。
- **Kent Beck 的四條簡單設計規則**：Beck 本人的文字沒有找到可合法讀取的版本——*Extreme Programming Explained* 第 1 版 p.57（Fowler 所註）未讀；1999 年 IEEE Computer 文章與 Springer 論文需要登入；Beck 的電子報相關文章要付費；c2 wiki 的 XpSimplicityRules 頁面列出的規則沒有署名 Beck（Beck 只出現在討論中）。目前仍依 Fowler 的整理 [BDR]。
- **Meyer 的 *Object-Oriented Software Construction* 原書**未讀；CQS 依據的是他本人的講稿。DbC 讀的是 Eiffel Software（Meyer 創辦的公司）的介紹頁。
- **Lieberherr & Holland 1989 年 IEEE Software 論文**未讀（作者網站只列書目、沒有 PDF）；C11 依據 1988 年的 OOPSLA 版本，1989 年版是它的修訂版。
- **Tell, Don't Ask** 的 Hunt & Thomas 原文未讀，取自 Fowler 的說明。
- **Bernhardt** 只讀到 screencast 頁面的描述，影片本身與 "Boundaries" 演講未看。
- **[P] Parnas 1972 與 [DPDP] Martin 2000：標為未驗證**（2026-12-20 決定；2026-12-26 追蹤核對仍未解除）。Parnas 論文讀的是 TU/e 課程網站上的副本，ACM Digital Library（DOI 10.1145/361598.361623）回傳 HTTP 403 與 Cloudflare 機器人驗證（`Cf-Mitigated: challenge`），未繞過，亦未找到作者或所屬大學公開的全文。Martin 論文讀的是 SDSU 課程網站上的副本（objectmentor.com 原址已失效、Wayback Machine 無法讀取）；2026-12-26 檢查 `cleancoder.com`、`blog.cleancoder.com`、`github.com/unclebob`、`butunclebob.com` 仍未找到 2000 年原文。凡引用 [P] 或 [DPDP] 的主張（§2 C2–C4、C7、C8，§3 Parnas 段與 ISP，§6 介面通用性列，§7 第 1、11 項）都視為未驗證。要解除：Parnas 須由使用者透過瀏覽器在 ACM DL 核對；Martin 論文需找到作者或出版社發布的版本。
- .NET 設計指南頁面註明內容出自 2008 年第 2 版，可能過時；第 3 版未讀。
- Effective Go 頁面自述為 2009 年撰寫、不再主動更新。

---

## 來源

- [P] **（未驗證：非正式發布副本，見 §8）** D. L. Parnas, "On the Criteria To Be Used in Decomposing Systems into Modules," *Communications of the ACM* 15(12), Dec. 1972, pp. 1053–1058。讀的是 PDF 全文：https://wstomv.win.tue.nl/edu/2ip30/references/criteria_for_modularization.pdf
- [OU-MD] J. Ousterhout, CS 190 "Modular Design" 講義（Winter 2018）：https://web.stanford.edu/~ouster/cgi-bin/cs190-winter18/lecture.php?topic=modularDesign
- [OU-EX] J. Ousterhout, CS 190 "Exception Handling" 講義（Winter 2018）：https://web.stanford.edu/~ouster/cgi-bin/cs190-winter18/lecture.php?topic=exceptions
- [OU-EH15] J. Ousterhout, CS 190 "Error Handling" 講義（Spring 2015）：https://web.stanford.edu/~ouster/cgi-bin/cs190-spring15/lecture.php?topic=errorHandling
- [OU-BOOK] J. Ousterhout, *A Philosophy of Software Design* 書頁：https://web.stanford.edu/~ouster/cgi-bin/aposd.php ；課程主題列表：https://web.stanford.edu/~ouster/cgi-bin/cs190-winter21/lecture.php?topic=bookReview
- [DEB] J. Ousterhout & R. C. Martin, "A Philosophy of Software Design vs Clean Code"：https://github.com/johnousterhout/aposd-vs-clean-code/blob/main/README.md （段落：Method Length、Comments、Test-Driven Development、Closing Remarks；全文已讀）
- [DPDP] **（未驗證：非正式發布副本，見 §8）** R. C. Martin, "Design Principles and Design Patterns," 2000（objectmentor.com 原版；讀的是 SDSU 課程網站上的副本）：https://eli.sdsu.edu/courses/fall19/cs635/Principles_and_Patterns.pdf
- [SRP] R. C. Martin, "The Single Responsibility Principle," The Clean Code Blog, 2014-05-08：https://blog.cleancoder.com/uncle-bob/2014/05/08/SingleReponsibilityPrinciple.html
- [LW] B. Liskov & J. Wing, "A Behavioral Notion of Subtyping," *ACM TOPLAS* 16(6), Nov. 1994, pp. 1811–1841：https://www.cs.columbia.edu/~wing/publications/LiskovWing94.pdf
- [DBC] Eiffel Software, "Design by Contract — Introduction"：https://www.eiffel.com/values/design-by-contract/introduction/
- [MEY] B. Meyer, "Principles of Library Design: The Eiffel Experience," Lecture 1, ADFOCS Summer School 2003（Max Planck Institute 會議網站發布的講稿）：https://conferences.mpi-inf.mpg.de/adfocs-03/Slides/Meyer_1.pdf （slides 7、25–30）
- [CQS] M. Fowler, "CommandQuerySeparation"：https://martinfowler.com/bliki/CommandQuerySeparation.html
- [TDA] M. Fowler, "TellDontAsk"：https://martinfowler.com/bliki/TellDontAsk.html
- [ADM] M. Fowler, "AnemicDomainModel," 2003-11-25：https://martinfowler.com/bliki/AnemicDomainModel.html
- [FL] M. Fowler, "FunctionLength," 2016-11-30：https://martinfowler.com/bliki/FunctionLength.html
- [EF] M. Fowler, Refactoring catalog, "Extract Function"：https://refactoring.com/catalog/extractFunction.html
- [BDR] M. Fowler, "BeckDesignRules"：https://martinfowler.com/bliki/BeckDesignRules.html
- [FCIS] G. Bernhardt, "Functional Core, Imperative Shell," Destroy All Software, 2012-07-12：https://www.destroyallsoftware.com/screencasts/catalog/functional-core-imperative-shell
- [LOD] K. Lieberherr, Law of Demeter 頁面：https://www.ccs.neu.edu/home/lieber/LoD.html （引用 Lieberherr & Holland, "Assuring Good Style for Object-Oriented Programs," *IEEE Software*, Sept. 1989, pp. 38–48）
- [LHR88] K. Lieberherr, I. Holland, A. Riel, "Object-Oriented Programming: An Objective Sense of Style," *OOPSLA '88 Proceedings*, pp. 323–334（ACM 版本，放在作者所屬 Northeastern 的 Demeter 專案網站）：https://www2.ccs.neu.edu/research/demeter/papers/law-of-demeter/oopsla88-law-of-demeter.pdf ；連結出處：https://www2.ccs.neu.edu/research/demeter/biblio/LoD-Checkers-2002.html
- [GAM] B. Venners, "Design Principles from Design Patterns: A Conversation with Erich Gamma, Part III," Artima, 2005-06-06：https://www.artima.com/articles/design-principles-from-design-patterns
- [BL-API] J. Bloch, "How to Design a Good API and Why it Matters"（Google Tech Talk 投影片，Google Research 發布）：https://static.googleusercontent.com/media/research.google.com/en//pubs/archive/32713.pdf
- [BL-QA] J. J. Heiss, "More Effective Java With Google's Joshua Bloch," Oracle Technical Article, Oct. 2008（Bloch 的訪談；條目編號為第 2 版：Item 13 accessibility、Item 15 mutability）：https://www.oracle.com/technical-resources/articles/javase/bloch-effective-08-qa.html
- [EJ-TOC] *Effective Java* 3rd ed. 目錄（InformIT；Item 15 p.73、Item 17 p.80、Item 18 p.87、Item 19 p.93）：https://informit.com/store/effective-java-9780134686059 ；https://www.informit.com/store/effective-java-9780134685991
- [EJ-GH] J. Bloch, *effective-java-3e-source-code* 官方 GitHub repository（Item 18：`InstrumentedHashSet.java` p.87、`ForwardingSet.java` p.90、`InstrumentedSet.java` p.90；Item 19：`Super.java` p.95、`Sub.java` p.96）：https://github.com/jbloch/effective-java-3e-source-code
- [PEP8] PEP 8 – Style Guide for Python Code：https://peps.python.org/pep-0008/ （Designing for Inheritance；Programming Recommendations）
- [PEP20] PEP 20 – The Zen of Python：https://peps.python.org/pep-0020/
- [EG] Effective Go：https://go.dev/doc/effective_go （Names；Interfaces；Generality；Embedding；Errors）
- [GP] Go Proverbs（Rob Pike, Gopherfest SV 2015）：https://go-proverbs.github.io/
- [RA] Rust API Guidelines Checklist：https://rust-lang.github.io/api-guidelines/checklist.html
- [GC] Google C++ Style Guide：https://google.github.io/styleguide/cppguide.html （Write Short Functions；Inputs and Outputs；Inheritance；Structs vs. Classes；Function Overloading；Default Arguments）
- [NP] Microsoft, Framework Design Guidelines — Parameter Design：https://learn.microsoft.com/en-us/dotnet/standard/design-guidelines/parameter-design （總覽：https://learn.microsoft.com/en-us/dotnet/standard/design-guidelines/）
