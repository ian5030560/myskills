Status: ready-for-agent

# evaluate-skill：跨 Agent、跨模型的 skill 執行效果評測 skill

## Problem Statement

開發或維護 AI agent skills 時，想確認某個 skill 是否真的改善輸出品質、以及在不同模型下的表現差異，目前面臨幾個問題：

- **評測工具綁死單一平台或重型環境**：現有主流方案要嘛綁定特定 CLI／SDK 與獨立 API key，要嘛高度依賴 Docker／Linux 沙盒，無法順暢地直接用「使用者當前正在使用的 AI agent」或「口頭指定的本機 CLI」完成評測，在 Windows 環境尤為不便。
- **缺乏一致的對照隔離與誠實標記**：若在主對話直接測試，**對照組**極易受到主專案規則或既有 skill 清單污染；不同環境回傳的成本與讀取軌跡資訊量也不同，容易產生不可靠的比較結論。
- **數值總分掩蓋關鍵違規，且評審存在偏誤**：單一 1–5 分平均容易把「編造數據」「漏讀參考檔」「違反範圍紀律」等嚴重問題平均掉；LLM 評審也會受選項前後順序與**同源評審**偏好影響。
- **成本失控與互動摩擦**：一次展開 `測項 × 模型 × 實驗組/對照組 × 盲測` 容易意外消耗大量 token；反之，每次開跑前反覆詢問過多表單細節又會降低使用意願。

## Solution

新增可透過 skills CLI 獨立安裝的 `evaluate-skill` skill（頂層目錄，符合 repo 通用 skill 規格），專注於跨 agent、跨模型的 skill **執行效果評測**（不含觸發率測試與資安掃描）。

1. **先偵測、再精準補問的互動編排**：開跑前自動偵測本機可用 CLI 與當前環境子代理能力，僅針對使用者口頭未指定的缺漏項目提問（最多 1 輪、不超過 3 題，不私自猜測模型名稱）。若目標 skill 尚無**測項**檔案，先讀其 `SKILL.md` 互動起草 3–5 題（含邊界／負例）並經使用者確認後再繼續。
2. **三層漸進式執行與隔離**：依序支援 **嚴格 CLI（`strict-cli`）**（建立獨立暫存目錄；旗標探索順序為「本機 `<cli> --help` → 內建精簡參考（`claude`、`codex`、`gemini`）→ 不足時才上網查官方文件」，並支援 `custom` 指令模板）、**子代理（`subagent`）**（允許執行但明確提醒並標記可能繼承主專案脈絡）、**手動題本（`manual`）**（產出乾淨題本供使用者貼回結果後共用同一套評分與報表流程）。
3. **開跑前護欄（執行計畫表＋單題試跑）**：任何模型呼叫前一律先呈現**執行計畫表**（含評審模型建議與預估呼叫總數）並提供 3 選 1（推薦先用第 1 題做**單題試跑**，通過後可接著跑完剩餘測項）。內部腳本另提供自檢與除錯用的預演能力，預設不將暫存路徑與指令細節貼到對話干擾使用者。
4. **兩段式防偏誤評分與不打總分報表**：
   - 每次必跑純程式**機械預檢**（內建通用宣告式檢查＋選用 `check_script` 掛鉤），結果作為評審硬性約束。
   - 每條**準則**只記 `✔`、`✘` 或 `部分`，不加總成數值分數。
   - **盲測比較**預設僅在「使用者要求開啟」或「兩者皆通過硬性準則需分高下」時觸發，採 2× 位置對調（兩次都勝才記勝，否則記平手）。多模型預設只跑各模型內的**實驗組** vs **對照組**；**同源評審**不阻擋執行，但在報表頂部醒目標註偏誤風險。
   - 所有原始產物與最終 Markdown 報表按時間戳存於 `benchmarks/<skill-name>/runs/<YYYYMMDD-HHMM>/`，不自動 commit。

## User Stories

