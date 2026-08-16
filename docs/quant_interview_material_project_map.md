# 量化面试材料与本项目知识映射

这份文档把《A Practical Guide to Quantitative Finance Interviews》中的常见量化面试知识，翻译成我们项目里的模块、算法和代码落点。目标不是逐题刷题，而是让你能用项目这条主线理解材料里的数学、统计、金融和工程知识。

> 说明：当前本地 PDF 是扫描版，没有可直接抽取的文字层和目录书签。因此本文先按该类量化面试材料的核心知识模块做项目化拆解，不做页码级引用。后续如果补 OCR 文本，可以继续加“题目/页码 -> 项目模块”的精确索引。

## 1. 先用项目主线理解材料

本项目可以概括成一条量化研究流水线：

```text
股票池 -> 数据处理 -> 因子计算 -> 因子检验 -> Alpha 组合 -> 组合构建 -> T+1 回测 -> 风险归因与上线控制
```

材料中的知识点也可以放进这条线里：

| 材料知识模块 | 在项目里对应什么 | 你要掌握的核心问题 |
| --- | --- | --- |
| 概率、期望、方差、协方差、相关性 | 收益率、波动率、IC、Sharpe、VaR/ES | 策略收益是不是稳定，信号和未来收益有没有关系 |
| 线性代数与回归 | CAPM beta、Fama-MacBeth、Barra-style WLS、PCA、正交化 | 如何把收益拆成市场、风格、行业和残差 |
| 时间序列与滚动窗口 | 动量、反转、低波、IC decay、walk-forward | 只能用过去信息预测未来，不能未来函数 |
| 组合理论与 CAPM | 多空组合、beta 中性、行业中性、风险暴露 | 为什么不能只买高分股票，还要控制暴露 |
| 优化方法 | v4 turnover-aware optimizer、行业净暴露约束、no-trade band | 如何把 alpha 分数变成可交易权重 |
| 风险管理 | Drawdown、VaR、ES、stress regime、acceptance gates | 什么时候应该降仓、暂停或禁止上线 |
| 交易成本与市场微观结构 | turnover、linear cost、sqrt impact、ADV participation、slippage、borrow | 为什么 gross signal 会被 net implementation drag 吃掉 |
| 面试脑筋急转弯/估算题 | sanity tests、fail-closed、coverage gate | 如何在信息不完整时做稳健判断 |

## 2. 概率统计：收益、风险和信号有效性

材料里的概率统计，落到项目里主要是“把市场结果当成随机变量来度量”。

| 项目算法/模块 | 代码位置 | 用到的材料知识 | 直观理解 |
| --- | --- | --- | --- |
| 日收益与 PnL | `src/backtest/pnl.py::compute_pnl` | 随机变量、加权求和、期望收益 | 每天组合收益 = 每只股票收益 x 对应权重，再求和 |
| Sharpe、Sortino、Calmar | `src/backtest/pnl.py::compute_metrics` | 均值、标准差、年化、风险调整收益 | 不只看赚多少，还看承担了多少波动 |
| 最大回撤 | `src/backtest/pnl.py::compute_metrics`, `src/portfolio/risk.py` | 路径依赖、极端损失 | 从历史高点跌到低点的最大损失 |
| IC | `src/research/ic_analysis.py` | 相关性、Spearman rank correlation | 因子分数和未来收益的横截面相关性 |
| IC decay | `src/research/ic_decay.py` | 多期相关性、信号衰减 | 信号过几天还有效，还是很快失效 |
| VaR / ES | `src/portfolio/v4/risk_budget.py` | 分位数、尾部期望、尾部风险 | 正常情况下最差可能亏多少；极端情况下平均亏多少 |

你可以这样理解：

```text
材料里的“均值、方差、相关性”
在项目里变成：
Sharpe、volatility、IC、beta、VaR、ES、drawdown
```

复习抓手：

