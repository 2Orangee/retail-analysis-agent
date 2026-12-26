# 零售数据 AI 分析助手

## PDF 导出（可选）

安装 `requirements.txt` 中的依赖。如果电脑没有可用的 Chromium 或 Windows Edge，执行 `python -m playwright install chromium`。网页分析完成后可下载包含图表的 PDF 报告，原有 Markdown 报告仍支持下载。命令行增加 `--pdf`，例如：

```powershell
python -m src.pipeline --input data/sample.csv --output-dir outputs/sample --pdf
```

输出目录同时包含 `report.md` 与 `report.pdf`。

《大模型原理与技术》2026 年课程项目，选择 **06-Data-Processing（数据处理及统计）** 方向。

项目目标：上传零售交易 CSV 或 Excel 后，自动清洗数据、计算销售指标、生成图表、完成一项简单统计检验；可选本地小模型作为轻量 Agent 选择并调用预设分析工具，再根据真实结果输出 Markdown 分析报告。项目已完成前八周的主要工作，第九周的课程报告草稿和复现记录见 `report/`、`progress/week09.md`。

模型实测状态：第八周已记录本地 Ollama 对比实验，但小模型结果不稳定，默认仍为模板模式。第九周已使用 Conda `LLM` 环境完成全量模板流程复跑。详见 `progress/week08.md` 和 `progress/week09.md`。

## 已完成内容

- `src/load_data.py`：读取 CSV 或 Excel，显示读取行数、列名、数据类型和各列缺失值数量。
- `src/clean.py`：清洗数据，统计并移除重复、缺失、取消订单、非正数数量/价格五类问题行。
- `tests/test_clean.py`：清洗规则的单元测试。
- `src/features.py`：计算每行销售额、交易月份和订单金额。
- `src/analyze.py`：汇总订单、月份、热门商品和国家销售额。
- `tests/test_analyze.py`：金额计算与汇总规则的单元测试。
- `src/charts.py`：输出月度销售额、商品销售额和国家销售额图表。
- `src/stats.py`：按订单比较英国与非英国的金额分布。
- `src/report.py`：把前四周结果整理成报告，支持模板模式和本地 Ollama 模型两种方式。
- `src/agent.py`：让本地模型从白名单中选择分析工具，由程序执行并记录结果。
- `src/pipeline.py`：一条命令执行完整分析并保存报告、图表和 CSV/JSON 汇总。
- `app.py`：上传数据、查看图表和报告、下载 Markdown 的网页 Demo。
- `prompts/report.txt`：限制 AI 只能引用已计算数据、不编造数字、不宣称因果的提示词。
- `data/sample.csv`：自造的小样例，用于检查脚本，不代表真实实验数据。
- `data/README.md`：真实数据来源和放置方法。
- `progress/`：各周实现与实际运行记录。

## 安装与运行（Windows PowerShell）

