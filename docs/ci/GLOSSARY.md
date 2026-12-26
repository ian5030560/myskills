# CI

為任意專案建立 GitHub Actions CI workflow 的領域語言（`create-ci-workflow` skill）。只談檢查程式碼，不談發佈與部署。

## Language

**檢查（Check）**:
專案本來就有、能以通過或失敗回答「這份程式碼有沒有問題」的一道指令，例如測試、lint、型別檢查、build。發佈與部署不是檢查。
_Avoid_: 任務、步驟、驗證

**CI workflow**:
只執行檢查的 workflow。負責發佈或部署的 workflow 不是 CI workflow，即使它在過程中也跑了測試。
_Avoid_: pipeline、action

**依據（Evidence）**:
專案裡能證明某項檢查該怎麼執行的檔案與位置。沒有依據的指令不寫進 CI workflow。
_Avoid_: 線索、來源

**推論指令（Inferred Command）**:
依據只有工具設定、沒有明寫指令時，由工具的慣用方式得出的指令；必須標明是推論。
_Avoid_: 預設指令、猜測

**設計表（Design Table）**:
寫檔前給使用者確認的一張表：觸發條件、各項檢查、指令與依據、執行環境、權限、固定版本的方式、是否處理 `dependabot.yml`，monorepo 另提醒執行時間。使用者同意前不寫檔。
_Avoid_: 規格、計畫

**試跑（Trial Run）**:
寫檔前在使用者的機器上執行每項檢查，結果是通過、失敗或未試跑（附原因）。要安裝東西時須先得到使用者明確同意；失敗如實回報，不掩蓋。
_Avoid_: 本機測試、預跑

**工具檢查**:
寫檔後用 actionlint 和 zizmor 查產生的檔案；與專案本身的「檢查」分開稱呼。使用者拒絕、沒有工具可用或工具本身出錯時標「未檢查」。
_Avoid_: 檢查（單用時指專案的指令）

**固定版本（Pinning）**:
workflow 引用 action 的方式：預設完整版本標籤，使用者可改成 commit hash；專案已有 `actions.lock` 時沿用。
_Avoid_: 鎖版、主版本標籤

**骨架（Skeleton）**:
每個 CI workflow 共用、不分語言的固定結構；檢查與執行環境由專案決定。
_Avoid_: 範本、模板