- 会解释 `Sharpe = 年化收益 / 年化波动`，但也要知道高 Sharpe 可能来自过拟合或未来函数。
- 会解释 IC 为什么常用 Spearman：因子研究更关心排序能力，而不只是线性关系。
- 会解释 VaR 和 ES 的区别：VaR 是分位点，ES 是尾部平均损失。

## 3. 时间序列：动量、反转和未来函数控制

材料里的时间序列问题，在项目里最直接对应因子计算和回测对齐。

| 项目算法/模块 | 代码位置 | 用到的材料知识 | 项目里的含义 |
| --- | --- | --- | --- |
| 12-1 动量 | `src/factors/momentum.py::Momentum12_1` | 历史收益、滞后、滚动窗口 | 看过去约 12 个月表现，但跳过最近 1 个月 |
| 短期反转 | `src/factors/momentum.py::ShortTermReversal` | 均值回复、短期噪声 | 过去 1 个月跌得多的股票可能反弹 |
| 52 周高点 | `src/factors/momentum.py::Week52High` | 滚动最大值、趋势延续 | 当前价格离一年高点越近，趋势特征越强 |
| T+1 回测 | `src/backtest/pnl.py::compute_pnl` | 信息时间、条件期望 | 今天算出的权重只能赚明天的收益 |
| forward returns | `src/research/ic_analysis.py::make_forward_returns` | 未来窗口、标签构造 | 用 T+1 之后的收益检验 T 日信号 |
| walk-forward | `scripts/run_walk_forward_validation.py`, `scripts/run_v4_walk_forward_selection.py` | 样本内/样本外 | 用过去窗口选择或验证，再看未来窗口表现 |

项目里最重要的时间纪律是：

```text
T 日看到数据并生成信号
T 日收盘后得到目标权重
T+1 日才开始赚取对应收益
```

对应代码关键点是 `weights.shift(1)`。面试时可以说：

> 我们强制 T+1 对齐，今天收盘后才能算出的权重，不能拿来赚今天的收益。否则回测就会偷看未来。

## 4. 回归与线性代数：从 CAPM 到 Barra-style 归因

材料里的线性回归、矩阵、最小二乘，是本项目风险模型和因子检验的核心。

| 项目算法/模块 | 代码位置 | 用到的材料知识 | 项目里的用途 |
| --- | --- | --- | --- |
| rolling beta | `src/factors/lowvol.py::_rolling_beta` | 协方差、方差、CAPM | beta = cov(stock, market) / var(market) |
| idiosyncratic volatility | `src/factors/lowvol.py::_rolling_residual_volatility` | 回归残差、残差方差 | 扣掉市场解释后的个股自身波动 |
| Fama-MacBeth | `src/research/fama_macbeth.py` | 横截面回归、t 值、HAC/Newey-West | 检验因子是否有稳定解释力 |
| Barra-style WLS | `src/risk/risk_model.py::BarraStyleRiskModel` | 加权最小二乘、矩阵求解、ridge | 估计风格和行业因子收益，拆分组合收益来源 |
| PCA / 正交化 | `src/portfolio/factor_interactions.py` | 特征向量、降维、残差化 | 判断因子是否重复、是否被其他因子解释 |

Barra-style 归因可以这样讲：

```text
股票收益 = 风格因子暴露 x 风格因子收益
        + 行业暴露 x 行业收益
        + 残差收益
```

本项目的关键工程边界是：正式归因需要真实、正数、覆盖足够的 `market_cap`。如果市值数据不够，系统默认 fail-closed，不用 equal-cap fallback 冒充 Barra-style 归因。

复习抓手：

- CAPM beta 是单因子回归思想，Barra-style 是多因子横截面回归思想。
- WLS 和 OLS 的区别是样本权重不同；本项目使用 `sqrt(market_cap)`，让大市值股票更有影响，但不完全支配回归。
- ridge 是为了在设计矩阵接近奇异时提高数值稳定性。

## 5. 因子研究：材料里的“预测变量”在项目里怎么落地

材料中关于统计预测、相关性和回归检验的知识，在项目里表现为一套因子研究框架。

