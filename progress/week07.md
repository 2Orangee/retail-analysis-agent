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
- 当前笔记本没有可用的 Ollama 程序或服务，因此本周新增加的“模型先选择工具”尚无真实模型实测记录；已有单元测试覆盖工具白名单与工具结果交接。此前第五周的模型产物并非学生本人在当前笔记本复现，也是增加工具调用前的输出。

## E 盘安装准备状态

- 已创建 `E:\LLM-Course\ollama-local\bin` 和 `E:\LLM-Course\ollama-local\models`，预定分别存放 Ollama 程序与模型；该目录不属于 Git 仓库，不提交大文件。
- 已下载官方 Windows 独立版压缩包至 `E:\LLM-Course\ollama-local\ollama-windows-amd64.zip`（1,784,363,396 字节）。前一次跨版本续传的文件校验失败并已删除；当前文件尚未解压和验证。按本人要求，安装工作暂时停止。
- 尚未下载模型，也未运行新的 Agent 实测。后续必须先校验并解压当前压缩包，再设置模型目录到 E 盘；不能把下载完成等同于安装完成。

## 需要本人在笔记本完成

1. 继续在 E 盘安装并启动 Ollama，下载小模型，按实际 `ollama list` 名称选 Ollama 模式，检查页面列出的工具名及报告；记录成功或错误信息，供第八周评估。
2. 如需验证真实数据的网页操作，可上传本机 `data/raw/Online Retail.xlsx`；本次已完成该数据的命令行全量分析。

## 下一周

评估模板、旧版模型报告和增加工具调用后的模型报告，重点核对金额格式、完整性与统计解释。
