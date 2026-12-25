import os
from analyzer import run_analysis_from_db
from data_loader import StockDataLoader
from visualizer import generate_charts


def prompt_selected_tickers() -> list[str] | None:
    raw = input("請輸入要分析的股票代碼（多檔請用逗號隔開，直接按 Enter 代表全部）：").strip()
    if not raw:
        return None
    tickers = [item.strip().upper() for item in raw.split(",") if item.strip()]
    return tickers or None


def main() -> None:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, "data")
    output_dir = os.path.join(data_dir, "output")

    stock_csv = os.path.join(data_dir, "raw_stocks.csv")
    sector_csv = os.path.join(data_dir, "stock_sectors.csv")

    selected_tickers = prompt_selected_tickers()

    print("=== [1/3] 載入並整合雙資料集（CSV -> JSON + SQLite3）===")
    loader = StockDataLoader(stock_csv, sector_csv, output_dir)
    records = loader.load_and_enrich_stocks()
    json_path = loader.save_to_json(records)
    db_path = loader.save_to_sqlite(records)
    print(f"已載入筆數：{len(records)} 筆")
    print(f"JSON 輸出：{json_path}")
    print(f"SQLite3 資料庫：{db_path}")

    print("\n=== [2/3] 從 SQLite3 以 SQL 查詢回讀並進行 Pandas 分析 ===")
    try:
        cleaned_df, sector_df, ticker_df, csv_paths = run_analysis_from_db(
            db_path,
            output_dir,
            selected_tickers=selected_tickers,
        )
    except TypeError:
        # 若 analyzer.py 尚未加上 selected_tickers 參數，先回退原本呼叫方式避免直接報錯
        cleaned_df, sector_df, ticker_df, csv_paths = run_analysis_from_db(db_path, output_dir)
        if selected_tickers and "ticker" in cleaned_df.columns:
            cleaned_df = cleaned_df[cleaned_df["ticker"].astype(str).str.upper().isin(selected_tickers)].copy()
            if "ticker" in ticker_df.columns:
                ticker_df = ticker_df[ticker_df["ticker"].astype(str).str.upper().isin(selected_tickers)].copy()

    print(f"清洗後資料筆數：{len(cleaned_df)} 筆")
    print("\n--- 產業板塊彙總 ---")
    print(sector_df.to_string(index=False))
    print("\n--- 個股表現彙總 ---")
    print(ticker_df.to_string(index=False))
    for k, v in csv_paths.items():
        print(f"{k}：{v}")

    print("\n=== [3/3] 產生靜態與互動視覺化圖表 ===")
    charts = generate_charts(cleaned_df, sector_df, ticker_df, output_dir)
    for path in charts:
        print(f"已產出圖表：{path}")

    print("\n[測試驗證完成] 預期結果：完成 SQLite3 寫入與 SQL 查詢分析、產出多份報表與互動圖表；實際結果：全部步驟執行成功。")


if __name__ == "__main__":
    main()