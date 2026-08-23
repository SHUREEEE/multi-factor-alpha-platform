# Multi-Factor Alpha Platform 中英对照面试手册

This bilingual guide is designed for interview preparation. Each section gives
you a Chinese version first, followed by an English version you can use in
interviews.

## 1. 项目一句话 / One-Sentence Pitch

中文：

> 这是一个覆盖 2014 到 2024 年美股样本的端到端多因子量化研究与风险工程平台，包含股票池构建、数据清洗、因子研究、alpha 组合、组合构建、T+1 回测、Barra-style 风险归因和上线前风控检查。

English:

> This is an end-to-end US equity multi-factor research and risk-engineering platform covering a 2014 to 2024 sample. It includes universe construction, data cleaning, factor research, alpha combination, portfolio construction, T+1 backtesting, Barra-style risk attribution, and pre-launch risk controls.

## 2. 最核心的项目定位 / Core Positioning

中文：

> 我不会把这个项目包装成一个已经可以实盘的高 Sharpe 策略。v1 的净 Sharpe 只有约 0.39，年化换手达到 85.6 倍，所以它不是一个完成版 alpha 产品。它真正有价值的地方是：我搭建了一套完整研究系统，并用这套系统诊断出策略的主要问题来自组合构建和交易实现层的 implementation drag。

English:

> I do not present this project as a live-ready high-Sharpe strategy. The v1 net Sharpe is only around 0.39, and annual turnover is 85.6x, so it is not a finished alpha product. The real value is that I built a complete research system and used it to diagnose that the main weakness comes from implementation drag in the portfolio construction and trading layer.

中文：

> 这个项目展示的不是“我调出了一个漂亮回测”，而是“我能搭建可复现、可诊断、能阻止错误结论的量化研究平台”。

English:

> The project is not about showing a polished backtest curve. It is about demonstrating that I can build a reproducible and diagnostic quant research platform that can also block unsupported claims.

## 3. 七大模块 / Seven-Pillar Architecture

```text
Universe -> Data -> Factors -> Alpha Combination -> Portfolio -> Backtest -> Attribution
```

### 3.1 股票池 / Universe

中文：

> 股票池决定我们研究和交易哪些股票。本项目的完整研究 universe 是 516 只美股，后续因为完整市值数据覆盖不足，又构建了一个 416 只股票的 market-cap-ready 子集用于正式 no-fallback attribution。

English:

> The universe defines which stocks are included in the research and trading process. The full research universe contains 516 US equities. Because full historical market-cap coverage is incomplete, the project also builds a 416-name market-cap-ready subset for publishable no-fallback attribution.

### 3.2 数据工程 / Data Engineering

中文：

> 数据层负责价格、成交量、行业分类、基本面和市值数据的清洗与对齐。项目使用 adjusted close，避免拆股和分红污染动量、反转和波动因子。基本面数据设计上要做 point-in-time lag，避免未来函数。

English:

> The data layer cleans and aligns prices, volume, sectors, fundamentals, and market caps. The project uses adjusted close to avoid contamination from splits and dividends. Fundamental data is designed to be point-in-time lagged to avoid look-ahead bias.

### 3.3 因子库 / Factor Library

中文：

> 因子就是给股票打分的规则。本项目包含短期反转、12-1 动量、52 周高点、特异性波动、实现波动、低 beta、价值、质量和规模等因子。当前 v1 主要使用价格类因子，因为完整基本面覆盖仍受限制。

English:

> Factors are rules for scoring stocks. The project includes short-term reversal, 12-1 momentum, 52-week-high, idiosyncratic volatility, realized volatility, low beta, value, quality, and size factors. The active v1 path mainly uses price-based factors because full-universe fundamental coverage is still constrained.

### 3.4 Alpha 组合 / Alpha Combination

中文：

> Alpha 组合把多个因子合成一个综合分数。项目会先根据研究结果调整因子方向，让所有因子都变成“分数越高越看多”，然后按日期做横截面 z-score 标准化，避免某个因子因为数值尺度太大而压过其他因子。

English:

