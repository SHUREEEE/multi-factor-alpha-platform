# V5 面试补充说明

这份补充说明用于把最新反馈转成中文面试表达。它不替代现有
README、Project Brief 或 Interview Q&A，而是帮助候选人在面试中把
V5、416/516 股票池、`week_52_high` 和 live-readiness 边界讲清楚。

## 一句话定位

最稳妥的说法是：

> 我搭建的是一个端到端美股多因子研究与风险工程平台，并用它诊断
> 为什么第一版策略还不具备可投资性。项目的价值不在于包装一个高
> Sharpe 策略，而在于展示完整研究流程、失败诊断、风险归因边界和
> 上线前工程控制。

不要说：

> 我做出了一个已经可以实盘交易的盈利策略。

## 当前项目已经证明了什么

可以明确说：

- v1 证明了端到端研究流水线可以跑通。
- v1 也证明了第一版策略并不强：net Sharpe 0.39、年化换手 85.6x、
  最大回撤 -26.19%。
- gross PnL sum 是 1.055，net PnL sum 是 0.595，中间约 0.46 的累计
  收益损耗来自组合构建和交易实现。
- v2 增强了机构级验证证据，包括 IC decay、HAC、FDR、OOS、PCA、
  正交化测试、风险分解、feature importance 和 capacity scenarios。
- v4 增加了工程控制和上线门槛，17/17 acceptance gates 通过，但
  live launch 仍被真实 PB borrow feed 阻塞。

## 416/516 股票池怎么解释

面试官可能会问：

> 为什么不用完整 516 只股票做正式 Barra attribution？

建议回答：

> 因为完整 516-name universe 还没有完整、正数、可用的历史市值覆盖。
> Barra-style attribution 依赖 sqrt(market_cap) 加权横截面回归，如果
> 市值数据不完整还强行发布全量归因，会制造虚假的精确性。所以系统
> 默认 fail closed。当前可以发布的是 416-name market-cap-ready subset，
> 这个子集有真实 `market_cap` 输入，并且不使用 equal-cap fallback。

这不是缺点，而是研究纪律。重点是：

- 不用假市值补洞。
- 不把 equal-cap smoke test 包装成正式 Barra attribution。
- 对 516 全量 universe 保持 coverage-gated。
- 对 416 子集只声称它能支持 no-fallback attribution。

## 为什么下一步是 V5 组合构建

当前最高价值的下一步不是继续堆更多统计检验，而是解决
implementation drag。

面试表达：

> 现在问题已经不是单纯问“有没有信号”，而是问“信号经过组合构建和
> 交易成本之后还能不能留下来”。gross PnL sum 是 1.055，net PnL sum
> 是 0.595，说明约 0.46 的累计收益点损失在 construction/trading layer。
> 所以 V5 应该重点比较 turnover penalty、no-trade band、softer
> neutralization、signal-decay-aware holding period 和 cost-aware optimizer。

V5 的验收标准应该是：

- 年化换手显著低于 v1 的 85.6x。
- gross-to-net gap 收窄。
- net Sharpe 改善，而不是只改善 no-cost Sharpe。
- beta、sector、capacity、borrow 和 drawdown 控制仍然可解释。
- 不能因为 v5 回测变好就声称 live-ready。

## `week_52_high` 怎么讲

当前证据是：dropping `week_52_high` improves no-cost combo Sharpe by 0.07。

面试表达：

> `week_52_high` 是一个直觉上合理的趋势类因子，但实验显示它在当前
> no-cost combination 里可能削弱组合表现。我的处理方式不是因为它
> 听起来标准就保留，也不是只凭一次 ablation 就武断删除，而是把它
> 放进 V5 optimizer loop，比较 keep、drop、half-weight 和 orthogonalize
> to momentum 这几种方案，再看成本后组合表现。

这能体现三点：

- 因子直觉必须服从样本证据。
- 因子是否保留要看组合层、成本后表现。
- 研究结论要能被优化器和回测工件复现。

## live-readiness 怎么讲

不要说：

> v4 gates 全过，所以可以上线。

建议说：

> v4 是 better engineered candidate，不是 live strategy。17/17 gates
> passing 说明本地 replay 和工程控制达到了定义好的验收条件，但多空
> 策略上线必须依赖真实 PB borrow feed。没有真实 borrow availability、
> borrow cost、freshness SLA、schema validation 和 dry-run evidence，就
> 不能负责任地使用 live-ready 语言。

这其实是加分点，因为它说明候选人知道：

- 回测通过不等于可以交易。
- 本地 acceptance gates 不等于 live-readiness。
- 做空约束不是可选项。
- 缺少关键生产输入时应该 block launch。

## 30 秒中文回答模板

> 这个项目最强的地方不是我做出了一个高 Sharpe 策略，而是我搭建了
> 一个完整的美股多因子研究与风险工程平台，并且用它诚实诊断第一版
> 策略为什么还不具备可投资性。v1 的 net Sharpe 只有 0.39，年化换手
> 85.6x，gross 到 net 损失约 0.46，说明主要问题在组合构建和交易实现。
> 后续 v2 补强了机构级验证，v4 加了工程门槛和 launch guardrails，但
> 因为缺少真实 PB borrow feed，仍然不能叫 live-ready。下一步 V5 会
> 聚焦降低 implementation drag，而不是继续包装收益指标。

## 90 秒中文回答模板

> 这是一个覆盖 2014 到 2024 年美股样本的端到端多因子研究与风险工程
> 平台。它从股票池、数据清洗、因子研究、alpha 组合、组合构建，到
> T+1 回测、Barra-style 归因和上线前风控门槛都有完整流程。
>
> 我不会把它包装成已经可实盘的盈利策略。v1 的 net Sharpe 是 0.39，
> 年化换手 85.6x，最大回撤 -26.19%，所以它不是 investable strategy。
> 但它作为研究平台是有价值的，因为它诊断出核心问题：gross PnL sum
> 是 1.055，net PnL sum 是 0.595，约 0.46 的累计收益损耗来自组合构建
> 和交易实现。
>
> 归因方面，我也没有强行对完整 516 只股票发布结论，因为完整 universe
> 市值覆盖不足。系统选择 fail closed，只对 416-name market-cap-ready
> subset 做真实 `market_cap` 输入下的 no-fallback attribution。后续 v4
> 通过了 17/17 local acceptance gates，但因为真实 PB borrow feed 还没
> 接入和验证，我仍然不说 live-ready。下一步 V5 会重点优化 turnover
> penalty、no-trade band、softer neutralization、signal decay 和成本感知
> 优化器，目标是减少 implementation drag。
