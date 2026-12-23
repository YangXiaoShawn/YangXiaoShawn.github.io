# -*- coding: utf-8 -*-
"""Simplified Chinese (zh-Hans) strings for the research portfolio site.

Companion to scripts/build_research_portfolio.py. Plain data only:

* STORIES_ZH  -- per-study copy, same keys as STORIES (minus 'folder').
* CHARTS_ZH   -- per-chart title / subtitle / caption / columns, keyed by chart id.
                 'columns' has the same length and order as the English list.
                 SVG-internal labels and table row values are intentionally NOT translated.
* MONITOR_ZH  -- text fragments of build_architecture_and_monitor_html().
                 Values are HTML fragments (inserted like the English literals, i.e. without
                 esc()); entries with {placeholders} are str.format templates.
"""

STORIES_ZH = {
    'casuallab': {
        'topic': '实验与激励',
        'title': '优惠应该发给谁？',
        'why': '折扣可以提升活跃度。更难的问题在于，模型能否识别出谁会作出响应——并把同样的预算花得更好。',
        'finding': '复杂的定向模型尚未证明其优势。',
        'method': '我先将效应估计与已知答案对照检验，再在未参与训练的留出模拟市场中，于相同预算下比较各投放规则。',
        'takeaway': '学习器未达到效应还原基准。在预算实验中，均匀分配带来的增量出行次数也多于基于模型的规则。',
        'boundary': '半合成验证，并非对纽约市真实促销活动效应的实测。先知基准（oracle）知道真实的平均效应；它是检验基准，而非可部署的策略。',
        'short': '定向优惠',
        'fact': '简单基线在本检验中胜出',
    },
    'macroeconomics': {
        'topic': '预测与信息',
        'title': '该预测在实时条件下是否依然有效？',
        'why': '经济统计数据在发布后会被修订。如果回测使用了当时无人知晓的数字，模型在事后看来可能表现更好。',
        'finding': '更换数据版本（vintage）会改变哪些模型看起来最优。',
        'method': '我重建官方数据的发布历史，并在三种信息规则下重新运行预测：当时已知的数据、可得性相同的修订值，以及不受限制的最新值。',
        'takeaway': '只有严格的“截至当时”（as-of）规则能同时避免未来发布与未来修订。即使保持可得性不变，修订值也会改变全部六个模型的 GDP 排名。',
        'boundary': '固定掩码比较是一种事后诊断（hindsight diagnostic），并非有效的实时预测。结果仅描述本试点研究及其最终留出样本；并不能确立一个普遍最优的模型。',
        'short': '实时预测',
        'fact': '数据修订改变模型排名',
    },
    'realestate': {
        'topic': '住房与家庭金融',
        'title': '低息房贷会把贷款留住吗？',
        'why': '当新房贷的成本高于房主现有的贷款时，放弃旧贷款的代价就会变高。我研究这类贷款被还清的可能性是否更低。',
        'finding': '更大的利率差与更少的房贷退出相关。',
        'method': '我比较不同利率差下的月度还清率，再估计一个控制了可观测贷款特征与本地市场特征的互补双对数（complementary log-log）风险模型。',
        'takeaway': '调整后模型显示，利率差每扩大一个百分点，风险比为 0.817。未加权的样本占比呈现出大致的排序，但并非总体退出概率。',
        'boundary': '这是相关关系，而非因果估计。还清与到期被合并处理；无法区分与再融资相关和与出售相关的还清。家庭搬迁未被观测。这是一个经过筛选的 Freddie Mac 样本。',
        'short': '房贷锁定',
        'fact': '利率更低，贷款退出更少',
    },
    'tariff-incidence': {
        'topic': '贸易与公共政策',
        'title': '谁承担了关税？',
        'why': '美国提高进口关税时，外国供应商可能降价——也可能是进口商支付更多。二者的区别决定了初始成本由谁承担。',
        'finding': '证据指向美国进口商成本上升。',
        'method': '我将每一批被加征关税的产品与从未被加征关税的产品进行比较，追踪政策前后的进口单位价值，并检验三个样本窗口。',
        'takeaway': '不含关税的单位价值未出现明显的抵消性下降。含关税的单位价值上升。这一模式在样本范围内支持关税归宿落在进口商一侧。',
        'boundary': '单位价值并非单笔交易价格。含关税指标在构造上即包含关税；因此税前序列至关重要。数量指标未通过日期安慰剂检验。',
        'short': '关税归宿',
        'fact': '加征关税后进口成本上升',
    },
    'microstructure': {
        'topic': '市场微观结构',
        'title': '订单流蕴含多少短周期优势？',
        'why': '订单流失衡可以预判小幅价格变动。要正确衡量这一优势，需要在贴近现实的执行延迟和明确的费用门槛下对其进行回放。',
        'finding': '在 144 个执行情景中的 110 个里，订单流呈现正的毛优势（gross edge）。',
        'method': '我回放一段时长四小时的 BTC/ETH 订单簿采集数据，覆盖两个评估阶段、四个预测期限和九种延迟组合，并采用固定的 4 bp 费用。',
        'takeaway': '最佳毛优势达到 2.39 bp，对照的是固定的 4 bp 吃单（taker）费用；更低成本的执行是下一步检验。',
        'boundary': '探索性模拟 · 仅供研究参考 · 非实盘交易。这 144 个情景相互重叠，既不是独立实验，也不构成可以相加的投资组合。',
        'short': '订单流优势',
        'fact': '144 个情景中有 110 个存在毛优势',
    },
    'em-factor-timing': {
        'topic': '新兴市场因子择时',
        'title': '机器学习能否对股票因子进行择时？',
        'why': '因子收益随时间变化。我检验在新兴市场中，学习型预测能否在合并（pooled）收缩均值基准之外带来增量价值。',
        'finding': '表面上的可预测性在很大程度上可由合并（pooling）解释。已发布的收缩均值在 20 bp 成本下的净 Sharpe 为 1.91；在同样的月份上，走步前向选择没有超过固定的 kappa=240。',
        'method': '我在 JKP 全球因子上比较线性、树模型和神经网络的样本外预测，检验从发达市场到新兴市场的迁移，并评估扣除换手成本后的择时表现。',
        'takeaway': '在设上限的市值加权因子上，所有学习型预测的样本外 R² 均不及收缩均值。在基准交易成本下，收缩均值倾斜组合也优于学习型择时组合。',
        'boundary': '样本外预测性关联。结果取决于因子加权方式与交易成本；等权因子的结果不同。因子收益不含其自身的再平衡成本。',
        'short': '新兴市场因子择时',
        'fact': '收缩均值胜过学习型择时',
    },
    'polymarket-factors': {
        'topic': 'Polymarket 与预测市场',
        'title': '哪些预测市场信号能经受住贴近现实的回测？',
        'why': '价格有界、提前结算和陈旧报价都可能制造表面上的可预测性。我研究在修正这些假象之后，哪些横截面信号依然成立。',
        'finding': '反转、波动率和非流动性在修正后依然成立。',
        'method': '我研究 4,000 个 Polymarket 市场，剔除五类回测假象，控制价格水平，并在留出的一半面板数据上评估因子符号。',
        'takeaway': '五类回测假象将 30 日动量 IC 放大了八倍（−0.440 至 −0.054）；价格中性的样本外 IC 对非流动性（−0.072）、波动率（−0.069）和反转（−0.032）依然显著。',
        'boundary': '回测关联，而非实盘执行。容量约为每个头寸 $100–200。组合策略的权重是在样本内选定的，且按日收盘价成交的假设忽略了日内滑点。',
        'short': 'Polymarket 因子',
        'fact': '非流动性样本外 IC −0.072',
    },
    'crypto-factors': {
        'topic': '加密货币资金费率与持仓',
        'title': '股票微观结构因子能否迁移到加密市场？',
        'why': '加密市场提供公开的分钟级 K 线与永续合约数据。我检验源自一个 A 股微观结构研究系列的思路能否迁移到这个不同的市场。',
        'finding': '多数因子无法迁移。按修正后的 5 bp，低价振幅（+1.52）、复现序列上的散户多空（+1.18）和资金费率（+1.16）仍为正；理想反转转为负（−0.15）。锁定的 6–8 月发布后组合为 −6.5%；自 2026-06-19 至 2026-11-30，冻结对冲为 −7.72%（夏普 −1.05）；2026 年 12 月回撤行情中（截至 12-21/22，BTC −24.54%），OKX 资金费率多空单月净赚 +11.46%。',
        'method': '我在 105 个币种上检验横截面因子，检查分样本与参数，并在发布后追踪复合组合。日度 K 线与持仓指标延伸至 2026-12-21（OKX 日线与 8h 资金费率至 2026-12-22；Binance 月度资金费率归档止于 2026-11-30）。',
        'takeaway': '两边各按 5 bp 计，低价振幅为 +1.52，散户多空在复现序列上为 +1.18（已发布的 +1.39 未能复现），资金费率为 +1.16。理想反转在发布前转为负（−0.15），但在发布后 185 天样本外（截至 2026-12-21）领跑单因子（+16.98%，夏普 +1.21）。自 2026-06-19 至 2026-11-30，冻结对冲为 −7.72%（夏普 −1.05，最大回撤 −12.4%，165 天）。2026 年 12 月普跌期间，OKX 资金费率（+11.46% MTD）与 Binance 散户多空（+5.24% MTD）保持净正收益。',
        'boundary': '回测及样本外回测关联，而非实盘交易。以完成信号计算的那个收盘价成交，未考虑执行滞后或市场冲击。发布窗口的组合与修正后的延伸结果使用所述成本。2026-10 的实盘就绪压力测试没有重建。主动买入占比与持仓量变化因子没有重跑。样本处于山寨币熊市。',
        'short': '加密因子迁移',
        'fact': '修正后 5 bp：+1.52、+1.18、+1.16',
    },
}