1. As a skill 維護者, I want 透過 skills CLI 單獨安裝 `evaluate-skill`, so that 我能在不同專案與 AI agent 上重複使用同一套評測流程
2. As a skill 維護者, I want 在口頭要求評測某個 skill 時由當前 agent 先自動偵測本機可用 CLI 與子代理能力, so that 我不必手動盤點環境或填寫冗長設定檔
3. As a skill 維護者, I want agent 只針對我未指定的缺漏項目提問（最多 1 輪、不超過 3 題）, so that 我已經說清楚的條件（例如「用 claude 比較 sonnet 和 haiku」）不會被重複詢問
4. As a skill 維護者, I want agent 在我沒指定模型名稱時不私自猜測，而是在**執行計畫表**標明使用預設模型或等我確認, so that 測試不會跑錯模型或燒錯配額
5. As a skill 維護者, I want 目標 skill 尚未準備**測項**檔時由 agent 先讀 `SKILL.md` 起草 3–5 題（含邊界或負例）並等我確認, so that 新 skill 也能快速開始評測而不會空手卡關
6. As a skill 維護者, I want **測項**檔相容現有 `evals.json` 結構並預設存放在目標專案的 `benchmarks/<skill-name>/evals.json`, so that 不會污染被測 skill 目錄或破壞其封裝驗證
7. As a skill 維護者, I want 在支援 headless CLI 的環境優先以**嚴格 CLI（`strict-cli`）**在全新暫存目錄執行每組 run, so that **對照組**與**實驗組**之間有最乾淨的隔離
8. As a skill 維護者, I want CLI 旗標探索優先讀本機 `<cli> --help`、其次對照內建精簡參考（`claude`、`codex`、`gemini`）、最後才上網查官方文件，並接受 `custom` 指令模板, so that 不會因 CLI 改版而執行過期旗標，也能接上任何未來的新 agent CLI
9. As a skill 維護者, I want 在只有子代理可用的環境改走**子代理（`subagent`）**模式，且開跑前提醒可能繼承主專案脈絡並在報表標註, so that 我不必裝一堆外部 CLI 也能做評測，同時清楚結果的限制
10. As a skill 維護者, I want 在沒有 CLI 也沒有子代理的環境（例如網頁版聊天介面）能改走**手動題本（`manual`）**模式，貼回結果後仍可共用預檢與報表腳本, so that 評測方法不受單一介面限制
11. As a skill 維護者, I want 開跑前一定先看到**執行計畫表**（測項數、受測 agent 與模型、**隔離等級**、預估總呼叫數、評審模型建議與是否開啟**盲測比較**）, so that 我能完全掌握成本後才決定要不要啟動
12. As a skill 維護者, I want 在確認**執行計畫表**時直接看到 3 選 1（先用第 1 題做**單題試跑**、直接全跑、調整參數），且試跑通過後能直接接續剩餘**測項**, so that 我可以先低成本確認管線正常又不浪費重複執行
13. As a skill 維護者, I want 腳本內部保留零模型呼叫的預演自檢能力，但預設不在對話中傾倒大量暫存路徑與指令明細, so that 對話介面保持簡潔好讀（僅在我要求除錯時展開）
14. As a skill 維護者, I want 每組執行都以統一格式保存 `response.md` 與 `meta.json`（含 `agent`、`model`、`condition`、**隔離等級**、`references_read`、`tokens`、`duration_ms`、`exit_code`）, so that 不同執行來源都能交給同一套評分與報表工具處理
15. As a skill 維護者, I want 不回傳 tokens 或耗時的執行來源在報表如實標示「未回傳／不支援」, so that 報表不會用假數據或 0 誤導成本判讀
16. As a skill 維護者, I want 每次執行必跑免費的**機械預檢**（`expected_references`、`must_contain`、`must_not_contain`、`expected_files`）, so that 客觀合規與漸進式揭露讀取情況能穩定自動把關
17. As a skill 維護者, I want 需要複雜領域檢查的 skill 能透過選用的 `check_script` 掛鉤接入自訂預檢腳本, so that 不必把特定 skill 的邏輯寫死在通用評測器裡
18. As a skill 維護者, I want **機械預檢**的客觀事實被當作硬性約束注入後續 LLM 評審提示詞, so that 評審模型不會憑印象編造並給出與事實矛盾的結論
19. As a skill 維護者, I want 每條**準則**只記 `✔`、`✘` 或 `部分` 而不加總成數值分數, so that 嚴重違規（如編造或漏讀參考檔）不會被高分項目平均掩蓋
20. As a skill 維護者, I want **盲測比較**只在「我要求開啟」或「兩者皆過硬性準則需要分高下」時觸發, so that 不必為每次明顯分出勝負的執行多付 2× 評審成本
21. As a skill 維護者, I want **盲測比較**隱藏**實驗組**／**對照組**與模型身分，並對調順序執行兩次、兩次都勝才記勝（否則記平手）, so that 位置偏誤不會扭曲比較結果
22. As a skill 維護者, I want 多模型評測時預設只跑各模型內的**實驗組** vs **對照組**，只有我明確要求才加跑跨模型捉對**盲測比較**, so that 呼叫數量不會隨模型數平方暴增
23. As a skill 維護者, I want 評審模型與受測模型屬於**同源評審**時不阻擋執行，但在報表頂部醒目標註偏誤風險並建議異源評審或人工覆核, so that 單一帳號使用者也能跑完評測同時維持結果透明度
24. As a skill 維護者, I want 最終報表區分「哪些問題是所有模型都踩到（偏向規則不清）」與「只有特定模型踩到（偏向模型能力）」, so that 我能直接決定下一步該改 `SKILL.md` 還是換模型
25. As a skill 維護者, I want 執行結果按時間戳存在 `benchmarks/<skill-name>/runs/<YYYYMMDD-HHMM>/` 且不自動 `git commit`, so that 歷次版本可追溯對照且不會意外改動版本庫
26. As a skill 維護者, I want 所有輔助腳本只使用 Python 標準函式庫並強制指定 UTF-8 編碼, so that 在 Windows（`cp950`）、macOS 與 Linux 都能零額外套件穩定執行
27. As a skill 維護者, I want `evaluate-skill` 符合全 repo 的 Agent Skills 規格測試（名稱不含保留字、僅 6 個標準 frontmatter 欄位、`SKILL.md < 500` 行、單層參考檔引用且無孤兒檔）, so that 跨平台分發與 CI 檢查持續通過

