# 建築師事務所快查

## 目前狀態（115/12/16）
本 ZIP 是部署原始碼，不是已驗收的全國資料庫。`data/architects.json` 是空陣列，`meta.json` 明確標記 pending。沒有使用前一版的樣本，也沒有將林振榮電話寫死在資料庫。首次成功更新前，前端不開放搜尋。GitHub 連接器可對既有授權儲存庫寫檔，但本帳號 2342323-source 未列出可存取儲存庫，且沒有建立 repo、首次 workflow_dispatch、Pages 設定操作，因此尚無實際 repo／執行／上線網址。

本機 Python 連線測試：`https://data.gov.tw/dataset/9517` 失敗，`NameResolutionError: Failed to resolve 'data.gov.tw' ([Errno -3] Temporary failure in name resolution)`。網頁檢索可讀取資料集頁面，但 CSV 下載連結不能透過該工具取得。因此無法統計實際筆數或宣稱各來源解析、首次更新、林振榮或五縣市線上驗收通過。

## 部署步驟（不用 API 金鑰、無需手動下載名冊）
1. 解壓 ZIP。登入 GitHub 網站（帳號 2342323-source），按右上角 `+` → `New repository`。名稱 `architect-office-lookup`，選 Public，預設分支 main；先不要勾選 Add README / .gitignore / license。
2. 在電腦安裝 Git（若已有可略），於解壓後包含 `index.html` 的資料夾開啟 Git Bash 或 PowerShell。執行以下指令。GitHub 可能要求以瀏覽器登入授權 Git Credential Manager；不需要 Google API 金鑰。注意 `.github` 是隱藏資料夾，也必須上傳。

```bash
git init -b main
git add .
git commit -m "Initial architect lookup project"
git remote add origin https://github.com/2342323-source/architect-office-lookup.git
git push -u origin main
```
若首次使用 Git 提示 Author identity unknown，先依 Git 指示設定自己的 user.name 與 user.email 再 commit。若 repo 已有檔案，不要強制 push；先 clone 並將 ZIP 內容複製到 clone 資料夾再 commit。

也可透過 GitHub 網頁 `Add file` → `Upload files` 上傳一般檔案及資料夾（不是 ZIP 本身）。檢查 `scripts/`、`data/`、`tests/` 是否存在；若隱藏的 `.github` 未上傳，另以 `Add file` → `Create new file`，檔名完整輸入 `.github/workflows/update-data.yml`，貼上 ZIP 中同名檔案內容並 commit。

3. Repo → Settings → Actions → General，確認允許官方 Actions，且工作流程可寫入內容（workflow 已宣告 `contents: write`）。
4. Repo → Settings → Pages → Build and deployment → Source 選 **GitHub Actions**。這是刻意與原指定 main/root 分支發布方式不同：使用 Actions 的 GITHUB_TOKEN 自動 commit 不會觸發 branch-based Pages build，故同一流程在驗收後直接 deploy Pages，無需額外 token。網站仍由 main 的根目錄 index.html 和 data/ 產生。若一定要 Deploy from a branch: main / root，需將 YAML 中 Pages 準備／upload／deploy 步驟移除，並另以有權限的人為推送觸發每次 Pages 更新；不建議直接改設定而不調整 workflow。官方說明：https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site
5. 點 Repo → Actions → `更新全國建築師名錄` → Run workflow → main → Run workflow。若顯示需啟用 Actions 或核准環境，依畫面操作。點該次執行，查看 `抓取、整合及驗收` log。週期設定 UTC 每週日 19:00，即臺灣週一 03:00；GitHub 排程可能延遲。
6. 若執行紅色，代表未達門檻或抓取失敗；不會 commit 新名錄或部署。查看 log 和執行頁 Artifacts 的 `source-report`（若主名單取得失敗，只有 log）。依來源錯誤修正 `scripts/sources.py` 或解析程式後重跑。**不建議為了讓流程變綠而降低門檻。** 初始成功與否仍須以 GitHub 真實執行結果判斷。
7. 綠色成功後，於 Settings → Pages 或 deploy job 的 URL 點進正式網站。預期網址（不是已上線網址）：`https://2342323-source.github.io/architect-office-lookup/`。查「林振榮」確認事務所、地址與電話；log 另外印出固定亂數種子跨五縣市的名錄抽查（資料庫內部抽查，不是獨立查證）。用網頁實測每筆，並以來源標籤點入原始網站核對。批次貼上兩家已存在事務所及一個不存在的名稱，確認 2 已比對／1 查無，匯出 CSV，以 Excel 開啟核對。

