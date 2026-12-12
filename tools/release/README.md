# 核准版本發行

此工具只新增 CI/CD，不改動引擎、規則或既有 CLI。Python 標準函式庫與 Repository vendor 即可執行。

## 架構與驗證

GitHub 是程式來源，Google Drive 是核准發行來源。workflow 由 GitHub Release published 或
workflow_dispatch 觸發；不在普通 push 時發布。發行工具 PR 另跑不含憑證的 verify 工作，只驗證、不發布。目標 SHA 必須在 main 歷史內。
發行工具使用受信任 main 的確切 control revision；建置測試工作不接觸 Drive 憑證。
drive-release Environment 的 publish 工作在所有驗證通過後才取得憑證。

release.py build 會 git archive 指定 HEAD，閱讀 SKILL.md、確認 vendor，先在來源快照執行
selfcheck 與每個 scripts/test_*.py，再產生 deterministic ZIP 並解壓再次執行。
若該版本包含 tools/release/test_release.py，也會直接執行。依程序 exit code 與
selfcheck 的 READY 判定，不依賴 39/39 等字串。報告保留實際 command/stdout/stderr/exit code。
兩階段皆以 -S 停用 site-packages。ZIP 只含 Git 追蹤檔，拒絕快取、金鑰與常見 session 產物。
程式無法自動判斷所有任意檔名內容是否私人資料，因此提交來源仍需人工審查。

publish 再檢查報告必要套件與 checksum，建立不可覆寫的版本 ZIP、報告、Manifest，
逐檔從 Drive 下載比對全部 bytes。先更新並驗證人工下載副本，最後才改 latest.json。
檔案名稱有重複時停止，不能任選一個。同 commit 的 ZIP 若不同 bytes 會停止；
重跑沿用已核准歷史 Manifest，未完成的報告可在驗證後重用。
一般 publish 只可前進（目前版本須為目標的祖先）；降版必須明確 rollback。
concurrency 防止此 workflow 同時發布；不要用其他程式並行修改發行目錄。

Drive 多檔案更新不是交易：latest.zip 與 latest.json 可能短暫不同。
Project 只用 latest.json 指向的版本專屬 ID，必須驗證 hash／大小／status。
Drive 帳戶擁有者仍能手動修改歷史檔；這裡的不可變是發行工具強制不覆寫，
不是 Google Drive 提供的 WORM 保留鎖。

## 一次性授權（個人 My Drive，無付費服務）

發行目錄：1SyT3xCsntiieXZ0M-pgOReIyVh5q6gxQ。
此目錄是個人 My Drive，普通 service account 沒有個人儲存配額，不使用該方案。
ChatGPT 連接器的 token 不能轉交 Actions。

1. Google Cloud Console 建立或選擇不需 Billing 的專案。
2. APIs & Services > Library 啟用 Google Drive API（不啟用任何付費 API）。
3. Google Auth Platform 設定 Branding、Audience（External）及自己的帳號。
   Data Access 加入 https://www.googleapis.com/auth/drive。
   這是廣泛的 Drive 讀寫權限：既有發行檔由另一個 OAuth App 建立，drive.file 無法保證能看見。
   若要求嚴格 drive.file，需另實作 Google Picker 對既有檔案逐一授權或重建 CI 所屬目錄；
   本版不宣稱已做到資料夾層級的 OAuth scope。程式本身限制只查詢發行目錄。
4. Audience 的 Publishing status 切為 In production；External 的 Testing 模式通常會讓
   此類 refresh token 七天失效。個人自用是否需額外驗證以 Google 畫面政策為準，
   遇到阻擋不要關閉安全控管。不要讓其他人使用你的 OAuth Client。
5. Clients > Create client > Desktop app，下載 client JSON 至自己電腦的私人目錄。
   不上傳到 GitHub、對話或 Drive 發行目錄。
6. GitHub Repository > Settings > Environments > New environment，命名 drive-release。
   建議只允許 main 與受信任的發行 tag 執行部署，並依帳號支援設定 required reviewer。
   如果 fork 的 Actions 尚未啟用，在 Actions 頁面啟用；不需升級付費方案。