## Implementation Decisions

**Skill 定位與對外契約**
- 新增頂層正式 skill `evaluate-skill`，名稱不含 `claude`／`anthropic` 保留字；frontmatter 僅使用 Agent Skills 允許的 6 欄位以內（`name`、`description`、`license`、`metadata`）。
- 核心指引保持精簡（主文件 `< 500` 行），將細部格式與 CLI 參考拆至單層 `references/`（不互相嵌套引用），共用確定性邏輯放進純 Python stdlib `scripts/`。
- 所有輔助腳本強制使用 `encoding="utf-8"` 與 POSIX 斜線路徑（`/`），避開 `select.select()` on pipe 與 PowerShell `>` 重導向編碼問題。

**通用產物與 Schema 契約**
- **測項輸入（`evals.json`）**：相容既有結構，支援選用欄位 `expected_references`、`must_contain`、`must_not_contain`、`expected_files` 與選用掛鉤 `check_script`。
- **單次執行產物**：每個 `(case, agent, model, condition)` 輸出於獨立子目錄，含 `response.md` 與統一 `meta.json`：
  ```json
  {
    "case_id": "01-example",
    "agent": "claude",
    "model": "sonnet",
    "condition": "with_skill",
    "isolation_level": "strict-cli",
    "references_read": ["references/guide.md"],
    "tokens": null,
    "duration_ms": 12340,
    "exit_code": 0,
    "notes": ""
  }
  ```
- **執行目錄佈局**：`benchmarks/<skill-name>/runs/<YYYYMMDD-HHMM>/<case-id>/<agent>__<model>/<with|without>/`，並於該 run 根目錄彙整預檢結果、選用的盲測結果與最終 Markdown 報表。

**執行層與三層隔離**
- 優先順序：`strict-cli` ＞ `subagent` ＞ `manual`。
- **CLI 旗標探索順序**：先執行本機 `<cli> --help` 確認可用旗標 → 對照內建精簡參考文件（`claude`、`codex`、`gemini`）→ 若未知或資訊不足才上網查官方文件 → 將最終預計指令摘要寫入**執行計畫表**確認。支援使用者口頭提供 `custom` 指令模板。
- **隔離原則**：`strict-cli` 下每組執行皆建立全新的暫存工作目錄，僅放入該題必要的 fixture 檔案；**對照組**不複製也不提及目標 skill 目錄。若已知特定 CLI 旗標限制（例如登入模式不相容 `--bare`），在參考文件明確註記避免誤用。
- **斷點續跑**：已完成的單題試跑（`--smoke`）結果可直接保留在同一個 run 目錄，使用者同意跑完剩餘測項時跳過已完成單元，不重複消耗呼叫。

**評分層與偏誤控制**
- **機械預檢**：由純 Python 腳本執行內建宣告式檢查與選用 `check_script`，輸出結構化 JSON 供報表與 LLM 評審直接讀取，並標註硬約束上限。
- **兩段式評審**：
  1. 逐條**準則**判定 `✔`／`✘`／`部分`（不加總成數值分數），記錄證據。
  2. 僅在「使用者開啟」或「雙邊硬性準則平手需分高下」時觸發**盲測比較**；將兩份輸出匿名化為 A/B 並以相反順序評兩次，兩次皆指向同一邊才記勝，不一致記平手。
