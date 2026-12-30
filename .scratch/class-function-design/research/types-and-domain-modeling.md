# 型別設計與領域建模：用型別守規則、Value Object／Entity、Aggregate 邊界

調查日期：2026-12-23。研究問題（第四輪，延伸）：
1. 資料有規則要守時，該用型別的形狀（sum type、enum、record）讓錯誤的組合寫不出來，還是用建構子與類別不變式（封裝）來守？
2. 一組值什麼時候該成為自己的 Value Object，什麼時候需要身分而成為 Entity？
3. 哪些物件要一起修改（Aggregate），邊界怎麼畫？

本文件延續 [class-and-function-design.md](class-and-function-design.md)（下稱「主文件」）與 [object-vs-function-and-splitting.md](object-vs-function-and-splitting.md)（下稱「第二文件」）的格式與來源代號。表達問題、Data Clump、Data Class、Primitive Obsession、貧血領域模型、Hickey 與 Fowler 對「資訊要不要包成物件」的分歧，前兩份已寫過，這裡只連回去（第二文件 §1.3–§1.5、§4；主文件 C9）。

只採用作者本人、官方或出版社發布的來源。引文都很短，其餘是改寫。標示「未驗證」的內容沒有讀到這類來源。

---

## 0. 結論摘要

- **資料有規則要守，不一定要用封裝。** 第二文件的結論是「有不變式要守就用類別」；本輪補上另一條路：先問這條規則能不能用**型別的形狀**表達——各狀態各自帶自己的欄位（sum type／discriminated union／sealed + record），讓非法組合根本建構不出來（Minsky、Wlaschin、Rust Book、TypeScript Handbook）。形狀表達不了的規則（範圍、格式、跨欄位算式），才退到**建構子驗證加隱藏建構子**（smart constructor、compact constructor、私有建構子）（King、Wlaschin、JEP 395）。
- **兩者的信任位置不同。** 形狀守規則時，信任的是型別檢查器；建構子守規則時，信任的是定義那個型別的模組——它必須被審查與測試（King "Names are not type safety"）。所以能用形狀就用形狀，用建構子時把受信任的程式碼縮到最小。
- **「驗證」要變成「解析」：** 在系統邊界把鬆散的輸入轉成更精確的型別，並回傳那個型別，而不是檢查完就丟掉結果；之後的程式碼就不必再檢查（King "Parse, don't validate"）。
- **Value Object vs Entity 的判準是「你在乎的是值還是身分」。** 只在乎屬性與邏輯 → Value Object，做成不可變、操作無副作用；必須在屬性改變後仍能認出「同一個」 → Entity，類別保持簡單、聚焦於身分與生命週期（Evans DDD Reference）。同一個概念可以依情境不同而歸類不同（Fowler 舉地址為例）。
- **能做成 Value Object 就做成 Value Object。** 部件能整個替換、不必自己隨時間改變 → 用值，不用 Entity（Vernon）。Evans 也建議把複雜邏輯盡量搬進 Value Object 的無副作用函式。
- **Aggregate 的邊界由「真正的不變式」決定，不由物件關聯決定。** 必須在同一個交易內保持一致的東西放在一起，其他的用 ID 參照、以最終一致（eventual consistency）處理；Aggregate 盡量小（Evans、Vernon 的四條規則）。分不清要即時還是最終一致時，問「讓資料一致是誰的工作」（Vernon 轉述 Evans）。
- 主要分歧：DDD 的 Entity／Value Object 是帶行為的物件（Evans、Fowler），函數式 DDD 則以型別加函式表達同一套概念，並警告不要讓類別階層扭曲領域（Wlaschin）；Java record 把資料做成「透明」載體，放棄了封裝表示法的自由（JEP 395），這和 Fowler 對純資料類別的疑慮方向相反。

---

## 1. 用型別守規則 vs 用封裝守規則

### 1.1 「讓非法狀態無法表示」是什麼

| 來源 | 例子 | 改寫前 | 改寫後 |
|---|---|---|---|
| Minsky, "Effective ML Revisited"（2011-03-09） | 網路連線狀態 | 一個 record：狀態 enum 加一堆 option 欄位（上次 ping 時間、session id、斷線時間…），很多欄位只在某些狀態下才有意義 | 每個狀態一個 record，狀態 variant 直接帶著該狀態的 record；外層只留狀態與伺服器 [MIN] |
| Wlaschin, "Making illegal states unrepresentable"（2013-01-14） | 聯絡人「至少要有 email 或郵寄地址其中之一」 | 兩欄都必填太嚴，兩欄都 option 又允許「兩者皆無」 | 三個 case 的 union：EmailOnly、PostOnly、EmailAndPost；「兩者皆無」寫不出來 [W-ILL] |
| Wlaschin, "Making state explicit"（2013-01-16） | email 是否已驗證、訂單是否已付款／出貨 | `IsEmailVerified: bool`；`PaidDate`、`ShippedDate` 等 option 欄位 | 每個狀態一個 case，只帶該狀態需要的資料；狀態轉移寫成函式 [W-STATE] |
| Rust Book §6.1 | IP 位址 | struct：`kind` 欄位加 `address` 字串 | enum 各 variant 直接帶資料，且各 variant 可帶不同型別與數量的資料 [RUST] |
| TypeScript Handbook, Narrowing | 圖形 | 一個 interface：`kind` 加 `radius?`、`sideLength?`；檢查 `kind` 之後仍被報「可能是 undefined」，只能用 `!` 硬壓 | `Circle | Square` 各自必填自己的欄位；以 `kind` 收窄（narrowing）後不需要 `!` [TSN] |