先安装 Python 3.10 或更新版本，并确认 `py -3 --version` 能显示版本号。然后在本项目目录执行：

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.load_data --input data/sample.csv
.\.venv\Scripts\python.exe -m src.clean --input data/sample.csv
.\.venv\Scripts\python.exe -m src.analyze --input data/sample.csv
```

下文示例的 `python` 表示已激活虚拟环境后的命令；未激活时统一用 `.\.venv\Scripts\python.exe` 替换。若 `py` 报 `No installed Pythons found`，需要先安装 Python。

真实数据下载并放入 `data/raw/` 后，可先读取前 5,000 行，避免第一步耗时过长：

```powershell
python -m src.load_data --input 'data/raw/Online Retail.xlsx' --limit 5000
```

`--limit` 显示的是**本次读取行数**，不是整个文件的总行数。读取整个文件时去掉 `--limit`。支持 `.csv`、`.xlsx`、`.xls`，但 `.xls` 可能需要额外依赖；本项目主数据为 `.xlsx`。

## 第二周：清洗脏数据

`src/clean.py` 会按下面五类规则逐行判断，并输出每一类命中的行数、清洗前后总行数：

| 规则 | 判定 |
|---|---|
| 重复行 | 与前面某行完全相同，只保留首条 |
| 缺失值 | `CustomerID` 或 `Description` 缺失 |
| 取消订单 | `InvoiceNo` 以字母 C 开头（大小写不敏感） |
| 非正数数量 | `Quantity <= 0` |
| 非正数价格 | `UnitPrice <= 0` |

各规则是独立统计的（同一行可能同时命中多类，例如取消订单通常数量为负）；清洗时只要命中任意一类就移除该行。运行：

```powershell
python -m src.clean --input data/sample.csv
python -m src.clean --input 'data/raw/Online Retail.xlsx' --limit 5000
python -m src.clean --input data/sample.csv --output data/cleaned.csv
```

加 `--output` 会把清洗后的数据另存为 CSV。运行单元测试：

```powershell
python -m pytest tests/test_clean.py -q
```

真实数据下载后，去掉 `--limit` 可对全量数据清洗；`--limit` 只处理前 N 行，统计结果不代表全量。

## 第三周：计算基础指标

分析命令会先复用第二周规则清洗数据，再计算和输出以下指标：

| 指标 | 定义 |
|---|---|
| 每行销售额 `Sales` | `Quantity × UnitPrice` |
| 交易月份 `InvoiceMonth` | 从 `InvoiceDate` 提取的 `YYYY-MM` |
| 订单金额 `OrderTotal` | 同一 `InvoiceNo` 下各行销售额之和 |
| 月度销售额 | 同一交易月份的销售额之和 |
| 热门商品 | 按 `StockCode + Description` 汇总，默认按销售额降序取前 10，同时显示销量 |
| 国家销售额 | 同一 `Country` 的销售额之和，按销售额降序 |

运行样例、真实数据和测试：

```powershell
python -m src.analyze --input data/sample.csv
python -m src.analyze --input 'data/raw/Online Retail.xlsx' --limit 5000 --top-n 10
python -m pytest -q
```

`--top-n` 控制显示的热门商品数量。对真实数据使用 `--limit` 时，汇总只代表本次读取的数据；正式全量结果应去掉该参数。

本项目已用真实数据前 5,000 行完成联调：读取 5,000 行，清洗后保留 3,646 行，得到 248 个订单；相关汇总和三条手算核对见 `progress/week03.md`。这些数字是限量调试结果，不应写成全量结论。当前命令会打印所有订单，全量运行时终端内容较长。

## 第四周：生成图表和统计检验

下载真实 Excel 并放入 `data/raw/` 后，从项目目录运行：

```powershell
python -m src.charts --input 'data/raw/Online Retail.xlsx' --output-dir outputs/week04
python -m src.stats --input 'data/raw/Online Retail.xlsx'
```

绘图命令生成 `monthly_sales.png`、`top_products.png`、`top_countries.png`，销售额以英镑计。商品与国家排行榜默认各取前 10 名，可用 `--top-n` 调整。全量数据生成的示例图及统计结果见 [第四周周报](progress/week04.md)。`--limit` 可用于调试，例如前 5,000 行只覆盖一个月。

统计命令先按既有规则清洗交易行，再按发票号将每张订单汇总成一个金额。国家缺失或不一致的订单会排除，其余订单按英国和非英国分组。双侧 Mann–Whitney U 检验的零假设是两组订单金额分布相同，输出各组订单数、中位数、U 值、p 值和秩二列相关。结论只描述样本中的分布差异。重复购买的客户会影响订单独立性，且非英国组汇集多个国家。

## 第五周：生成本地 AI 分析报告

`src/report.py` 复用第一至四周的分析代码，把清洗结果、销售指标、图表说明和统计检验结果整理成统一输入，再用两种方式之一生成 Markdown 报告：

| 模式 | 说明 |
|---|---|
| `template` | 模板模式，直接根据程序算出的真实数字生成报告，无需模型，永远可用 |
| `ollama` | 调用本地 Ollama 小模型，仅依据计算结果写报告；模型不可用时自动回退到模板模式 |

模板模式运行（默认，无需任何模型）：

```powershell
python -m src.report --input data/sample.csv
python -m src.report --input 'data/raw/Online Retail.xlsx' --output examples/example_report.md
```

Ollama 模式运行（需先安装并启动 Ollama，例如 `ollama run qwen2.5:3b`）：

```powershell
python -m src.report --input 'data/raw/Online Retail.xlsx' --mode ollama --model qwen2.5:3b
```

`--model` 指定 Ollama 模型名，**必须与本机 `ollama list` 里的名字完全一致**；名字不符时 Ollama 返回 404，程序会打印警告并回退到模板模式。`--ollama-url` 指定服务地址（默认 `http://localhost:11434`）。提示词见 `prompts/report.txt`，它要求模型只能引用 JSON 中已计算的数据、不得编造数字、不得宣称因果。Ollama 未启动或缺少 `requests` 依赖时同样会回退到模板模式。

