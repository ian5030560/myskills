# 類別、函式與型別的設計原則（排除測試）

整理日期：2026-12-26。自 [design-rules.md](design-rules.md) 整理而成，移除所有與軟體測試（mock、test double、TDD、測試方式等）相關的規則並重新編號。不考慮特定語言的語法。

來源有兩類：

- **研究筆記**（一手來源，出處見各檔）：
  - [class-and-function-design.md](research/class-and-function-design.md)：函式、類別、模組深度、繼承、錯誤處理
  - [object-vs-function-and-splitting.md](research/object-vs-function-and-splitting.md)：物件或函式、何時拆、何時抽象
  - [types-and-domain-modeling.md](research/types-and-domain-modeling.md)：型別設計、Value Object／Entity、Aggregate
  - [dependencies-testing-naming.md](research/dependencies-testing-naming.md)：依賴方向與組裝、命名、註解
- **Matt Pocock skills**（repo 內 `.agents/skills/`）：codebase-design（含 DEEPENING、DESIGN-IT-TWICE）、improve-codebase-architecture、domain-modeling。這是實務者的作法整理，不是一手研究，沒有經過研究流程的來源驗證。

標記：〔M〕Matt skills 的規則；⚖ 權威之間有分歧；⚠ 來源未驗證。

---

## 分析：Matt skills 和研究結果的關係

**性質。** Matt skills 的主幹借用 Ousterhout 的深模組、Feathers 的 seam、Cockburn 的 ports & adapters、Ousterhout 的「設計兩次」。

**和研究一致的地方：**
- 深模組、刪掉只轉呼叫的模組。
- 回傳結果，不直接產生副作用。
- 用 YAGNI 決定什麼時候抽象。

**Matt 新增、研究裡沒有的：**
- 一套固定用語：module、interface、depth、seam、adapter、leverage、locality。
- 刪除測試：想像把模組刪掉，看複雜度會消失，還是會散到各個呼叫者身上。
- 「只有一個 adapter 的 seam 是假的，有兩個才是真的」。
- 每個外部操作各給一個專用函式，不用一個通用的 fetch。
- 名詞統一記在 GLOSSARY，什麼情況該寫 ADR 的三個條件。

**Matt 和研究意見不同的地方：**
1. **「深」怎麼衡量：** Matt 明確拒絕 Ousterhout「介面相對實作很小」的看法，因為那會鼓勵把實作寫得又長又胖。他改用「每學一單位介面，呼叫者能用到多少行為」（leverage）。
2. **依賴注入的範圍：** Matt 的口號是「接收依賴，不要自己建立」。研究的結論比較細：快速、結果固定的協作者可以直接建立。Matt 在 DEEPENING 裡對程式內依賴的處理，和研究的結論一致。

---

## 〇、共同用語（〔M〕codebase-design）

- **模組（module）：** 任何有介面和實作的東西，函式、類別、套件都算。
- **介面（interface）：** 呼叫者要正確使用模組必須知道的一切。不只型別簽名，還包括不變式、呼叫順序、錯誤情況、必要設定、效能特性。
- **深度（depth）：** 呼叫者每學一單位介面，能用到多少行為。
- **接縫（seam）：** 不改那個地方的程式碼，就能改變行為的位置，也就是介面所在的地方（Feathers）。
- **Adapter：** 在 seam 上實作介面的具體東西。
- **Leverage：** 呼叫者得到的好處，同一份實作在很多地方被重用。
- **Locality：** 維護者得到的好處，修改、bug 和知識集中在一處。

## 一、函式

1. 一段程式碼要花力氣才看得懂在做什麼，就抽成函式，用「做什麼」命名。看的是意圖和實作有沒有分開，不是行數（Fowler）。
2. ⚖ 要拆多細：Martin 主張非常短、只做一件事；Ousterhout 主張拆完後讀者要知道的變少，由獨立片段組成的長函式可以接受。
3. 拆出去的部分要能取描述性的名字，而且做得比原函式少（Martin）。
4. 讀懂一個函式必須同時讀另一個，就合併或重切（Ousterhout）。
5. 回傳結果，不直接產生副作用（〔M〕、Bernhardt）。用回傳值，不用輸出參數（Google、Rust、.NET）。
6. 不用 bool 參數切換行為，改用列舉或專用型別（.NET、Rust）。
7. 參數型別取能滿足需求的最抽象型別（.NET、Rust、Bloch）。
8. 參數盡量三個以內，參數要少、要簡單（Bloch、〔M〕）。一串同型別參數容易傳錯順序，可以拆函式或包成參數物件（Fowler & Beck）。
9. 各函式的參數順序要一致（Bloch）。
10. 不回傳 null 或需要特別處理的值（Bloch）。
11. ⚖ 命令和查詢分開（Meyer）。Fowler 允許像 `pop` 這類例外。
12. 決策邏輯寫成純函式，I/O 推到外層（Bernhardt）。
13. 對外公開的函式要驗證引數，錯誤盡早回報（.NET、Rust、Bloch）。
14. 呼叫者常寫的樣板程式碼，由函式自己做掉。行為要符合預期（Bloch）。

## 二、用函式還是用物件