7. 自己電腦安裝 Python 3.10+ 與 GitHub CLI，執行 gh auth login（登入擁有該 repo 的帳號）。
8. 從審核後的 GitHub 版本取得工具，在自己電腦執行：
   python3 tools/release/authorize_drive.py --client-json /私人路徑/client.json
   瀏覽器登入 Google Drive 擁有者，閱讀並同意權限。
   工具使用 localhost callback，將三項值直接送入 GitHub Environment Secrets，
   不輸出 token，也不將 token 寫入 repository：
   GDRIVE_CLIENT_ID、GDRIVE_CLIENT_SECRET、GDRIVE_REFRESH_TOKEN。
9. 在 GitHub drive-release Environment 確認三個 Secret 名稱存在（無需查看內容）。
   先測試存取既有目錄；如 Google 或 GitHub 拒絕，停止並依錯誤處理，不擴權猜測。

refresh token 在 Production 正常使用時不需定期手動更新，但使用者撤銷、
長期未使用、Google 帳號或組織政策變更仍可能失效，屆時重新執行一次授權。
無需提供 refresh token 給 ChatGPT。本版不聲稱零維護或永不失效。

## 正式發行與回滾

- GitHub Release：先建立指向 main 歷史 commit 的 tag，發布 Release；等待 workflow。
- 手動：Actions > Verified Google Drive release > Run workflow，分支 main，
  commit_sha 填完整 SHA，operation=publish。
- 回滾：同一入口，填歷史核准 SHA，operation=rollback。
  工具從歷史 Manifest 重新下載 ZIP／報告並驗證，再更新 latest.zip，最後才改 latest.json。
  不重建舊 ZIP；保留舊 Manifest 及 promotion-backup-<hash>.json。
- 完整初始版本：3e330e71974e67652a8325396db5a15ccd5fbe87。
  同 SHA 重建後若包裝 bytes 與原包不同，停止而不覆寫歷史 ZIP；使用 rollback 可重選已核准版本。
- GitHub 並行群組可能取消尚未開始的 pending run；不會同時 promote，取消者不代表已發行。
- CI 依受保護 Environment 的現有規則發行；不為了繞過審核移除保護。

## ChatGPT Project 固定指令範本

每個新的私人對話開始使用 Skill 前，透過自己的 Google Drive 連線讀取發行目錄
https://drive.google.com/drive/folders/1SyT3xCsntiieXZ0M-pgOReIyVh5q6gxQ
內唯一的 latest.json（目前固定 ID：1tOqGGfMMVUX6SX1Vejo_P9yJEMCLV6D0）。
檢查 schema_version=1、repository 正確、validation 三個狀態均 passed。
只用 artifact.drive_file_id 下載版本專屬 ZIP，驗證 SHA-256 及 size_bytes。
解壓後先執行 selfcheck，通過才依 SKILL.md 使用；固定記錄此次 commit，不在同一占問中途換版。
不得從 latest.zip 猜版本；不得將私人問題、產物或解讀寫回 GitHub 或發行目錄。
任何讀取、下載、Python 能力或 checksum 驗證不可用時，停止並說明，不冒充已執行。
不得自動授予公開分享權限。

這是指令範本，不是 ChatGPT Project 的排程／自動掛載功能；
需要該對話有可讀 Drive 連接器與可執行 Python 的環境。
此工作不會自動改寫使用者 ChatGPT Project 的設定。

## 測試與已知驗收界線

python3 -S tools/release/test_release.py：
Fake Drive 測試涵蓋失敗測試、缺套件、checksum 損壞、上傳失敗、latest 副本失敗、
重複發行、回滾及路徑穿越；不會接觸真人占問或外部憑證。
這些是本機故障注入驗證，不能代替 Actions + Google OAuth 的實際端到端驗收。
初始 Manifest 與下載包另以本對話的 Drive 連接器建立／驗證，不能冒稱為 Actions 發行。