> Alpha combination turns multiple factor signals into a composite score. The project first applies research-approved direction transforms so that higher scores consistently mean more bullish views. It then applies cross-sectional z-score normalization by date so that no factor dominates simply because of scale.

### 3.5 组合构建 / Portfolio Construction

中文：

> 组合构建把 alpha 分数变成真实多空权重。它要处理 beta 中性、行业暴露、流动性、交易成本、换手和做空约束。v1 的主要问题就在这里：gross PnL sum 是 1.055，net PnL sum 是 0.595，中间约 0.46 的累计收益被实现层损耗掉。

English:

> Portfolio construction turns alpha scores into actual long-short weights. It handles beta neutrality, sector exposure, liquidity, transaction costs, turnover, and short-side constraints. This is where v1 has its main weakness: gross PnL sums to 1.055, while net PnL sums to 0.595, meaning around 0.46 cumulative return points are lost through implementation drag.

### 3.6 回测 / Backtest

中文：

> 回测使用严格的 T+1 对齐。今天用数据算出的权重，只能赚明天的收益。代码里通过 `weights.shift(1)` 实现，避免用今天收盘后才知道的信息去赚今天的收益。

English:

> The backtest enforces strict T+1 alignment. Weights decided using today’s information can only earn tomorrow’s returns. In code, this is implemented with `weights.shift(1)`, which prevents today’s close-based signal from earning today’s close-to-close return.

### 3.7 风险归因 / Risk Attribution

中文：

> 风险归因回答“策略赚的钱来自哪里”。本项目使用 Barra-style 横截面回归，用因子暴露和行业暴露解释股票收益，并使用 sqrt(market_cap) 作为 WLS 权重。因为这种归因依赖有效市值数据，所以项目在市值覆盖不足时默认 fail-closed。

English:

> Risk attribution answers where the strategy’s returns came from. The project uses a Barra-style cross-sectional regression, explaining stock returns with factor and industry exposures, using sqrt(market_cap) as WLS weights. Because this attribution depends on valid market-cap data, the project fails closed when market-cap coverage is insufficient.

## 4. 关键结果 / Key Results

中文：

| 指标 | 数值 | 解释 |
| --- | ---: | --- |
| v1 Net Sharpe | 0.39 | 净表现较弱 |
| Annual Return | 4.54% | 年化收益不高 |
| Max Drawdown | 26.19% | 回撤较大 |
| Annual Turnover | 85.6x | 换手过高 |
| Gross PnL Sum | 1.055 | 成本前信号仍有一定效果 |
| Net PnL Sum | 0.595 | 成本后收益明显下降 |
| Implementation Drag | 0.46 | 组合和交易实现层损耗 |

English:

| Metric | Value | Interpretation |
| --- | ---: | --- |
| v1 Net Sharpe | 0.39 | Weak net performance |
| Annual Return | 4.54% | Modest annualized return |
| Max Drawdown | 26.19% | Large drawdown |
| Annual Turnover | 85.6x | Excessive turnover |
| Gross PnL Sum | 1.055 | Some pre-cost signal exists |
| Net PnL Sum | 0.595 | Net performance drops materially |
| Implementation Drag | 0.46 | Loss from construction and trading implementation |

## 5. V1、V2、V4 怎么区分 / V1, V2, and V4

### v1: 研究诊断 / Research Diagnosis

中文：

> v1 完成了端到端研究 pipeline，但策略净表现弱。它的价值在于诚实诊断：策略不是没有任何信号，而是 gross 到 net 的损耗太大，组合构建和交易实现层是主要问题。

English:

> v1 completes the end-to-end research pipeline, but the net strategy result is weak. Its value is honest diagnosis: the strategy is not completely signal-free, but the gap between gross and net performance is too large, and portfolio construction plus trading implementation are the main issues.

### v2: 机构化验证 / Institutional Validation

中文：

> v2 强化研究证据，包括 IC decay、Fama-MacBeth、显著性检验、regime split、因子相关、PCA、OOS validation 和 capacity scenarios。它提升的是研究可信度，不等于 live-ready。

English:

