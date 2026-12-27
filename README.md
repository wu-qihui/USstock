# 美股歷史行情與產業板塊比較分析系統

《大數據倉儲》期末專題（乙班 第九組 ｜ C114156237 吳奇徽，單人獨立完成）

本系統整合美股歷史價量資料與產業板塊分類，透過 Python、SQLite3 與 Pandas 完成資料清理、量化指標計算與分組彙總，並產出靜態圖表與 Plotly 互動式網頁圖表，支援執行時動態篩選股票代號。

## 專案特色
- **雙資料集整合**：合併交易行情（`raw_stocks.csv`）與產業維度（`stock_sectors.csv`），透過 `StockDataLoader` 類別與 `lambda` 函式進行代碼正規化與日內振幅計算。
- **結構化儲存與查詢**：同時輸出 `enriched_stocks.json` 與 SQLite3 資料庫（`us_stocks.db`），分析端以參數化 SQL 查詢取回資料。
- **量化指標與彙總**：自動計算日內振幅、日報酬率與累積報酬率，依產業板塊與個股輸出 CSV 彙總報表。
- **動態股票篩選**：執行 `main.py` 時可輸入欲分析的股票代號（如 `AAPL,NVDA`），直接按 `Enter` 則預設分析全部示範標的（`AAPL`、`JNJ`、`JPM`、`MSFT`、`NVDA`、`XOM`）。
- **雙軌視覺化**：產出適合書面報告的 Matplotlib / Seaborn 靜態圖（PNG），以及支援縮放與懸停資訊的 Plotly 互動式網頁圖表（HTML）。

## 專案結構
```text
us_stock_project/
├── data/
│   ├── raw_stocks.csv          # 美股每日交易行情
│   ├── stock_sectors.csv       # 股票代碼對應公司與產業板塊
│   └── output/                 # 執行後自動產生（已列入 .gitignore）
├── data_loader.py              # 資料載入、清理、JSON 與 SQLite3 寫入
├── analyzer.py                 # SQL 查詢、Pandas 指標計算與分組報表
├── visualizer.py               # 靜態圖表 (PNG) 與 Plotly 互動圖表 (HTML)
├── README.md
├── main.py                     # 主程式入口（含動態代號篩選）
├── requirements.txt            # Python 套件清單
├── WORKFLOW_NOTES.md           # 開發與版控紀錄
└── .gitignore