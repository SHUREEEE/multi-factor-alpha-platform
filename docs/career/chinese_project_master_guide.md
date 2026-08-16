# 多因子量化项目中文总复习手册

这份文档面向“金融、编程、数学基础都比较薄弱，但需要在面试中讲清楚项目”的场景。目标不是让你一夜之间真的变成量化专家，而是让你能用正确的框架理解项目、解释关键数字、承认边界，并回答常见追问。

## 1. 先把项目一句话讲清楚

项目名称可以叫：

`Multi-Factor Alpha Research & Risk Engineering Platform`

中文可以讲成：

> 这是一个覆盖 2014 到 2024 年美股样本的端到端多因子量化研究与风险工程平台。它从股票池和数据清洗开始，计算因子，做因子研究和 alpha 组合，再构建多空组合，进行 T+1 回测，最后尝试 Barra-style 风险归因和上线前风控检查。项目的重点不是包装一个已经可实盘的高收益策略，而是展示一套可复现、能自我诊断、能阻止不可靠结论的量化研究系统。

面试时最安全的主线：

> 我不是只做了一条收益曲线，而是搭了一套研究流水线。第一版 v1 的净 Sharpe 只有 0.39，年化换手 85.6 倍，所以我不会说它已经可投资。这个项目真正有价值的地方是，它能定位问题：gross PnL 到 net PnL 中间损失了约 0.46 的累计收益，说明组合构建和交易实现层存在明显 implementation drag。同时，归因模块在市值数据不足时会 fail-closed，避免发布假的 Barra-style 结论。后续 v4 则是在这个诊断基础上加了换手控制、风险约束、验收门和 launch go/no-go，但仍然因为真实 PB borrow feed 缺失而禁止说 live-ready。

## 2. 你需要知道的量化行业背景

量化投资的基本想法是：用数据和模型帮助投资决策。传统主观投资可能靠研究员判断某家公司好不好，量化投资更强调把判断规则写成系统，让机器每天批量算。

本项目属于“股票多因子策略”。核心问题是：

1. 有很多股票。
2. 每天给每只股票打分。
3. 分数高的更想买，分数低的更想卖或做空。
4. 同时控制风险、交易成本、流动性和行业暴露。
5. 用历史数据回测，看这个方法过去是否有效。

几个最重要的词：

- `Alpha`：超额收益来源。简单说，就是模型觉得自己比市场更聪明的那部分预测能力。
- `Factor`：因子，给股票打分的特征。例如过去涨得多不多、波动大不大、估值贵不贵。
- `Long-short`：多空组合。做多看好的股票，做空不看好的股票，目标是减少市场整体涨跌的影响。
- `Backtest`：回测。用历史数据模拟如果过去按这个策略交易，会得到什么结果。
- `Sharpe`：收益相对波动的性价比。不是收益越高越好，还要看过程有多颠簸。
- `Drawdown`：回撤。从历史高点跌下来的幅度。
- `Turnover`：换手。仓位变化有多频繁。换手太高会带来交易成本和滑点。
- `Attribution`：归因。策略赚的钱到底来自哪里，是因子暴露、个股选择、市场 beta，还是只是运气。

## 3. 项目七大模块

整个项目按七个 pillar 组织：

```text
Universe -> Data -> Factors -> Alpha Combination -> Portfolio -> Backtest -> Attribution
```

### Pillar 1: 股票池

股票池决定“我们研究哪些股票”。本项目是美股多因子研究，完整研究 universe 是 516 只股票。后来归因部分因为市值数据覆盖不足，又筛出一个 416 只股票的 market-cap-ready 子集。

面试表达：

> 股票池不是随便拿一个 ticker list，而是整条 pipeline 的研究对象。它决定后面因子、回测、归因能覆盖哪些股票。

### Pillar 2: 数据工程

数据工程负责价格、成交量、行业分类、基本面、市值等数据的清洗和对齐。

项目里最重要的数据纪律是：

- 价格使用 adjusted close，避免拆股、分红导致假信号。
- 基本面数据要做 point-in-time lag，例如 45 天延迟，避免未来信息穿越。
- 市值数据不足时，归因不能假装完成。

面试表达：

> 量化项目里数据质量比模型名字更重要。如果数据带未来信息，回测会虚高；如果拆股没有处理，动量和波动因子会被污染；如果市值覆盖不足，Barra-style WLS 归因就不应该发布。