- 這句話的出處：目前讀到最早的一手文字是 Minsky 2010-04-22 的 Jane Street 部落格文章 "Effective ML"。文中說他幾週前在 Northeastern 與 Harvard 客座講授如何有效地用 ML 寫程式，並列出九條心得，"Make illegal states unrepresentable" 是第三條，前後是 "Create uniform interfaces" 與 "Code for exhaustiveness" [MIN-2010]。2011-03-09 的 "Effective ML Revisited" 以同一句話為小節標題，補上連線狀態的程式碼例子 [MIN]。Wlaschin 明說這句話借自 Minsky [W-ILL]。是不是 Minsky 首創，只有他自己的推文可證，而那則推文只見於第三方轉引（見 §6）。
- **共同信號**（綜合上表）：
  - 一個 `kind`／`status`／`type` 欄位，加上幾個「只在某種 kind 下才有值」的 nullable／optional 欄位。
  - 布林旗標代表狀態（Wlaschin：看到這種旗標，多半就是在處理狀態 [W-STATE]）。
  - 程式中到處是 `!`、`.Value`、`error "impossible"` 之類「我知道這裡一定有值」的斷言 [TSN][W-ILL][PDV]。
  - 兩個欄位「至少要有一個」或「恰好一個」。

### 1.2 「Parse, don't validate」：把檢查結果留在型別裡

King（2019-11-05）[PDV]：
- 驗證（validate）檢查一個性質後丟掉結果；解析（parse）把較鬆散的輸入轉成較精確的輸出型別，保留「已經檢查過」這件事。例：`validateNonEmpty :: [a] -> IO ()` 與 `parseNonEmpty :: [a] -> IO (NonEmpty a)` 做同樣的檢查，差別只在回傳型別。
- 讓函式變成 total 有兩個方向：放寬回傳（回傳 `Maybe`，把檢查推給每個呼叫者），或**加強參數**（只接受 `NonEmpty`，檢查只做一次）。她偏好後者。
- 檢查散落在處理流程各處，是 LangSec 所稱的 shotgun parsing：無效輸入可能在部分已被處理之後才被發現。
- 她的建議（改寫）：用能讓非法狀態無法表示的資料結構；在系統邊界就轉成最精確的表示，但不要提早到超過需要；不要為了正在寫的函式加 `Bool` 欄位；對「主要工作是丟錯誤、回傳 `m ()`」的函式保持懷疑；避免非正規化資料，必要的重複藏在抽象邊界後面；型別表達不了時，用 newtype 加 smart constructor 模擬解析器。
- **她自己的限制**：有時用型別表達某性質就是不切實際（例如整數範圍）；為了消除一個 `error "impossible"` 就重構整個程式通常不值得；這些是理想，不是硬性要求。

Wlaschin 的 F# 版本把同樣的想法用在工作流程：`ValidateOrder = UnvalidatedOrder -> Result<ValidatedOrder, ValidationError list>`，未驗證與已驗證是兩個不同型別，可能失敗寫進簽章 [DMMF-MOD] pp.7–9。

### 1.3 形狀守不住時：建構子與封裝

| 機制 | 做法 | 來源 |
|---|---|---|
| Smart constructor + 不匯出建構子 | newtype 包住原始型別，只匯出會驗證的建構函式 | [PDV][NTS] |
| F# single-case union + 簽章檔 | `EmailAddress`、`ZipCode` 各自一個型別避免混用；驗證放在建構時，回傳 option 或 result；用 `.fsi` 簽章檔讓型別不透明，呼叫者只能走公開的建構函式；建構後不可變，不怕之後被改 | [W-SCU] |
| Java record compact constructor | `record Range(int lo, int hi) { Range { if (lo > hi) throw ... } }`：建構子專注驗證與正規化 | [JEP395] |
| 類別不變式 | 主文件 C6：不變式約束所有公開方法 | 主文件 [DBC] |
| DDD Assertions | 寫出操作的後置條件與類別、Aggregate 的不變式；語言無法直接寫出時，寫成自動化單元測試 | [DDDR] p.22 |
| Python `NewType` | 只是給型別檢查器看的「不同型別」，官方說用途是幫忙抓邏輯錯誤；執行時就是傳回原值的 callable，不做任何檢查 | [PYT] |
| Python `@dataclass(frozen=True)` + `__post_init__` | `frozen=True` 讓賦值欄位時丟出 `FrozenInstanceError`，但官方明說 Python 無法建立真正不可變的物件，只是「模擬」；`__post_init__` 由產生的 `__init__` 呼叫，官方說的用途是計算依賴其他欄位的值，**沒有**明說用於驗證（拿來驗證是常見用法，但屬推論） | [PY-DC] |