本机实测（2026-12-01）用的是国内 ModelScope 镜像模型，完整命令为：

```powershell
python -m src.report --input 'data/raw/Online Retail.xlsx' `
  --mode ollama --model 'modelscope.cn/Qwen/Qwen2.5-3B-Instruct-GGUF:latest' `
  --output examples/example_report_ollama.md
```

AI 报告产物见 `examples/example_report_ollama.md`（模板模式产物为 `examples/example_report.md`），硬件、耗时与数字核对结论记录在 `progress/week05.md`。实测发现小模型抄写大数时千分位分隔易出错，核对报告数字时请对照模板报告。

## 第六周：一条命令运行完整流程

模板模式不需要 Ollama，适合作为默认的可复现运行方式：

```powershell
python -m src.pipeline --input 'data/raw/Online Retail.xlsx' --output-dir outputs/week06
```

调试时可以限制读取行数；这些结果不能当作全量结论：

```powershell
python -m src.pipeline --input 'data/raw/Online Retail.xlsx' --output-dir outputs/debug --limit 5000
```

使用本地模型时增加参数；如果 Ollama 无法连接，流水线会记录错误并自动用模板完成报告：

```powershell
python -m src.pipeline --input 'data/raw/Online Retail.xlsx' --output-dir outputs/week06 --mode ollama --model qwen2.5:3b
```

每次运行会在输出目录生成：

```text
report.md
manifest.json
figures/monthly_sales.png
figures/top_products.png
figures/top_countries.png
summaries/cleaning.json
summaries/monthly_sales.csv
summaries/top_products.csv
summaries/country_sales.csv
summaries/order_totals.csv
summaries/statistics.json
```

流水线会明确报告文件不存在、空文件、缺少字段、字段无法解析或清洗后无数据等问题。小数据无法满足统计检验的样本数量时，只跳过统计检验，其他图表、汇总和报告仍会生成。

运行全部测试：

```powershell
python -m pytest -q
```

## 数据和提交原则

真实数据来自 [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail)。下载方法见 [data/README.md](data/README.md)。原始大数据放在 `data/raw/`，该目录被 `.gitignore` 排除，不上传项目仓库。不要把密码、密钥或个人敏感信息提交到公开仓库。

## 九周路线

第 1 周读取数据 → 第 2 周清洗 → 第 3 周指标 → 第 4 周图表与检验 → 第 5 周本地模型报告 → 第 6 周一键流程 → 第 7 周网页 Demo 与工具选择 → 第 8 周评估改进 → 第 9 周最终报告。每周任务在 `progress/` 中留有记录。

## 第七周：网页 Demo 与模型工具选择

在项目目录安装依赖后运行：

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

浏览器打开 Streamlit 显示的本地地址，上传 `.csv` 或 `.xlsx`，选择固定模板或本地 Ollama 模型，再点击「开始分析」。网页会调用与命令行相同的 `run_pipeline`，显示三张图和报告，并提供 Markdown 下载。原始上传文件和中间输出只放在临时目录；页面保留本次报告和图表供查看和下载。