### Pillar 3: 因子库

因子就是给股票打分的规则。本项目主要有：

- `short_term_reversal`：短期反转。过去一个月跌得多的股票，未来可能反弹。
- `momentum_12_1`：12 减 1 动量。看过去约 12 个月表现，但跳过最近一个月。
- `week_52_high`：距离 52 周高点。越接近高点，一般代表趋势较强。
- `idiosyncratic_vol`：特异性波动。扣掉市场影响后的个股自身波动。
- `realized_vol`：历史实现波动。
- `beta_inverse`：低 beta 风格。
- `value / quality / size`：价值、质量、规模类因子，代码存在，但全 universe 基本面覆盖仍受限制。

本项目一个重要设计是：原始因子定义和研究层方向转换分开。比如低波因子原始定义是“低波得高分”，但样本里低波表现可能反向，所以组合层可以记录 `direction = -1`，而不是偷偷改掉因子定义。

面试表达：

> 我保留 raw factor 的经济含义，再在 combination layer 记录研究验证后的方向转换。这样不会把样本内发现伪装成理论定义，审计链更清楚。

### Pillar 4: Alpha 组合

单个因子可能很弱，所以要把多个因子合成一个综合分数。项目配置里 baseline 组合用了 4 个 price factors：

- `short_term_reversal`
- `idiosyncratic_vol`
- `realized_vol`
- `week_52_high`

组合前会做两件事：

1. 根据研究结果调整方向，让所有因子都变成“分数越高越看多”。
2. 每天横截面 z-score 标准化，避免一个因子数值尺度太大压过其他因子。

z-score 的直觉：

```text
z = (某股票因子值 - 当天所有股票平均值) / 当天所有股票标准差
```

意思是：这只股票在当天横截面里比平均水平高多少个标准差。

项目的因子消融结果显示：

- 完整 4 因子 no-cost Sharpe：0.7734
- 去掉 `week_52_high` 后 Sharpe：0.8400
- 说明 `week_52_high` 可能在这个组合里拖累表现，后续应重点复查。

面试表达：

> 因子消融不是为了马上宣称更强策略，而是定位哪些输入可能增加噪音或换手。当前证据显示去掉 week_52_high 反而提高 no-cost 组合 Sharpe，所以它是 v2 研究重点。

### Pillar 5: 组合构建

组合构建把 alpha 分数变成真实权重。不是简单买最高分、卖最低分，而是要考虑：

- 多空两边权重怎么分配。
- beta 是否接近中性。
- 行业暴露是否过度集中。
- 流动性是否足够。
- 换手和交易成本是否过高。
- 做空股票是否借得到。

v1 的主要问题就出在这里：

- gross PnL sum：1.055
- net PnL sum：0.595
- implementation drag：约 0.46
- annual turnover：85.6x

直觉解释：

> 策略在不考虑实现成本时还有一些信号，但经过频繁调仓、成本、风险中性化之后，很多收益被吃掉了。

不能说：

> 风险控制没用，应该去掉。

应该说：

> 风险控制方向是对的，但 v1 过于激进。下一步应该做 turnover-aware construction，例如 no-trade band、turnover penalty、 softer neutralization，而不是简单取消风控。

### Pillar 6: 回测

回测用历史数据模拟策略。项目最关键的回测纪律是 `T+1`：

```text
T 日看到数据并决定权重
T+1 日才用这个权重赚取收益
```

代码里用 `weights.shift(1)` 来保证今天的收益不能用今天收盘后才算出来的权重赚到。

v1 核心指标：

| 指标 | 数值 | 含义 |
| --- | ---: | --- |
| Net Sharpe | 0.3868 | 风险调整后表现偏弱 |
| Annual Return | 4.54% | 年化收益不高 |
| Annual Vol | 14.01% | 年化波动 |
| Max Drawdown | 26.19% | 最大回撤较大 |
| Hit Rate | 48.99% | 每日胜率略低于 50% |
| Annual Turnover | 85.63x | 换手非常高 |
| Final NAV | 1.6285 | 样本期净值终值 |

面试表达：

> 我不会把 0.39 的净 Sharpe 包装成强策略。它说明 v1 还不 investable。但这个结果是有价值的，因为它让我们知道问题主要在 implementation drag 和换手，而不是只能模糊地说策略不好。

### Pillar 7: 风险模型与归因

归因的目标是回答：

