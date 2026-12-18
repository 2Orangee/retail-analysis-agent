"""The model can only request known, precomputed analysis tools."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.agent import execute_tool, run_agent, select_tools  # noqa: E402


def test_tool_rejects_unknown_name():
    with pytest.raises(ValueError, match="不允许调用"):
        execute_tool("run_python", {})


def test_tool_selection_rejects_unsafe_model_output(monkeypatch):
    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {"response": '{"tools":["run_python"]}'}

    monkeypatch.setattr("requests.post", lambda *args, **kwargs: Response())
    overview = {"rows_kept": 4, "order_count": 3, "month_count": 1,
                "total_sales": 42, "stats": None}
    with pytest.raises(RuntimeError, match="白名单"):
        select_tools(overview, "test-model", "http://localhost:11434")


def test_agent_passes_real_tool_result_to_report(monkeypatch):
    findings = {"monthly_sales": [{"month": "2026-01", "sales": 42.0}],
                "peak_month": {"month": "2026-01", "sales": 42.0}}
    monkeypatch.setattr("src.agent.select_tools", lambda *args: ["monthly_trend"])

    def report(context, model, url):
        assert context["tool_results"]["monthly_trend"]["monthly_sales"] == findings["monthly_sales"]
        return "# 报告"

    monkeypatch.setattr("src.report.generate_with_ollama", report)
    content, selected = run_agent(findings, "test-model", "http://localhost:11434")
    assert content == "# 报告"
    assert selected == ["monthly_trend"]