| 因子/研究动作 | 代码位置 | 材料知识 | 要掌握的项目原理 |
| --- | --- | --- | --- |
| 横截面 z-score | `src/combination/baseline.py::build_sign_adjusted_panel` | 标准化、均值、标准差 | 每天把不同因子变成可比较分数 |
| rank correlation | `src/research/ic_analysis.py`, `src/combination/baseline.py` | 秩相关 | 检查排序能力和因子重复度 |
| 分位数组合 | `src/research/quantile_test.py`, `src/combination/baseline.py::backtest_top_bottom_decile` | 排序、分组、均值差 | 高分组是否比低分组表现好 |
| FDR / 多重检验 | `src/research/significance.py::benjamini_hochberg` | p-value、多重比较 | 同时检验很多因子时，控制假阳性 |
| bootstrap CI | `src/research/significance.py::bootstrap_mean_ci` | 重采样、置信区间 | 对样本不确定性做稳健估计 |

本项目当前 active price factors 主要来自 `config/pillar4_candidate_factors.yaml`：

| 项目因子 | 原始经济含义 | 组合层方向 | 需要注意 |
| --- | --- | --- | --- |
| `short_term_reversal` | 短期反转 | 正向 | 跌得多可能反弹 |
| `idiosyncratic_vol` | 特异性波动 | 在组合层反向为 high-vol premium | 说明样本中低波定义和研究证据存在张力 |
| `realized_vol` | 实现波动 | 在组合层反向为 high-vol premium | 同上，方向由研究层记录 |
| `week_52_high` | 接近 52 周高点 | 在组合层反向为 reversal | 当前 ablation 显示它可能拖累 no-cost 组合 |

这里有一个很重要的产品级理解：

> 原始因子定义保留经济含义，方向调整放在 combination layer。这样不会把样本内发现伪装成理论定义，审计链更清楚。

## 6. 组合理论与优化：从分数到真实权重

材料里的组合理论、约束优化、拉格朗日直觉，在项目里对应 Pillar 5 和 v4。

| 项目算法/模块 | 代码位置 | 用到的材料知识 | 项目里的用途 |
| --- | --- | --- | --- |
| top-bottom decile weights | `src/combination/baseline.py::_daily_decile_weights` | 排序、多空组合 | 买最高分一组，卖最低分一组 |
| beta neutralization | `src/portfolio/neutralization.py` | CAPM beta、暴露控制 | 降低组合对市场涨跌的依赖 |
| sector cap | `src/portfolio/neutralization.py::apply_sector_cap` | 约束、集中度控制 | 防止行业暴露过度集中 |
| sector net optimizer | `src/portfolio/v4/optimization.py::solve_sector_net_weights` | 约束投影、归一化 | 控制每个行业的净多/净空暴露 |
| turnover-aware optimizer | `src/portfolio/v4/optimization.py::solve_turnover_aware_weights` | 凸优化、L1 换手惩罚、二次目标 | 在接近 alpha 目标的同时减少换手 |
| no-trade band | `src/portfolio/v4/optimization.py::_apply_no_trade_band` | 阈值、交易成本 | 小变化不交易，避免噪声驱动换仓 |

v4 优化目标可以用非公式语言理解：

```text
尽量接近 alpha 想要的 raw weights
同时不要离昨天持仓变化太大
同时控制 beta 和行业净暴露
同时满足多空两边 gross 目标
```

这正是材料中“优化不是追求单一最大收益，而是在约束下取最优”的项目化版本。

## 7. 风险管理：从数学风险到上线控制

材料里的风险概念，在本项目里不是只做指标展示，而是变成了能阻止上线的 gate。