> 策略赚的钱到底来自哪里？

本项目做的是 Barra-style 横截面风险模型，大概逻辑：

1. 每天把股票收益作为因变量。
2. 把股票在各个因子上的暴露作为自变量。
3. 加入行业虚拟变量。
4. 用 sqrt(market_cap) 加权最小二乘估计因子收益。
5. 再把组合的因子暴露乘以因子收益，拆出 factor contribution 和 pure alpha。

为什么要 sqrt(market_cap)：

> 它比等权更接近真实可投资市场，但又不会让最大市值股票完全支配回归。

项目做得很好的地方是 fail-closed：

- 如果没有有效 positive market_cap panel，默认不运行 publishable attribution。
- 旧的 equal-cap fallback 只能用于 smoke test，不能当正式 Barra-style 结论。
- 完整 516 名股票 universe 市值最低日覆盖率只有 80.62%，未达 95% 合同。
- 416 名 market-cap-ready 子集市值覆盖率 100%，可以做 no-fallback attribution。

416 子集归因结果：

| 指标 | 数值 |
| --- | ---: |
| total_return | 0.4752 |
| factor_contribution_total | 0.4024 |
| pure_alpha_total | 0.0728 |
| pure_alpha_pct_of_total | 15.31% |
| factor_risk_pct | 72.75% |
| idiosyncratic_risk_pct | 27.25% |

面试表达：

> 完整 universe 的归因仍然 coverage-gated，我只会说 416 只 market-cap-ready 子集恢复了真实市值输入下的 no-fallback Barra-style attribution。这个边界很重要，因为错误归因比没有归因更危险。

## 4. V1、V2、V4 分别是什么

### v1: 研究平台和诚实诊断

v1 完成端到端 pipeline，但策略净表现弱。它的价值是证明系统能发现问题：

- 净 Sharpe 低。
- 换手高。
- gross 到 net 损失明显。
- 归因数据不足时不发布假结论。

### v2: 机构化验证包

v2 主要加强研究证据，不等于 live-ready。包括：

- IC decay
- Fama-MacBeth
- 显著性检验
- regime split
- 因子相关和 PCA
- OOS validation
- capacity scenarios
- 416 子集 no-fallback 市值归因

### v4: 工程候选层

v4 是针对 v1 问题的工程响应，重点不是“换一组因子”，而是让组合构建更像真实上线前系统：

- turnover penalty
- no-trade band
- sector net cap
- beta monitor
- short concentration cap
- PB borrow constraints
- participation limit
- VaR / ES budget
- drawdown halt
- slippage attribution
- PIT audit
- launch go/no-go

v4 本地结果：

- 17 个 acceptance gates 全部 PASS。
- full-sample acceptance Sharpe 约 1.05。
- 固定 time-split：6/6 测试窗口 Sharpe 为正，但 2024 很弱，Sharpe 约 0.045。
- 参数选择 walk-forward：5/6 测试窗口 Sharpe 为正，2021 为 -0.043，2024 接近 0。
- launch decision：`BLOCKED`。
- P0 blocker：真实 PB borrow feed 缺失。

面试表达：

> v4 是 better engineered candidate，不是 live strategy。它通过本地工程验收，但 live launch 需要真实 PB borrow feed、schema validation、freshness SLA 和 dry-run evidence bundle。

## 5. 编程零基础如何理解项目技术栈

这个项目主要是 Python 数据工程项目。

核心依赖：

- `pandas`：表格数据处理，类似更强大的 Excel。
- `numpy`：数值计算。
- `pyarrow`：读写 parquet 数据文件。
- `statsmodels`：统计回归和检验。
- `matplotlib`：画图。
- `pytest`：自动化测试。
- `cvxpy`：优化求解，用在 v4 组合优化。
- `PyYAML`：读取 yaml 配置。

代码目录可以这样理解：

| 路径 | 作用 |
| --- | --- |
| `src/data/` | 数据清洗、收益率、基本面滞后、市值合同 |
| `src/factors/` | 因子计算 |
| `src/research/` | IC、Fama-MacBeth、分位数组合、显著性 |
| `src/combination/` | 因子方向调整、标准化、合成 alpha |
| `src/portfolio/` | 组合构建、成本、容量、中性化、v4 风控 |
| `src/backtest/` | T+1 回测、PnL、指标 |
| `src/risk/` | Barra-style 风险模型和归因 |
| `src/reporting/` | 生成 tearsheet 和报告 |
| `scripts/` | 一键运行各阶段流程 |
| `tests/` | 自动化测试 |
| `reports/` | 人类可读研究报告 |
| `results/` | 回测和验证产物 |
| `config/` | 参数配置 |

