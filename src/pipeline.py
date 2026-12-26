"""Run the complete retail analysis with one command.

Week 6 connects loading, cleaning, feature creation, summaries, charts,
statistical comparison and report generation.  Besides the Markdown report
and PNG figures it saves machine-readable CSV/JSON outputs for later reuse.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from .analyze import summarize_metrics
from .agent import run_agent
from .charts import save_sales_charts
from .clean import clean_data
from .features import add_sales_features
from .load_data import load_data
from .report import collect_findings, render_template_report
from .stats import compare_order_values

REQUIRED_INPUT_COLUMNS = {
    "InvoiceNo", "StockCode", "Description", "Quantity",
    "InvoiceDate", "UnitPrice", "CustomerID", "Country",
}


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def run_pipeline(
    input_path: str | Path,
    output_dir: str | Path,
    *,
    mode: str = "template",
    model: str = "qwen2.5:3b",
    ollama_url: str = "http://localhost:11434",
    top_n: int = 10,
    limit: int | None = None,
) -> dict[str, Any]:
    """Execute the full analysis and return a manifest of generated outputs."""
    if mode not in {"template", "ollama"}:
        raise ValueError("mode 只能是 template 或 ollama")
    if top_n < 1:
        raise ValueError("top_n 必须是正整数")

    raw = load_data(input_path, limit)
    if raw.empty:
        raise ValueError("输入文件没有数据行")
    missing = sorted(REQUIRED_INPUT_COLUMNS - set(raw.columns))
    if missing:
        raise ValueError(f"输入数据缺少必要字段：{', '.join(missing)}")

    cleaned, reasons = clean_data(raw)
    if cleaned.empty:
        raise ValueError("数据清洗后没有可分析的有效交易")

    featured = add_sales_features(cleaned)
    summaries = summarize_metrics(featured, top_n)

    root = Path(output_dir)
    figures_dir = root / "figures"
    summaries_dir = root / "summaries"
    root.mkdir(parents=True, exist_ok=True)
    summaries_dir.mkdir(parents=True, exist_ok=True)
    figure_paths = save_sales_charts(summaries, figures_dir, top_n)

    stats_error = None
    try:
        stats = compare_order_values(featured)
    except ValueError as exc:
        stats = None
        stats_error = str(exc)

    findings = collect_findings(
        raw, cleaned, reasons, summaries, stats, figure_paths,
        Path(input_path).name, top_n,
    )
    if stats_error is not None:
        findings["stats_error"] = stats_error

    report_mode = "template"
    model_error = None
    selected_tools: list[str] = []
    if mode == "ollama":
        try:
            report, selected_tools = run_agent(findings, model, ollama_url)
            report_mode = f"ollama:{model}"
        except RuntimeError as exc:
            model_error = str(exc)
            report = render_template_report(findings)
            report_mode = "template-fallback"
    else:
        report = render_template_report(findings)

    report_path = root / "report.md"
    report_path.write_text(report, encoding="utf-8")
    summaries["orders"].to_csv(summaries_dir / "order_totals.csv", index=False, encoding="utf-8-sig")
    summaries["monthly"].to_csv(summaries_dir / "monthly_sales.csv", index=False, encoding="utf-8-sig")
    summaries["products"].to_csv(summaries_dir / "top_products.csv", index=False, encoding="utf-8-sig")
    summaries["countries"].to_csv(summaries_dir / "country_sales.csv", index=False, encoding="utf-8-sig")
    _write_json(summaries_dir / "cleaning.json", reasons)
    _write_json(
        summaries_dir / "statistics.json",
        {"result": stats, "error": stats_error},
    )

    manifest = {
        "input": str(input_path),
        "rows_read": len(raw),
        "rows_kept": len(cleaned),
        "report_mode": report_mode,
        "model_error": model_error,
        "selected_tools": selected_tools,
        "stats_error": stats_error,
        "report": str(report_path),
        "figures": [str(path) for path in figure_paths],
        "summaries": str(summaries_dir),
    }
    _write_json(root / "manifest.json", manifest)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="一条命令运行完整零售数据分析")
    parser.add_argument("--input", required=True, help="本地 CSV 或 Excel 文件路径")
    parser.add_argument("--output-dir", default="outputs/pipeline", help="全部结果的输出目录")
    parser.add_argument("--mode", choices=["template", "ollama"], default="template")
    parser.add_argument("--model", default="qwen2.5:3b", help="Ollama 模型名")
    parser.add_argument("--ollama-url", default="http://localhost:11434", help="Ollama 服务地址")
    parser.add_argument("--top-n", type=int, default=10, help="商品和国家排行数量")
    parser.add_argument("--limit", type=int, default=None, help="调试时只读取前 N 行")
    parser.add_argument("--pdf", action="store_true", help="同时导出包含图表的 PDF 报告")
    args = parser.parse_args()

    try:
        result = run_pipeline(
            args.input,
            args.output_dir,
            mode=args.mode,
            model=args.model,
            ollama_url=args.ollama_url,
            top_n=args.top_n,
            limit=args.limit,
        )
    except (OSError, ValueError, ImportError, UnicodeError, pd.errors.ParserError) as exc:
        parser.exit(1, f"流水线失败：{exc}\n")

    print(f"流水线完成：读取 {result['rows_read']:,} 行，清洗后 {result['rows_kept']:,} 行。")
    print(f"报告：{result['report']}")
    if args.pdf:
        from .pdf_report import export_pdf
        pdf_path = Path(args.output_dir) / "report.pdf"
        try:
            export_pdf(Path(result["report"]), pdf_path, [Path(path) for path in result["figures"]])
        except (ImportError, RuntimeError, OSError) as exc:
            parser.exit(1, f"PDF 导出失败，Markdown 报告已生成：{exc}\n")
        print(f"PDF 报告：{pdf_path}")
    print(f"图表：{Path(args.output_dir) / 'figures'}")
    print(f"汇总：{result['summaries']}")
    print(f"报告模式：{result['report_mode']}")
    if result["stats_error"]:
        print(f"提示：统计检验已跳过：{result['stats_error']}")
    if result["model_error"]:
        print(f"警告：Ollama 调用失败，已回退模板模式：{result['model_error']}", file=sys.stderr)
    if args.limit is not None:
        print(f"注意：只处理前 {args.limit} 行，结果不代表全量数据。")


if __name__ == "__main__":
    main()
