"""第六周完整流水线测试。"""

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.pipeline import run_pipeline  # noqa: E402


def test_pipeline_generates_all_outputs_for_small_sample(tmp_path):
    sample = Path(__file__).resolve().parents[1] / "data" / "sample.csv"
    output = tmp_path / "run"

    result = run_pipeline(sample, output)

    assert result["rows_read"] == 7
    assert result["rows_kept"] == 4
    assert result["stats_error"] is not None
    assert (output / "report.md").is_file()
    assert (output / "manifest.json").is_file()
    assert (output / "figures" / "monthly_sales.png").is_file()
    assert (output / "figures" / "top_products.png").is_file()
    assert (output / "figures" / "top_countries.png").is_file()
    assert (output / "summaries" / "monthly_sales.csv").is_file()
    assert (output / "summaries" / "order_totals.csv").is_file()
    assert "未能完成统计检验" in (output / "report.md").read_text(encoding="utf-8")


def test_pipeline_rejects_empty_input(tmp_path):
    empty = tmp_path / "empty.csv"
    empty.write_text("InvoiceNo,Quantity,InvoiceDate,UnitPrice\n", encoding="utf-8")

    with pytest.raises(ValueError, match="没有数据行"):
        run_pipeline(empty, tmp_path / "out")


def test_pipeline_reports_missing_columns(tmp_path):
    bad = tmp_path / "bad.csv"
    pd.DataFrame({"InvoiceNo": ["1"], "Quantity": [1]}).to_csv(bad, index=False)

    with pytest.raises(ValueError, match="缺少必要字段"):
        run_pipeline(bad, tmp_path / "out")


def test_pipeline_ollama_failure_falls_back_to_template(tmp_path, monkeypatch):
    sample = Path(__file__).resolve().parents[1] / "data" / "sample.csv"

    def fail(*args, **kwargs):
        raise RuntimeError("测试中的 Ollama 不可用")

    monkeypatch.setattr("src.pipeline.run_agent", fail)
    result = run_pipeline(sample, tmp_path / "run", mode="ollama")

    assert result["report_mode"] == "template-fallback"
    assert "Ollama 不可用" in result["model_error"]
    manifest = json.loads((tmp_path / "run" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["report_mode"] == "template-fallback"