| 项目算法/模块 | 代码位置 | 用到的材料知识 | 项目里的作用 |
| --- | --- | --- | --- |
| annualized volatility | `src/portfolio/risk.py` | 标准差、年化 | 衡量日收益波动 |
| drawdown events | `src/portfolio/risk.py`, `src/portfolio/v4/drawdown.py` | 路径风险 | 识别连续亏损和回撤熔断 |
| VaR / ES budget | `src/portfolio/v4/risk_budget.py` | 分位数、尾部均值 | 控制尾部亏损预算 |
| beta monitoring | `src/portfolio/v4/beta_monitoring.py` | rolling beta | 检查组合是否偏离 beta 中性目标 |
| regime sizing | `src/portfolio/v4/regime.py` | 状态切换、趋势过滤 | 不同市场状态下调整风险暴露 |
| acceptance gates | `src/portfolio/v4/acceptance_gates.py` | 阈值检验、验收标准 | 把“能不能发布/上线”变成可检查条件 |

面试表达可以是：

> 风险管理在项目里不是报告最后的一张表，而是贯穿组合构建、回测、归因和上线验收的控制系统。比如 v4 本地 acceptance gates 可以通过，但 live launch 仍然因为真实 PB borrow feed 缺失而 blocked。

## 8. 交易成本与市场微观结构：为什么 gross 变成 net 会掉很多

材料里的市场微观结构、流动性和交易成本，在项目里解释了 v1 的核心问题：implementation drag。

| 项目算法/模块 | 代码位置 | 用到的材料知识 | 项目里的作用 |
| --- | --- | --- | --- |
| linear transaction cost | `src/backtest/pnl.py::compute_costs` | bps 成本 | 每次换仓按交易额扣固定比例 |
| square-root impact | `src/backtest/pnl.py::_impact_cost` | 市场冲击、ADV、波动率 | 大单相对 ADV 越大，冲击成本越高 |
| turnover decomposition | `src/portfolio/implementation.py::decompose_turnover` | 换手、交易频率 | 定位收益被频繁调仓吃掉的程度 |
| participation check | `src/portfolio/v4/capacity.py::check_order_participation` | 流动性、成交占比 | 单票订单不能占 ADV 太高 |
| borrow constraints | `src/portfolio/v4/borrow.py` | 融券、hard-to-borrow、做空约束 | 多空策略必须确认空头能借到券 |
| slippage attribution | `src/portfolio/v4/slippage.py` | 成交价偏离、执行质量 | 区分模型收益和实际执行损耗 |

项目当前最重要的诊断结论是：

```text
gross PnL sum 约 1.055
net PnL sum 约 0.595
中间约 0.46 的累计收益损失来自 implementation drag
```

这说明策略不是“完全没有信号”，而是信号经过换手、成本、约束和执行之后被明显削弱。

## 9. 面试估算与稳健思维：项目里的 sanity checks

材料中的脑筋急转弯和估算题，不一定直接对应某个金融公式，但训练的是“在信息有限时做稳健判断”。本项目对应的是 sanity check、fail-closed 和 quarantine。

| 项目机制 | 代码/文档位置 | 材料能力 | 项目里的含义 |
| --- | --- | --- | --- |
| random alpha sanity | `src/backtest/sanity.py::random_alpha_sharpe` | 随机基准、反例思维 | 策略是否只是随机也能跑出类似结果 |
| perfect foresight sanity | `src/backtest/sanity.py::perfect_foresight_sharpe` | 上界估计 | 如果偷看未来，结果应该明显异常 |
| reverse strategy sanity | `src/backtest/sanity.py::reverse_strategy_sharpe` | 反向验证 | 反向策略表现帮助判断信号方向 |
| fail-closed attribution | `scripts/run_attribution.py`, `src/risk/risk_model.py` | 边界条件、缺失信息处理 | 市值数据不够时不发布正式归因 |
| data integrity gate | `src/portfolio/v4/data_integrity.py` | 输入校验 | 上线前检查数据新鲜度和 PIT 纪律 |
| launch go/no-go | `scripts/check_v4_launch_go_no_go.py` | 决策门槛 | 缺关键输入时即使本地指标好也不能说 live-ready |

这部分适合形成一个高质量面试观点：

> 好的量化系统不只是会给出答案，还要知道什么时候答案不可信，并主动阻止自己发布不可靠结论。