面试里如果被问“你写了什么工程能力”，可以说：

> 我把研究流程拆成可复用模块，并通过 CLI 脚本和测试把每一步固定下来。这样不是 notebook 里临时跑一个结果，而是可以复现、可以检查、可以失败时定位问题的 pipeline。

## 6. 数学零基础必懂概念

### 收益率

如果股票从 100 涨到 105，收益率是：

```text
(105 - 100) / 100 = 5%
```

策略每天收益就是持仓权重乘以股票收益再求和。

### 均值和波动

- 均值：平均每天赚多少。
- 波动：每天收益上下跳动有多大。

### Sharpe

简化理解：

```text
Sharpe = 年化收益 / 年化波动
```

Sharpe 高说明单位风险带来的收益更高。但不能只看 Sharpe，还要看是否过拟合、是否扣成本、是否有未来函数。

### 回撤

净值从最高点跌下来多少。比如从 1.5 跌到 1.2：

```text
回撤 = 1.2 / 1.5 - 1 = -20%
```

### 相关性

衡量两个东西是否一起动。IC 本质上也是一种相关性，只不过是因子分数和未来收益之间的 rank correlation。

### 回归

回归是用几个解释变量解释一个结果。归因里大概是：

```text
股票收益 = 动量因子收益 * 动量暴露
        + 波动因子收益 * 波动暴露
        + 行业影响
        + 残差
```

残差里可能包含个股 alpha，也可能包含噪音。

### WLS

普通回归默认每只股票同等重要。WLS 是加权回归。本项目用 sqrt(market_cap) 加权，让大市值股票更有影响，但不过度支配。

## 7. 面试 90 秒中文稿

可以直接背这版：

> 这个项目是一个端到端的美股多因子量化研究和风险工程平台，覆盖 2014 到 2024 年。它不是单个 notebook，而是一整套 pipeline：股票池构建、数据清洗、因子计算、因子研究、alpha 组合、组合构建、T+1 回测，以及 Barra-style 风险归因。
>
> 我不会把它包装成一个已经可实盘的高 Sharpe 策略。v1 的结果其实偏弱：净 Sharpe 大约 0.39，年化收益 4.54%，最大回撤 26.2%，年化换手 85.6 倍。但这正是项目有价值的地方：系统能把问题定位出来。gross PnL 大约是 1.055，net PnL 是 0.595，中间约 0.46 的累计收益损失主要来自组合构建和交易实现层，也就是 implementation drag。
>
> 另一个重点是研究纪律。项目的风险归因设计是 sqrt(market_cap) 加权的 Barra-style 横截面回归，但完整 516 只股票 universe 的市值覆盖不足，所以系统默认 fail-closed，不允许用 equal-cap fallback 去冒充正式 Barra 归因。后来我恢复了一个 416 只股票的 market-cap-ready 子集，可以在真实市值输入下做 no-fallback attribution。
>
> 后续 v4 是对 v1 问题的工程响应，加入了换手惩罚、无交易带、行业和 beta 控制、借券约束、订单参与率、VaR/ES、回撤熔断、PIT 审计和 launch go/no-go。v4 本地 17 个 acceptance gates 都通过，但我仍然不说它 live-ready，因为真实 PB borrow feed 还没有接入和验证。这个项目最想展示的是：我不仅能跑回测，也能搭建可复现、能自我否定、知道上线边界的量化研究系统。

## 8. 常见追问和安全回答

### Q: 你的 Sharpe 只有 0.39，是不是策略失败？

安全回答：

> v1 作为可投资策略确实不强，我不会回避这个问题。但它作为研究平台是有效的，因为它定位出了问题来源：gross signal 比 net result 好，说明组合构建、换手和交易成本造成了明显 implementation drag。我的结论不是“策略已经成功”，而是“系统成功发现了策略不够好的原因”。

### Q: 为什么不用 v4 的 Sharpe 直接说策略成功？

安全回答：

> 因为 v4 是工程候选层，不是最终 live alpha 证明。它通过了本地 acceptance gates，也有 walk-forward replay 证据，但仍有弱窗口，比如 2021 selected-test Sharpe 为负、2024 接近 0。更重要的是，真实 PB borrow feed 没有接入，所以 long-short 策略不能宣称 live-ready。

