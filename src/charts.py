"""Plot the sales summaries produced by the Week 3 analysis."""

from __future__ import annotations

import argparse
from pathlib import Path
from textwrap import shorten

import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.dates import DateFormatter
from matplotlib.figure import Figure

from .analyze import summarize_metrics
from .clean import clean_data
from .features import add_sales_features
from .load_data import load_data


def save_sales_charts(
    summaries: dict[str, pd.DataFrame], output_dir: str | Path, top_n: int = 10
) -> list[Path]:
    """Save the monthly, product and country plots as PNG files."""
    if top_n < 1:
        raise ValueError("top_n 必须是正整数")

    monthly = summaries["monthly"]
    if monthly.empty:
        raise ValueError("清洗后没有可绘图的交易")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    monthly_path = output_dir / "monthly_sales.png"
    figure = Figure(figsize=(10, 4.5), layout="constrained")
    FigureCanvasAgg(figure)
    ax = figure.subplots()
    months = pd.to_datetime(monthly["InvoiceMonth"], format="%Y-%m")
    ax.plot(months, monthly["Sales"], marker="o", color="#226d75")
    ax.set_title("Monthly sales")
    ax.set_ylabel("Sales (GBP)")
    ax.set_xticks(months.iloc[::max(1, (len(months) + 11) // 12)])
    ax.xaxis.set_major_formatter(DateFormatter("%Y-%m"))
    ax.tick_params(axis="x", labelrotation=30)
    ax.ticklabel_format(axis="y", style="plain")
    ax.grid(axis="y", alpha=0.25)
    figure.savefig(monthly_path, dpi=150)

    products = summaries["products"].head(top_n)
    product_labels = [
        f"{code}  {shorten(str(description), width=36, placeholder='...')}"
        for code, description in zip(products["StockCode"], products["Description"])
    ]
    countries = summaries["countries"].head(top_n)
    product_path = output_dir / "top_products.png"
    country_path = output_dir / "top_countries.png"
    _save_ranking(product_labels, products["Sales"], "Top products by sales", product_path)
    _save_ranking(
        countries["Country"].fillna("(unknown)").astype(str).tolist(),
        countries["Sales"], "Top countries by sales", country_path,
    )
    return [monthly_path, product_path, country_path]


def _save_ranking(labels: list[str], sales: pd.Series, title: str, path: Path) -> None:
    figure = Figure(figsize=(10, max(3, 0.4 * len(labels) + 1.2)), layout="constrained")
    FigureCanvasAgg(figure)
    ax = figure.subplots()
    positions = range(len(labels))
    ax.barh(positions, sales, color="#226d75")
    ax.set_yticks(positions, labels)
    ax.invert_yaxis()
    ax.set_title(title)
    ax.set_xlabel("Sales (GBP)")
    ax.ticklabel_format(axis="x", style="plain")
    ax.grid(axis="x", alpha=0.25)
    ax.set_axisbelow(True)
    figure.savefig(path, dpi=150)


def main() -> None:
    parser = argparse.ArgumentParser(description="生成零售销售图表")
    parser.add_argument("--input", required=True, help="本地 CSV 或 Excel 路径")
    parser.add_argument("--output-dir", default="outputs/week04", help="图表输出目录")
    parser.add_argument("--top-n", type=int, default=10, help="商品和国家排行数量")
    parser.add_argument("--limit", type=int, help="调试时只处理前 N 行")
    args = parser.parse_args()

    try:
        raw = load_data(args.input, args.limit)
        cleaned, _ = clean_data(raw)
        summaries = summarize_metrics(add_sales_features(cleaned), args.top_n)
        paths = save_sales_charts(summaries, args.output_dir, args.top_n)
    except (OSError, ValueError, ImportError, UnicodeError, pd.errors.ParserError) as exc:
        parser.exit(1, f"绘图失败：{exc}\n")

    print(f"读取 {len(raw):,} 行，清洗后 {len(cleaned):,} 行，覆盖 {len(summaries['monthly'])} 个月。")
    for path in paths:
        print(path)
    if args.limit is not None:
        print(f"当前只使用前 {args.limit} 行，图表不代表全量数据。")


if __name__ == "__main__":
    main()