CHARTS_ZH = {
    # --- 01 CasualLab -------------------------------------------------------
    'effect-recovery': {
        'title': '模型未达到简单基准',
        'subtitle': '效应估计误差 · 越低越好',
        'caption': '定向模型的误差高于一个已知真实平均效应的常数基准。本检验不支持“该模型能可靠识别谁获益更多”的说法。',
        'columns': ['估计量', '均方根误差'],
    },
    'policy-budget': {
        'title': '预算相同，定向无优势',
        'subtitle': '增量出行次数 · 八个留出模拟市场',
        'caption': '在每个市场预算均为 1,000 的情况下，基于模型的策略平均带来 64.50 次额外出行，而均匀分配为 68.50 次。这些是模拟的策略结果，而非实地实验估计。',
        'columns': ['分配规则', '平均增量出行次数'],
    },
    # --- 02 Macroeconomics --------------------------------------------------
    'information-audit': {
        'title': '事后信息经由两条途径进入',
        'subtitle': '每种规则下审计 7,985 个特征单元格',
        'caption': '严格的“截至当时”规则只使用当时已知的信息。固定掩码保留原始发布可得性，但引入了 5,464 个后续修订。不受限制的最新值还会引入 863 个未来发布。两项计数可能重叠；不得相加。',
        'columns': ['信息规则', '未来发布单元格', '未来修订单元格'],
    },
    'gdp-ranking': {
        'title': '全部六个 GDP 模型的排名均发生变化',
        'subtitle': '可得性相同、数据修订不同 · 8 次最终留出预测 · 预测期限 0',
        'caption': '在最终 GDP 留出样本中，当后续修订值替换原始值时，弹性网络从第四升至第一，AR(1) 从第一降至第二。预测变量值与评分目标均被修订，而发布可得性保持不变。八次预测（2024 年 7 月–2026 年 4 月）太少，不足以确立模型的普遍优越性。',
        'columns': ['模型', '严格截至当时排名', '修订值固定掩码排名'],
    },
    # --- 03 RealEstate ------------------------------------------------------
    'mortgage-model': {
        'title': '调整后的关联仍为负',
        'subtitle': '互补双对数模型 · 估计样本，2021–2023 年',
        'caption': '在该模型中，利率差扩大一个百分点与条件风险降低 18.3%（1 − 0.817）相关。这是相对关联，而非月度概率下降 18.3 个百分点。图中未显示置信区间；这不是因果估计。',
        'columns': ['模型', '利率差系数', '风险比', '贷款-月数'],
    },
    'mortgage-gap': {
        'title': '样本呈现大致的利率差模式',
        'subtitle': '未加权估计样本 · 2021–2023 年',
        'caption': '每个点代表一个利率差分组，置于其平均利率差处。样本中退出的贷款占比偏高；这些未加权占比并非总体月度概率。下降模式中存在反转，且与上方的调整后模型不同。',
        'columns': ['利率差分组', '平均利率差（pp）', '未加权样本退出占比（%）', '贷款-月数'],
    },
    # --- 04 TariffIncidence -------------------------------------------------
    'tariff-windows': {
        'title': '含关税成本上升；税前价值几乎不变',
        'subtitle': '三个样本窗口中加征关税后的平均效应',
        'caption': '在所有窗口中，税前效应都保持在 +0.025 对数点附近，而没有呈现供应商一侧的大幅降价。含关税效应保持在 +0.15 附近。单位价值是不完美的价格代理指标。',
        'columns': ['窗口', '不含关税（对数点）', '含关税（对数点）'],
    },
    'tariff-event': {
        'title': '分化出现在加征关税之后',
        'subtitle': '堆叠事件研究 · 以从未受处理的产品为对照',
        'caption': '细竖线表示报告的 95% 区间。被省略的参照月为 −3。税前价值未出现持续的抵消性下降；含关税价值在处理后上升。本图使用报告中经四舍五入的估计值。',
        'columns': ['事件月', '不含关税', '置信区间下限', '置信区间上限', '含关税', '置信区间下限', '置信区间上限'],
    },
    # --- 05 Microstructure --------------------------------------------------
    'trading-all-scenarios': {
        'title': '144 个情景的毛优势',
        'subtitle': '每个点代表一个费用与延迟情景 · 虚线标示固定的 4 bp 费用',
        'caption': '每个点代表一个情景每单位换手的毛优势，按从低到高排序；144 个中有 110 个高于零，最佳达到 2.39 bp。虚线标示固定的 4 bp 吃单费用。相互重叠的情景不得相加。',
        'columns': ['交易品种', '阶段', '预测期限', '决策延迟（事件数）', '下单延迟（事件数）', '毛优势（bp）'],
    },
    'trading-positive': {
        'title': '每个预测期限上毛优势均为正',
        'subtitle': '各预测期限 36 个情景中毛优势为正的情景数',
        'caption': '每个预测期限上，36 个情景中至少有 22 个毛优势为正；在 100 个事件的预测期限上为 36 个中的 35 个。这只是一段四小时的探索性采集数据，并非对实盘盈利能力或跨日可靠性的检验。',
        'columns': ['预测期限', '毛优势为正的情景数', '情景总数'],
    },
    # --- 06 EMFactorTiming --------------------------------------------------
    'em-static-vs-timing': {
        'title': '收缩均值的样本外 R² 胜过所有学习型择时模型',
        'subtitle': '相对于未合并自身均值的样本外 R²（%）· 801,536 个国家-因子-月',
        'caption': '相对于未合并的自身均值，每个模型的样本外 R² 均为正（+0.83% 至 +1.16%），但不做择时的区域收缩均值单独即可达到 +1.20%（t = 9.05）。以收缩均值为基准衡量，所有学习型模型的样本外 R² 均为负。',
        'columns': ['模型 / 范围', '样本外 R²（相对自身均值，%）', '样本外 R²（相对收缩均值，%）', '净 Sharpe（20 bp）'],
    },
    'em-factor-themes': {
        'title': '扣除换手成本后，收缩均值倾斜组合的净 Sharpe 领先',
        'subtitle': '扣除 20 bp 换手成本后的年化 Sharpe 比率 · 2000–2025 年样本外',
        'caption': '由于学习型择时规则每月换手率为 41%–61%，而收缩均值倾斜组合仅为 6.1%，收缩均值组合取得了最高的净 Sharpe（1.91），领先于静态等权（1.48）和 GBRT（1.26）。',
        'columns': ['组合规则', '净 Sharpe（20 bp）', '月度换手率'],
    },
    # --- 07 PolymarketFactors -----------------------------------------------
    'polymarket-factor-ic': {
        'title': '控制价格水平后，非流动性、波动率与反转依然成立',
        'subtitle': '样本外价格中性秩 IC · 54 个五日周期，覆盖 4,000 个市场',
        'caption': '对 [1, p, p²] 取残差后，非流动性（PM-LIQ，IC = −0.072）、低波动率（PM-VOL，−0.069）、30 日反转（PM-MOM，−0.032）和距结算时间（PM-TTR，−0.028）在样本外仍具统计显著性。',
        'columns': ['因子', '价格中性 IC（样本外）', '原始 Δp IC（样本外）', '解读'],
    },
    'polymarket-category-ic': {
        'title': '五类回测假象将朴素动量 IC 放大八倍',
        'subtitle': '逐步剔除假象各阶段的 30 日动量原始 IC',
        'caption': '接近零的百分比收益、极端价格边界、同一根 K 线内的反弹、结算前漂移以及陈旧且不可执行的报价，夸大了表面上的 30 日反转 IC：原始 IC 从 −0.440 到 −0.054（价格中性为 −0.032）。',
        'columns': ['清洗阶段', '原始 IC', '价格中性 IC'],
    },
    # --- 08 CryptoFactors ---------------------------------------------------
    'crypto-factor-transfer': {
        'title': '修正后 5 bp：三个因子仍为正，理想反转转为负',
        'subtitle': '两边各 5 bp 的修正后多空 Sharpe · 发布窗口 · 105 个币种',
        'caption': '按两边各 5 bp 的修正成本，低价振幅（+1.52）、复现序列上的散户多空（+1.18）和资金费率（+1.16）仍为正。理想反转转为负（−0.15）。动量（−0.58）和大户多空比（−1.40）仍为负。OKX、叠加方案和发布后各月已按修正成本重跑。2026-10 压力测试没有重建。',
        'columns': ['因子', '修正后多空 Sharpe', '审计结论'],
    },
    'crypto-postpub-composite': {
        'title': '发布后的样本外窗口既有收益也有回撤',
        'subtitle': '锁定的 2026 年 6–8 月收益、其后的修正月份，以及自发布日起的窗口',
        'caption': '在 2026 年 5 月截止日之后不重新拟合、进行样本外追踪，锁定的组合于 2026 年 6 月为 +4.57%，7 月 −6.93%，8 月 −3.97%（累计 −6.55%，最大回撤 −11.9%）。修正后的重跑复现了这几个月。9 月、10 月和 11 月分别为 +1.47%、+0.48% 和 +0.27%。自 2026-06-19 至 2026-11-30（最后官方月度资金费率归档日），冻结的产品 B 对冲为 −7.72%（夏普 −1.05，最大回撤 −12.4%，165 天，15 bp）。',
        'columns': ['发布后窗口', '净收益（%）', '夏普比率', '最大回撤（%）'],
    },
}


