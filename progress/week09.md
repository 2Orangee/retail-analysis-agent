# Week 09：最终整理与复现记录

## 完成内容

- 对照九周计划检查：前八周的读取、清洗、指标、图表、统计检验、模板与 Ollama 报告、完整流水线、网页 Demo 和报告评估材料均在同一仓库。
- 更新 `README.md` 的依赖安装、数据下载、命令行与网页使用说明；最终依赖列于 `requirements.txt`。
- 完成三位组员署名的课程实验报告，说明数据、方法、结果、AI 报告改进、局限性和 Demo 流程。
- 使用 UCI 全量 Excel 运行网页，保存上传与结果、报告开头、统计结论与下载入口三张截图：`examples/demo_full.png`、`examples/demo_report.png`、`examples/demo_report_download.png`。

## 全量复现与核对（2026-12-21）

在仓库根目录按 `requirements.txt` 安装依赖，按 `data/README.md` 准备 `data/raw/Online Retail.xlsx` 后执行：

```powershell
python -m pytest -q -p no:cacheprovider
python -m src.pipeline --input 'data/raw/Online Retail.xlsx' --output-dir outputs/final
python -m streamlit run app.py
```

- 测试：**20 passed**。Streamlit AppTest 加载 `app.py`，页面异常数为 0。
- 完整流水线：读取 **541,909** 行，清洗后保留 **392,692** 行，形成 **18,532** 单、覆盖 **13** 个月；销售额按两位小数显示为 **£8,887,208.89**。
- 订单检验：英国 **16,646** 单、中位数 **£298.28**；非英国 **1,886** 单、中位数 **£424.43**；U = **11,245,968.5**，p = **7.250324184481453e-91**，秩二列相关约 **−0.2836**。
- 独立读取原始 Excel 复核了清洗数量、销售额、订单数和 13 个月的汇总；发票 `536365` 的手算金额 **£139.12** 与订单 CSV 一致。
- 本次生成的 `outputs/final/report.md` 与 `examples/example_report.md` 逐字节一致；三张新生成图与 `examples/figures/` 对应 PNG 的 SHA-256 一致。`outputs/` 和原始 Excel 不进入 Git。
- 全量网页截图展示报告和下载按钮。**按钮可见，但未点击核验下载文件内容**；截图只证明页面中可见的结果。

## 提交范围

第九周报告、截图、进度记录和 README 已提交到项目代码仓库。课程仓库 `submissions/` 的报告与 PR 是另一项提交步骤，当前未执行；本记录不将其写成已完成。