> v2 strengthens the evidence layer with IC decay, Fama-MacBeth tests, significance testing, regime splits, factor correlations, PCA, OOS validation, and capacity scenarios. It improves research credibility, but it does not make the strategy live-ready.

### v4: 工程候选层 / Engineering Candidate

中文：

> v4 是对 v1 问题的工程响应，加入换手惩罚、无交易带、行业净敞口上限、beta 监控、做空集中度、PB borrow 约束、订单参与率、VaR/ES、回撤熔断、滑点归因、PIT 审计和 launch go/no-go。

English:

> v4 is the engineering response to the v1 diagnosis. It adds turnover penalties, no-trade bands, sector net caps, beta monitoring, short concentration limits, PB borrow constraints, order participation checks, VaR/ES budgets, drawdown halts, slippage attribution, PIT audits, and a launch go/no-go guard.

中文：

> v4 本地 17 个 acceptance gates 全部通过，但 launch decision 仍然是 `BLOCKED`，因为真实 PB borrow feed 还没有交付和验证。

English:

> v4 passes all 17 local acceptance gates, but the launch decision remains `BLOCKED` because the real PB borrow feed has not been delivered and validated.

## 6. 最重要的金融概念 / Essential Finance Concepts

### Alpha

中文：

> Alpha 是策略试图捕捉的超额收益，也就是扣除市场和常见风险解释后，模型真正带来的价值。

English:

> Alpha is the excess return the strategy tries to capture. It is the value added by the model after accounting for the market and common risk exposures.

### Factor

中文：

> 因子是给股票打分的特征。例如过去一个月跌得多不多、过去一年涨得多不多、波动大不大、估值贵不贵。

English:

> A factor is a feature used to score stocks, such as recent reversal, long-term momentum, volatility, valuation, or quality.

### Long-Short Portfolio

中文：

> 多空组合是做多高分股票、做空低分股票，希望减少市场整体涨跌影响，更集中地暴露于选股信号。

English:

> A long-short portfolio buys high-score stocks and shorts low-score stocks. The goal is to reduce broad market exposure and focus more directly on stock-selection signals.

### Sharpe Ratio

中文：

> Sharpe 衡量单位风险带来的收益。它不是单纯看赚多少钱，而是看收益相对波动是否划算。

English:

> The Sharpe ratio measures return per unit of risk. It does not only ask how much the strategy earned, but whether the return was attractive relative to volatility.

### Drawdown

中文：

> 回撤是净值从历史高点跌下来的幅度。最大回撤越大，说明投资者需要承受的心理和资金压力越大。

English:

> Drawdown measures how far the NAV falls from its previous peak. A larger maximum drawdown means higher psychological and capital pressure for investors.

### Turnover

中文：

> 换手表示仓位变化有多频繁。换手太高会带来交易成本、滑点和容量问题。

English:

> Turnover measures how frequently the portfolio changes its positions. Excessive turnover creates transaction costs, slippage, and capacity issues.

### Implementation Drag

中文：

> Implementation drag 是从理论信号到真实可交易收益之间的损耗，包括交易成本、滑点、频繁调仓和风险约束带来的收益损失。

English:

> Implementation drag is the loss between theoretical signal performance and tradable net performance. It includes transaction costs, slippage, frequent rebalancing, and losses from risk constraints.

### Fail-Closed

中文：

> Fail-closed 指的是当关键输入缺失时，系统直接阻止输出，而不是悄悄用不可靠替代方案继续生成报告。

English:

> Fail-closed means the system blocks the output when required inputs are missing, instead of silently falling back to an unreliable substitute.

## 7. 90 秒面试稿 / 90-Second Interview Pitch

中文：