King 把兩者分成**內在**（intrinsic，形狀本身讓非法值不存在）與**外在**（extrinsic，規則在驗證函式裡，型別系統看不見）的安全 [NTS]（2020-11-01）：
- 外在安全依賴「定義模組正確」，所以那個模組要被審查與測試（如 property-based testing）；它不構成不變式成立的證明。
- 下游失去窮舉檢查（exhaustiveness），可能仍需要執行期的 `error` 分支。
- 邊界容易外洩：自動衍生的實例（如 `Read`、`Generic`）可能讓使用者繞過建構子。
- 應用程式碼的邊界會隨修改而侵蝕，所以她建議在可行時都用「構造即正確」。
- 只包一層、到處立刻拆開的 newtype 是「安全毯」（security blanket），不如直接用原型別或別名。

### 1.4 語言支援對照（官方文件）

| 語言 | sum type 的寫法 | 窮舉檢查 | 執行期強制？ | 來源 |
|---|---|---|---|---|
| Rust | `enum`，各 variant 可帶不同資料；`Option<T>` 取代 null，`Option<i8>` 與 `i8` 不能直接相加 | `match` | 編譯期 | [RUST] |
| TypeScript | 共用字面量屬性的 union（discriminated union） | `default` 分支賦值給 `never`，漏掉 case 就報錯 | 只在編譯期 | [TSN] |
| Python | `X | Y`、`Literal[...]`、`NewType` | `match` 的 `case _:` 呼叫 `typing.assert_never(x)`（3.11 起）：型別檢查器發現這行可達就報錯；執行期被呼叫時丟出例外 | **否**：執行期不強制型別註記，`NewType` 只由靜態檢查器檢查 | [PYT] |
| Java | `sealed` 介面 + `record` 實作；JEP 409 稱這個組合「有時被稱為」代數資料型別 | JEP 441（JDK 21）與 JLS SE 21 §14.11.1.1／§14.11.2／§15.28.1：`switch` 表達式與 enhanced `switch` 陳述式必須窮舉，sealed 階層可以不寫 `default`；JEP 440（JDK 21）：record pattern 可巢狀解構，且參與窮舉判斷 | 編譯期；執行期若遇到編譯後才新增的子類別（且選擇器非 `null`），丟出 `MatchException`（JLS §14.11.3） | [JEP409][JEP395][JEP441][JEP440][JLS21-14][JLS21-15] |

- JEP 409（JDK 17）的動機：enum 適合「固定數量的值」，sealed 適合「固定數量的**種類**」；當目的是「建模替代方案」而不是程式碼重用時，超類別應該「廣泛可存取但不廣泛可擴充」[JEP409]。這和第二文件 §1.1 的表達問題直接相關：sealed 等於宣告「種類固定」，因此選擇了「容易新增操作」的那一側。
- JEP 395（JDK 16）：record 是不可變資料的「透明載體」，可視為具名 tuple；目標是「把資料當資料建模」，而不是減少樣板；代價是放棄「讓 API 與內部表示法脫鉤」的自由 [JEP395]。
- JEP 441 的結論：能窮舉時，**不寫 match-all（`default`）的窮舉 switch 比寫了的好**。手寫 `default` 不只煩人，還有害：漏掉的 case 要到執行期才發現；之後有人新增一個常數或子類別，有 `default` 的 switch 會把這個錯誤掩蓋掉，沒有 `default` 的則在下次重新編譯時就報錯 [JEP441]。這是「形狀守規則」在新增變體時的具體好處；TypeScript 的 `never`、Python 的 `assert_never` 是同一個做法。

### 1.5 判讀：形狀還是封裝？

本研究的綜合（不是任何單一來源的原話）：

| 規則的類型 | 優先用 | 理由／來源 |
|---|---|---|
| 「在某狀態下才有某欄位」、「恰好一個」、「至少一個」 | 形狀：sum type 各 case 帶自己的資料 | [MIN][W-ILL][W-STATE][TSN] |
| 同一個原始型別、不同意義（email vs zip、userId vs orderId） | 包一層具名型別 | [W-SCU][PYT]；Fowler 的 Primitive Obsession 見第二文件 [SM] |
| 值的範圍、格式、跨欄位算式（`lo <= hi`） | 建構子驗證 + 不讓別人繞過建構子 | [PDV] 限制段、[JEP395]、[W-SCU] |
| 跨多個物件、要在修改時一起維持的規則 | Aggregate 根負責（§3） | [DDDR] p.16 |
| 狀態很少影響領域邏輯、狀態轉移發生在程式外、規則常變 | 不值得用型別編碼 | Wlaschin 自己的限制 [W-STATE] |

這張表也是第二文件 §1.5「資料有不變式就用類別」的修正：**有不變式，先試著用形狀表達；表達不了，才需要封裝**。兩條路可以並用：Value Object 常常就是「不可變 record + 驗證過的建構子」。

---

## 2. 什麼時候做成 Value Object／Entity

### 2.1 Evans 的定義（DDD Reference 2015）

- **Entity**：有一條跨越時間、常跨越不同表示法的身分線，即使屬性改變也必須被認出是同一個；認錯身分會造成資料損壞。做法：把身分當成定義的核心；類別保持簡單、聚焦於生命週期與身分；定義一個能區分每個物件的方式（外部給的或系統產生的 ID），而且要對應模型中的身分區分。模型必須定義「什麼叫同一個東西」[DDDR] p.11。
- **Value Object**：描述或計算某事物的特徵，沒有概念上的身分。替不需要身分的東西加上身分，會傷效能、增加分析工作、讓所有物件看起來一樣。做法：只在乎屬性與邏輯時，歸為 Value Object；讓它表達屬性的意義並給它相關功能；視為不可變；所有操作都是無副作用的函式 [DDDR] p.12。
- **Service**：有些領域概念「不是一個東西」；硬塞給 Entity 或 Value Object 會扭曲它們或製造無意義的人工物件，這時用獨立的 service 操作 [DDDR] p.14。
- **Side-Effect-Free Functions**：盡量把邏輯放在無副作用的函式裡，命令（改變狀態）保持非常簡單、不回傳領域資訊；有適合的概念時，把複雜邏輯搬進 Value Object [DDDR] p.21。
- **Closure of Operations**：回傳型別與參數型別相同的操作（如金額 + 金額 = 金額），最常用在 Value Object；Entity 一般不會是計算的結果 [DDDR] p.24。

