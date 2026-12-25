import os
from typing import List
import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import seaborn as sns


def generate_charts(
    cleaned_df: pd.DataFrame,
    sector_df: pd.DataFrame,
    ticker_df: pd.DataFrame,
    output_dir: str,
) -> List[str]:
    """產生靜態圖表（PNG）與互動式視覺化圖表（HTML）。"""
    os.makedirs(output_dir, exist_ok=True)
    sns.set_theme(style="whitegrid")
    saved_files: List[str] = []

    # 圖 1：各美股標的收盤價走勢
    fig1, ax1 = plt.subplots(figsize=(8, 4.5))
    for ticker, group in cleaned_df.groupby("ticker"):
        ax1.plot(group["date"], group["close"], marker="o", label=ticker)
    ax1.set_title("US Stocks Closing Price Trend")
    ax1.set_xlabel("Date")
    ax1.set_ylabel("Close Price (USD)")
    ax1.legend(loc="best")
    fig1.autofmt_xdate()
    fig1.tight_layout()
    chart1_path = os.path.join(output_dir, "closing_price_trend.png")
    fig1.savefig(chart1_path, dpi=150)
    plt.close(fig1)
    saved_files.append(chart1_path)

    # 圖 2：各產業平均日報酬率比較
    fig2, ax2 = plt.subplots(figsize=(7.5, 4.2))
    sns.barplot(data=sector_df, x="sector", y="avg_daily_return_pct", ax=ax2)
    ax2.set_title("Average Daily Return (%) by Sector")
    ax2.set_xlabel("Sector")
    ax2.set_ylabel("Avg Daily Return (%)")
    plt.xticks(rotation=20)
    fig2.tight_layout()
    chart2_path = os.path.join(output_dir, "sector_return_comparison.png")
    fig2.savefig(chart2_path, dpi=150)
    plt.close(fig2)
    saved_files.append(chart2_path)

    # 圖 3（加分互動視覺化）：Plotly 累積報酬率與日內振幅互動圖
    fig3 = px.line(
        cleaned_df,
        x="date",
        y="cumulative_return_pct",
        color="ticker",
        hover_data=["company", "sector", "close", "intraday_range_pct"],
        markers=True,
        title="Interactive Cumulative Return (%) by US Stock Ticker",
    )
    fig3.update_layout(
        xaxis_title="Date",
        yaxis_title="Cumulative Return (%)",
    )
    html_path = os.path.join(output_dir, "interactive_cumulative_return.html")
    fig3.write_html(html_path)
    saved_files.append(html_path)

    return saved_files
if __name__ == "__main__":
    from analyzer import run_analysis_from_db

    base_dir = os.path.dirname(os.path.abspath(__file__))
    db_file = os.path.join(base_dir, "data", "output", "us_stocks.db")
    out_dir = os.path.join(base_dir, "data", "output")
    c_df, s_df, t_df, _ = run_analysis_from_db(db_file, out_dir)
    files = generate_charts(c_df, s_df, t_df, out_dir)
    print("[visualizer 獨立測試] 產出檔案：", files)