# Week 07：补齐工具调用并制作网页 Demo

## 本周完成

- 补齐第五周计划的 `src/agent.py`：本地模型从四个预设工具中选 1–2 个，程序检查白名单、执行预先计算好的查询，再将真实工具结果交给模型写报告。模型不能运行任意代码。
- 命令行 `src.report` 和完整流水线 `src.pipeline` 的 Ollama 模式均接入工具选择；固定模板模式保持可复现。
- `manifest.json` 新增 `selected_tools`；模型不可用或工具选择无效时回退模板，并记录错误。
- 新增 Streamlit `app.py`：上传 CSV/Excel、选择报告模式、查看图表及报告、下载 Markdown。
- 更新依赖、提示词和 README；网页复用 `run_pipeline`。

## 本机验证（2026-12-18）

- `python -m pytest -q -p no:cacheprovider`：20 项通过。
- 真实 UCI Online Retail 全量数据采用模板模式运行：读取 541,909 行，保留 392,692 行；生成报告、图表与汇总，保存在本机 `outputs/week07/`。
- Streamlit AppTest 加载 `app.py`：没有页面异常，能找到标题及上传控件。
- 使用本机 Edge 实际打开 Streamlit 网页，上传 `data/sample.csv`，点击「开始分析」；页面显示读取 7 行、保留 4 行、三张图、报告及下载按钮。截图保存为 `examples/demo.png`。
- 本次环境的 Ollama 服务未启动，因此本周新增加的“模型先选择工具”尚无真实模型实测记录；已有单元测试覆盖工具白名单与工具结果交接。此前第五周的 Ollama 原始报告是增加工具调用前的输出。

## 需要本人在笔记本完成

1. 在本人笔记本上启动 Ollama，按 README 中的完整模型名选 Ollama 模式，检查页面列出的工具名及报告；记录成功或错误信息，供第八周评估。
2. 如需验证真实数据的网页操作，可上传本机 `data/raw/Online Retail.xlsx`；本次已完成该数据的命令行全量分析。

## 下一周

评估模板、旧版模型报告和增加工具调用后的模型报告，重点核对金额格式、完整性与统计解释。