# MONITOR_ZH -- fragments of build_architecture_and_monitor_html().
#
# Values are HTML (same inline tags as the English literals; insert without esc()).
# Templates use str.format; placeholder names and the English expression each replaces:
#   {rel_prefix}           -> rel_prefix (function argument; '' or '../')
#   {total_files:,}        -> EVIDENCE["portfolio"]["total_files"]
#   {generated_at_utc}     -> esc(mon["generated_at_utc"])
#   {rev_mtd:+.2f}         -> rev_mtd
#   {rev_sep1:+.2f}        -> rev_sep1
#   {rev_rec:+.2f}         -> rev_rec
#   {inv_mtd:+.2f}         -> inv_mtd
#   {mom_last4_str}        -> mom_last4_str
#   {binance_settled_date} -> esc(cf["latest_binance_settled_date"])
#   {okx_utc_date}         -> esc(cf["latest_okx_utc_date"])
#   {us_trading_date}      -> esc(em["latest_us_trading_date"])
#   {session_state}        -> MONITOR_ZH['em_state_live'] if em["latest_is_live"] else MONITOR_ZH['em_state_settled']
#                             (English: " (archived, not intraday)" / " (archived)")
#   {n_prereg}             -> len(prereg_rows_html)
#   {em_first_day}         -> esc(em["day_headers"][0])
#   {em_last_day}          -> esc(em["day_headers"][-1])
# Literal hrefs in the English (GitHub repo, HF dataset, HF Space) are kept literally.
# Link labels (link_*) are the anchor text only; their hrefs stay source_url(...) as in English.
# Data-driven header labels (cf["recent_settled_label"], cf["recent_all_label"], cf["oct_label"],
# em["recent_cum_label"], em["oct_label"], day headers) and table row names/categories come from
# daily_trading_monitor.json and are not covered here.
MONITOR_ZH = {
    # --- Architecture section ----------------------------------------------
    'arch_kicker': '统一的 monorepo 架构',
    'arch_heading': '一套代码库。八项研究。<br>共享的统计严谨性。',
    'arch_lead': '全部八个项目均整合在 <a href="https://github.com/YangXiaoShawn/open-economic-quant" style="color:var(--accent);font-weight:600">open-economic-quant</a> monorepo 中，共享一个核心计量经济与投资组合引擎（<code>oeq-core v0.2.0</code>）以及自动化 CI 验证。',

    'layer1_kicker': '第 01 层 · 共享引擎',
    'layer1_heading': '<code>oeq-core v0.2.0</code> 基础设施',
    'layer1_lead': '集中化的统计与投资组合基础组件，供各子项目导入，单元测试覆盖率 100%：',
    'layer1_li_shrinkage': '<strong>收缩与协方差：</strong>经验贝叶斯自适应横截面收缩，以及 Ledoit-Wolf 协方差正则化。',
    'layer1_li_inference': '<strong>统计推断与多重检验：</strong>Newey-West HAC t 统计量、Politis-Romano 平稳自助法、White 现实检验（Reality Check），以及紧缩 Sharpe 比率（Deflated Sharpe Ratio，DSR）。',
    'layer1_li_execution': '<strong>执行缺口：</strong>换手抑制权重、盈亏平衡费率求解器，以及 Almgren-Chriss 平方根市场冲击。',

    'layer2_kicker': '第 02 层 · 八个子项目',
    'layer2_heading': '三大研究支柱',
    'layer2_lead': '标准化的 <code>pyproject.toml</code> + <code>src/</code> 包结构，含 48 个规范的数据与报告产物：',
    'layer2_li_causal': '<strong>因果与政策（01–04）：</strong><a href="{rel_prefix}projects/casuallab/">实验与激励</a>、<a href="{rel_prefix}projects/macroeconomics/">实时宏观预测</a>、<a href="{rel_prefix}projects/realestate/">住房与家庭金融</a>、<a href="{rel_prefix}projects/tariff-incidence/">关税归宿</a>。',  # {rel_prefix} = rel_prefix
    'layer2_li_micro': '<strong>微观结构与预测（05、07）：</strong><a href="{rel_prefix}projects/microstructure/">市场微观结构</a>（144 个 L2 延迟情景）、<a href="{rel_prefix}projects/polymarket-factors/">预测市场因子</a>（4,000 个市场）。',  # {rel_prefix} = rel_prefix
    'layer2_li_live': '<strong>已归档的因子择时记录（06、08，截至 2026-10-28）：</strong><a href="{rel_prefix}projects/em-factor-timing/">新兴市场因子择时</a>（22 个新兴市场国家与 49 只 ETF）、<a href="{rel_prefix}projects/crypto-factors/">加密货币因子</a>（105 个永续合约）。',  # {rel_prefix} = rel_prefix

    'layer3_kicker': '第 03 层 · 2026 年 10 月审计（已归档）',
    'layer3_heading': '固定检查，不是实时更新',
    'layer3_lead': '2026 年 10 月的记录保留了 <code>verify_monorepo.py</code> 与 <code>sync_ecosystem.py</code> 当时对 GitHub 和 Hugging Face 的检查结果，之后不再逐日刷新。',
    'layer3_li_audit': '<strong>4 部分就绪审计（已归档，截至 2026-10-28）：</strong>执行延迟（0m / 1m / 5m / 1h / 24h）、贴近现实的 24 个永续合约空头对冲（含 8h 资金费率）、容量压力测试（$10k–$5M），以及交易前异常报价（bad print）防护。',
    'layer3_li_repro': '<strong>公开可复现：</strong>固定版本的 <a href="https://huggingface.co/datasets/ShawnChamberlain/open-economic-quant-research-data">Hugging Face 数据集</a>（{total_files:,} 个文件）与 <a href="https://huggingface.co/spaces/ShawnChamberlain/open-economic-quant-research-observatory">Hugging Face 交互式 Space</a>。',  # {total_files} = EVIDENCE["portfolio"]["total_files"]

    # --- Daily monitor: heading --------------------------------------------
    'mon_kicker': '2026 年 10 月样本外记录（已归档，截至 2026-10-28）',
    'mon_heading': '已归档的逐日结果。',
    'mon_lead': '105 个加密永续合约（Binance Vision + OKX UTC）和 49 只美国上市新兴及发达市场 ETF 的已实现样本外收益。这是 2026 年 10 月样本外记录（已归档，截至 2026-10-28），不是实时或每日更新的监测。',

    # --- Daily monitor: KPI cards ------------------------------------------
    'kpi_prodb_label': '加密交付策略 · 产品 B',
    'kpi_prodb_value': '+28.41%',
    'kpi_prodb_note': '537 天净收益（Sharpe +0.81），条件为贴近现实的 24 个永续合约空头对冲、8h 资金费率与 1 分钟延迟（容量 $500k–$1M）',
    'kpi_rev_label': '加密高成交量反转',
    'kpi_rev_value': '{rev_mtd:+.2f}%',
    'kpi_rev_note': '2026 年 10 月月初至今净收益（自 9 月 1 日起 {rev_sep1:+.2f}%），最近 7 个已结算日（10 月 21–27 日）为 {rev_rec:+.2f}%',
    'kpi_em_tilt_label': '新兴市场收缩因子倾斜',
    'kpi_em_tilt_value': '517–1,720 bp',
    'kpi_em_tilt_note': '2026 年样本外的盈亏平衡交易成本（2026 年初至今可交易 ETF 超额收益 +1.98%，EEM 为 −5.71%）',
    'kpi_inv_label': '新兴市场保守投资',
    'kpi_inv_value': '{inv_mtd:+.2f}%',
    'kpi_inv_note': '2026 年 10 月月初至今价差收益（IWD − IWF），在 10 月 22 日股市抛售期间提供 +3.09% 的危机 alpha',

    # --- Daily monitor: block 01 CryptoFactors -----------------------------
    'cf_block_heading': '01 · CryptoFactors 逐日净收益（已归档，截至 2026-10-28；105 个币种，UTC 日）',
    'cf_block_status': '已归档，截至 2026-10-28 · Binance 已结算 {binance_settled_date} · OKX UTC {okx_utc_date}',  # {binance_settled_date} = esc(cf["latest_binance_settled_date"]); {okx_utc_date} = esc(cf["latest_okx_utc_date"])
    'cf_note': '每一列报告该 UTC 日实现的净收益，信号形成于前一个 00:00 UTC 收盘（单因子已扣除 10 bp 往返成本，产品 B 已扣除 15 bp 每周再平衡成本，并计入 8h 永续合约资金费率）。在 10 月 22–25 日的去杠杆抛售中（Big-24 等权 −7.70%），<strong>低价振幅</strong>在连续四个正收益日中上涨 +7.73%，<strong>产品 B Beta 对冲</strong>在 10 月 22 日暴跌日上涨 +1.52%；在 10 月 26–27 日的空头挤压中，<strong>主动买入 / 大单 OFI</strong> 和 <strong>高成交量反转</strong>领先。',
    'th_strategy': '策略 / 因子 / 基准',
    'th_type': '类型',
    'th_since_sep29': '自 9 月 29 日起',
    'th_since_sep01': '自 9 月 1 日起',

    # Pre-registered 2026-10-23 signal book (<details>)
    'prereg_summary': '逐日查看预注册的 2026-10-23 固定持仓信号簿（{n_prereg} 个 UTC 日）',  # {n_prereg} = len(prereg_rows_html)
    'prereg_book_cell': '冻结的 2026-10-23 信号簿',  # literal table cell 'Frozen 2026-10-23 Book'
    'th_utc_date': 'UTC 日期',
    'th_book': '信号簿',
    'th_btc': 'BTC',
    'th_eth': 'ETH',
    'th_big24_ew': 'Big-24 等权',
    'th_wide105_ew': 'Wide-105 等权',
    'th_prodb_long8': '产品 B 做多前 8',
    'th_prodb_mkt_neutral': '产品 B 市场中性',
    'th_prodb_top8_bot5': '产品 B 前 8 减后 5',
    'th_retail_ls': '散户多空',
    'th_funding_ls': '资金费率多空',
    'th_low_price_range_ls': '低价振幅多空',
    'th_reversal_ls': '反转多空',

    'link_cf_csv': '下载 CryptoFactors 逐日 CSV ↗',
    'link_cf_audit': '阅读 2026 年 10 月就绪审计 ↗',

    # --- Daily monitor: block 02 EMFactorTiming ----------------------------
    'em_block_heading': '02 · EMFactorTiming 逐日收益（已归档，截至 2026-10-28；49 只美国上市新兴/发达市场 ETF）',
    'em_block_status': '已归档，截至 2026-10-28 · 最后美国交易日 {us_trading_date}{session_state}',  # {us_trading_date} = esc(em["latest_us_trading_date"]); {session_state} = em_state_live / em_state_settled
    'em_state_live': '（已归档，非盘中）',  # English ' (archived, not intraday)'
    'em_state_settled': '（已归档）',  # English ' (archived)'
    'em_note': '涵盖 7 个可交易的全球/新兴市场风格因子、2 个复合择时组合和 21 只 MSCI 新兴市场国家 ETF 的每日因子价差与国家 ETF 收益。10 月 22 日（星期四），EEM 下跌 −2.91%、SPY 下跌 −1.18%，全部六个基本面/防御型风格因子均上涨（<strong>投资</strong> +3.09%，<strong>低风险</strong> +1.65%，<strong>价值</strong> +1.03%，<strong>收缩倾斜</strong> +1.27%）；10 月 23–28 日，<strong>动量</strong>连续四个交易日反弹（{mom_last4_str}）。',  # {mom_last4_str} = mom_last4_str
    'th_factor_spread': '因子价差 / 择时组合 / 基准',
    'th_category': '类别',
    'th_ytd_2026': '2026 年初至今',

    # EM 21 country ETFs (<details>)
    'cty_summary': '逐日查看全部 21 只 MSCI 新兴市场国家 ETF（{em_first_day} 至 {em_last_day}）',  # {em_first_day} = esc(em["day_headers"][0]); {em_last_day} = esc(em["day_headers"][-1])
    'th_country_etf': '国家 ETF',
    'th_universe': '标的池',
    'badge_msci_em_country': 'MSCI 新兴市场国家',  # literal badge 'MSCI EM Country'

    'link_em_csv': '下载 EMFactorTiming 逐日 CSV ↗',
    'link_em_audit': '阅读新兴市场 2026 年 10 月就绪审计 ↗',
}


