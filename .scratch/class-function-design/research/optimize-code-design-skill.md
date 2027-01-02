# `code-design` Skill 最佳化研究報告

調查日期：2026-12-31。本報告只引用一手來源（repo 內既有檔案與 Agent Skills／Anthropic 官方文件），並明確區分「已驗證事實」與「建議／綜合推論」。不修改 `code-design/` 或任何既有檔案，僅輸出本份研究筆記。

---

## 0. 結論摘要

現有 `code-design` skill（`v1.0.0`）整體結構健康：完全通過 [tests/test_skill_files.py](file:///c:/myskills/tests/test_skill_files.py) 的 Agent Skills 規格檢查（合法 frontmatter 欄位、`SKILL.md` 遠低於 500 行上限、單層引用深度、無孤兒檔案、全使用 `/` 路徑），且完全對齊 [docs/adr/0006-code-design-scope-and-stances.md](file:///c:/myskills/docs/adr/0006-code-design-scope-and-stances.md) 的七項定案立場。

然而，若以 **LLM 觸發準確率、單一真相來源（SSOT）、可掃描性與執行一致性** 四個維度檢視，仍有以下高報酬最佳化空間：

1. **Frontmatter `description`（高影響）**：目前 399 字元偏抽象、句內名詞重複，缺少開發者自然口語會出現的觸發詞，也缺少與 `code-review`（diff/spec 審查）、`tdd`（測試流程）及微小修改的負面區隔，存在 undertrigger 與鄰近 skill 誤觸發風險。
2. **跨檔案重複與清單不一致（高影響）**：核心概念（如「兩個真實 Adapter 才建 Seam」、「Depth 以 Leverage 衡量」、「純資料 vs 可變物件」）在 `SKILL.md` 與 `references/` 間重複出現 3–5 次；且 Mode 1 與 Mode 2 的「程式碼片段逐行自檢」清單用詞不一致。
3. **`references/*.md` 單行密度過高（高影響）**：四份參考檔每份僅 21–36 行，但單條規則最長達 **610–802 字元**，把多個決策塞在同一長句裡，降低 AI 掃描與逐條自檢的遵循率。
4. **Mode 1/2 路由與完成判準可更銳利（中影響）**：缺少混合任務／純問答的輕量路徑、`no git history` 退避條件、`GLOSSARY.md` 不存在時的退避條件，以及 Mode 2 的輕量輸出格式模板。
5. **邊界指標與微小張力釐清（中影響）**：外部邊界輸入解析同時橫跨 `functions-and-errors.md` 與 `types-and-domain.md`；`dependencies.md` 規則 3 的「minimal consumer-side structural protocol」措辭易與 `SKILL.md` 核心原則 #4 產生表面張力。

---

## 1. 現況基準量測（已驗證事實）

直接量測 `c:\myskills\code-design\` 檔案（2026-12-31）：

| 檔案 | 行數 | Bytes | 字數 | 粗估 Tokens（Bytes/4） | 最長單行字元 | 平均行長字元 |
|---|---:|---:|---:|---:|---:|---:|
| [SKILL.md](file:///c:/myskills/code-design/SKILL.md) | 70 | 10,722 | 1,472 | ~2,680 | — | — |
| [references/dependencies.md](file:///c:/myskills/code-design/references/dependencies.md) | 21 | 5,077 | 668 | ~1,269 | **802** | 242 |
| [references/functions-and-errors.md](file:///c:/myskills/code-design/references/functions-and-errors.md) | 33 | 7,094 | 1,013 | ~1,774 | **610** | 215 |
| [references/modules-and-abstraction.md](file:///c:/myskills/code-design/references/modules-and-abstraction.md) | 36 | 10,352 | 1,398 | ~2,588 | **727** | 288 |
| [references/types-and-domain.md](file:///c:/myskills/code-design/references/types-and-domain.md) | 28 | 7,303 | 987 | ~1,826 | **638** | 261 |
| **合計** | **188** | **40,548** | **5,538** | **~10,137** | — | — |

其他已驗證規格檢查項：

- **`description` 長度**：399 字元、49 字（上限 1,024 字元，見 [tests/test_skill_files.py](file:///c:/myskills/tests/test_skill_files.py#L85)）。
- **硬性規格相容**：僅含 `name`、`description`、`license`、`metadata` 四個允許欄位（`metadata.version` 為字串 `"1.0.0"`），無 XML tag，無保留字，引用皆為 `/` 相對路徑且維持單層深度（[tests/test_skill_files.py](file:///c:/myskills/tests/test_skill_files.py#L16-L128)）。
- **共用詞彙在參考檔的出現次數**（區分大小寫計數 `GLOSSARY.md`、`Seam`、`Adapter`、`Deletion Test`、`Leverage`、`Locality`、`Interface`、`Module`）：`modules-and-abstraction.md` 20 次、`functions-and-errors.md` 9 次、`dependencies.md` 8 次、`types-and-domain.md` 2 次。
- **典型單次任務載入量**：`SKILL.md` + 1–2 份 reference 約 4,000–7,000 tokens；若四份全載入則約 ~10,137 tokens（官方建議 `SKILL.md` 本文 `< 500` 行且 `< 5,000` tokens，目前已符合，見 [agent-skills-spec.md](file:///c:/myskills/.scratch/evaluate-paper/research/agent-skills-spec.md#L44-L45)）。

---

## 2. 最佳化基準來源

1. **Agent Skills 官方規格與 Anthropic 最佳實務**：
   - 三層漸進式揭露（Tier 1 frontmatter → Tier 2 `SKILL.md` → Tier 3 `references/`）、`SKILL.md` < 500 行 / < 5,000 tokens、參考檔單層深度、明確的條件式讀取指標、前向斜線路徑（https://agentskills.io/specification ）。
   - `description` 須涵蓋「做什麼」與「何時使用」並採第三人稱；為避免 Claude undertrigger 可適度積極，並加上負面觸發條件排除誤觸發；大型參考檔（> 100 行）建議開頭附目錄；假設模型具備基本常識，刪除冗餘解釋（https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices ；並參照 repo 內整理的 [agent-skills-spec.md](file:///c:/myskills/.scratch/evaluate-paper/research/agent-skills-spec.md)）。
2. **`skill-creator` 評測與迭代框架**：
   - 以 16–20 題含 near-misses 的真實查詢評估 `description` 觸發率；設計／審查類主觀任務適合搭配 blind comparator 與 process transcript assertion（見 [anthropic-skill-creator.md](file:///c:/myskills/.scratch/skill-creator-evals/research/anthropic-skill-creator.md)）。
3. **本 repo 寫作原則**：
   - [writing-for-agents/SKILL.md](file:///c:/myskills/.agents/skills/writing-for-agents/SKILL.md)：context pointer 須前置關鍵詞（leading words）且每條分支一個觸發詞；資訊階層與漸進式揭露；完成判準須具備清晰度（clarity）與要求度（demand）；正向指令優先於否定禁令；單一真相來源（SSOT）；刪除 no-ops。
   - [writing-for-agents/SKILL-MECHANICS.md](file:///c:/myskills/.agents/skills/writing-for-agents/SKILL-MECHANICS.md)：`code-design` 為 model-invoked skill，其 `description` 是常駐 context pointer。
4. **專案既有決策與測試邊界**：
   - [docs/adr/0006-code-design-scope-and-stances.md](file:///c:/myskills/docs/adr/0006-code-design-scope-and-stances.md)：排除測試規則、七項權威分歧採單一立場。
   - [spec.md](file:///c:/myskills/.scratch/class-function-design/spec.md)：83 條原始原則與 DI 研究收斂範圍、零重複、純 Markdown 無腳本。
   - [tests/test_skill_files.py](file:///c:/myskills/tests/test_skill_files.py)：允許的 6 個 frontmatter 欄位、`description <= 1024`、`SKILL.md < 500` 行、嚴格單層引用、無孤兒檔。

---

## 3. 優先級最佳化提案

### High Impact（高影響）

#### H1. 重寫 frontmatter `description`：補強自然口語觸發詞與負面邊界
- **位置**：[SKILL.md:3](file:///c:/myskills/code-design/SKILL.md#L3)
- **現況問題**：
  - 目前內容：`Designs new functions, classes, modules, interfaces, types, and domain boundaries, and reviews or refactors existing code structure across any programming language. Use when shaping module boundaries, deciding between pure data and objects, tightening types, isolating dependencies, or diagnosing structural smells. Excludes software testing strategies and language-specific linter formatting rules.`（399 字元）
  - **名詞重複**（違反 [writing-for-agents/SKILL.md:17](file:///c:/myskills/.agents/skills/writing-for-agents/SKILL.md#L17)「每分支一觸發詞」）：第一句與第二句重複涵蓋 `modules` / `module boundaries`、`types` / `tightening types`、`interfaces` / `isolating dependencies`。
  - **術語偏抽象**：真實開發者常說「split a long function」「reduce parameters」「class vs function」「avoid returning null」「refactor god class」「replace Service Locator」「error handling design」，較少直接打「diagnosing structural smells」。
  - **負面邊界不足**：只排除 testing strategies 與 linter formatting，未區隔「依 spec/issue 審查 PR diff」（`code-review` 領域）與「微小單行修改／純修 typo」。
- **依據**：[anthropic-skill-creator.md](file:///c:/myskills/.scratch/skill-creator-evals/research/anthropic-skill-creator.md#L57)（Claude 傾向 undertrigger）；`agentskills.io` best practices（建議負面觸發詞）；[tests/test_skill_files.py:85](file:///c:/myskills/tests/test_skill_files.py#L85)（上限 1,024 字元，尚有寬裕空間）。
- **建議修改方向**（草稿約 600–680 字元，維持第三人稱且合規）：
  ```yaml
  description: "Designs new functions, classes, modules, APIs, types, and domain boundaries, and reviews or refactors existing code structure in any language. Use when deciding class vs. pure data, splitting or merging modules, reducing parameters, replacing boolean flags or null returns, structuring error handling, parsing external inputs into types, defining Value Objects/Entities/Aggregates, wiring dependencies (DI vs. Service Locator), or naming/commenting interfaces. Do not use for software testing/TDD/mocking strategies, linter/formatter style rules, PR spec-compliance reviews, or trivial one-line edits."
  ```
  *(註：此為建議起點，實際定稿應搭配 §4 的 trigger eval set 驗證後微調，避免過擬合。)*

#### H2. 消除跨檔案重複，收斂為單一真相來源（SSOT）並統一自檢清單
- **位置**：
  - 「兩個真實 Adapter 才建 Seam」重複 4 處：[SKILL.md:27](file:///c:/myskills/code-design/SKILL.md#L27)、[SKILL.md:35](file:///c:/myskills/code-design/SKILL.md#L35)、[modules-and-abstraction.md:29](file:///c:/myskills/code-design/references/modules-and-abstraction.md#L29)、[dependencies.md:9](file:///c:/myskills/code-design/references/dependencies.md#L9)（另在 [modules-and-abstraction.md:24](file:///c:/myskills/code-design/references/modules-and-abstraction.md#L24) 再次提及）。
  - 「Depth 是 Interface 性質／以 Leverage 衡量，不是實作行數」重複 5 處：[SKILL.md:23-24](file:///c:/myskills/code-design/SKILL.md#L23-L24)、[modules-and-abstraction.md:13-15](file:///c:/myskills/code-design/references/modules-and-abstraction.md#L13-L15)。
  - 「不變動資料保持純資料 + 獨立純函式 vs 可變狀態封裝物件」重複 3 處：[modules-and-abstraction.md:7](file:///c:/myskills/code-design/references/modules-and-abstraction.md#L7)、[modules-and-abstraction.md:23](file:///c:/myskills/code-design/references/modules-and-abstraction.md#L23)、[types-and-domain.md:17](file:///c:/myskills/code-design/references/types-and-domain.md#L17)。
  - **Mode 1 與 Mode 2 的程式碼片段自檢清單不一致**：
    - Mode 1 Step 4（[SKILL.md:45](file:///c:/myskills/code-design/SKILL.md#L45)）：`parameter counts, null returns, unused fields, unreachable branches, and error-contract consistency`
    - Mode 2 Step 4（[SKILL.md:52](file:///c:/myskills/code-design/SKILL.md#L52)）：`parameter counts, null returns, pass-through wrappers, and error contracts`
- **依據**：[writing-for-agents/SKILL.md:77](file:///c:/myskills/.agents/skills/writing-for-agents/SKILL.md#L77)（SSOT：重複會消耗 tokens、提高維護成本，並人為拉高某規則在注意力階層中的權重）。
- **建議修改方向**：
  - `SKILL.md` 負責「詞彙定義 + 核心 4 原則錨點」；`references/` 不再重述定義本體，只寫**操作判準、例外與重構動作**。
  - 在 `SKILL.md` 的 `## Workflows` 開頭或下方抽取一段共用的單行 **Snippet Audit** 判準（涵蓋 `parameter counts, boolean flags, null returns, unused fields, unreachable branches, pass-through wrappers, and error-contract consistency`），讓 Mode 1 Step 4 與 Mode 2 Step 4 直接引用同一份標準。

#### H3. 拆解 `references/*.md` 超長單行規則（610–802 字元），提升掃描性與遵循率
- **位置**：所有四份參考檔，尤其：
  - [dependencies.md:9](file:///c:/myskills/code-design/references/dependencies.md#L9)（Rule 3，**802 字元**單行塞入 3 件事：顯式接收跨邊界依賴、單實作時用具體型別或結構化 protocol、建構子不可做 I/O）。
  - [modules-and-abstraction.md:29](file:///c:/myskills/code-design/references/modules-and-abstraction.md#L29)（Rule 17，**727 字元**塞入兩層抽象、通用介面範例、兩 Adapter YAGNI 與刪未發生 hooks）。
  - [modules-and-abstraction.md:33](file:///c:/myskills/code-design/references/modules-and-abstraction.md#L33)（Rule 21，LSP 行為子型別 + DbC 前後置條件 + self-use 文件 + `final`/`sealed`）。
  - [functions-and-errors.md:19](file:///c:/myskills/code-design/references/functions-and-errors.md#L19)（Rule 10，0–3 參數 + 同型別防錯 + 參數物件 + 建構子例外指引）。
- **依據**：[writing-for-agents/SKILL.md:41](file:///c:/myskills/.agents/skills/writing-for-agents/SKILL.md#L41)（Sprawl 會稀釋注意力）；Anthropic 最佳實務強調精簡、易掃描的參考文件。
- **建議修改方向**：
  - 將每條超過 ~300 字元的複合規則，改寫為「**粗體結論句**」搭配 2–3 個短子項目（例如：Rule / Exception / Red flag），同時刪減贅字，而非拉長總字數。
  - 若重排後某份 reference 檔超過 100 行，依官方建議（[agent-skills-spec.md](file:///c:/myskills/.scratch/evaluate-paper/research/agent-skills-spec.md#L49) #25）在檔案開頭加上簡短 `Contents` 目錄，方便 AI 快速定位章節。

---

### Medium Impact（中影響）

#### M1. 強化 Mode 1 / Mode 2 的分流邊界、退避條件與輸出格式
- **位置**：[SKILL.md:38-53](file:///c:/myskills/code-design/SKILL.md#L38-L53)
- **現況問題**：
  1. **缺少混合／輕量任務路由**：當使用者只問一個單點設計問題（如「這個該用 class 還是 function？」）或同時要求「審查舊碼＋設計新模組」時，未說明可跳過不適用的步驟，模型可能對小函式硬做冗長的「設計兩次」。
  2. **Mode 1 Step 3 判準模糊**（[SKILL.md:44](file:///c:/myskills/code-design/SKILL.md#L44)）：`"For each key **Module** or public **Interface**"` 中的 *key* 缺乏可操作邊界。
  3. **Mode 2 Step 1 缺少無 git 歷史退避**（[SKILL.md:49](file:///c:/myskills/code-design/SKILL.md#L49)）：使用者若只貼一段程式碼，沒有修改頻率資訊可排序。
  4. **Mode 2 Step 4 缺少輕量 finding 格式**：每次輸出的報告結構容易浮動。
- **依據**：[writing-for-agents/SKILL.md:43-49](file:///c:/myskills/.agents/skills/writing-for-agents/SKILL.md#L43-L49)（Steps 與 completion criteria 的 Clarity 與 Demand）。
- **建議修改方向**：
  - 在 `## Workflows` 加一句路由提示：單點設計問答只需載入對應 reference 並直接套用原則；混合任務先做 Mode 2 診斷再進 Mode 1。
  - 將 Mode 1 Step 3 的 *key* 明文化為「對外公開、跨邊界或有多個呼叫端的 **Module**／**Interface**（局部私有 helper 免設計兩次）」。
  - Mode 2 Step 1 補註：`(If given only a snippet without repository history, skip hotspot ranking and start at Step 2.)`。
  - Mode 2 Step 4 提供單行輸出骨架：``- `[location]` **Rule/Principle:** … **Why/Trade-off:** … **Move:** …``。

#### M2. 為 `GLOSSARY.md` 加上「不存在時的退避條件」
- **位置**：[SKILL.md:57](file:///c:/myskills/code-design/SKILL.md#L57)、[types-and-domain.md:27](file:///c:/myskills/code-design/references/types-and-domain.md#L27)
- **現況問題**：`code-design` 可獨立安裝於任意 repo，多數目標專案並沒有 `GLOSSARY.md`。目前寫法 `"Use one consistent term from the project's GLOSSARY.md per concept system-wide"` 未說明不存在時的行為，可能導致模型浪費回合尋找或在不必要的小專案強推建立 `GLOSSARY.md`。
- **建議修改方向**：改為 `"if the repo maintains a GLOSSARY.md, use one canonical term from it per concept (otherwise follow existing domain terms consistently)"`；Rule 15 亦標明 `GLOSSARY.md` 適用於多概念易混淆的領域。

#### M3. 銳化 `## Topic References` 指標，避免邊界解析漏載
- **位置**：[SKILL.md:63-68](file:///c:/myskills/code-design/SKILL.md#L63-L68)
- **現況問題**：
  - 當任務涉及「驗證外部 API／CLI／表單輸入」時，使用者往往會先想到 `argument validation` → 只載入 `functions-and-errors.md`（Rule 13），而漏載真正核心的 `types-and-domain.md`（Rule 3 `parse, don't validate` 與 Rule 4 runtime parsing）。
  - 注意：**不可**在 `functions-and-errors.md` 內直接引用 `types-and-domain.md`，因為 [tests/test_skill_files.py:121-128](file:///c:/myskills/tests/test_skill_files.py#L121-L128) 硬性規定 references 必須從 `SKILL.md` 算起維持**單層深度**。
- **建議修改方向**：調整 [SKILL.md:65](file:///c:/myskills/code-design/SKILL.md#L65) 與 [SKILL.md:67](file:///c:/myskills/code-design/SKILL.md#L67) 的觸發關鍵詞，明確將「**external/untrusted input** → 載入 `types-and-domain.md`（parsing into narrow types）；**internal/public function preconditions** → 載入 `functions-and-errors.md`」切開。

#### M4. 釐清 `dependencies.md` 規則 3 與核心原則 #4 的表面張力
- **位置**：[dependencies.md:9](file:///c:/myskills/code-design/references/dependencies.md#L9) vs [SKILL.md:35](file:///c:/myskills/code-design/SKILL.md#L35)
- **現況問題**：`SKILL.md` 原則 #4 要求 `"Require two real adapters for a seam"`，而 `dependencies.md` 規則 3 允許 `"accept that concrete client (or a minimal consumer-side structural protocol) directly rather than declaring a standalone port or abstract base class"`。在 Go／TypeScript／Python 中，LLM 容易把「structural protocol」解讀成又多建了一個 `interface` 檔案。
- **建議修改方向**：補上 5–6 個字的精準限定（例如：inline/local structural type only when needed for decoupling without adding a separate nominal interface/ABC file），維持與 ADR 0006 立場 #3、#4 完全一致。

#### M5. 精簡 `dependencies.md` 內與 Rule 9 重複的 Service Locator 否定句
- **位置**：[dependencies.md:13](file:///c:/myskills/code-design/references/dependencies.md#L13)（Rule 6）、[dependencies.md:20](file:///c:/myskills/code-design/references/dependencies.md#L20)（Rule 9）
- **依據**：[writing-for-agents/SKILL.md:73](file:///c:/myskills/.agents/skills/writing-for-agents/SKILL.md#L73)（正向指令優先；否定禁令僅保留於必要硬護欄）。
- **建議修改方向**：`code-design` 整體正向表達已做得相當好。僅建議讓 Rule 6 專注在「診斷建構子過載與正向重構解法（抽純函式／Facade）」，將 Service Locator 的禁止與單次邊界例外集中留在 Rule 9 單一處說明（或 Rule 6 只留極短提醒）。

---

### Low Impact（低影響）

#### L1. 保留故意為之的測試邊界消歧語句（避免未來誤刪）
- **位置**：[SKILL.md:28](file:///c:/myskills/code-design/SKILL.md#L28)（Deletion Test 註明 `"distinct from automated software tests"`）與 [SKILL.md:35](file:///c:/myskills/code-design/SKILL.md#L35)（`"whether a test double justifies a Seam belongs to your testing workflow"`）。
- **判定**：這是為了落實 [ADR 0006](file:///c:/myskills/docs/adr/0006-code-design-scope-and-stances.md)「排除測試規則但保留邊界說明」的刻意消歧，不是範圍溢出，後續最佳化時應**保留**。

#### L2. `types-and-domain.md` 與 `metadata.version` 維護細節
- [types-and-domain.md](file:///c:/myskills/code-design/references/types-and-domain.md) 的共用詞彙出現率較低（僅 2 次）屬正常現象，因為該檔主要討論 DDD 領域概念（`Value Object`、`Entity`、`Aggregate`、`Domain Service`）。若要微調，只需在 Rule 10 或 Rule 15 適度確認粗體標記與 `SKILL.md` 一致即可。
- 修改完成後記得同步更新 [SKILL.md:6](file:///c:/myskills/code-design/SKILL.md#L6) 的 `metadata.version`（如 `"1.1.0"`）並跑 `pytest tests/test_skill_files.py`。

---

## 4. 可量測的評估方案建議

參照 [anthropic-skill-creator.md](file:///c:/myskills/.scratch/skill-creator-evals/research/anthropic-skill-creator.md) 的方法論，可設計最小可行的評估集來驗證最佳化前後（`v1.0.0` snapshot vs 新版）是否真的進步。

> **Windows 環境提醒（已驗證於原始碼靜態閱讀）**：`anthropic/skills` 內 `skill-creator/scripts/run_eval.py` 使用 `select.select()` 讀取 `subprocess.PIPE`，在原生 Windows 上不支援（詳見 [anthropic-skill-creator.md:173-174](file:///c:/myskills/.scratch/skill-creator-evals/research/anthropic-skill-creator.md#L173-L174)）。建議於 WSL/Linux 執行，或改寫為 thread/queue 讀取 stdout，並設定 `PYTHONUTF8=1`。

### 4.1 Trigger Eval Set 設計方向（建議 16–20 題，含中英文）

| 類型 | 建議題數 | 範例查詢（should_trigger） |
|---|---:|---|
| 正例 — Mode 1 設計新碼 | 5 | 「設計一個匯率轉換與金額計算的模組，避免浮點與幣別傳錯」「這幾個外部 payment client 怎麼用 DI 組裝，不要用 Service Locator」「幫我設計 order state transition 的型別，讓非法狀態寫不出來」 |
| 正例 — Mode 2 審查／重構 | 5 | 「這個 400 行的 `OrderManager` 類別太肥了，幫我審查結構並提出拆分方向」「審查這段函式，參數太多而且有用 bool flag 跟回傳 null」「這個 `UserServiceWrapper` 有存在的必要嗎？」 |
| 近失負例（near-misses） | 6–8 | 「幫我用 TDD 寫購物車的 unit test 跟決定要 mock 哪一層」（`should_trigger: false`，屬測試策略）<br>「Review this PR diff against issue #42 and our repo coding standards」（`should_trigger: false`，屬 `code-review`）<br>「幫我設定 ESLint/Prettier 的縮排與 import 排序規則」（`should_trigger: false`，屬 formatter/linter）<br>「修正這行拼字錯誤 / 把 timeout 從 5 改 10」（`should_trigger: false`，瑣碎修改）<br>「這條 PostgreSQL query 很慢，幫我設計複合索引」（`should_trigger: false`，純 DB 效能） |

### 4.2 Mode 1 / Mode 2 評分 Rubric（供 Grader / Blind Comparator）

- **流程檢查（transcript assertions）**：
  - 按需載入對應的 `references/*.md`（單純函式問題未不必要地載入 `types-and-domain.md` 或 `dependencies.md`；外部邊界輸入問題有載入 `types-and-domain.md`）。
  - Mode 1：每個提議模組皆點名其隱藏的變動決策；對關鍵對外介面提出 ≥ 2 種不同設計並比較 Depth / Locality / Seam。
  - Mode 2：對可疑 wrapper 執行 Deletion Test；每條 finding 含位置、違反原則、取捨理由與具體重構動作；純程式碼片段無 git 歷史時平順跳過熱點排序。
- **產出品質與 ADR 0006 護欄檢查**：
  - 提議或重構後的範例程式碼無 `bool` 模式旗標、無 `null` 回傳、無單實作獨立 interface/ABC、無業務層 Service Locator、普通函式參數 ≤ 3。
  - 以使用者對話語言回覆，程式碼識別字維持原專案語言。
  - Blind A/B 比較時，對比新版與 `v1.0.0` snapshot 的清晰度、精準度與 token 效率。

---

## 5. 不在最佳化範圍（Out of Scope）

以下事項受限於既有 ADR、spec 或測試契約，**不應**納入本次最佳化：

1. **加入 TDD、mock 邊界或測試替身策略**（違反 [ADR 0006](file:///c:/myskills/docs/adr/0006-code-design-scope-and-stances.md)）。
2. **在 `references/*.md` 之間互相建立連結**（違反 [tests/test_skill_files.py:121-128](file:///c:/myskills/tests/test_skill_files.py#L121-L128) 的單層深度檢查）。
3. **新增非 Agent Skills 標準的 frontmatter 欄位**（如 `user-invocable`、`when_to_use`，違反 [tests/test_skill_files.py:16](file:///c:/myskills/tests/test_skill_files.py#L16) 與跨平台相容原則）。
4. **新增執行腳本或外部套件依賴**（[spec.md](file:///c:/myskills/.scratch/class-function-design/spec.md) 明定純 Markdown 指導文件、零外部依賴）。
5. **將研究考據、作者署名或文獻正反辯論搬回正式 `code-design/`**（違反 [ADR 0006](file:///c:/myskills/docs/adr/0006-code-design-scope-and-stances.md)）。

---

## 6. 主要參考來源

- Local primary artifacts：
  - [code-design/SKILL.md](file:///c:/myskills/code-design/SKILL.md)
  - [code-design/references/dependencies.md](file:///c:/myskills/code-design/references/dependencies.md)
  - [code-design/references/functions-and-errors.md](file:///c:/myskills/code-design/references/functions-and-errors.md)
  - [code-design/references/modules-and-abstraction.md](file:///c:/myskills/code-design/references/modules-and-abstraction.md)
  - [code-design/references/types-and-domain.md](file:///c:/myskills/code-design/references/types-and-domain.md)
  - [docs/adr/0006-code-design-scope-and-stances.md](file:///c:/myskills/docs/adr/0006-code-design-scope-and-stances.md)
  - [.scratch/class-function-design/spec.md](file:///c:/myskills/.scratch/class-function-design/spec.md)
  - [tests/test_skill_files.py](file:///c:/myskills/tests/test_skill_files.py)
  - [.agents/skills/writing-for-agents/SKILL.md](file:///c:/myskills/.agents/skills/writing-for-agents/SKILL.md)
  - [.agents/skills/writing-for-agents/SKILL-MECHANICS.md](file:///c:/myskills/.agents/skills/writing-for-agents/SKILL-MECHANICS.md)
  - [.scratch/evaluate-paper/research/agent-skills-spec.md](file:///c:/myskills/.scratch/evaluate-paper/research/agent-skills-spec.md)
  - [.scratch/skill-creator-evals/research/anthropic-skill-creator.md](file:///c:/myskills/.scratch/skill-creator-evals/research/anthropic-skill-creator.md)
- External official docs：
  - Agent Skills Specification：https://agentskills.io/specification
  - Anthropic Skill authoring best practices：https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
