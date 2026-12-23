# 06: 檢查產生的檔案

**What to build:** skill 寫檔後用 actionlint 查語法、用 zizmor 查安全，並如實解讀結果；缺少工具時不擋住使用者。

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] 寫檔後執行 actionlint 與 zizmor，回報結果
- [ ] 工具沒安裝時，先問要安裝還是暫時執行；被拒絕就略過，回報註明「未檢查」，不因此停下
- [ ] 使用版本標籤時，zizmor 的 `unpinned-uses` 結果標為「已知，依設計採用標籤」，並說明取捨；其他結果照常回報
- [ ] 不替專案新增 zizmor 或 actionlint 設定檔
- [ ] actionlint 或 zizmor 回報其他問題時，修正產生的檔案並重新檢查
- [ ] 實測：工具可用與工具被拒絕兩種情況；結果記入結果紀錄