Fowler 的整理 [F-EC]（2005-12-14）：Entity 通常不覆寫相等比較；Value Object 以屬性決定相等、應該不可變，要「改」就換一個新的。他承認這三類很難精確定義，並提醒 "Entity" 常被誤用為資料庫資料表。

Wlaschin 在函數式語言中的寫法（他的演講 "Domain-driven design with the F# type system" 的官方範例程式碼 [W-DDD]）：
- Value Object 就是 F# record：兩個內容相同的 `PersonalName` 預設就相等，不必寫相等比較。
- Entity 有兩種寫法。一種是 `[<CustomEquality>]` 並覆寫 `Equals`，只比較 `Id`。另一種是 `[<NoEquality>]` 完全禁止相等比較，要比就明確比 `Id`；需要時另加 `Version` 欄位。
- Entity 可以用不可變 record 加 `with` 產生新版本，也可以用 `mutable` 欄位。
- 把 `[<NoEquality>]` 的 Entity 放進 `[<StructuralEquality>]` 的 Value Object 會編譯失敗，也就是由編譯器擋下「值裡面放 Entity」。
- 範例程式碼沒有 Aggregate 的例子。

### 2.2 決策信號

| 問題 | 答「是」→ | 來源 |
|---|---|---|
| 兩個屬性完全相同的實例，可以互換嗎？ | Value Object | [DDDR] p.12、[F-VO] |
| 屬性全變了，仍必須認出是「同一個」（客戶改名、訂單改地址）？ | Entity | [DDDR] p.11 |
| 這個部件需要自己隨時間改變，還是改變時整個換掉就好？能整個換掉 | Value Object | [VV1] p.5 |
| 一個原始型別（字串、數字）承載了領域意義或格式規則？ | 包成 Value Object：更明確、可驗證、避免無意義操作（如對 ID 做算術） | [F-VO]；第二文件 Primitive Obsession [SM] |
| 幾個值總是一起出現（start/end、金額/幣別）？ | Value Object（Range、Money） | [F-VO]；第二文件 Data Clump [DC] |
| 某個操作不屬於任何 Entity 或值？ | Service，不要硬塞 | [DDDR] p.14 |
| 業務專家把兩個結構相同的東西當不同的東西講（帳單地址 vs 收件地址）？ | 分成兩個型別，即使結構一樣 | [DMMF-MOD] p.5 |

- **情境決定分類**：Fowler 說要不要把某物當值「取決於你的情境」，郵寄地址兩種都可能 [F-VO]（2016-11-14）。Value Object 最適合小物件；大結構只有在沒有概念身分、也不需要以參照共享時才適合。小的 Value Object 常被忽略。
- **為什麼要不可變**：Fowler 的 aliasing 例子——兩個變數指向同一個可變的 `Date`，改派對日期連退休日期也被改了；不可變是主要防線 [F-VO]。這和 Evans 的「視為不可變」、JEP 395 的「預設不可變」一致。
- **Vernon 的經驗數據**（轉述 Niclas Hedhman 的專案）：約 70% 的 Aggregate 只有一個根 Entity 加上一些值型屬性，其餘 30% 只有兩到三個 Entity；他強調這不是普遍比例 [VV1] p.5。

---

## 3. Aggregate 邊界怎麼畫

### 3.1 定義

- Evans：有複雜關聯的模型很難保證修改的一致性；物件會因為概念上屬於自己一部分的其他物件被改而「措手不及」。做法：把 Entity 與 Value Object 聚成 Aggregate，各選一個 Entity 當根；外部只能持有根的參照（內部成員的參照只能在單一操作內暫用）；為整個 Aggregate 定義性質與不變式，由根（或指定的框架機制）負責執行；以同樣的邊界管理交易與分散——邊界內同步套用一致性規則，跨邊界非同步更新 [DDDR] p.16。
- Evans 也說：如果這些設計決定沒有被 Aggregate 邊界好好引導，就重新考慮模型，可能有新的領域洞見 [DDDR] p.16。
- Fowler [F-AGG]（2013-04-23）：Aggregate 是可當成一個單位處理的一群領域物件（例：訂單與訂單項目）；交易不應跨越 Aggregate 邊界；Aggregate 是領域概念（訂單、門診、播放清單），不是泛用的集合。

### 3.2 Vernon 的四條規則（Effective Aggregate Design, 2011）

