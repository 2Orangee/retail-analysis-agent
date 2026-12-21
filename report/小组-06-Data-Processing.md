# 06-Data-Processing：零售交易数据分析与报告生成

组员：SX2624016 陈恩郅、SX2616038 赖楠、SZ2624028 郭俊
项目：[retail-analysis-agent](https://github.com/2Orangee/retail-analysis-agent)
实验范围：全量模板流程、三版报告对比与网页样例演示

## 一、数据与分析问题

数据来自 [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail)（Chen，2015，DOI: 10.24432/C5BW33）。UCI 说明该数据记录一家英国无实体店零售商在 2010-12-01 至 2011-12-09 的交易，共 541,909 行，许多客户为批发商；`UnitPrice` 的单位是英镑。项目使用按仓库 `data/README.md` 下载并放入 `data/raw/Online Retail.xlsx` 的文件，本次核查文件 SHA-256 为 `43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d`。原始文件未提交仓库。

每行是某张发票中的一个商品项目，并非一笔独立订单。八列分别是发票号 `InvoiceNo`、商品号 `StockCode`、商品描述 `Description`、数量 `Quantity`、开票时间 `InvoiceDate`、单价 `UnitPrice`、客户号 `CustomerID`、客户所在国家 `Country`。UCI 将 C 开头的发票号定义为取消交易。本实验要回答：清洗后的销售额如何随月份、商品和国家分布；英国与非英国的**订单金额分布**是否有统计证据显示差异。

UCI 网页元数据写着“Has Missing Values? No”，但本次使用的 Excel 直接读取后的缺失计数为 `CustomerID` 135,080 行、`Description` 1,454 行，其他列为 0。两者不一致；本报告的清洗数量以所分析文件的实际读取结果为准，不把网页元数据当作清洗结论。

## 二、方法与可复算口径

流水线 `src/pipeline.py` 调用 `src/load_data.py` 读取 Excel，再调用 `src/clean.py`、`src/features.py`、`src/analyze.py`、`src/charts.py`、`src/stats.py` 和 `src/report.py`。清洗规则在**原始行上分别计数**，只要命中任一规则就剔除；各原因可重叠，因此五项之和不能当作剔除总数。

| 排除原因 | 原始行命中数 |
|---|---:|
| 完全重复，保留第一次出现 | 5,268 |
| `CustomerID` 或 `Description` 缺失 | 135,080 |
| 发票号以 C 开头 | 9,288 |
| `Quantity <= 0` | 10,624 |
| `UnitPrice <= 0` | 2,517 |
| 至少命中一项而剔除 | **149,217** |
| 最终保留 | **392,692** |

清洗后的每行销售额为 `Quantity × UnitPrice`；月份由开票日期取 `YYYY-MM`；同一 `InvoiceNo` 的行销售额求和才是一笔订单金额。商品排行按 `StockCode + Description` 合并并按销售额排序，国家排行按 `Country` 合并；图表各显示前 10 名。取消和非正数记录被排除，因此这里计算的是**保留交易的正向销售额**，不是计入退货后的净营收。剔除缺失客户号也可能改变商品、国家和金额分布；结果不能代表原始 541,909 行的全部交易。

原始 Excel 的发票 `536365` 提供可手算的检查：商品 `85123A` 为 `6 × £2.55 = £15.30`，`71053` 为 `6 × £3.39 = £20.34`，`84406B` 为 `8 × £2.75 = £22.00`。该发票其余四行依次为 £20.34、£20.34、£15.30、£25.50，七行合计 **£139.12**；`outputs/final/summaries/order_totals.csv` 中对应订单也是 £139.12。该例说明“商品行金额”与“订单金额”不能互换。

英国与非英国比较以**发票**为观察单位。`src/stats.py` 先要求同一发票的国家非空且一致，再按国家分组，使用 SciPy 的双侧 Mann–Whitney U 渐近检验；零假设是两组订单金额分布相同。检验不要求正态分布，但对订单间独立性仍有要求。秩二列相关的符号按“英国相对非英国”计算。此次数据中被国家问题排除的订单数为 0。

## 三、全量结果与图表

在 Conda `LLM` 环境执行全量模板流水线后，`outputs/final/manifest.json` 记录读取 **541,909** 行、保留 **392,692** 行；形成 **18,532** 张订单，覆盖 **13** 个日历月份，保留行销售额合计 **£8,887,208.89**。月度 CSV 未提前舍入的合计为 8,887,208.894，报告按英镑两位小数显示。直接从原始 Excel 按相同规则另算一次，得到相同的保留行数、订单数、月份数和销售额。

![全量数据月度销售额](https://raw.githubusercontent.com/2Orangee/retail-analysis-agent/main/examples/figures/monthly_sales.png)

月度图对应 `outputs/final/summaries/monthly_sales.csv`。2011-11 为最高月，**£1,156,205.61**；2011-10 为 £1,035,642.45。2011-12 为 £517,190.44，但源数据截至 12 月 9 日，不能把它与完整月份直接比较并断言需求骤降。各月金额逐行与重新从 Excel 分组的结果核对一致。

![全量数据销售额前十商品](https://raw.githubusercontent.com/2Orangee/retail-analysis-agent/main/examples/figures/top_products.png)

商品图按**销售额**而非销量排序。第一名 `23843 / PAPER CRAFT , LITTLE BIRDIE` 销售额 **£168,469.60**、数量 **80,995**；第二名 `22423 / REGENCY CAKESTAND 3 TIER` 为 £142,264.75。原始描述中的空格和逗号按数据保留。排行含 `POST / POSTAGE` 和 `M / Manual`，因此“前十商品”不全是通常意义的实物商品；图表只能说明当前分组规则下的金额排序。

![全量数据销售额前十国家](https://raw.githubusercontent.com/2Orangee/retail-analysis-agent/main/examples/figures/top_countries.png)

国家图中 United Kingdom 为 **£7,285,024.64**，其次 Netherlands 为 £285,446.34、EIRE 为 £265,262.46；图形上英国远高于其他单一国家。这里的 `Country` 是客户所在国，不是发货地或交易发生地；不能由图推断各国市场规模或经营效率。图表由同次 `summaries/` 数据生成，本次生成的三张 PNG 与 `examples/figures/` 对应文件 SHA-256 均一致。

订单检验的英国组 **16,646** 单、中位数 **£298.28**；非英国组 **1,886** 单、中位数 **£424.43**。双侧 U = **11,245,968.5**，p = **7.250324184481453e-91**，秩二列相关约 **−0.2836**。极小的 p 值提供了反对“两组订单金额分布相同”的统计证据；负号与本样本中英国订单金额较低的方向一致。它不能证明国别导致订单金额变化，也不意味着每一笔非英国订单都高于英国订单。

## 四、报告质量改进的实证比较

按 `evaluation/checklist.md` 的同一套 A（数字）、B（图文）、C（解释）、D（格式）条目，比较 `examples/example_report.md`（模板）、`examples/example_report_ollama.md`（第一版 AI 原始正文）、`examples/example_report_ollama_v2.md`（改进后 AI 原始正文）。模板报告与本次 `outputs/final/report.md` **逐字节相同**，并作为对照。第八周使用的模型为 `modelscope.cn/Qwen/Qwen2.5-3B-Instruct-GGUF:latest`；程序新增 `_fmt` 预格式化值，`prompts/report.txt` 要求模型原样复制、保留专有名词，并列齐统计项和热门商品。

| 检查点 | 第一版 AI 的原文问题 | 改进后 v2 的原文表现 | 判断 |
|---|---|---|---|
| A8 金额格式 | 把正确的 `168,469.60` 写成 `1,684,69.60` | 对应商品写成 `168,469.60` | 该例纠正 |
| D2 专有名词 | 将 United Kingdom 写成“英国” | 保留 United Kingdom | 该例纠正 |
| A7 统计完整性 | 只给 p 与 r，缺两组样本量、中位数和 U | 五项都出现，但原始值与 `_fmt` 值重复罗列 | 内容补齐，表达仍冗余 |
| D3 商品列表 | 只列前五项 | 列出工具结果中的前十项 | 该项纠正 |
| A1、D4 元信息 | 缺读取、保留行数 | 仍缺读取、清洗和总额等概况 | 未解决 |
| A6 国家列表 | 列出十国但翻译名称 | 只列 United Kingdom、Belgium、Sweden 三项 | 完整性退步 |
| D1、D5 表达 | 有 GBP 单位 | 全英文、金额多处不标 GBP/£ | 未解决 |

以上仅说明**保存的这次 v2 输出**在四个目标检查点有改善，不能推断模型每次都会正确。第八周记录的另一次 v3 试验把真实总额 £8,887,208.89 错写为 `$5,645,187.33`，并误解检验结果；该原始 v3 文件在当前工作区不存在，因此本次只能核查 `evaluation/results.md` 的记录，**不能独立复验 v3 原文**。第八周的“去掉统计段”实验表明省略后只剩描述性汇总；这支持保留检验段，但也不能把显著性当作因果证据。最终示例选择模板模式，因为其固定结构和程序计算值在本次核查中保持一致。

## 五、局限性与 Demo 证据

数据只来自一家零售商，其中有批发客户；结论不能外推到零售行业。清洗排除了缺客户号、取消和非正数记录，销售额口径偏向有效正向交易，无法代表退货后的净营收。同一客户可能多次下单，订单间并非严格独立；非英国组把多个国家合并，差异可能与客户构成和批发订单有关。2010-12 与 2011-12 都不是可比的完整年度周期，本实验不作季节性或未来预测。AI 单次输出存在缺项、单位遗漏和幻觉，必须经检查表核对。

### 网页 Demo 的使用流程与截图

在仓库根目录运行 `python -m streamlit run app.py`，打开终端显示的网页地址。上传 `data/sample.csv`，选择“固定模板”，点击“开始分析”；页面显示读取 7 行、保留 4 行，并展示图表与 Markdown 报告。向下滚动到报告末尾，可见“下载 Markdown 报告”按钮。该样例中英国仅 1 笔订单，统计检验提示样本不足；全量数据的统计结果以本报告第三节的命令行实测为准。

![Demo 上半屏：上传样例并显示分析结果](https://raw.githubusercontent.com/2Orangee/retail-analysis-agent/main/examples/demo_full.png)

![Demo 下半屏：报告结尾和下载按钮](https://raw.githubusercontent.com/2Orangee/retail-analysis-agent/main/examples/demo_report_download.png)

两图于 2026-12-21 拍摄，为同一演示流程的实际网页截图，展示上传、模式选择、运行结果、报告及下载入口；上传的是人工编写的 `data/sample.csv`，不能用来证明 UCI 全量数据的网页运行结果。截图中的按钮可见，但本次没有执行下载操作，因此不将截图表述为已验证下载文件内容。
## 六、复现与核查记录

复现者按仓库 `requirements.txt` 安装依赖，按 `data/README.md` 准备原始数据，再在仓库根目录执行：

```powershell
python -m pytest -q -p no:cacheprovider
python -m src.pipeline --input 'data/raw/Online Retail.xlsx' --output-dir outputs/final
```

测试结果为 **20 passed**。本次复核直接读取原始 Excel，独立用布尔条件筛选并重新按发票、月份、国家汇总；`536365` 的手算订单额与订单 CSV 相等，13 个月逐项与 `monthly_sales.csv` 相等。另核对 `outputs/final/summaries/cleaning.json`、`statistics.json`、`manifest.json`、`report.md` 和三张 PNG；新报告与仓库示例逐字节相同，图片哈希相同。`outputs/final/` 被 `.gitignore` 排除，正式复现需按上述命令在本机生成。组员信息已填；当前未推送或创建课程 PR。