## 驗收機制
- 政府 CSV 欄位必須有開業證號、事務所名稱、事務所所在地、建築師姓名；UTF-8 BOM／Big5／CP950。先解析資料集頁面，再嘗試已查證的下載網址。以正規化開業證號去重；證號缺漏或名稱地址衝突即失敗，避免誤併。
- 名稱統一臺／台、NFKC、去空格標點及事務所後綴。唯一名稱比對；同名需地址或建築師佐證；有地址矛盾時不合併。沒有在來源看到完整區碼的電話不補猜；格式不符留空。只取公開事務所聯絡資料，不擷取電子郵件或私人欄位。
- 來源優先：地方公會、888、臺北市都更處。每筆電話／傳真都保留來源名稱及 URL；同優先順位號碼衝突則不猜測。來源抓取有錯誤時保留上一版相同證號、名稱、地址的該來源既有資料。
- 總家數 >=3900、有電話 >=2000、林振榮地址含金山路150號且電話 05-2837968、所有電話都有來源及 URL，全部通過才寫入正式 JSON。主名單或任何驗收失敗不 commit、不部署。來源個別失敗可保留舊值，但會列入報告及頁尾。
- 頁面顯示原始筆數、去重筆數、電話涵蓋率、每縣市統計、資料來源抓取狀態。沒有驗證過的全國統計不填 0 冒充實際數字。

## 來源狀態與維護
主來源：政府資料開放平臺 https://data.gov.tw/dataset/9517 。21 個地方公會涵蓋 22 縣市（福建金門馬祖合併）。`scripts/sources.py` 列出每一區入口及策略。
- 已從網頁檢索找到公開名錄入口：臺南、高雄、新竹市、苗栗、嘉義縣、屏東、宜蘭、澎湖。能找到入口不代表完整解析成功。
- 臺北、新北、桃園（舊站）、臺中、基隆、嘉義市、新竹縣、彰化、南投、雲林、花蓮、金門／連江：由公會入口探索名錄連結，未確認各站完整公開名單或分頁機制。臺東尚無確認的官網入口（嘉義市公會連結頁也標示尚無官網）。這些區域有涵蓋率偏低的風險，但未實測不能認定未公開。
- 888：公開建築師搜尋列表，從實際分頁總數逐頁擷取，限制最多 150 頁。公開頁面可查到林振榮資料：https://www.888civil.com/vendor/search/建築師/32 。這只作驗收佐證，沒有硬編進正式名錄。實際頁面 DOM 未能以 Python 驗證。應先確認來源允許自動擷取及聯絡資訊再利用，尤其 888 有版權及服務條款；若禁止，應停用該來源並取得授權，勿繞過限制。
- 臺北市都市更新處：公開整建維護諮詢名冊入口，依標題找附件，支援 PDF 表格、XLSX、CSV；掃描圖、複雜表格、舊 XLS 或動態頁面可能需另寫解析器。
- `collect` 使用網頁表格欄名、單一事務所區塊、公開分頁及明確名錄連結，不登入、不繞過驗證；有 User-Agent、每個主機至少 2 秒間隔、robots.txt 檢查及重試；遇 401／403／429 停止來源。部分 JS 渲染、表單 POST、特殊分頁及附件不保證能解析，需依實際 log 逐站調整。robots.txt 允許不等於取得再發布授權。

全國來源入口的參考：
- https://www.naa.org.tw/Associations.php
- https://www.ccaa.org.tw/相關連結/其他建築師公會
- https://uro.gov.taipei/News_Content.aspx?n=9CAC69257CFAC70E&s=3D1C3C3D8BA45985&sms=1635F69C7777535B

## 本地維護與檔案結構
```
index.html                       # 前端，即時查詢、批次、CSV、localStorage
 data/architects.json             # 工作流程驗收後產生
 data/meta.json                   # 更新及來源統計
 scripts/sources.py               # 公開來源設定
 scripts/fetch_data.py            # 下載、清洗、比對及驗收
 tests/test_fetch.py              # 解析、正規化、驗收單元測試
 requirements.txt
 .github/workflows/update-data.yml
 README.md
```
開發者本地（須能連外）可執行 `python -m pip install -r requirements.txt`、`python -m unittest discover -s tests -v`、`python scripts/fetch_data.py`；成功後使用 `python -m http.server 8000`，瀏覽 `http://localhost:8000`。本地直接雙擊 HTML 的 fetch 可能被瀏覽器 file:// 規則阻擋，正式用途以 Pages 網頁為主，不需要本地伺服器。

本次實際已通過 7 項 Python 單元測試（合成測試字串僅存在測試程式，不會發布成資料）。尚未通過網路整合及首次正式部署。此套原始碼提供可執行管線及失敗保護，不保證未經實際驗證的來源解析能立即達到 2,000 筆。
