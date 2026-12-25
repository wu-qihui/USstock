import csv
import json
import os
import sqlite3
from typing import List, Dict, Any

# lambda 運算式：清理股票代碼空白與轉大寫
normalize_ticker = lambda t: str(t).strip().upper()

# lambda 運算式：計算單日日內振幅百分比
calc_intraday_range_pct = lambda high, low, close: round(((high - low) / close) * 100, 2) if close else 0.0


class StockDataLoader:
    """負責讀取兩種美股資料集、整理欄位，並儲存至 JSON 與 SQLite3 資料庫。"""

    def __init__(self, stock_csv_path: str, sector_csv_path: str, output_dir: str) -> None:
        self.stock_csv_path = stock_csv_path
        self.sector_csv_path = sector_csv_path
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def load_sector_map(self) -> Dict[str, Dict[str, str]]:
        """讀取第二份資料集（股票代碼 -> 公司名稱與產業板塊）。"""
        sector_map: Dict[str, Dict[str, str]] = {}
        with open(self.sector_csv_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                ticker = normalize_ticker(row.get("ticker", ""))
                if ticker:
                    sector_map[ticker] = {
                        "company": str(row.get("company", "")).strip(),
                        "sector": str(row.get("sector", "Unknown")).strip(),
                    }
        return sector_map

    def load_and_enrich_stocks(self) -> List[Dict[str, Any]]:
        """讀取第一份美股價量資料，並結合產業資料與 lambda 計算欄位。"""
        sector_map = self.load_sector_map()
        records: List[Dict[str, Any]] = []

        with open(self.stock_csv_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                ticker = normalize_ticker(row.get("ticker", ""))
                open_p = float(row["open"])
                high_p = float(row["high"])
                low_p = float(row["low"])
                close_p = float(row["close"])
                volume = int(float(row["volume"]))

                info = sector_map.get(ticker, {"company": ticker, "sector": "Unknown"})
                records.append({
                    "date": str(row["date"]).strip(),
                    "ticker": ticker,
                    "company": info["company"],
                    "sector": info["sector"],
                    "open": open_p,
                    "high": high_p,
                    "low": low_p,
                    "close": close_p,
                    "volume": volume,
                    "intraday_range_pct": calc_intraday_range_pct(high_p, low_p, close_p),
                })
        return records

    def save_to_json(self, records: List[Dict[str, Any]], filename: str = "enriched_stocks.json") -> str:
        """將整合後資料存為 JSON 檔。"""
        out_path = os.path.join(self.output_dir, filename)
        with open(out_path, mode="w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)
        return out_path

    def save_to_sqlite(self, records: List[Dict[str, Any]], db_name: str = "us_stocks.db") -> str:
        """將整合後資料寫入 SQLite3 資料庫（符合加分項目）。"""
        db_path = os.path.join(self.output_dir, db_name)
        conn = sqlite3.connect(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS stock_prices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_date TEXT NOT NULL,
                    ticker TEXT NOT NULL,
                    company TEXT,
                    sector TEXT,
                    open_price REAL,
                    high_price REAL,
                    low_price REAL,
                    close_price REAL,
                    volume INTEGER,
                    intraday_range_pct REAL
                )
            """)
            cursor.execute("DELETE FROM stock_prices")
            rows_to_insert = [
                (
                    r["date"], r["ticker"], r["company"], r["sector"],
                    r["open"], r["high"], r["low"], r["close"],
                    r["volume"], r["intraday_range_pct"]
                )
                for r in records
            ]
            cursor.executemany("""
                INSERT INTO stock_prices (
                    trade_date, ticker, company, sector,
                    open_price, high_price, low_price, close_price,
                    volume, intraday_range_pct
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, rows_to_insert)
            conn.commit()
        finally:
            conn.close()
        return db_path
if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, "data")
    out_dir = os.path.join(data_dir, "output")
    test_loader = StockDataLoader(
        os.path.join(data_dir, "raw_stocks.csv"),
        os.path.join(data_dir, "stock_sectors.csv"),
        out_dir,
    )
    test_records = test_loader.load_and_enrich_stocks()
    print(f"[data_loader 獨立測試] 載入筆數：{len(test_records)}")