15. 未來常加的是新「種類」就用物件加多型，常加的是新「操作」就用資料加函式（Wadler、Cook）。
16. 必須同時看兩個值內部的操作，適合資料加函式或抽象資料型別（Cook）。
17. 只有建構子加一個方法的類別，改寫成函式（Diederich、Cannon）。
18. 只是想把東西放在一起，用模組（Cannon）。
19. 需要多種可互換的實作，或讓呼叫者在途中改變行為，才用類別（Cannon、Cook）。
20. ⚖ 單純的資訊保持純資料（Hickey）。只有資料、沒有行為的類別是壞味道（Fowler）。只存放一次計算結果、不再改的紀錄例外（Fowler & Beck）。

## 三、模組的深度與介面

21. 一個模組要藏住一個可能改變的設計決策（Parnas ⚠、Ousterhout）。
22. 做深模組：小介面背後有大量行為（Ousterhout、〔M〕）。設計介面時問自己三件事：方法能不能再少？參數能不能再簡單？能不能把更多複雜度藏進去（〔M〕）？
23. ⚖ 深度怎麼量：Ousterhout 看「介面相對實作很小」；〔M〕看 leverage，並明確拒絕前者，因為那會鼓勵把實作寫胖。
24. 深度是介面的性質，不是實作的性質。深模組內部可以由小而可替換的零件組成，只要它們不出現在介面上（〔M〕）。
25. 〔M〕刪除測試：想像刪掉這個模組。複雜度跟著消失，它只是轉手；複雜度散回 N 個呼叫者身上，它才有存在價值。這和 Ousterhout 的「不要寫只轉呼叫的方法」、Fowler & Beck 的 Middle Man 說的是同一件事。
26. 類別大小不是重點，為了小而拆出一堆淺類別是病（Ousterhout）。〔M〕的摩擦信號：理解一個概念要在很多小模組之間跳來跳去。
27. 實作細節不能洩漏到介面，包括「必須先呼叫 A 再呼叫 B」這種順序依賴（Ousterhout）。這類順序本身也算介面的一部分，要明寫（〔M〕）。
28. 常見用法要簡單，複雜度拉進模組內部（Ousterhout）。
29. 會要求修改它的是兩群不同的人，就拆開（Martin）。
30. 資料和行為放在一起，不要只剩 getter/setter（Fowler）。
31. 成員預設不公開（PEP 8、Rust、Bloch）。
32. 能不可變就不可變（Bloch）。
33. API 只做一件事。拿不準的功能先不放，因為加得上去卻拿不掉（Bloch）。
34. 只對自己的欄位、參數、自己建立的物件送訊息（Law of Demeter）。
35. 介面至少設計兩次再比較（Ousterhout）。〔M〕具體作法：用不同的限制各做一版，例如「入口最少」「彈性最大」「最常見的呼叫最簡單」「用 ports & adapters」，再比較深度、locality 和 seam 放的位置。

## 四、拆出新類別或合併回去

36. 會在同一時間改變的東西放在一起（Beck）。〔M〕的說法是 locality：修改、bug 和知識集中一處，修一次就全部修好。
37. 幾個值總是一起出現、刪掉一個其他就沒意義，就包成物件（Fowler & Beck）。
38. 一組函式都拿同一份資料當參數，就合成類別（Fowler）。
39. 方法老是讀別人的資料，就搬過去（Fowler & Beck）。
40. 因多種不相關的理由被修改，或呼叫者各用一部分，就照理由或用法拆開（Fowler & Beck、Martin）。
41. 共享資訊、同一件工作的兩半、需要同樣處理，就合在一起。幾乎不共享資訊、一邊通用一邊特定，就分開（Ousterhout）。
42. 拆完兩邊還得一起讀、一起改，就不拆或合回去（Beck、Ousterhout）。
43. 拆出來只會轉呼叫，就不拆或內聯回去（Ousterhout、Fowler & Beck、〔M〕刪除測試）。
44. 〔M〕重構要挑地方：先看最近一直在改的地方。深化的好處在於讓未來的修改變容易，很少改的程式碼不值得先動。

## 五、抽象、seam 與繼承

45. 已經有第二個真實的實作或使用者，才引入抽象（YAGNI、Go）。〔M〕版本：只有一個 adapter 的 seam 是假的，有兩個才是真的。
46. 介面由使用方定義（Go）。
47. 介面越小，抽象越強（Pike）。
48. 同樣的型別分支在多處重複，才換成多型（Fowler & Beck）。
49. 為沒發生的變化加的參數，刪掉（Fowler & Beck）。
50. ⚖ 抽象開始依呼叫者長出不同分支，就內聯回去重來。錯的抽象比重複貴（Metz）；Beck 把「沒有重複」排在「元素最少」前面。
51. 〔M〕對外部服務，每個操作給一個專用函式，例如 `getUser`、`createOrder`，不要用一個通用 `fetch(endpoint)`。
52. 組合優先於繼承，針對介面寫程式（GoF、Bloch）。
53. 只有「每個 B 都是 A」且行為可替換才繼承（Bloch、Liskov）。
54. 子型別的前置條件只能放寬、後置條件只能加強，要保住父型別的不變式（Meyer、Liskov & Wing）。
55. 允許繼承就寫清楚方法間怎麼互相呼叫，否則禁止繼承（Bloch）。
56. 子類別用不到父類別大部分介面，改用委派（Fowler & Beck）。
57. ⚖ 什麼時候設計抽象：Go／Pike 主張等真的要用；Ousterhout 主張設計時就做得「有點通用」。

