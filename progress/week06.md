# Week 06：一条命令运行完整流程

## 已完成

- 新增 `src/pipeline.py`，统一串联读取、清洗、销售特征、汇总指标、三张图、统计检验和 Markdown 报告。
- 每次运行自动生成 `report.md`、三张 PNG、五份 CSV、两份结果 JSON 和运行清单 `manifest.json`。
- 模板模式不依赖本地模型；Ollama 不可用时自动回退模板，并在清单与终端中保留错误原因。
- 对文件不存在、空文件、缺少必要字段、字段解析失败、清洗后无有效交易等情况给出明确错误。
- 当小数据无法满足 Mann–Whitney U 检验的两组样本要求时，只跳过统计步骤，不影响其他结果生成。
- 更新 `src/report.py`，允许报告明确展示“统计检验未完成”及原因。
- 新增 `tests/test_pipeline.py`，覆盖完整输出、空数据、缺字段和 Ollama 回退。
- 更新 `README.md` 与 `data/README.md`，补充一键运行和输出目录说明。

## 使用方法

```powershell
python -m src.pipeline --input 'data/raw/Online Retail.xlsx' --output-dir outputs/week06
```

输出结构：

```text
outputs/week06/
├── report.md
├── manifest.json
├── figures/
│   ├── monthly_sales.png
│   ├── top_products.png
│   └── top_countries.png
└── summaries/
    ├── cleaning.json
    ├── monthly_sales.csv
    ├── top_products.csv
    ├── country_sales.csv
    ├── order_totals.csv
    └── statistics.json
```

## 样例数据验证

- 输入 `data/sample.csv`：读取 7 行，清洗后保留 4 行。
- 成功生成报告、三张图和全部 CSV/JSON 汇总。
- 样例只有 1 个英国订单、2 个非英国订单，不满足两组各至少 2 个订单的检验要求；程序正确跳过统计检验并在报告中说明原因。
- 该情况不会导致整个流程失败。

## 真实全量数据验证

- 运行日期：2026-12-01。
- 环境：Conda `D:\anaconda\envs\LLM`，Python 3.12.16。
- 输入：UCI `Online Retail.xlsx`，读取 **541,909** 行。
- 清洗后保留 **392,692** 行，移除 **149,217** 行。
- 订单 **18,532** 个，覆盖 **13** 个月，总销售额 **£8,887,208.89**。
- 英国 **16,646** 单、中位数 **£298.28**；非英国 **1,886** 单、中位数 **£424.43**。
- U = 11,245,968.5，p = 7.25032×10⁻⁹¹，秩二列相关 −0.2836；与第四、五周结果一致。
- 报告模式：模板模式。
- 完整流程耗时：约 **39.20 秒**。
- 结果目录：`outputs/week06/`（本机结果，被 `.gitignore` 排除）。

## 测试记录

- 命令：`python -m pytest -q -p no:cacheprovider`
- 结果：**17 passed**（原有 13 项加第六周 4 项）。

## 已知限制

- 本机仍未实跑 Ollama 模型；已用测试验证连接失败后的模板回退路径。
- 原始数据和 `outputs/` 不提交 GitHub；文档只记录真实运行结果。
- 第七周网页应直接调用 `run_pipeline` 或其底层函数，不另写一套计算逻辑。

## 下一周

使用 Streamlit 制作上传文件、选择报告模式、查看图表和下载报告的网页 Demo，并复用本周流水线。