- **同源評審標註**：優先以 stdlib `urllib.request`（短逾時）查詢公開無金鑰模型清冊（如 OpenRouter `/api/v1/models`）判定模型家族，離線／逾時／查無資料時退回精簡啟發式規則（含 `o\d+`，未知回 `"unknown"`）；只要評審模型與任一受測模型屬於同家族，報表頂部強制顯示同源評審風險提示與人工覆核建議。
- **未執行測項摘要與 `--all-cases`**：報表預設只展開本次 `run_dir` 內實際有產物的測項（支援 `case_slug` 與 `meta.case_id` fallback），未執行測項收斂為總覽中的單行摘要；需要全表時加上 `--all-cases`。
- **失敗歸因與證據**：索引鍵統一採 `(case_slug, agent, model, condition)`；單一已評 `(agent, model)` 時單獨標示無法區分規則或模型上限，多組時僅以實際有紀錄者為分母。報表包含條件式機械預檢明細、非空 `evidence` 摘錄、`exit_code`/`notes` 異常備註，以及文末 `## 證據路徑` 相對連結。
- **預演自檢**：腳本支援零模型呼叫的 `--dry-run` 供 agent 自行驗證測項合法性、路徑與呼叫數；除非使用者主動要求除錯，對話層不傾倒其明細。

**互動護欄**
- 開跑前自動偵測可用環境，最多 1 輪（≤ 3 題）只補問缺漏的受測 agent／模型資訊。
- 執行前必展示**執行計畫表**（含 3 選 1：單題試跑／全量執行／調整參數），未獲使用者確認絕不啟動模型呼叫。
- 報表產出後只回報檔案路徑與關鍵結論（**實驗組** vs **對照組**增益、模型差異、規則不清 vs 模型能力歸因），不自動執行 `git commit`。

## Testing Decisions

- **好測試的標準**：只驗證外部可觀察行為與結構契約，不對說明文字措辭做脆弱斷言，也不在自動化測試中真的呼叫付費 LLM CLI。
- **要測試的模組與接縫**：
  1. **全 repo 既有 skill 規格測試**：將 `evaluate-skill` 納入必備 skill 清單，驗證 frontmatter 欄位、`< 500` 行上限、引用存在、單層深度與無孤兒檔案。
  2. **純 Python 輔助腳本單元測試**（放在 `tests/evaluate_skill/`）：
     - `evals.json` 解析與驗證（含相容現有 `benchmarks/code-design/evals.json`、非法格式錯誤提示）。
     - **機械預檢**引擎（`expected_references`、`must_contain`、`must_not_contain`、`expected_files` 與選用 `check_script` 掛鉤）。
     - 執行計畫與 `--dry-run` 呼叫數計算（確認 `smoke` / full、斷點續跑跳過已完成組）。
     - **盲測比較**的 2× 位置對調聚合邏輯（兩次一致→勝、不一致→平手、**同源評審**標記）。
     - 報表產生器（驗證輸出含 `✔`／`✘`／`部分`、無加總數值總分、缺漏欄位顯示「未回傳／不支援」、正確顯示**隔離等級**）。
     - 使用假 CLI（mock executable / stub subprocess）驗證暫存目錄隔離、UTF-8 編碼與 `meta.json` 輸出。
- **既有前例**：沿用本 repo `tests/test_skill_files.py` 與 `tests/compare_models/test_check.py` 的測試風格（pytest + `tmp_path`，不呼叫真實網路或付費模型）。

## Out of Scope

- **觸發率測試**（`should_trigger` / near-miss 誤觸發最佳化與 description 自動改寫迴圈）。
- **資安與供應鏈掃描**（YARA、prompt injection、credential 掃描等）。
- **Docker／雲端沙盒編排**與大規模公開 benchmark 整合（如 `SkillsBench`、`Harbor`）。
- **數值加權總分排行榜**或跨平台 HTML 靜態檢視器伺服器。
- **自動修改被測 `SKILL.md`** 或自動執行 `git commit`／`git push`。

## Further Notes

- 領域詞彙定義見 [docs/skill-eval/GLOSSARY.md](file:///C:/myskills/docs/skill-eval/GLOSSARY.md) 與 [GLOSSARY-MAP.md](file:///C:/myskills/GLOSSARY-MAP.md)。
- 核心架構取捨已記錄於 [docs/adr/0007-evaluate-skill-scope-and-stances.md](file:///C:/myskills/docs/adr/0007-evaluate-skill-scope-and-stances.md)。
- 前期研究依據：
  - [anthropic-skill-creator.md](file:///C:/myskills/.scratch/skill-creator-evals/research/anthropic-skill-creator.md)
  - [popular-skill-eval-projects.md](file:///C:/myskills/.scratch/skill-creator-evals/research/popular-skill-eval-projects.md)
  - [agent-native-eval-skill-feasibility.md](file:///C:/myskills/.scratch/skill-creator-evals/research/agent-native-eval-skill-feasibility.md)
