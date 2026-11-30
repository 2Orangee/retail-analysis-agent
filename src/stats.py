"""Compare UK and non-UK order values with a Mann–Whitney U test."""

from __future__ import annotations

import argparse

import pandas as pd
from scipy.stats import mannwhitneyu

from .clean import clean_data
from .features import add_sales_features
from .load_data import load_data


def compare_order_values(featured: pd.DataFrame) -> dict[str, int | float]:
    """Compare the distributions with one observation per invoice."""
    required = {"InvoiceNo", "Country", "OrderTotal"}
    missing = sorted(required - set(featured.columns))
    if missing:
        raise ValueError(f"缺少订单比较所需字段：{', '.join(missing)}")

    # OrderTotal from Week 3 is repeated on the rows of the same invoice.
    rows = featured[["InvoiceNo", "Country", "OrderTotal"]].copy()
    rows["Country"] = rows["Country"].astype("string").str.strip().str.casefold().replace("", pd.NA)
    orders = rows.groupby("InvoiceNo", dropna=False).agg(
        country=("Country", "first"),
        country_count=("Country", "nunique"),
        known_rows=("Country", "count"),
        total_rows=("Country", "size"),
        total=("OrderTotal", "first"),
    )
    valid = orders.loc[
        orders.index.notna() & orders["country_count"].eq(1)
        & orders["known_rows"].eq(orders["total_rows"]) & orders["total"].notna()
    ]
    uk = valid.loc[valid["country"].eq("united kingdom"), "total"]
    non_uk = valid.loc[valid["country"].ne("united kingdom"), "total"]
    if min(len(uk), len(non_uk)) < 2:
        raise ValueError(f"两组各需至少 2 个订单（英国 {len(uk)}，非英国 {len(non_uk)}）")

    result = mannwhitneyu(uk, non_uk, alternative="two-sided", method="asymptotic")
    return {
        "uk_count": len(uk),
        "non_uk_count": len(non_uk),
        "excluded_orders": len(orders) - len(valid),
        "uk_median": float(uk.median()),
        "non_uk_median": float(non_uk.median()),
        "u_statistic": float(result.statistic),
        "p_value": float(result.pvalue),
        "rank_biserial": float(2 * result.statistic / (len(uk) * len(non_uk)) - 1),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="比较英国与非英国订单金额分布")
    parser.add_argument("--input", required=True, help="本地 CSV 或 Excel 路径")
    parser.add_argument("--limit", type=int, help="调试时只处理前 N 行")
    args = parser.parse_args()

    try:
        raw = load_data(args.input, args.limit)
        cleaned, _ = clean_data(raw)
        result = compare_order_values(add_sales_features(cleaned))
    except (OSError, ValueError, ImportError, UnicodeError, pd.errors.ParserError) as exc:
        parser.exit(1, f"检验失败：{exc}\n")

    print(f"读取 {len(raw):,} 行，清洗后 {len(cleaned):,} 行。")
    print(f"英国：{result['uk_count']:,} 个订单，中位数 £{result['uk_median']:,.2f}")
    print(f"非英国：{result['non_uk_count']:,} 个订单，中位数 £{result['non_uk_median']:,.2f}")
    print(f"排除无法明确归组或计算金额的订单：{result['excluded_orders']:,}")
    print(f"双侧 Mann–Whitney U：U = {result['u_statistic']:,.1f}，p = {result['p_value']:.6g}")
    print(f"秩二列相关（英国相对非英国）：{result['rank_biserial']:+.4f}")
    if args.limit is not None:
        print(f"当前只使用前 {args.limit} 行，检验结果不代表全量数据。")


if __name__ == "__main__":
    main()