| 規則 | 內容（改寫） | 來源 |
|---|---|---|
| Model True Invariants in Consistency Boundaries | 先找出真正的不變式——必須在交易內**即時**一致的業務規則（例：`c = a + b`）；只有這些決定哪些物件要聚在一起。Aggregate 就是交易一致性的邊界 | [VV1] p.3 |
| Design Small Aggregates | 只放根 Entity 和最少的屬性／值型屬性——「必要的，不多」。必要的是那些必須與其他屬性一致的，即使業務專家沒明說（例：產品名稱與描述）。大 Aggregate 傷效能與擴充性，且並行修改時交易更容易衝突 | [VV1] pp.4–5 |
| Reference Other Aggregates by Identity | 用 ID（如 `ProductId`）參照其他 Aggregate，不持有物件參照；Aggregate 因此自然變小、載入更快 | [VV2] p.2 |
| Use Eventual Consistency Outside the Boundary | 一個命令若需要在其他 Aggregate 上執行業務規則，用最終一致（事件、批次）；先問業務專家能否容忍延遲，他們常比開發者更能接受 | [VV2] pp.2–3 |

- **「不要相信每個 use case」**：use case 要求在單一交易內維持一致，不代表就該那樣做；常能改用 Aggregate 之間的最終一致，必要時改寫 use case 並寫明可接受的延遲 [VV1] pp.5–6。
- **「這是誰的工作？」**（Vernon 轉述與 Evans 的討論）：如果讓資料一致是執行這個 use case 的使用者的工作，試著做成交易一致；如果是別的使用者或系統的工作，允許最終一致。這能揭露真正需要交易一致的不變式 [VV2] p.3。
- **打破規則的理由**：使用者介面的批次操作方便性、缺少訊息或背景處理等技術機制、全域交易的要求、查詢效能 [VV2] p.4。
- Part III 示範：團隊為了縮小每個 Aggregate，反覆追問 BacklogItem 與 Task 之間是否真有不變式，並估算記憶體與並行使用情境，再決定邊界 [VV3]。
- **2013 年書中版本（《Implementing Domain-Driven Design》第 10 章，InformIT 發布的線上試閱）**：四條規則、「這是誰的工作」（同樣歸功於與 Evans 的討論）、打破規則的理由都保留，DDD p.128 的引文也在 [IDDD-10]。書中另外補充了以下幾點：
  - 章首區分真正的不變式與「假不變式」（false invariants），後者是開發者強加的人工限制。
  - Implementation 一節：每個根要有全域唯一的身分；能用 Value Object 就不要把內部部件做成 Entity。
  - 用戶端不應伸手進內部部件，也不應替它們決定狀態變化，應對根下命令，再由根委派給部件；這裡套用的是 Tell, Don't Ask 與 Law of Demeter（見主文件）。
  - 一般不要把 Repository 或 Domain Service 注入 Aggregate，改由 Application Service 查好後傳給命令方法。
  - 只替根做版本控制不一定能偵測到內部部件的修改，處理樂觀並行時要另外設計。

### 3.3 和「什麼時候拆成另一個物件」的關係

第二文件 §2 的拆分信號（Data Clump、Feature Envy、Divergent Change、Ousterhout 的共享資訊）是**類別層級**的；Aggregate 加上一個更強的、**交易層級**的判準：
- 會「一起改」的定義，從「常在同一次需求變更中一起被改程式碼」（Beck 的凝聚度，第二文件 [KB-COH]）變成「執行期必須在同一個交易內一起維持正確」。
- 本研究的解讀：前者決定類別怎麼分，後者決定哪些物件由同一個根把關、哪些只用 ID 互相參照。兩者不一定一致，例如兩個類別可以凝聚地放在同一個模組，卻屬於不同的 Aggregate。

---

## 4. 分歧

| 議題 | 一方 | 另一方 | 來源 |
|---|---|---|---|
| 領域模型的載體 | Evans／Fowler：Entity 與 Value Object 是帶行為的物件；把行為搬進資料旁邊（主文件 C9 貧血模型） | Wlaschin：用型別（AND／OR）加函式建模同一套 DDD 概念；工作流程是函式型別；警告「類別驅動設計」會引入領域裡不存在的人工基底類別（如 `OrderBase`）；Entity／Value Object 的區分改由相等比較的屬性（`CustomEquality`／`NoEquality`）表達 | [DDDR][F-EC][ADM]；[DMMF-UND] p.6、[DMMF-MOD]、[W-DDD] |
| 規則由誰守 | 封裝：類別不變式、Aggregate 根負責、Assertions | 型別形狀：讓非法狀態寫不出來；King 認為建構子驗證只是外在安全，不是證明 | [DBC][DDDR]；[MIN][PDV][NTS] |
| Value Object vs 純 record | Evans：Value Object 要表達屬性的意義並「給它相關功能」；Fowler 的 Data Class smell | JEP 395：record 是透明的資料載體，「把資料當資料」，放棄表示法封裝；Hickey／Clojure：資訊就是資料 | [DDDR] p.12、[SM]；[JEP395]、[CLJ] |
| 資料要多嚴格的模型 | Minsky／King／Wlaschin：盡量精確，在邊界就解析 | Wlaschin 自己的序言：半結構化資料不適合剛性模型，改用 map，並指向 Clojure 社群的做法；Hickey 的立場見第二文件 | [MIN][PDV]；[DMMF-PRE] p.vii、[CLJ] |
| 一致性的預設 | 傳統 DDD 偏交易一致 | CQRS 偏最終一致；Vernon 認為兩者都只是技術偏好，應以「誰的工作」決定 | [VV2] p.3 |
| 型別編碼值不值得 | Minsky、King 的原則 | Wlaschin：會增加複雜度；狀態不影響領域邏輯或規則常變時不要用；King：只為消除一個 impossible 不值得 | [W-STATE][PDV] |