Ollama 模式现在先让模型从 `monthly_trend`、`top_products`、`country_sales`、`order_comparison` 中选 1–2 个工具。程序只执行白名单中的预设查询，记录 `selected_tools`，再把计算结果交给模型写报告。模型调用失败或选择结果无效时回退固定模板。旧版原始模型报告仍保留在 `examples/example_report_ollama.md`，它是在增加工具选择之前生成的。

## 第八周：评估、改进与对比实验

第八周聚焦报告质量，产物在 `evaluation/` 目录：

- `evaluation/checklist.md`：报告质量检查表，覆盖数字正确性、图文一致性、过度解释/因果化、格式与完整性四大维度共 20 项。
- `evaluation/results.md`：模板报告与第一版 AI 报告的逐项对比结果、改进说明、去掉统计检验的对比实验结论、实际耗时与限制。

改进内容：

- **程序层**：`collect_findings` 为每个金额/计数生成 `_fmt` 字段（已预加千分位分隔符），让模型原样复制而非自行加逗号。
- **提示词层**：`prompts/report.txt` 新增三约束——金额/计数复制 `_fmt` 值、专有名词不翻译、统计段与热门商品必须完整。
- **对比实验**：`src.report` 新增 `--omit-stats`，可生成省略统计检验的实验版报告，用于观察报告信息完整度的变化。

全量数据完整流程实测约 23 秒，权威数字与历史一致。Ollama 模式实测（`modelscope.cn/Qwen/Qwen2.5-3B-Instruct-GGUF:latest`）约 29–36 秒，改进后的 `_fmt` 字段与提示词解决了第一版 AI 报告的金额逗号错位、专有名词翻译、统计段缺项、商品截断四个问题；但也发现 3B 小模型输出语言不稳定、偶发幻觉，模板模式仍是可靠默认路径。详见 `progress/week08.md` 和 `evaluation/results.md`。

## 第九周：最终复现与课程报告

真实数据放入 `data/raw/Online Retail.xlsx` 后，可按以下顺序从头运行。先执行本文“安装与运行”的虚拟环境安装步骤；后续命令使用虚拟环境解释器，不需要激活脚本。也可使用自有 Conda 环境，先按 `requirements.txt` 安装依赖，再把下列命令中的虚拟环境解释器换成该环境的 `python`。

```powershell
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
.\.venv\Scripts\python.exe -m src.pipeline --input data/sample.csv --output-dir outputs/sample
.\.venv\Scripts\python.exe -m src.pipeline --input 'data/raw/Online Retail.xlsx' --output-dir outputs/final
.\.venv\Scripts\python.exe -m streamlit run app.py
```

`outputs/final/` 中的 `manifest.json` 记录读取及保留行数；`report.md` 是本次报告；`figures/` 有三张图；`summaries/` 保存清洗、月度、商品、国家、订单及统计结果。检查这些文件是否来自同次运行，再决定是否更新 `examples/` 的代表性产物。`--limit` 只用于调试，不能用于最终全量结论。网页上传文件后点击“开始分析”，即可查看图表、报告并下载 Markdown。

课程实验报告见 [report/SX2624016-陈恩郅-SX2616038-赖楠-SZ2624028-郭俊-06-Data-Processing.md](report/SX2624016-陈恩郅-SX2616038-赖楠-SZ2624028-郭俊-06-Data-Processing.md)。`examples/demo.png` 是第七周的样例截图，第九周使用 UCI 全量数据补充了 `examples/demo_full.png`、`examples/demo_report.png` 与 `examples/demo_report_download.png`；第九周复跑得到的模板报告与 `examples/example_report.md` 逐字节一致，三张 PNG 图与 `examples/figures/` 的 SHA-256 一致。完整核对记录见 [progress/week09.md](progress/week09.md)。组员信息已列于报告；课程仓库的 PR 另按课程要求办理。
