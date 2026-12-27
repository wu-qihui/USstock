# Workflow Notes

Single-developer workflow using `main` branch with staged commits after local verification.

## 開發與版控階段紀錄
1. 建立專案骨架與 `data_loader.py`、`analyzer.py`、`visualizer.py`、`main.py` 核心流程。
2. 整合 SQLite3 資料庫讀寫、Pandas 量化指標與靜態／互動式圖表輸出。
3. 新增 `main.py` 與 `analyzer.py` 的動態股票代號篩選功能。
4. 整理 `.gitignore`（排除 `__pycache__/` 與 `data/output/`），並補齊 `README.md`、`requirements.txt` 與本版控紀錄。