**縮小距離的地方**：
- Evans 本人要求 Value Object 不可變、操作無副作用，並建議把邏輯盡量放進無副作用函式 [DDDR] pp.12、21——這已經是函數式的做法；DDD 與函數式建模真正的差異在「行為掛在物件上」還是「獨立函式對型別做模式比對」，對應的正是第二文件 §1.1 的表達問題取捨。
- Fowler 也說 DDD 的核心概念是概念性的，適用任何程式設計方式 [F-DDD]（2020-04-22）。
- 第二文件 §1.5 的結論「分界在資料是否有自己的不變式與行為」仍成立；本輪的補充是：不變式可以由形狀承擔，於是「有不變式」不必然推出「要封裝成類別」，一個不可變 record 加 sum type 就可能足夠。原文中 Evans 與 Wlaschin、Fowler 與 King 都沒有直接回應對方。

---

## 5. 決策清單

**用型別還是用封裝守規則？**
1. 有沒有「某種狀態下才有值」的 nullable 欄位、代表狀態的布林旗標、或「至少一個／恰好一個」的規則？有 → 改成 sum type，每個 case 帶自己的資料 [MIN][W-ILL][W-STATE][TSN]。
2. 程式裡有沒有 `!`、`.Value`、"impossible" 斷言？有 → 型別比實際規則寬，收緊它 [TSN][PDV]。
3. 有沒有回傳 void、只會丟錯誤的檢查函式？有 → 改成回傳更精確型別的解析函式，在邊界做一次 [PDV][DMMF-MOD]。
4. 規則是範圍、格式或跨欄位算式（形狀表達不了）？→ 驗證過的建構子，並確保沒有繞過建構子的路徑；這段程式碼要測試 [NTS][W-SCU][JEP395]。
5. 用的語言在執行期不檢查型別（Python、TypeScript）？→ 邊界資料仍需要執行期解析，型別註記只保護內部 [PYT][TSN]。
6. 型別編碼的成本是否大於收益（狀態不影響邏輯、規則常變、轉移發生在系統外）？是 → 不要 [W-STATE]。

**Value Object 還是 Entity？**
7. 屬性相同的兩個實例可以互換嗎？可以 → Value Object [DDDR][F-VO]。
8. 屬性改變後仍要認出「同一個」嗎？要 → Entity，並明確定義身分 [DDDR]。
9. 部件改變時能整個替換嗎？能 → Value Object [VV1]。
10. 原始型別帶有意義或規則、或幾個值總一起出現？→ 包成不可變的 Value Object，把相關計算搬進去 [F-VO][DDDR]；另見第二文件 [DC][SM]。
11. 這個操作不屬於任何 Entity 或值？→ Service [DDDR]。

**Aggregate 邊界？**
12. 哪些規則必須在**同一個交易內**立即成立？只把這些涉及的物件放在同一個 Aggregate [VV1][DDDR]。
13. 讓這份資料一致，是執行這個操作的使用者的工作嗎？是 → 交易一致；否 → 最終一致 [VV2]。
14. 外部是否持有內部成員的參照？是 → 改成只參照根 [DDDR][F-AGG]。
15. 是否用物件參照連到另一個 Aggregate？→ 改用 ID [VV2]。
16. Aggregate 是否大到並行修改常衝突、載入很慢？→ 縮小，把不需要即時一致的部分拆出去 [VV1][VV3]。
17. 邊界很難畫、交易與分散的決定處處彆扭？→ 回頭檢查模型，可能漏了一個概念 [DDDR] p.16。

---

## 6. 未驗證／限制

已解決（2026-12-23 第五輪補充驗證）：
- **"make illegal states unrepresentable" 的最早出處**：原本寫最早是 2011-03-09 的 "Effective ML Revisited"。**此說法錯誤，已更正**：Minsky 2010-04-22 的部落格文章 "Effective ML" 已把這句話列為九條心得之一，講座地點是 Northeastern 與 Harvard [MIN-2010]。2010-08-21 的 "Effective ML video" 說 Harvard 講座的影片已上傳，但頁面上沒有連結 [MIN-VID]。"Effective ML Revisited" 的原文說，作者在 Harvard 第一年 OCaml 課程（cs51）客座講授的是「去年對同一班講過的 Effective ML 演講」的一個版本，和 2010 年的文章吻合 [MIN]。
- **Wlaschin 在 F# 中怎麼寫 Value Object 與 Entity**：已用他自己網站上的演講範例程式碼核對（"Domain-driven design with the F# type system" [W-DDD]），寫入 §2.1。
- **Vernon 的書中版本**：已用 InformIT（Pearson）發布的《Implementing Domain-Driven Design》第 10 章 Aggregates 線上試閱核對 [IDDD-10]，共 9 頁，讀了第 1、5、8 頁。規則與 2011 年的文章一致；書中多出的內容寫入 §3.2。DDD p.128 的引文在書中同樣出現，但仍是 Vernon 的引用，不是 Evans 原書。
- **Python**：`typing.assert_never`、`NewType` 的用途與執行期成本、`dataclasses` 的 `frozen=True` 與 `__post_init__`，都已用官方文件核對，寫入 §1.3、§1.4。**補充**：官方文件說 `frozen=True` 只是「模擬」不可變；`__post_init__` 官方說的用途是計算衍生欄位，沒有說用於驗證。
- **Java 窮舉**：已讀 JEP 441（Pattern Matching for switch，JDK 21）與 JEP 440（Record Patterns，JDK 21），寫入 §1.4。

