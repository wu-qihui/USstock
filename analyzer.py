import os
import sqlite3
from typing import Dict, List, Optional, Tuple
import pandas as pd


def load_from_sqlite_by_sql(
    db_path: str,
    min_volume: int = 0,
    selected_tickers: Optional[List[str]] = None,
) -> pd.DataFrame:
    """使用 SQL 查詢從 SQLite3 資料庫讀取資料，再轉為 Pandas DataFrame。"""
    conn = sqlite3.connect(db_path)
    try:
        where_clauses = ["volume >= ?"]
        params: list = [min_volume]

        if selected_tickers:
            clean_tickers = [t.strip().upper() for t in selected_tickers if t and t.strip()]
            if clean_tickers:
                placeholders = ", ".join(["?"] * len(clean_tickers))
                where_clauses.append(f"UPPER(ticker) IN ({placeholders})")
                params.extend(clean_tickers)

        where_sql = " AND ".join(where_clauses)
        query = f"""
            SELECT
                trade_date AS date,
                ticker,
                company,
                sector,
                open_price AS open,
                high_price AS high,
                low_price AS low,
                close_price AS close,
                volume,
                intraday_range_pct
            FROM stock_prices
            WHERE {where_sql}
            ORDER BY ticker ASC, trade_date ASC
        """
        df = pd.read_sql_query(query, conn, params=tuple(params))
    finally:
        conn.close()
    return df


def clean_and_prepare_df(df: pd.DataFrame) -> pd.DataFrame:
    """清理缺失值、重複值與型別，並計算日報酬率與區間累積報酬率。"""
    cleaned = df.copy()
    cleaned = cleaned.drop_duplicates(subset=["date", "ticker"])
    cleaned["date"] = pd.to_datetime(cleaned["date"], errors="coerce")
    for col in ["open", "high", "low", "close", "volume", "intraday_range_pct"]:
        if col in cleaned.columns:
            cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")

    cleaned = cleaned.dropna(subset=["date", "ticker", "close", "volume"])
    cleaned = cleaned.sort_values(["ticker", "date"]).reset_index(drop=True)

    # 日報酬率（%）
    cleaned["daily_return_pct"] = (
        cleaned.groupby("ticker")["close"].pct_change().fillna(0.0) * 100
    ).round(2)

    # 相較於該檔股票首日收盤的累積漲跌幅（%）
    first_close = cleaned.groupby("ticker")["close"].transform("first")
    cleaned["cumulative_return_pct"] = (
        ((cleaned["close"] - first_close) / first_close) * 100
    ).round(2)

    return cleaned


def summarize_by_sector(df: pd.DataFrame) -> pd.DataFrame:
    """依產業板塊分組統計。"""
    if df.empty:
        return pd.DataFrame(
            columns=[
                "sector",
                "record_count",
                "avg_close",
                "avg_volume",
                "avg_daily_return_pct",
                "avg_intraday_range_pct",
            ]
        )

    summary = (
        df.groupby("sector", as_index=False)
        .agg(
            record_count=("ticker", "count"),
            avg_close=("close", "mean"),
            avg_volume=("volume", "mean"),
            avg_daily_return_pct=("daily_return_pct", "mean"),
            avg_intraday_range_pct=("intraday_range_pct", "mean"),
        )
    )
    summary["avg_close"] = summary["avg_close"].round(2)
    summary["avg_volume"] = summary["avg_volume"].round(0).astype(int)
    summary["avg_daily_return_pct"] = summary["avg_daily_return_pct"].round(2)
    summary["avg_intraday_range_pct"] = summary["avg_intraday_range_pct"].round(2)
    return summary.sort_values("avg_daily_return_pct", ascending=False).reset_index(drop=True)


def summarize_by_ticker(df: pd.DataFrame) -> pd.DataFrame:
    """依個股分組統計累積報酬與平均日內振幅。"""
    if df.empty:
        return pd.DataFrame(
            columns=[
                "ticker",
                "company",
                "sector",
                "trading_days",
                "latest_close",
                "total_volume",
                "final_cumulative_return_pct",
                "avg_intraday_range_pct",
            ]
        )

    summary = (
        df.groupby(["ticker", "company", "sector"], as_index=False)
        .agg(
            trading_days=("date", "count"),
            latest_close=("close", "last"),
            total_volume=("volume", "sum"),
            final_cumulative_return_pct=("cumulative_return_pct", "last"),
            avg_intraday_range_pct=("intraday_range_pct", "mean"),
        )
    )
    summary["latest_close"] = summary["latest_close"].round(2)
    summary["final_cumulative_return_pct"] = summary["final_cumulative_return_pct"].round(2)
    summary["avg_intraday_range_pct"] = summary["avg_intraday_range_pct"].round(2)
    return summary.sort_values("final_cumulative_return_pct", ascending=False).reset_index(drop=True)


def run_analysis_from_db(
    db_path: str,
    output_dir: str,
    selected_tickers: Optional[List[str]] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, Dict[str, str]]:
    """從 SQLite3 查詢資料並完成分析與報表輸出。"""
    raw_df = load_from_sqlite_by_sql(
        db_path,
        min_volume=0,
        selected_tickers=selected_tickers,
    )
    cleaned_df = clean_and_prepare_df(raw_df)
    sector_df = summarize_by_sector(cleaned_df)
    ticker_df = summarize_by_ticker(cleaned_df)

    cleaned_csv = os.path.join(output_dir, "cleaned_stocks.csv")
    sector_csv = os.path.join(output_dir, "sector_summary.csv")
    ticker_csv = os.path.join(output_dir, "ticker_summary.csv")

    cleaned_df.to_csv(cleaned_csv, index=False, encoding="utf-8-sig")
    sector_df.to_csv(sector_csv, index=False, encoding="utf-8-sig")
    ticker_df.to_csv(ticker_csv, index=False, encoding="utf-8-sig")

    paths = {
        "cleaned_csv": cleaned_csv,
        "sector_csv": sector_csv,
        "ticker_csv": ticker_csv,
    }
    return cleaned_df, sector_df, ticker_df, paths


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    db_file = os.path.join(base_dir, "data", "output", "us_stocks.db")
    out_dir = os.path.join(base_dir, "data", "output")
    c_df, s_df, t_df, _ = run_analysis_from_db(db_file, out_dir)
    print(f"[analyzer 獨立測試] 清洗後筆數：{len(c_df)}，產業數：{len(s_df)}，標的數：{len(t_df)}")