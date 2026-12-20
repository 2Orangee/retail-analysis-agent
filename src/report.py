"""Generate a Markdown analysis report from the previous weeks' results.

Week 5 scope: collect the numbers, chart descriptions and statistical-test
result produced by Weeks 1-4, then turn them into a Markdown report using one
of two backends:

* ``template`` -- a deterministic, model-free report built directly from the
  computed values (always works, no network or model required).
* ``ollama``   -- ask a local Ollama model to write the report while being
  restricted to the computed numbers only.

Both backends share the same ``collect_findings`` input assembly, so the model
never receives anything it could use to invent numbers beyond the real output.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from .analyze import summarize_metrics
from .charts import save_sales_charts
from .clean import RULE_DESCRIPTIONS, clean_data
from .features import add_sales_features
from .load_data import load_data
from .stats import compare_order_values

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "report.txt"


# --------------------------------------------------------------------------- #
# Collect the real results into a plain, model-friendly dictionary.
# --------------------------------------------------------------------------- #
def _money(value: float) -> str:
    """Format an amount with thousands separators and two decimals."""
    return f"{value:,.2f}"


def _int(value: int) -> str:
    """Format an integer with thousands separators."""
    return f"{value:,}"


def collect_findings(
    frame: pd.DataFrame,
    cleaned: pd.DataFrame,
    reasons: dict[str, int],
    summaries: dict[str, pd.DataFrame],
    stats: dict[str, int | float] | None,
    figure_paths: list[Path],
    source_name: str,
    top_n: int,
) -> dict[str, Any]:
    """Bundle every computed value into a single dict for report generation.

    The returned dict contains only numbers that the program actually produced;
    nothing here is estimated or invented.

    Each amount/count also carries a ``*_fmt`` sibling with the thousands
    separators already applied.  A small model can copy those strings verbatim
    instead of re-inserting commas by itself (the source of Week 5's mis-placed
    separators), and the prompt instructs it to do exactly that.
    """
    monthly = summaries["monthly"]
    products = summaries["products"]
    countries = summaries["countries"]

    peak_month = monthly.sort_values("Sales", ascending=False).iloc[0]
    top_country = countries.iloc[0]

    return {
        "source_name": source_name,
        "rows_read": int(len(frame)),
        "rows_read_fmt": _int(len(frame)),
        "rows_kept": int(reasons.get("total_kept", 0)),
        "rows_kept_fmt": _int(int(reasons.get("total_kept", 0))),
        "rows_removed": int(reasons.get("total_removed", 0)),
        "rows_removed_fmt": _int(int(reasons.get("total_removed", 0))),
        "cleaning_reasons": {
            desc: int(reasons.get(key, 0)) for key, desc in RULE_DESCRIPTIONS.items()
        },
        "cleaning_reasons_fmt": {
            desc: _int(int(reasons.get(key, 0))) for key, desc in RULE_DESCRIPTIONS.items()
        },
        "order_count": int(len(summaries["orders"])),
        "order_count_fmt": _int(int(len(summaries["orders"]))),
        "month_count": int(len(monthly)),
        "month_count_fmt": _int(int(len(monthly))),
        "total_sales": float(monthly["Sales"].sum()),
        "total_sales_fmt": _money(float(monthly["Sales"].sum())),
        "monthly_sales": [
            {
                "month": str(row["InvoiceMonth"]),
                "sales": round(float(row["Sales"]), 2),
                "sales_fmt": _money(float(row["Sales"])),
            }
            for _, row in monthly.iterrows()
        ],
        "peak_month": {
            "month": str(peak_month["InvoiceMonth"]),
            "sales": round(float(peak_month["Sales"]), 2),
            "sales_fmt": _money(float(peak_month["Sales"])),
        },
        "top_products": [
            {
                "stock_code": str(row["StockCode"]),
                "description": str(row["Description"]),
                "quantity": int(row["Quantity"]),
                "quantity_fmt": _int(int(row["Quantity"])),
                "sales": round(float(row["Sales"]), 2),
                "sales_fmt": _money(float(row["Sales"])),
            }
            for _, row in products.iterrows()
        ],
        "top_countries": [
            {
                "country": str(row["Country"]),
                "sales": round(float(row["Sales"]), 2),
                "sales_fmt": _money(float(row["Sales"])),
            }
            for _, row in countries.head(top_n).iterrows()
        ],
        "top_country": {
            "country": str(top_country["Country"]),
            "sales": round(float(top_country["Sales"]), 2),
            "sales_fmt": _money(float(top_country["Sales"])),
        },
        "stats": None if stats is None else {
            "uk_count": int(stats["uk_count"]),
            "uk_count_fmt": _int(int(stats["uk_count"])),
            "non_uk_count": int(stats["non_uk_count"]),
            "non_uk_count_fmt": _int(int(stats["non_uk_count"])),
            "uk_median": round(float(stats["uk_median"]), 2),
            "uk_median_fmt": _money(float(stats["uk_median"])),
            "non_uk_median": round(float(stats["non_uk_median"]), 2),
            "non_uk_median_fmt": _money(float(stats["non_uk_median"])),
            "u_statistic": round(float(stats["u_statistic"]), 1),
            "u_statistic_fmt": f"{float(stats['u_statistic']):,.1f}",
            "p_value": float(stats["p_value"]),
            "p_value_fmt": f"{float(stats['p_value']):.6g}",
            "rank_biserial": round(float(stats["rank_biserial"]), 4),
            "rank_biserial_fmt": f"{float(stats['rank_biserial']):+.4f}",
        },
        "figures": [str(path) for path in figure_paths],
    }


# --------------------------------------------------------------------------- #
# Template backend: deterministic, no model required.
# --------------------------------------------------------------------------- #
def render_template_report(findings: dict[str, Any], *, omit_stats: bool = False) -> str:
    """Render a complete Markdown report purely from the computed findings.

    ``omit_stats`` is used by the Week 8 comparison experiment: when ``True``
    the statistical-test section is left out entirely (with a short note), so
    one can observe how the report's usefulness changes without that part.
    """
    monthly = findings["monthly_sales"]
    products = findings["top_products"]
    countries = findings["top_countries"]
    stats = findings.get("stats")
    cleaning = findings["cleaning_reasons"]

    lines: list[str] = []
    lines.append("# 零售数据分析报告")
    lines.append("")
    lines.append(f"- 数据来源：`{findings['source_name']}`")
    lines.append(f"- 读取行数：{findings['rows_read']:,}")
    lines.append(f"- 清洗后保留：{findings['rows_kept']:,} 行，移除：{findings['rows_removed']:,} 行")
    lines.append("")

    lines.append("## 一、数据清洗")
    lines.append("")
    lines.append("沿用第二周的清洗规则，各类问题独立统计（同一行可能命中多类）：")
    lines.append("")
    lines.append("| 规则 | 命中行数 |")
    lines.append("|---|---:|")
    for desc, count in cleaning.items():
        lines.append(f"| {desc} | {count:,} |")
    lines.append("")

    lines.append("## 二、销售概况")
    lines.append("")
    lines.append(f"清洗后共 **{findings['order_count']:,}** 个订单，覆盖 **{findings['month_count']}** 个月，销售总额 **£{findings['total_sales']:,.2f}**。")
    lines.append("")
    peak = findings["peak_month"]
    lines.append(f"销售额最高的月份是 **{peak['month']}**（£{peak['sales']:,.2f}）。")
    lines.append("")

    lines.append("### 月度销售额")
    lines.append("")
    lines.append("| 月份 | 销售额（GBP） |")
    lines.append("|---|---:|")
    for row in monthly:
        lines.append(f"| {row['month']} | £{row['sales']:,.2f} |")
    lines.append("")

    lines.append(f"### 热门商品（按销售额，前 {len(products)}）")
    lines.append("")
    lines.append("| 商品编号 | 描述 | 销量 | 销售额（GBP） |")
    lines.append("|---|---|---:|---:|")
    for row in products:
        lines.append(f"| {row['stock_code']} | {row['description']} | {row['quantity']:,} | £{row['sales']:,.2f} |")
    lines.append("")

    lines.append(f"### 国家销售额（前 {len(countries)}）")
    lines.append("")
    lines.append("| 国家 | 销售额（GBP） |")
    lines.append("|---|---:|")
    for row in countries:
        lines.append(f"| {row['country']} | £{row['sales']:,.2f} |")
    lines.append("")

    lines.append("## 三、英国与非英国订单金额比较")
    lines.append("")
    if omit_stats:
        lines.append("> 本报告按对比实验要求省略了统计检验部分，仅保留描述性销售指标，用于观察缺少检验说明时报告的信息完整度变化。")
    elif stats is None:
        reason = findings.get("stats_error", "当前数据不足以完成统计检验")
        lines.append(f"未能完成统计检验：{reason}。其他销售指标和图表不受影响。")
    else:
        lines.append("按发票号汇总订单金额，比较英国与非英国两组，采用双侧 Mann–Whitney U 检验（渐近法）。零假设为两组订单金额分布相同。")
        lines.append("")
        lines.append("| 分组 | 订单数 | 金额中位数 |")
        lines.append("|---|---:|---:|")
        lines.append(f"| 英国 | {stats['uk_count']:,} | £{stats['uk_median']:,.2f} |")
        lines.append(f"| 非英国 | {stats['non_uk_count']:,} | £{stats['non_uk_median']:,.2f} |")
        lines.append("")
        lines.append(f"U = {stats['u_statistic']:,.1f}，p = {stats['p_value']:.6g}，秩二列相关（英国相对非英国）{stats['rank_biserial']:+.4f}。")
        lines.append("")
        lines.append("**解读**：结果只描述这批数据中的分布差异，不构成因果结论。同一客户可能重复下单，非英国组也汇集了多个国家。")
    lines.append("")

    if findings["figures"]:
        lines.append("## 四、图表")
        lines.append("")
        for fig in findings["figures"]:
            name = Path(fig).name
            lines.append(f"- `{name}`")
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("本报告由模板模式生成，所有数字均来自程序实际计算输出。")
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Ollama backend: local model, restricted to computed numbers only.
# --------------------------------------------------------------------------- #
def load_prompt() -> str:
    """Return the model prompt text from prompts/report.txt."""
    if not PROMPT_PATH.is_file():
        return (
            "你是零售数据分析助手。请仅依据下面给出的 JSON 结果，"
            "用中文写一份 Markdown 分析报告。不要编造任何未提供的数字，"
            "不要声称因果结论。"
        )
    return PROMPT_PATH.read_text(encoding="utf-8")


def _ollama_endpoint(base_url: str) -> str:
    return base_url.rstrip("/") + "/api/generate"


def generate_with_ollama(
    findings: dict[str, Any], model: str, base_url: str = "http://localhost:11434", timeout: int = 300
) -> str:
    """Ask a local Ollama model to write the report from the findings.

    Raises ``RuntimeError`` if Ollama is unreachable or returns an error, so the
    caller can fall back to the template backend.
    """
    try:
        import requests  # local import so the template path works without it
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("缺少 requests 依赖，无法调用 Ollama；请运行 pip install requests") from exc

    prompt = load_prompt()
    payload = {
        "model": model,
        "prompt": prompt + "\n\n计算结果（JSON）：\n" + json.dumps(findings, ensure_ascii=False, indent=2),
        "stream": False,
    }
    try:
        response = requests.post(_ollama_endpoint(base_url), json=payload, timeout=timeout)
    except requests.RequestException as exc:
        raise RuntimeError(f"无法连接 Ollama（{base_url}）：{exc}") from exc

    if response.status_code != 200:
        raise RuntimeError(f"Ollama 返回错误状态 {response.status_code}：{response.text[:200]}")

    data = response.json()
    text = data.get("response", "").strip()
    if not text:
        raise RuntimeError("Ollama 返回了空报告")
    return text


# --------------------------------------------------------------------------- #
# Pipeline: shared by both backends, mirrors Weeks 1-4 exactly.
# --------------------------------------------------------------------------- #
def build_findings(
    input_path: str | Path, limit: int | None, top_n: int, output_dir: str | Path
) -> tuple[dict[str, Any], list[Path]]:
    """Run the Week 1-4 analysis and return ``(findings, figure_paths)``."""
    raw = load_data(input_path, limit)
    cleaned, reasons = clean_data(raw)
    featured = add_sales_features(cleaned)
    summaries = summarize_metrics(featured, top_n)
    stats_error = None
    try:
        stats = compare_order_values(featured)
    except ValueError as exc:
        stats = None
        stats_error = str(exc)
    figure_paths = save_sales_charts(summaries, output_dir, top_n)
    source_name = Path(input_path).name
    findings = collect_findings(raw, cleaned, reasons, summaries, stats, figure_paths, source_name, top_n)
    if stats_error is not None:
        findings["stats_error"] = stats_error
    return findings, figure_paths


def main() -> None:
    parser = argparse.ArgumentParser(description="生成零售数据分析 Markdown 报告")
    parser.add_argument("--input", required=True, help="本地 CSV 或 Excel 文件路径")
    parser.add_argument("--output", default="examples/example_report.md", help="报告输出路径")
    parser.add_argument("--mode", choices=["template", "ollama"], default="template", help="报告生成方式")
    parser.add_argument("--model", default="qwen2.5:3b", help="Ollama 模型名（仅 mode=ollama）")
    parser.add_argument("--ollama-url", default="http://localhost:11434", help="Ollama 服务地址")
    parser.add_argument("--top-n", type=int, default=10, help="商品和国家排行数量")
    parser.add_argument("--figures-dir", default="outputs/week05", help="图表输出目录")
    parser.add_argument("--limit", type=int, default=None, help="只处理前 N 行；默认全部")
    parser.add_argument("--omit-stats", action="store_true", help="第八周对比实验：省略统计检验部分")
    args = parser.parse_args()

    try:
        findings, figure_paths = build_findings(args.input, args.limit, args.top_n, args.figures_dir)
    except (OSError, ValueError, ImportError, UnicodeError, pd.errors.ParserError) as exc:
        parser.exit(1, f"分析失败：{exc}\n")

    if args.mode == "ollama":
        try:
            from .agent import run_agent
            report, selected = run_agent(findings, args.model, args.ollama_url)
            mode_note = f"Ollama 模型 `{args.model}`；选择工具：{', '.join(selected)}"
        except RuntimeError as exc:
            print(f"警告：{exc}", file=sys.stderr)
            print("已回退到模板模式生成报告。", file=sys.stderr)
            report = render_template_report(findings, omit_stats=args.omit_stats)
            mode_note = "模板模式（Ollama 调用失败后回退）"
    else:
        report = render_template_report(findings, omit_stats=args.omit_stats)
        mode_note = "模板模式" + ("（省略统计检验）" if args.omit_stats else "")

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report, encoding="utf-8")

    print(f"生成报告：{out_path}")
    print(f"生成方式：{mode_note}")
    print(f"图表目录：{args.figures_dir}")
    for path in figure_paths:
        print(f"  图：{path}")
    if args.limit is not None:
        print(f"注意：指定了 --limit {args.limit}，本报告只代表前 N 行数据。")


if __name__ == "__main__":
    main()
