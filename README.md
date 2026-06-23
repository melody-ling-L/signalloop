# SignalLoop · AI 应用 / Agent 产品情报台

> 真实问题 → Agent 自动执行 → 证据可追溯 → 人工审批 → 评测指标 → 按反馈迭代

一份给 **AI 应用 / Agent 产品 PM** 岗位准备的作品集项目。技术栈:OpenClaw(浏览器 + 定时 + 子 Agent)+ DeepSeek(抽取与评审)+ Langfuse(可观测/评测)。

## 它解决什么

AI 产品 PM 每周要手动刷 HN / Reddit / 各家 changelog / 定价页,才能搞清楚:**竞品改了什么、用户在抱怨什么、机会在哪。** SignalLoop 把这件事自动化成一个**每周带原文证据的情报周报**,人工审批后可一键生成 PRD 草稿或实验方案。

## 5 份面试材料(本目录)

| # | 文件 | 作用 |
|---|---|---|
| 1 | [01-PRD.md](01-PRD.md) | 一页 PRD:问题、用户、JTBD、范围、指标、风险 |
| 2 | [02-architecture.md](02-architecture.md) | 工作流架构图 + 组件 + 数据模型 + Agent 编排 |
| 3 | [03-eval-set.md](03-eval-set.md) | 100 条评测集:任务定义、标注规范、指标、结果表 |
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

- 🟢 [w1_slice/](w1_slice/) — 可运行管道;跑法见 [RUN.md](RUN.md)。单测 **89 项**([test_w1](w1_slice/tests/test_w1.py) 39 + [test_w2](w1_slice/tests/test_w2.py) 24 + [test_eval](w1_slice/tests/test_eval.py) 26)
- 📄 [reports/cursor-weekly-2026-06-23-run_20260623_102219.md](reports/cursor-weekly-2026-06-23-run_20260623_102219.md) — 不可变真实周报快照(57 信号 → 19 结论,100% 证据覆盖,无效引用率 0%,单次 $0.00506);[日期版](reports/cursor-weekly-2026-06-23.md)为 latest。与打包材料(06/07/08/09)同 run,数字一致
- 🧪 [examples/experiment-cursor-churn.md](examples/experiment-cursor-churn.md) — 历史 worked example(`run_092022`),从候选结论 `ins_013` 生成并明确标注版本;不与头条 run 混算
- 🔁 [05-failure-retro.md](05-failure-retro.md) §2 — 取自真实运行的三个失败案例 + 过度碎片化修复的多轮 before/after 数据
- 📈 [reports/trend.md](reports/trend.md) + `runs/history.jsonl` —(W2)运行历史与跨周趋势
- ⏰ [deploy/](deploy/) — 已校验的 cron 示例与 macOS launchd 周调度配置
- 🧪 [reports/eval-results.md](reports/eval-results.md) + [eval/eval_set.jsonl](eval/eval_set.jsonl) — T1 分类评测(种子 18 条真实信号,准确率 100%,含 3 条 Show HN 困难样本验证修复)
- 🔁 [w1_slice/review.py](w1_slice/review.py) + `eval/candidates.jsonl` — 人工驳回 → 硬样本回流评测集的闭环(已用真实报告验证,6 条候选)

**演进**:W1 = 单源闭环 → 加固(对抗式复查 27 项全修)→ W2 = 多源(+Reddit)、分页、可观测、趋势、调度 → 评测驱动(T1 分类评测 + 人工驳回回流)。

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
