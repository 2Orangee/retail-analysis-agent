"""A small, constrained tool selection loop for the local Ollama model."""

from __future__ import annotations

import json
from typing import Any

TOOLS = {
    "monthly_trend": "查看月度销售额和峰值月份",
    "top_products": "查看热门商品的销售额与销量",
    "country_sales": "查看国家销售额排名",
    "order_comparison": "查看英国与非英国订单金额统计检验",
}


def execute_tool(name: str, findings: dict[str, Any]) -> Any:
    """Return only previously computed values; never execute model supplied code."""
    if name == "monthly_trend":
        return {"monthly_sales": findings["monthly_sales"], "peak_month": findings["peak_month"]}
    if name == "top_products":
        return findings["top_products"]
    if name == "country_sales":
        return findings["top_countries"]
    if name == "order_comparison":
        return {"stats": findings.get("stats"), "stats_error": findings.get("stats_error")}
    raise ValueError(f"不允许调用的工具：{name}")


def select_tools(findings: dict[str, Any], model: str, base_url: str, timeout: int = 120) -> list[str]:
    """Ask Ollama to choose one or two allowlisted tools from a data summary."""
    import requests

    overview = {
        "rows_kept": findings["rows_kept"],
        "order_count": findings["order_count"],
        "month_count": findings["month_count"],
        "total_sales": findings["total_sales"],
        "stats_available": findings.get("stats") is not None,
    }
    prompt = (
        "你是零售分析工具调度器。根据数据摘要选择最有价值的 1 到 2 个工具。"
        "只返回 JSON，例如 {\"tools\":[\"monthly_trend\",\"top_products\"]}。"
        "不得输出代码或其他文字。可用工具："
        + json.dumps(TOOLS, ensure_ascii=False)
        + "\n数据摘要：" + json.dumps(overview, ensure_ascii=False)
    )
    try:
        response = requests.post(
            base_url.rstrip("/") + "/api/generate",
            json={"model": model, "prompt": prompt, "stream": False, "format": "json"},
            timeout=timeout,
        )
        response.raise_for_status()
        answer = response.json().get("response", "")
        parsed = json.loads(answer)
    except (requests.RequestException, ValueError, KeyError) as exc:
        raise RuntimeError(f"Ollama 工具选择失败：{exc}") from exc
    names = parsed.get("tools") if isinstance(parsed, dict) else None
    if (not isinstance(names, list) or not 1 <= len(names) <= 2
            or any(not isinstance(name, str) or name not in TOOLS for name in names)
            or len(set(names)) != len(names)):
        raise RuntimeError("Ollama 工具选择结果不符合白名单或数量要求")
    return names


def run_agent(findings: dict[str, Any], model: str, base_url: str) -> tuple[str, list[str]]:
    """Select tools, execute them locally, then write a report from real results."""
    from .report import generate_with_ollama

    selected = select_tools(findings, model, base_url)
    tool_results = {name: execute_tool(name, findings) for name in selected}
    context = dict(findings)
    context["selected_tools"] = selected
    context["tool_results"] = tool_results
    report = generate_with_ollama(context, model, base_url)
    return report, selected
