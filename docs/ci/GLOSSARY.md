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
寫檔前給使用者確認的一張表：觸發條件、各項檢查、指令與依據、執行環境、權限。使用者同意前不寫檔。
_Avoid_: 規格、計畫

**骨架（Skeleton）**:
每個 CI workflow 共用、不分語言的固定結構；檢查與執行環境由專案決定。
_Avoid_: 範本、模板