> 这个项目是一个端到端的美股多因子量化研究和风险工程平台，覆盖 2014 到 2024 年。它不是单个 notebook，而是一整套 pipeline：股票池构建、数据清洗、因子计算、因子研究、alpha 组合、组合构建、T+1 回测，以及 Barra-style 风险归因。
>
> 我不会把它包装成一个已经可实盘的高 Sharpe 策略。v1 的结果偏弱：净 Sharpe 大约 0.39，年化收益 4.54%，最大回撤 26.2%，年化换手 85.6 倍。但这正是项目有价值的地方：系统能把问题定位出来。gross PnL 大约是 1.055，net PnL 是 0.595，中间约 0.46 的累计收益损失主要来自组合构建和交易实现层，也就是 implementation drag。
>
> 另一个重点是研究纪律。项目的风险归因设计是 sqrt(market_cap) 加权的 Barra-style 横截面回归，但完整 516 只股票 universe 的市值覆盖不足，所以系统默认 fail-closed，不允许用 equal-cap fallback 冒充正式 Barra 归因。后来我恢复了一个 416 只股票的 market-cap-ready 子集，可以在真实市值输入下做 no-fallback attribution。
>
> 后续 v4 是对 v1 问题的工程响应，加入了换手惩罚、无交易带、行业和 beta 控制、借券约束、订单参与率、VaR/ES、回撤熔断、PIT 审计和 launch go/no-go。v4 本地 17 个 acceptance gates 都通过，但我仍然不说它 live-ready，因为真实 PB borrow feed 还没有接入和验证。这个项目最想展示的是：我不仅能跑回测，也能搭建可复现、能自我否定、知道上线边界的量化研究系统。

English:

> This project is an end-to-end US equity multi-factor research and risk-engineering platform covering 2014 to 2024. It is not a single notebook, but a full pipeline: universe construction, data cleaning, factor computation, factor research, alpha combination, portfolio construction, T+1 backtesting, and Barra-style risk attribution.
>
> I do not present it as a live-ready high-Sharpe strategy. The v1 result is weak: net Sharpe is around 0.39, annual return is 4.54%, max drawdown is 26.2%, and annual turnover is 85.6x. But that is exactly where the project becomes valuable: the system identifies where the problem is. Gross PnL sums to around 1.055, while net PnL sums to 0.595, so around 0.46 cumulative return points are lost in portfolio construction and trading implementation. That is the implementation drag.
>
> Another key point is research discipline. The risk attribution design is a Barra-style cross-sectional regression weighted by sqrt(market_cap). However, the full 516-name universe does not have enough market-cap coverage, so the system fails closed by default and does not allow equal-cap fallback to be presented as publishable Barra attribution. I later restored a 416-name market-cap-ready subset that can run no-fallback attribution with real market-cap inputs.
>
> v4 is the engineering response to the v1 diagnosis. It adds turnover penalties, no-trade bands, sector and beta controls, borrow constraints, order participation checks, VaR/ES budgets, drawdown halts, PIT audits, and a launch go/no-go guard. v4 passes all 17 local acceptance gates, but I still do not call it live-ready because the real PB borrow feed has not been wired and validated. The project is meant to show that I can do more than run a backtest: I can build a reproducible quant research system that can diagnose itself, reject unsupported claims, and define clear production boundaries.

## 8. 常见追问 / Common Interview Questions

### Q1: 你的 Sharpe 只有 0.39，是不是策略失败？

中文回答：

> 作为可投资策略，v1 确实不强，我不会回避这个问题。但作为研究平台，它是有效的，因为它定位出了问题来源：gross signal 比 net result 好，说明组合构建、换手和交易成本造成了明显 implementation drag。我的结论不是“策略已经成功”，而是“系统成功发现了策略不够好的原因”。

English answer:

> As an investable strategy, v1 is indeed weak, and I do not hide that. But as a research platform, it works because it identifies the source of the problem. Gross signal is stronger than net performance, which means portfolio construction, turnover, and trading costs create significant implementation drag. My conclusion is not that the strategy is successful. It is that the system successfully diagnosed why the strategy is not good enough yet.

### Q2: 如果 v4 通过 17 个 gate，为什么不能说 production-ready？

中文回答：

> 因为本地 acceptance gates 和 live readiness 是两件事。v4 通过本地门槛说明工程约束和 replay 检查满足要求，但 long-short 策略上线必须依赖真实 PB borrow feed。现在真实借券数据还没有交付、校验和 dry run，所以 launch go/no-go 仍然是 BLOCKED。