## 10. 按项目模块复习材料

如果你想一边看材料一边看项目，可以按下面路线：

| 复习顺序 | 先看材料知识 | 再看项目代码/文档 | 你应该能回答 |
| --- | --- | --- | --- |
| 1 | 收益率、均值、方差、Sharpe | `src/backtest/pnl.py`, `results/backtest/metrics.json` | 项目 v1 为什么是弱策略但强诊断 |
| 2 | 相关性、秩相关、显著性 | `src/research/ic_analysis.py`, `src/research/significance.py` | 因子有效性怎么检验 |
| 3 | 滚动窗口、时间对齐 | `src/factors/momentum.py`, `src/backtest/pnl.py` | 为什么必须 T+1，为什么动量跳过最近 1 个月 |
| 4 | CAPM、回归、残差 | `src/factors/lowvol.py`, `src/research/fama_macbeth.py` | beta 和 idiosyncratic volatility 怎么算 |
| 5 | 多因子模型、WLS | `src/risk/risk_model.py`, `reports/market_cap_attribution_restoration.md` | Barra-style attribution 为什么需要 market cap |
| 6 | 组合约束和优化 | `src/portfolio/neutralization.py`, `src/portfolio/v4/optimization.py` | alpha 分数如何变成权重 |
| 7 | 流动性、成本、冲击 | `src/backtest/pnl.py`, `src/portfolio/v4/capacity.py` | 为什么 gross 到 net 会损失 |
| 8 | 风险管理、尾部风险 | `src/portfolio/v4/risk_budget.py`, `src/portfolio/v4/drawdown.py` | VaR/ES/drawdown 如何变成控制条件 |
| 9 | 样本外与稳健性 | `scripts/run_walk_forward_validation.py`, `scripts/run_v4_walk_forward_selection.py` | 为什么不能只看全样本回测 |
| 10 | 上线边界 | `reports/v4_live_readiness_checklist.md`, `results/v4_launch_go_no_go.json` | 为什么 v4 通过本地 gates 仍然 blocked |

## 11. 可以直接背的总括版

> 这份材料里的概率、统计、回归、优化和风险管理知识，在我的项目里不是抽象公式，而是贯穿一条完整的多因子研究流水线。比如概率统计对应收益、波动、Sharpe、IC 和 VaR/ES；回归对应 CAPM beta、Fama-MacBeth 和 Barra-style WLS 归因；时间序列对应动量、反转、rolling window 和 T+1 回测；优化对应 long-short 权重、行业净暴露、换手惩罚和 no-trade band；市场微观结构对应交易成本、冲击成本、ADV participation、slippage 和 borrow 约束。
>
> 项目最重要的不是包装一个高 Sharpe，而是展示一套能自我诊断的量化系统。v1 的净 Sharpe 不强，主要问题是 gross signal 到 net result 之间被 implementation drag 吃掉；v4 加入了更完整的风险和交易约束，但由于真实 PB borrow feed 还没接入，仍然不能宣称 live-ready。这个项目和材料结合起来看，核心就是：用数学和统计发现信号，用工程和风控证明哪些结论可以说，哪些必须先阻止。

## 12. 自测问题

1. 为什么 IC 常用 Spearman，而不是只用 Pearson？
2. 为什么 `weights.shift(1)` 是回测里不能省略的纪律？
3. `idiosyncratic_vol` 和 `realized_vol` 的区别是什么？
4. Fama-MacBeth 和 Barra-style WLS 都是回归，它们在项目里的目的有什么不同？
5. 为什么 market-cap 覆盖不足时不能发布正式 Barra-style attribution？
6. 为什么 v1 的 gross PnL 比 net PnL 好，但仍不能说策略可投资？
7. v4 的 turnover penalty 和 no-trade band 分别解决什么问题？
8. VaR 和 ES 分别回答了什么风险问题？
9. ADV participation 为什么会限制策略容量？
10. 为什么通过本地 acceptance gates 仍然不能说 live-ready？