# ---------------------------------------------------------------------------
# Chart text and chart data-table cells: English string -> Chinese.
# build_research_portfolio.py writes a Chinese copy of each site figure
# (assets/figures/<id>.zh.svg) from this table and fails if a label is missing.
# Codes, tickers and units (AR(1), PM-LIQ, BTCUSDT, bp) stay as they are.
# ---------------------------------------------------------------------------
FIGURE_TEXT_ZH = {
    # codes kept as they are
    "AR(1)": "AR(1)", "PM-LIQ": "PM-LIQ", "PM-VOL": "PM-VOL", "PM-MOM": "PM-MOM", "PM-TTR": "PM-TTR",
    "PM-DRIFT": "PM-DRIFT", "PM-EXTR": "PM-EXTR", "PM-SPREAD": "PM-SPREAD",
    # 01 CasualLab
    "Root mean squared error (effect units)": "均方根误差（效应单位）",
    "Targeting model": "定向模型",
    "Constant oracle": "常数基准（已知均值）",
    "Mean incremental trips": "平均增量出行次数",
    "Model-based": "基于模型",
    "Random": "随机",
    "Rule-based": "基于规则",
    "Uniform": "均匀分配",
    "RMSE": "均方根误差",
    # 02 Macroeconomics
    "Inputs selected after the forecast date": "预测日之后才可得的输入",
    "As-of": "截至当时",
    "Fixed mask": "固定掩码",
    "Naive revised": "不受限制的最新值",
    "Dark: future release · Red: future revision": "深色：未来发布 · 红色：未来修订",
    "Blue: future release · Orange: future revision": "蓝色：未来发布 · 橙色：未来修订",
    "Strict as-of": "严格截至当时",
    "Revised, fixed mask": "修订值，固定掩码",
    "Bridge": "桥接模型",
    "Elastic Net": "弹性网络",
    "Gradient boost": "梯度提升",
    "Historical mean": "历史均值",
    "No change": "无变化",
    "Rank 1 = lowest forecast error": "排名 1 = 预测误差最低",
    "FRED / ALFRED": "FRED / ALFRED",
    "BLS / BEA": "BLS / BEA",
    # 03 RealEstate
    "Adjusted hazard ratio for a +1 percentage-point rate gap": "利率差每扩大 1 个百分点的调整后风险比",
    "1.0 = no association": "1.0 = 无关联",
    "Below 1: lower modeled exit hazard": "低于 1：模型估计的退出风险更低",
    "Exit share in sampled loan-months": "样本贷款-月中的退出占比",
    "Market rate − existing loan rate (percentage points)": "市场利率 − 现有贷款利率（百分点）",
    "Unweighted sample exit share": "未加权样本退出占比",
    "Complementary log-log": "互补双对数",
    "SYNTHETIC": "合成数据",
    "< −200 bp": "< −200 bp",
    "−200 to −100": "−200 至 −100",
    "−100 to 0": "−100 至 0",
    "0 to +100": "0 至 +100",
    "+100 to +200": "+100 至 +200",
    "+200 to +300": "+200 至 +300",
    "+300 to +400": "+300 至 +400",
    "> +400 bp": "> +400 bp",
    # 04 TariffIncidence
    "Change in log unit value": "对数单位价值变化",
    "Aug 2019": "2019 年 8 月",
    "Dec 2019": "2019 年 12 月",
    "Feb 2020": "2020 年 2 月",
    "Sample ending month": "样本截止月份",
    "Excluding duty": "不含关税",
    "Including duty": "含关税",
    "Tariff begins": "加征关税",
    "Months relative to tariff implementation": "相对加征关税的月份",
    "Pre-4A": "4A 清单前",
    "End 2019": "截至 2019 年底",
    "Full": "全样本",
    "SYNTHETIC_PIPELINE_VALIDATION": "合成数据流程验证",
    # 05 Microstructure
    "Gross edge (basis points per unit turnover)": "毛优势（每单位换手的基点）",
    "4 bp taker fee": "4 bp 吃单费用",
    "Scenarios, sorted by gross edge": "情景（按毛优势排序）",
    "● Gross edge per scenario": "● 各情景毛优势",
    "Gross-positive scenarios": "毛优势为正的情景数",
    "20 events": "20 个事件",
    "100 events": "100 个事件",
    "1 second": "1 秒",
    "5 seconds": "5 秒",
    "event_20": "20 个事件",
    "event_100": "100 个事件",
    "clock_1000ms": "1 秒",
    "clock_5000ms": "5 秒",
    "primary_test": "主检验",
    "replication_test": "复验",
    "BTCUSDT": "BTCUSDT",
    "ETHUSDT": "ETHUSDT",
    # 06 EMFactorTiming
    "OOS R² vs own mean (%)": "样本外 R²（相对自身均值，%）",
    "Shrinkage mean": "收缩均值",
    "Elastic net (EM)": "弹性网络（新兴市场）",
    "OLS (EM)": "OLS（新兴市场）",
    "GBRT (pooled)": "GBRT（合并样本）",
    "GBRT (EM)": "GBRT（新兴市场）",
    "GBRT (DM → EM)": "GBRT（发达 → 新兴）",
    "Neural net (EM)": "神经网络（新兴市场）",
    "Own mean": "自身均值",
    "Net Sharpe ratio (at 20 bp cost)": "净 Sharpe 比率（20 bp 成本）",
    "Shrinkage-mean tilt": "收缩均值倾斜",
    "Static equal-weight": "静态等权",
    "Own-mean rule": "自身均值规则",
    "Elastic Net (EM)": "弹性网络（新兴市场）",
    "Neural Net (EM)": "神经网络（新兴市场）",
    # 07 PolymarketFactors
    "Price-neutral rank IC (OOS)": "价格中性秩 IC（样本外）",
    "30-day momentum IC": "30 日动量 IC",
    "1. Clip + % ret": "1. 截尾 + 百分比收益",
    "2. Δp + filter": "2. Δp + 过滤",
    "3. + Skip-day": "3. + 跳过一日",
    "4. + Settlement": "4. + 剔除结算",
    "5. + Executable": "5. + 可执行报价",
    "genuine illiquidity discount (t = −8.2)": "真实的非流动性折价（t = −8.2）",
    "genuine low-volatility premium (t = −6.7)": "真实的低波动溢价（t = −6.7）",
    "genuine 30d reversal (t = −3.4)": "真实的 30 日反转（t = −3.4）",
    "time to resolution (t = −3.5)": "距结算时间（t = −3.5）",
    "artifact (collapses to zero)": "回测假象（归于零）",
    "mostly price-level structure": "主要来自价格水平结构",
    # 08 CryptoFactors
    "730-day L/S Sharpe (as published)": "730 天多空 Sharpe（已发布）",
    "Corrected L/S Sharpe (5 bp, both legs)": "修正后多空 Sharpe（两边各 5 bp）",
    "highest corrected Sharpe; both halves positive (printed +1.63; OKX daily range +0.0022)": "修正后夏普最高；前后两半均为正（已发布 +1.63；OKX 日振幅 +0.0022）",
    "still positive; rolling share 84% (printed +1.42 and 91%; OKX funding +5.06 then -1.72)": "仍为正；滚动窗口为正的比例 84%（已发布 +1.42 与 91%；OKX 资金费率先 +5.06 后 −1.72）",
    "+1.18 on the reproduced series; printed +1.39 was not recovered": "复现序列上为 +1.18；已发布的 +1.39 未能复现",
    "corrected +0.36; first half turns negative (printed +0.73)": "修正后 +0.36；前半段转为负（已发布 +0.73）",
    "turns negative at the stated 5 bp (printed +0.25)": "按所述 5 bp 转为负（已发布 +0.25）",
    "stays negative (printed -0.38; corrected -0.58)": "仍为负（已发布 −0.38；修正后 −0.58）",
    "stays negative (printed -1.36; corrected -1.40)": "仍为负（已发布 −1.36；修正后 −1.40）",
    "Low-price range": "低价振幅",
    "Funding rate": "资金费率",
    "Retail L/S ratio": "散户多空比",
    "Large taker buys": "大单主动买入",
    "Ideal reversal": "理想反转",
    "Cross-sect. mom.": "横截面动量",
    "Top-trader ratio": "大户多空比",
    "Post-publication return (%)": "发布后收益（%）",
    "June 2026 (30d)": "2026 年 6 月（30 天）",
    "July 2026 (31d)": "2026 年 7 月（31 天）",
    "August 2026 (31d)": "2026 年 8 月（31 天）",
    "Jun–Aug total (92d)": "6–8 月合计（92 天）",
    "September 2026 (30d)": "2026 年 9 月（30 天）",
    "October 2026 (31d)": "2026 年 10 月（31 天）",
    "November 2026 (29d)": "2026 年 11 月（29 天）",
    "November 2026 (30d)": "2026 年 11 月（30 天）",
    "From publication (164d)": "自发布日起（164 天）",
    "From publication (165d)": "自发布日起（165 天）",
    "robust (bear-market defensive; OKX confirmed)": "稳健（熊市防御；OKX 验证）",
    "strongest (91% rolling windows > 0; OKX confirmed)": "最强（91% 的滚动窗口 > 0；OKX 验证）",
    "robust across halves (+11.8% post-pub)": "前后半段均稳健（发布后 +11.8%）",
    "low confidence (parameter-fragile)": "置信度低（对参数敏感）",
    "does not transfer (both halves negative)": "未能迁移（前后半段均为负）",
    "contrarian (following top traders loses)": "逆向（跟随大户会亏损）",
}