English answer:

> Local acceptance gates and live readiness are different things. Passing the v4 gates means the engineering constraints and replay checks satisfy the defined requirements, but a live long-short strategy requires a real PB borrow feed. Since the real borrow feed has not been delivered, validated, and dry-run, the launch go/no-go remains BLOCKED.

### Q3: 你如何避免 look-ahead bias？

中文回答：

> 回测强制 T+1 对齐，今天算出的信号和权重只能赚明天的收益，代码里用 `weights.shift(1)` 实现。价格因子只使用历史 rolling window，基本面数据设计上做 point-in-time lag，归因和市值数据不足时 fail-closed，避免用不可用数据生成假精度。

English answer:

> The backtest enforces T+1 alignment, so signals and weights computed today can only earn tomorrow’s returns. In code, this is implemented with `weights.shift(1)`. Price factors only use historical rolling windows, fundamental data is designed with point-in-time lags, and attribution fails closed when market-cap data is insufficient. This prevents unavailable information from creating false precision.

### Q4: 为什么 adjusted close 很重要？

中文回答：

> 因为拆股和分红会改变 raw close，但不代表真实投资收益发生同样跳变。如果不用 adjusted close，动量、反转和波动因子会被公司行为污染，回测结果也会失真。

English answer:

> Adjusted close matters because splits and dividends change raw close prices without representing true investment returns. If we do not use adjusted close, momentum, reversal, and volatility factors can be polluted by corporate actions, and the backtest can become misleading.

### Q5: 什么是 Barra-style attribution？

中文回答：

> 它是用横截面回归把股票收益拆成公共因子贡献、行业贡献和残差 alpha 的框架。本项目使用 sqrt(market_cap) 加权 WLS，所以必须有有效市值数据。如果市值覆盖不足，系统默认不发布正式归因。

English answer:

> Barra-style attribution uses cross-sectional regressions to decompose stock returns into common factor contribution, industry contribution, and residual alpha. This project uses sqrt(market_cap)-weighted WLS, so valid market-cap data is required. If market-cap coverage is insufficient, the system does not publish formal attribution.

### Q6: 下一步你会怎么改进？

中文回答：

> 我会优先做三件事：第一，引入更完整的历史基本面数据供应商，让完整 516 只股票 universe 通过市值覆盖合同；第二，把因子消融推进到 v4 优化循环，重点复查 `week_52_high`；第三，系统比较 no-trade band、turnover penalty 和 softer neutralization，看能否降低 implementation drag。

English answer:

> I would prioritize three things. First, add a more complete historical fundamentals vendor so the full 516-name universe can pass the market-cap coverage contract. Second, promote factor ablation into the v4 optimization loop, especially reviewing `week_52_high`. Third, systematically compare no-trade bands, turnover penalties, and softer neutralization to see whether they can reduce implementation drag.

## 9. 不要这样说 / Claims To Avoid

中文：

- 不要说“策略已经可以实盘”。
- 不要说“v4 通过 17 个 gate，所以已经 production-ready”。
- 不要说“完整 516 只股票已经有正式 Barra 归因”。
- 不要说“Sharpe 0.39 其实很好”。
- 不要说“equal-cap fallback 也算正式 Barra-style attribution”。

English:

- Do not say the strategy is live-ready.
- Do not say v4 is production-ready just because it passes 17 gates.
- Do not say the full 516-name universe has publishable Barra attribution.
- Do not say a 0.39 Sharpe is strong.
- Do not say equal-cap fallback is formal Barra-style attribution.

## 10. 最安全的总结 / Safest Closing Summary

中文：

> 这个项目的高级之处不在于我做出了一个完美策略，而在于我搭建了完整的量化研究与风控工程系统。这个系统能告诉我哪里有信号，哪里被交易实现吃掉，哪里的归因数据不足，哪里还不能上线。

English:

> The strength of this project is not that I built a perfect strategy. It is that I built a complete quant research and risk-engineering system. The system can tell me where signal exists, where trading implementation destroys value, where attribution data is insufficient, and where the strategy is not ready for launch.
