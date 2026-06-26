# SignalLoop · AI 产品情报台 (AI Product Intelligence Pipeline)

**An evidence-grounded weekly competitive-intelligence pipeline for AI product managers — every insight is traceable to a cited source, human-approved before any action, and continuously eval-checked.**

SignalLoop 把"每周手动刷 HN / GitHub / changelog 找竞品动向和用户痛点"自动化成一条可复现管道:
**真实问题 → 自动采集(官方 API)→ 去重 / 质量门 → DeepSeek 抽取(带可点击原文证据)→ 人工审批 → 评测指标 → 按反馈迭代**。

> 给 **AI 应用 / Agent 产品 PM** 岗位准备的作品集项目。
> 技术栈:Python(`requests`,零爬虫、只用官方 API)· DeepSeek(OpenAI 兼容,抽取 + 分类)· Langfuse(可选云端追踪)· cron / launchd(定时调度)。

## Status & findings(状态与发现)

**最近一次真实运行 [`run_20260623_102219`](reports/cursor-weekly-2026-06-23-run_20260623_102219.md)**:
57 信号 → 19 结论 · 证据覆盖 **100%** · 无效引用率 **0%** · 单次 **≈$0.005 / ~19s** · 单测 **98 项全过** · 两轮对抗式复查共修 **36 项**(27 + 9)。

诚实的、值得讲的发现(badcases 与 limitations 与结论一起公开):

- **光靠 prompt 修不掉 LLM 的"主题过度碎片化"** —— 同一事实被按 type 拆成多条,跨运行重复率在 **12%–38%** 间剧烈波动且不可控;必须加一步**确定性的证据 Jaccard 合并**(合并后高重叠对每次稳定归零)。Prompt 是必要不充分。
- **人工审核者的知识可能比 Agent 现采的数据更旧** —— 一条 90% 置信的"SpaceX 收购 Cursor"洞察差点被(基于过时认知的)审核者当假新闻驳回,而它是真的;**证据链不只给模型纠错,也给人纠错**。
- **T1 分类评测 100% 是 18 条清晰种子集上的 sanity check,不是 headline** —— 真正难度靠"人工驳回 → 硬样本回流评测集"持续注入(`review.py`)。
- **合规优先于源数量** —— 读完 Reddit 的 Responsible Builder Policy(数据留存义务)后**主动跳过 Reddit**;管道用 graceful degradation 设计,缺源不崩。

## Current status(当前状态)

**已落地并测试:**
- [x] W1 单源闭环:GitHub Issues + Hacker News → DeepSeek 抽取 → 带证据周报
- [x] 加固:两轮对抗式复查 **36 项(27+9)全修**(prompt injection、响应防御、限流退避、降级等)
- [x] W2 多源 + GitHub 分页 + 去重 + 主题去重(确定性 Jaccard 合并)
- [x] 可观测双轨:本地 `runs/history.jsonl` + **Langfuse v4 云端 trace(已实跑)**
- [x] 趋势报告 + cron / launchd 定时调度配置(`deploy/`)
- [x] 评测驱动:T1 分类评测(18 条种子)+ **人工驳回 → 硬样本回流闭环(已验证)**
- [x] **信号 → 决策闭环**:`generate.py` 从已采纳洞察一键生成 PRD/实验草稿(LLM 产判断、**证据链接由代码插入,零幻觉引用**)
- [x] **98 项单测**(零网络 / 零密钥)
- [x] 投递材料:PRD / 架构 / 评测集 / demo 脚本 / 失败复盘 + 简历 bullet / one-pager / mock Q&A

**尚未做(如实列出):**
- [ ] 评测集从 18 条种子扩到 ~100(靠每周回流持续累积,不一次性手填)
- [ ] T2 痛点抽取 / T3 证据真实性评测(目前只实现 T1 分类)
- [ ] 语义级去重(当前为证据重叠级,抓不住"不同证据、同语义"的近重复)
- [ ] 完整版编排(OpenClaw 子 Agent + 浏览器采集 + 多视角评审)—— 当前为 Python + cron 纵切
- [ ] Reddit 真实运行(代码就绪;因 Responsible Builder Policy 留存义务主动跳过)
- [ ] 3 分钟 demo 录制 + 5 人试用反馈

## 设计护栏(methodology)

- **无证据不出结论**;每条结论挂可点击原文,引用经二次校验(无效引用率纳入指标)。
- **人在环中**:审批前对外动作 = **0**(只读公开 API、只生成草稿)。
- **可复现**:不可变周报快照(`-run_id` 命名)、合并前/后指标在同一次运行内部计算、运行历史落 `runs/history.jsonl`。
- **健壮**:单源 / 单条失败隔离;抽取失败降级为"仅原始信号周报"(采集成功就一定有产出)。
- **prompt injection 纵深防御**:不可信文本以 `<signals>` 数据隔离 + 去指令化 + 输出侧降权,人工审核为最终防线。

## 仓库结构

```text
SignalLoop/
├── w1_slice/            # 管道代码 + 98 项单测
│   ├── collectors/      # github · hackernews · reddit(可选)
│   ├── pipeline.py extract.py report.py process.py
│   ├── eval.py review.py generate.py observability.py trend.py
│   └── tests/
├── reports/             # 不可变周报快照 + eval-results + trend(作品集证据)
├── eval/                # 评测种子集 + 驳回回流候选
├── portfolio/           # 06–09 投递 / 面试材料
├── examples/            # 实验方案 worked example
├── deploy/              # cron + launchd 定时配置
├── 01–05*.md            # PRD / 架构 / 评测集 / demo / 失败复盘
└── RUN.md  requirements.txt
```