已解決（2026-12-26 追蹤核對，詳見 [unverified-sources-followup.md](unverified-sources-followup.md)）：
- **Java 語言規格（JLS SE 21）**：已直接下載核對 Oracle 官方 JLS SE 21 §14.11.1.1（Exhaustive Switch Blocks）、§14.11.2（enhanced switch statement 必窮舉）、§14.11.3（執行期未命中拋出 `MatchException`）與 §15.28.1（switch expression 必窮舉），寫入 §1.4。

仍未驗證：
- **Minsky 是否首創這句話**：只有他自己的推文能證明，而推文只見於第三方部落格轉引。X／Twitter 需要登入才能讀，本輪沒有讀到原推文。他的 ACM Queue 文章 "OCaml for the Masses"（2011）在 queue.acm.org、cacm.acm.org、dl.acm.org 都被 Cloudflare 的機器人驗證擋下；用瀏覽器開啟時停在「正在執行安全驗證」頁面，依規則沒有繞過。從 Wayback Machine 讀取存檔的動作被本工具的權限設定拒絕。需要：使用者自己用瀏覽器開啟 https://queue.acm.org/detail.cfm?id=2038036，搜尋 "illegal states"。
- **Evans《Domain-Driven Design》（2003）原書**：InformIT 的免費試閱只有第 1 章 "Crunching Knowledge"（與索引），沒有涵蓋 Entity、Value Object、Aggregate 的第 5、6 章。所以本文件仍以作者以 CC BY 4.0 發布的 DDD Reference（2015）[DDDR] 為準；它是書中模式的摘要，不含書中的例子。以下三點只在付費的原書裡，**沒有核對原書**：
  - 地址可以是 Entity 也可以是 Value Object 的情境討論。
  - 採購單金額上限的 Aggregate 例子（Vernon 轉述過 [VV1] p.5）。
  - p.128 的原文（Vernon 引用過 [VV2] p.3、[IDDD-10]）。

  需要：使用者自己的 Evans 原書第 5 章（A Model Expressed in Software）與第 6 章（The Life Cycle of a Domain Object）。
- **Wlaschin 怎麼用 F# 表達 Aggregate**：出版社只發布四份摘錄：序言、"Fighting the Impulse to Do Database-Driven Design"、"Modeling Complex Data"、"Functions Are Things"，最後一份沒有開啟。書中 "Domain Modeling with Types" 章的 Aggregate 一節不在摘錄裡；他的演講範例程式碼 [W-DDD] 也沒有 Aggregate 的例子。他另外發布的投影片（SlideShare／Speaker Deck）本輪沒有開啟。需要：使用者自己的《Domain Modeling Made Functional》第 5 章（Domain Modeling with Types）。
- **《Implementing Domain-Driven Design》其餘章節**：第 5 章 Entities、第 6 章 Value Objects 沒有官方試閱；第 10 章只讀了 9 頁中的 3 頁。需要：使用者自己的書。
- **King 的兩篇**是她的個人部落格，以 Haskell 為例；她自己說原則適用其他語言，但跨語言的可行性（如 Python 沒有執行期檢查）是本研究的推論。Python 官方文件沒有找到「用型別讓非法狀態無法表示」的設計指引。
- §1.5、§3.3 與 §4 的「縮小距離」段是本研究的綜合，不是任何來源的原話。

---

## 來源