### Q: 什么是 implementation drag？

安全回答：

> 就是从理论信号到真实可交易收益之间的损耗，包括交易成本、滑点、频繁调仓、风险中性化带来的收益损失。这个项目里 gross PnL sum 是 1.055，net PnL sum 是 0.595，中间约 0.46 就是核心损耗。

### Q: 你如何避免未来函数？

安全回答：

> 回测里强制 T+1 对齐，今天算出的 signal 和 target weight 只能赚明天的收益，代码里是 `weights.shift(1)`。价格因子只用历史 rolling window；基本面数据设计上要做 point-in-time lag；归因和数据合同缺失时 fail-closed，避免用不可用数据生成假精度。

### Q: 为什么 adjusted close 很重要？

安全回答：

> 因为拆股和分红会改变 raw close，但不代表真实投资收益发生了对应跳变。如果不用 adjusted close，动量、反转、波动这些因子都会被公司行为污染。

### Q: Barra-style attribution 是什么？

安全回答：

> 它是把股票收益拆成公共因子贡献和残差 alpha 的框架。每天做横截面回归，用股票收益解释因子暴露和行业暴露。本项目用 sqrt(market_cap) WLS，这要求有有效市值数据，所以市值覆盖不足时必须 fail-closed。

### Q: 为什么完整 universe 不能做正式归因？

安全回答：

> 因为完整 516 只股票的最低日 positive market-cap 覆盖率只有 80.62%，低于 95% 合同。为了不发布误导性 Barra-style 结论，完整 universe 保持 coverage-gated。416 只子集覆盖率 100%，可以作为正式 no-fallback 归因路径。

### Q: 如果给你一周继续做，你先做什么？

安全回答：

> 我会先做三件事：第一，引入更完整历史基本面供应商，让完整 universe 通过市值覆盖合同；第二，把因子消融放进 v4 优化循环，重点复查 `week_52_high`；第三，对 no-trade band、turnover penalty 和 softer neutralization 做系统对比，看能否降低 implementation drag。

## 9. 哪些话不要说

不要说：

- “这个策略已经可以实盘。”
- “v4 通过 17 个 gate，所以已经 production-ready。”
- “完整 516 只股票已经有正式 Barra 归因。”
- “Sharpe 0.39 其实很好。”
- “我只要调参数就能把收益调高。”
- “equal-cap fallback 也算 Barra-style。”

应该说：

- “v1 是弱策略，但强诊断。”
- “v4 是工程候选，不是 live-ready claim。”
- “416 只 market-cap-ready 子集恢复了 no-fallback attribution。”
- “完整 universe 归因仍受市值覆盖合同限制。”
- “下一步重点是降低 implementation drag，而不是盲目堆因子。”

## 10. 推荐复习顺序

第一天：只背项目主线。

- 一句话介绍。
- 七大 pillar。
- v1 关键指标。
- implementation drag。
- fail-closed attribution。
- v4 blocked 原因。

第二天：补因子和回测。

- 什么是因子。
- 四个 active price factors。
- z-score。
- T+1。
- Sharpe、drawdown、turnover。

第三天：补风险和归因。

- beta。
- 行业暴露。
- WLS。
- sqrt(market_cap)。
- 为什么要 market-cap contract。

第四天：练面试追问。

- Sharpe 低怎么办。
- v4 为什么不能说 live-ready。
- 为什么 416 子集可以、516 不可以。
- 如果继续做 v2，你会怎么做。

第五天：看代码路径，不需要逐行懂。

- `src/factors/momentum.py`
- `src/factors/lowvol.py`
- `src/combination/baseline.py`
- `src/backtest/pnl.py`
- `src/risk/risk_model.py`
- `scripts/run_attribution.py`
- `src/portfolio/v4/optimization.py`
- `src/portfolio/v4/acceptance_gates.py`

## 11. 最后记住这句话

这个项目的高级之处不在于“我做出了一个完美策略”，而在于：

> 我搭建了一个完整的量化研究和风控工程系统，并且这个系统能够诚实地告诉我：哪里有信号，哪里被交易实现吃掉，哪里的数据不足以支持结论，哪里还不能上线。

这比单纯展示一条漂亮曲线更接近真实量化机构的工作方式。