## 它解决什么

AI 产品 PM 每周要手动刷 HN / Reddit / 各家 changelog / 定价页,才能搞清楚:**竞品改了什么、用户在抱怨什么、机会在哪。** SignalLoop 把这件事自动化成一个**每周带原文证据的情报周报**,人工审批后可一键生成 PRD 草稿或实验方案。

## 5 份面试材料(本目录)

| # | 文件 | 作用 |
|---|---|---|
| 1 | [01-PRD.md](01-PRD.md) | 一页 PRD:问题、用户、JTBD、范围、指标、风险 |
| 2 | [02-architecture.md](02-architecture.md) | 工作流架构图 + 组件 + 数据模型 + Agent 编排 |
| 3 | [03-eval-set.md](03-eval-set.md) | 评测闭环:种子集、回流候选、指标口径、结果表 |
| 4 | [04-demo-script.md](04-demo-script.md) | 3 分钟真实运行演示脚本(逐镜头) |
| 5 | [05-failure-retro.md](05-failure-retro.md) | 失败案例 + 迭代复盘(含一个填好的范例) |

## 打包材料(投递 / 面试)

| # | 文件 | 作用 |
|---|---|---|
| 6 | [portfolio/06-resume-bullets.md](portfolio/06-resume-bullets.md) | 简历 bullet · SignalLoop 主 + AIIntel 辅 |
| 7 | [portfolio/07-demo-narrative-3min.md](portfolio/07-demo-narrative-3min.md) | 3 分钟 demo 讲述线(含真实数字) |
| 8 | [portfolio/08-interview-one-pager.md](portfolio/08-interview-one-pager.md) | 面试官 one-pager |
| 9 | [portfolio/09-mock-interview-qa.md](portfolio/09-mock-interview-qa.md) | 5 个高频追问:30 秒口播 + 数字锚点 + 深挖 |

## 真实运行产出(作品集的"证据"部分)

已跑通真实数据,以下是可直接展示的产出:

- 🟢 [w1_slice/](w1_slice/) — 可运行管道;跑法见 [RUN.md](RUN.md)。单测 **98 项**([test_w1](w1_slice/tests/test_w1.py) 39 + [test_w2](w1_slice/tests/test_w2.py) 24 + [test_eval](w1_slice/tests/test_eval.py) 35)
- 📄 [reports/cursor-weekly-2026-06-23-run_20260623_102219.md](reports/cursor-weekly-2026-06-23-run_20260623_102219.md) — 不可变真实周报快照(57 信号 → 19 结论,100% 证据覆盖,无效引用率 0%,单次 $0.00506);[日期版](reports/cursor-weekly-2026-06-23.md)为 latest。与打包材料(06/07/08/09)同 run,数字一致
- 🧪 [examples/experiment-cursor-churn.md](examples/experiment-cursor-churn.md) — 历史 worked example(`run_092022`),从候选结论 `ins_013` 生成并明确标注版本;不与头条 run 混算
- 🔁 [05-failure-retro.md](05-failure-retro.md) §2 — 取自真实运行的三个失败案例 + 过度碎片化修复的多轮 before/after 数据
- 📈 [reports/trend.md](reports/trend.md) + `runs/history.jsonl` —(W2)运行历史与跨周趋势
- ⏰ [deploy/](deploy/) — 已校验的 cron 示例与 macOS launchd 周调度配置
- 🧪 [reports/eval-results.md](reports/eval-results.md) + [eval/eval_set.jsonl](eval/eval_set.jsonl) — T1 分类评测(种子 18 条真实信号,**sanity check 准确率 100%**;含 3 条 Show HN 困难样本验证修复,不包装成大样本结论)
- 🔁 [w1_slice/review.py](w1_slice/review.py) + `eval/candidates.jsonl` — 人工驳回 → 硬样本回流评测集的闭环(已用真实报告验证,6 条候选)
- 🧩 [w1_slice/generate.py](w1_slice/generate.py) + [examples/generated/](examples/generated/) — 从已采纳洞察自动生成 PRD/实验草稿(**证据由代码插入,零幻觉引用**);已用 `run_102219` 的 #1 流失洞察真实生成

**演进**:W1 = 单源闭环 → 加固(对抗式复查 **36 项**全修)→ W2 = 多源(+Reddit)、分页、可观测、趋势、调度 → 评测驱动(T1 分类 + 驳回回流)→ **信号→决策(`generate.py` 自动起草 PRD/实验)**。

## 填空约定

- `「待填」` = 跑通后用真实数据替换
- `「目标」` = 设定的目标值,不是已达成的结果(面试时务必区分,别把目标说成成绩)

## 监控对象(可配置 watchlist)

示例:ChatGPT / Claude apps、Perplexity、Cursor、Manus、v0、NotebookLM、Replit Agent、Dia。
> 面试时挑 **3 个**深做即可,贪多反而讲不深。

## 数据源策略(合规优先)

| 优先级 | 来源 | 取数方式 |
|---|---|---|
| P0 | GitHub issues / releases / changelog | 官方 API |
| P0 | Hacker News | 官方 Firebase API |
| P0 | Reddit(产品相关 sub) | 官方 API(遵守频控) |
| P1 | 官方 changelog / 博客 / 定价页 | RSS + 定时快照 |
| P1 | Product Hunt | 官方 API |
| P2 | App Store / Play 评论 | 谨慎,受 ToS 限制,作为补充 |

> 原则:**能用官方 API 就不爬**。稳定、可复现、面试里好讲合规边界。
