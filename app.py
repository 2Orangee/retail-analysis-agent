"""Streamlit demo: upload retail data and reuse the Week 6 pipeline."""

from __future__ import annotations

import tempfile
from pathlib import Path

import streamlit as st

from src.pipeline import run_pipeline
from src.pdf_report import render_pdf

st.set_page_config(page_title="零售数据 AI 分析助手", layout="wide")
st.title("零售数据 AI 分析助手")
st.caption("上传 CSV 或 Excel，生成销售图表、统计检验与 PDF / Markdown 报告。")

uploaded = st.file_uploader("上传零售交易文件", type=["csv", "xlsx"])
mode_label = st.selectbox("报告方式", ["固定模板", "本地 Ollama 模型"])
mode = "ollama" if mode_label == "本地 Ollama 模型" else "template"
model = st.text_input("Ollama 模型名", value="modelscope.cn/Qwen/Qwen2.5-3B-Instruct-GGUF:latest") if mode == "ollama" else "qwen2.5:3b"

if st.button("开始分析", type="primary", disabled=uploaded is None):
    with st.spinner("正在读取、分析并生成报告…"):
        try:
            with tempfile.TemporaryDirectory(prefix="retail-demo-") as temporary:
                source = Path(temporary) / Path(uploaded.name).name
                source.write_bytes(uploaded.getvalue())
                result = run_pipeline(source, Path(temporary) / "result", mode=mode, model=model)
                report = Path(result["report"]).read_text(encoding="utf-8")
                figures = [(Path(path).name, Path(path).read_bytes()) for path in result["figures"]]
            pdf, pdf_error = None, None
            try:
                pdf = render_pdf(report, figures)
            except (RuntimeError, ImportError) as exc:
                pdf_error = str(exc)
            st.session_state["retail_result"] = {"manifest": result, "report": report, "figures": figures, "pdf": pdf, "pdf_error": pdf_error}
        except (OSError, ValueError, ImportError, UnicodeError) as exc:
            st.error(f"分析失败：{exc}")
            st.stop()

if "retail_result" in st.session_state:
    result = st.session_state["retail_result"]
    manifest = result["manifest"]
    st.success(f"完成：读取 {manifest['rows_read']:,} 行，保留 {manifest['rows_kept']:,} 行。报告模式：{manifest['report_mode']}")
    if manifest["model_error"]:
        st.warning(f"本地模型不可用，已使用模板报告：{manifest['model_error']}")
    if manifest["stats_error"]:
        st.info(f"统计检验未完成：{manifest['stats_error']}")
    if manifest["selected_tools"]:
        st.write("模型选择的工具：", "、".join(manifest["selected_tools"]))
    st.subheader("图表")
    for name, picture in result["figures"]:
        st.image(picture, caption=name, use_container_width=True)
    st.subheader("分析报告")
    st.markdown(result["report"])
    if result.get("pdf"):
        st.download_button("下载 PDF 报告", result["pdf"], file_name="retail_report.pdf", mime="application/pdf", type="primary")
    elif result.get("pdf_error"):
        st.warning(result["pdf_error"])
    st.download_button("下载 Markdown 报告", result["report"], file_name="retail_report.md", mime="text/markdown")
