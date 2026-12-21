# Week 09：整理最终版本

## 已完成

- 对照九周计划检查仓库：第 1–8 周的预设主要代码、文档、图表、Demo 截图、评估检查表及结果均存在；第八周记录了全量数据与 Ollama 对比实测。
- 整理 README 的安装、数据下载、命令行、网页和结果核对说明。
- 撰写课程实验报告草稿，引用历史真实结果并标注截图来源；学号姓名待本人填写。
- 最终依赖仍采用 `requirements.txt` 的兼容版本范围。第七周引入的 `streamlit` 已列于其中；第八周没有新增依赖。

## 本次复现状态（2026-12-21）

- 本机存在 `data/raw/Online Retail.xlsx`（23,715,344 字节）。
- 当前 PowerShell 中 `python` 不存在，`py -0p` 报 `No installed Pythons found`，但找到了 `D:\anaconda\envs\LLM\python.exe`（Python 3.12.16），可直接用它运行。`conda.exe` 自身在当前终端报 DLL 重定位错误，因此没有依赖 `conda activate`。
- 初次检查发现环境缺少 `streamlit`，且用户级 Matplotlib 缺少 Pillow。执行 `D:\anaconda\envs\LLM\python.exe -m pip install -r requirements.txt` 后，以用户级 Python 目录补齐这些依赖；不需要改动依赖清单。
- `D:\anaconda\envs\LLM\python.exe -m pytest -q -p no:cacheprovider`：20 passed。
- 全量模板流水线运行成功：读取 541,909 行，保留 392,692 行。`outputs/final/report.md` 与 `examples/example_report.md` 逐字节一致；新生成的三张图与 `examples/figures/` 中对应 PNG 的 SHA-256 均一致。
- 月度汇总销售额合计 £8,887,208.894（报告按两位小数呈现为 £8,887,208.89）。统计 JSON：英国 16,646 单、中位数 £298.28；非英国 1,886 单、中位数 £424.43；U=11,245,968.5；p=7.250324184481453e-91；秩二列相关 −0.28356749856566577。与历史报告四舍五入后的展示值一致。
- Streamlit AppTest 载入 `app.py`，页面异常数 0。第九周使用 UCI 全量 Excel 实际操作网页，补拍 `examples/demo_full.png`、`examples/demo_report.png` 和 `examples/demo_report_download.png`，分别展示上传结果、报告和统计检验及下载入口。

## 本人待完成

1. 已补充全量数据网页截图；下载按钮可见，未点击核验下载文件。
2. 小组成员信息已写入 `report/SX2624016-陈恩郅-SX2616038-赖楠-SZ2624028-郭俊-06-Data-Processing.md`；课程仓库提交所需的最终文件名及 PR 仍需按课程要求办理。