## 六、型別與資料

58. 先用型別結構表達規則，讓不合法的狀態寫不出來（Minsky、Wlaschin）。
59. 出現「這裡不可能發生」的斷言或強制取值，代表型別太寬，應該收緊（King）。
60. 外部資料在邊界解析一次，轉成精確的型別（King）。
61. 型別結構表達不了的規則，用會驗證的建構子，並確保沒有繞過它的路徑（King、Wlaschin）。
62. 型別只在編譯期檢查的語言，邊界資料到了執行期仍要解析（Python、TypeScript 官方文件）。
63. 狀態不影響邏輯、規則常變時，不要硬把規則寫進型別（Wlaschin）。
64. 有意義或有規則的原始值，包成不可變的值物件（Fowler、Evans、Belshee）。

## 七、領域建模

65. 屬性相同就能互換的是 Value Object；屬性改變後還要認得出同一個的是 Entity（Evans）。
66. 能整個換掉的部件做成 Value Object（Vernon）。
67. 不屬於任何 Entity 或值的操作做成 Service（Evans）。
68. Aggregate 只包住必須在同一交易內成立的規則所牽涉的物件，Aggregate 要小（Vernon）。
69. 讓資料一致是這個操作的使用者的工作，就用交易一致，否則用最終一致（Vernon）。
70. 只參照 Aggregate 的根，跨 Aggregate 用 ID 參照（Evans、Vernon）。
71. 邊界畫不好，可能是模型漏了一個概念（Evans）。
72. 〔M〕領域名詞統一記在 GLOSSARY，用它來命名模組和 seam。遇到模糊或一詞多義的說法，例如 account 指的是 Customer 還是 User，要定出唯一的名稱。GLOSSARY 裡不放實作細節。
73. 〔M〕用具體情境去壓測概念之間的邊界。發現程式碼的行為和口頭描述不一致，要當場指出來。

## 八、錯誤處理

74. 先重新定義操作讓錯誤不會發生，其次在模組內處理掉，再其次集中一處處理，最後才讓程式結束（Ousterhout）。
75. 錯誤不能默默吞掉（PEP 20）。
76. 丟錯誤前先想好呼叫者會怎麼處理（Ousterhout）。錯誤情況也是介面的一部分（〔M〕）。

## 九、依賴方向與組裝

77. 業務邏輯只依賴自己定義的介面，外部技術用 adapter 接上（Cockburn）。
78. ⚖ 依賴注入的範圍：〔M〕的口號是「接收依賴，不要自己建立」。研究的結論比較細：跨邊界或不穩定的依賴（I/O、外部服務、時間）才注入，快速、結果固定的協作者可以直接建立（Seemann、Google）。
79. 所有組裝集中在程式入口一處（Seemann）。⚖ Service Locator：Fowler 認為在單一應用內可用，Seemann 認為是反模式。

## 十、命名、註解與決策紀錄

80. 名字表達用途和意圖，不表達實作。同一概念全系統同一個詞，而且用 GLOSSARY 裡的詞（〔M〕）。名字長度配合可見範圍（Bloch、Ousterhout、〔M〕）。
81. 取不出名字，或名字需要 And、Manager、Util，代表職責不清。先寫出完整誠實的長名字，再照名字裡不相關的部分拆開（Bloch、Ousterhout、Belshee）。
82. 註解寫契約、理由和程式碼看不出的事，不重述程式碼。註解在解釋難懂的程式碼，就先重構。介面註解寫不短，可能是介面太複雜（Ousterhout、Fowler & Beck）。⚖ Martin 認為寫註解代表程式碼表達失敗。
83. 〔M〕三個條件都成立才寫 ADR：很難反悔、沒有背景的讀者會覺得奇怪、確實是在幾個方案之間取捨的結果。

---

## 最核心的四條

- 第 21 條：每個模組藏一個會變的決定。
- 第 25 條：刪除測試。
- 第 36 條：會一起改的放在一起。
- 第 45 條：有第二個真實需求才抽象，也就是有兩個 adapter 的 seam 才是真的。

Matt 的 skills 把這四條串成一套流程：先用刪除測試和摩擦信號找出淺模組，接著用「設計兩次」比較幾種介面，再依依賴性質決定 seam 和組裝方式。

## 來源提醒

- Parnas（第 21 條）和 Martin 2000 論文的相關規則，讀的是課程網站上的副本，標為未驗證。
- Evans、Ousterhout、Fowler、Feathers、Seemann 書中的原文多半沒讀到，規則依據的是作者本人的講義、公開摘錄或官方摘要。各項缺口詳見四份研究筆記的「未驗證／限制」一節。
- 〔M〕標記的規則來自 Matt Pocock skills，沒有經過一手來源驗證。