# Daily-monitor row names (assets/data/daily_trading_monitor.json) -> Chinese.
MONITOR_NAME_ZH = {
    "BTC Spot/Perp Benchmark": "BTC 现货/永续基准",
    "ETH Spot/Perp Benchmark": "ETH 现货/永续基准",
    "Big-24 Equal-Weight Benchmark": "Big-24 等权基准",
    "Wide-105 Equal-Weight Benchmark": "Wide-105 等权基准",
    "Product B · Top-8 Big-Cap Long-Only": "产品 B · 前 8 大市值纯多头",
    "Product B · Top-8 Beta-Hedged (Market-Neutral)": "产品 B · 前 8 Beta 对冲（市场中性）",
    "v2.0 · 4-Factor Static Equal-Weight": "v2.0 · 4 因子静态等权",
    "v2.0 · Inverse-Vol + Funding Squeeze Gate": "v2.0 · 逆波动率 + 资金费率挤压闸门",
    "v2.0 · Gated + 15% Target Volatility": "v2.0 · 闸门 + 15% 目标波动率",
    "Low-Price Range (AMP_lo, Wide-105)": "低价振幅（AMP_lo，Wide-105）",
    "High-Volume Reversal (REV_hi, Wide-105)": "高成交量反转（REV_hi，Wide-105）",
    "Taker Buy Ratio (OFI, Big-24)": "主动买入占比（OFI，Big-24）",
    "Large-Trade Taker Imbalance (OFI_big, Big-24)": "大单主动买卖失衡（OFI_big，Big-24）",
    "Open-Interest Change (dOI, Big-24)": "持仓量变化（dOI，Big-24）",
    "Cross-Sectional Momentum (MOM, Wide-105)": "横截面动量（MOM，Wide-105）",
    "Top-Trader Long/Short Ratio (TLS, Big-24)": "大户多空比（TLS，Big-24）",
    "Retail Long/Short Contrarian (GLS, Big-24)": "散户多空逆向（GLS，Big-24）",
    "Funding-Rate Contrarian Carry (FUND, Big-24)": "资金费率逆向套息（FUND，Big-24）",
    "Investment / Conservative (IWD - IWF)": "投资 / 保守（IWD - IWF）",
    "Low Risk / Min-Vol (USMV-SPY & EEMV-EEM)": "低风险 / 最小波动（USMV-SPY 与 EEMV-EEM）",
    "Momentum (MTUM - SPY)": "动量（MTUM - SPY）",
    "Value (VLUE-SPY & DEM-EEM)": "价值（VLUE-SPY 与 DEM-EEM）",
    "EM Multi-Factor (EMGF - EEM)": "新兴市场多因子（EMGF - EEM）",
    "Size / Small-Cap (IWM-SPY & DGS-EEM)": "规模 / 小盘（IWM-SPY 与 DGS-EEM）",
    "Quality (QUAL - SPY)": "质量（QUAL - SPY）",
    "Empirical Bayes Shrinkage Tilt (Defensive/Value)": "经验贝叶斯收缩倾斜（防御/价值）",
    "Static Equal-Weight 7-Factor Basket": "静态等权 7 因子组合",
    "S&P 500 Benchmark (SPY)": "标普 500 基准（SPY）",
    "MSCI Emerging Markets Benchmark (EEM)": "MSCI 新兴市场基准（EEM）",
    "EM 21-Country Equal-Weight Benchmark": "新兴市场 21 国等权基准",
}

# ISO 3166 alpha-3 codes used by the monitor's country rows, e.g. "KOR (EWY)" -> "韩国（EWY）".
COUNTRY_ZH = {
    "ARE": "阿联酋", "BRA": "巴西", "CHL": "智利", "CHN": "中国", "EGY": "埃及", "GRC": "希腊",
    "IDN": "印度尼西亚", "IND": "印度", "KOR": "韩国", "KWT": "科威特", "MEX": "墨西哥", "MYS": "马来西亚",
    "PER": "秘鲁", "PHL": "菲律宾", "POL": "波兰", "QAT": "卡塔尔", "SAU": "沙特阿拉伯", "THA": "泰国",
    "TUR": "土耳其", "TWN": "台湾", "ZAF": "南非",
}