本文件新增：
- [MIN-2010] Y. Minsky, "Effective ML," Jane Street Tech Blog, 2010-04-22：https://blog.janestreet.com/effective-ml/ （九條心得的第三條）
- [MIN-VID] Y. Minsky, "Effective ML video," Jane Street Tech Blog, 2010-08-21：https://blog.janestreet.com/effective-ml-video/
- [MIN] Y. Minsky, "Effective ML Revisited," Jane Street Tech Blog, 2011-03-09：https://blog.janestreet.com/effective-ml-revisited/ （小節 Make illegal states unrepresentable）
- [PDV] A. King, "Parse, don't validate," 2019-11-05：https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/
- [NTS] A. King, "Names are not type safety," 2020-11-01：https://lexi-lambda.github.io/blog/2020/11/01/names-are-not-type-safety/
- [W-SCU] S. Wlaschin, "Designing with types: Single case union types," F# for Fun and Profit, 2013-01-13：https://fsharpforfunandprofit.com/posts/designing-with-types-single-case-dus/
- [W-ILL] S. Wlaschin, "Designing with types: Making illegal states unrepresentable," 2013-01-14：https://fsharpforfunandprofit.com/posts/designing-with-types-making-illegal-states-unrepresentable/
- [W-STATE] S. Wlaschin, "Designing with types: Making state explicit," 2013-01-16：https://fsharpforfunandprofit.com/posts/designing-with-types-representing-states/ （系列目錄：https://fsharpforfunandprofit.com/series/designing-with-types/）
- [DMMF-PRE] S. Wlaschin, *Domain Modeling Made Functional*, Pragmatic Bookshelf, 2018，出版社發布的序言摘錄：https://media.pragprog.com/titles/swdddf/preface.pdf （pp.v–vii）
- [DMMF-UND] 同書摘錄 "Fighting the Impulse to Do Database-Driven Design"：https://media.pragprog.com/titles/swdddf/understand.pdf （pp.5–8）
- [DMMF-MOD] 同書摘錄 "Modeling Complex Data"：https://media.pragprog.com/titles/swdddf/modeling.pdf （pp.5–10）；書頁：https://pragprog.com/titles/swdddf/domain-modeling-made-functional/
- [W-DDD] S. Wlaschin, "Domain Driven Design" 演講頁（"Domain Modeling Made Functional with the F# Type System"；投影片 NDC London 2013、F#unctional Londoners 2014，影片 NDC Oslo 2017）：https://fsharpforfunandprofit.com/ddd/ ；範例程式碼：https://fsharpforfunandprofit.com/ddd/ddd.fsx （EntityTypeExample、EntityVersioningExample、ValueAndEntityReview）
- [RUST] *The Rust Programming Language*, §6.1 "Defining an Enum"：https://doc.rust-lang.org/book/ch06-01-defining-an-enum.html
- [PYT] Python 文件, `typing` — NewType、Literal、Union、Never、assert_never：https://docs.python.org/3/library/typing.html
- [PY-DC] Python 文件, `dataclasses` — frozen、`__post_init__`、FrozenInstanceError：https://docs.python.org/3/library/dataclasses.html
- [TSN] TypeScript Handbook, "Narrowing" — Discriminated unions、Exhaustiveness checking：https://www.typescriptlang.org/docs/handbook/2/narrowing.html
- [JEP409] G. Bierman, "JEP 409: Sealed Classes"（JDK 17）：https://openjdk.org/jeps/409
- [JEP395] G. Bierman, "JEP 395: Records"（JDK 16）：https://openjdk.org/jeps/395
- [JEP441] G. Bierman, "JEP 441: Pattern Matching for switch"（JDK 21）：https://openjdk.org/jeps/441 （Exhaustiveness of switch expressions and statements；Exhaustiveness in practice）
- [JEP440] G. Bierman, "JEP 440: Record Patterns"（JDK 21）：https://openjdk.org/jeps/440 （Nested record patterns；Record patterns and exhaustive switch）
- [JLS21-14] Oracle, *The Java Language Specification, Java SE 21 Edition*, Chapter 14（§14.11.1.1、§14.11.2、§14.11.3）：https://docs.oracle.com/javase/specs/jls/se21/html/jls-14.html
- [JLS21-15] Oracle, *The Java Language Specification, Java SE 21 Edition*, Chapter 15（§15.28.1）：https://docs.oracle.com/javase/specs/jls/se21/html/jls-15.html
- [DDDR] E. Evans, *Domain-Driven Design Reference: Definitions and Pattern Summaries*, 2015-03, CC BY 4.0：https://www.domainlanguage.com/wp-content/uploads/2016/05/DDD_Reference_2015-03.pdf （頁碼為文件內頁碼：Entities 11、Value Objects 12、Services 14、Aggregates 16、Side-Effect-Free Functions 21、Assertions 22、Closure of Operations 24）；發布頁：https://www.domainlanguage.com/ddd/reference/
- [F-VO] M. Fowler, "ValueObject," 2016-11-14：https://martinfowler.com/bliki/ValueObject.html
- [F-EC] M. Fowler, "EvansClassification," 2005-12-14：https://martinfowler.com/bliki/EvansClassification.html
- [F-AGG] M. Fowler, "DDD_Aggregate," 2013-04-23：https://martinfowler.com/bliki/DDD_Aggregate.html
- [F-DDD] M. Fowler, "DomainDrivenDesign," 2020-04-22：https://martinfowler.com/bliki/DomainDrivenDesign.html
- [VV1] V. Vernon, "Effective Aggregate Design, Part I: Modeling a Single Aggregate," 2011, CC BY-ND 3.0：https://www.dddcommunity.org/wp-content/uploads/files/pdf_articles/Vernon_2011_1.pdf
- [VV2] V. Vernon, "Effective Aggregate Design, Part II: Making Aggregates Work Together," 2011：https://www.dddcommunity.org/wp-content/uploads/files/pdf_articles/Vernon_2011_2.pdf
- [VV3] V. Vernon, "Effective Aggregate Design, Part III: Gaining Insight Through Discovery," 2011：https://www.dddcommunity.org/wp-content/uploads/files/pdf_articles/Vernon_2011_3.pdf （系列頁：https://www.dddcommunity.org/library/vernon_2011/；[VV1]–[VV3] 的頁碼是 PDF 頁）
- [IDDD-10] V. Vernon, "Implementing Domain-Driven Design: Aggregates," InformIT, 2013-02-12（《Implementing Domain-Driven Design》第 10 章線上試閱，Pearson 發布，9 頁，讀了 `&seqNum=1`、`5`、`8`）：https://www.informit.com/articles/article.aspx?p=2020371

沿用主文件（定義見 [class-and-function-design.md](class-and-function-design.md)）：[ADM]、[DBC]。
沿用第二文件（定義見 [object-vs-function-and-splitting.md](object-vs-function-and-splitting.md)）：[SM]、[DC]、[CLJ]、[KB-COH]。
