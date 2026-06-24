# SignalLoop · 面试官 One-Pager

> 一页纸版本：打印或 PDF 导出。链接与数字更新于 **2026-06-23** · run `run_20260623_102219`。

---

## 一句话

**给 AI 应用 PM 的周频竞品情报台** — 自动采集公开信号 → 抽取机会（**强制原文证据**）→ 人工审批 → 评测迭代。不是聊天机器人，是 **有 gate 的决策草稿流水线**。

---

## 解决什么问题

| 痛点 | SignalLoop 怎么做 |
|---|---|
| 每周手动刷多源，3–5h | 一条命令 ~20s 出周报 |
| 洞察没有出处 | 每条结论 ≥1 可点击 URL |
| 模型胡说 | 100% 证据覆盖；引用二次校验；无证据不出结论 |
| Agent 乱发内容 | **审批前对外动作 = 0**（护栏写进指标卡） |

---

## 架构（30 秒版）

```mermaid
flowchart LR
    A[GitHub + HN API] --> B[去重 / 质量门]
    B --> C[DeepSeek 抽取]
    C --> D[机会排序周报]
    D --> E{人工 Approve/Reject}
    E -->|Reject| F[评测集回流]
    E -->|Approve| G[PRD / 实验草稿]
    C -.-> H[Langfuse trace]
    B -.-> I[history.jsonl]
```

**编排（规划/部分落地）**：OpenClaw 定时 + 子 Agent；当前 W1/W2 纵切为 **可运行 Python 管道** + cron/launchd 示例（`deploy/`）。

---

## 真实运行指标（Cursor · 7 天窗口）

| 指标 | 结果 |
|---|---|
| 原始信号 → 质量门后 | 62 → **57** |
| 来源 | GitHub Issues **4** · Hacker News **53** |
| 抽取结论 | **19**（合并前 22，主题去重 3） |
| 证据覆盖率 | **100%**（19/19） |
| 幻觉率（引用校验剔除） | **0%** |
| LLM 成本 / 耗时 | **≈$0.005** · **≈19s** |
| 单测 | **89** 项全过 |
| Langfuse | **`signalloop-weekly`** trace 已推送 |
| T1 分类评测（种子 sanity check） | **18 条 · 准确率 100%**（小样本基线,不作大样本结论） |

*Reddit：代码已实现，**作品集阶段主动不配置 key**（graceful skip + 合规 scoping 叙事）。*

---

## 演进史（体现 PM + 工程判断）

| 阶段 | 交付 |
|---|---|
| **W1** | 单产品（Cursor）闭环：采集 → 抽取 → 带证据周报 |
| **加固** | 对抗式复查 **27 项**修复（注入隔离、Langfuse v4 兼容、报告版本化快照） |
| **W2** | 可观测（Langfuse + history）、趋势、cron/launchd、主题 Jaccard 合并、评测 + `review.py` 驳回回流 |
| **Lab** | AIIntel：OpenClaw Standing Order 日频简报（与 SignalLoop 周频互补） |

---

## 设计原则（面试加分）

1. **证据 > 结论** — 机会榜排序含置信度与证据条数；单条信号自动降权  
2. **宁缺毋滥** — 无足够独立印证时不硬产结论  
3. **合规优先** — 官方 API；不爬登录墙；Reddit 接入做过 cost/benefit  
4. **可观测默认** — 本地 trace 必写；云端 Langfuse 可选  
5. **失败可讲** — [05-failure-retro.md](../05-failure-retro.md) 三案例（碎片化、报告覆盖、HN 歧义）

---

## 5 分钟深挖入口

| 材料 | 路径 |
|---|---|
| PRD | [01-PRD.md](../01-PRD.md) |
| 架构 | [02-architecture.md](../02-architecture.md) |
| 评测集 | [03-eval-set.md](../03-eval-set.md) |
| Demo 脚本 | [04-demo-script.md](../04-demo-script.md) |
| 失败复盘 | [05-failure-retro.md](../05-failure-retro.md) |
| 最新周报快照 | [cursor-weekly-2026-06-23-run_20260623_102219.md](../reports/cursor-weekly-2026-06-23-run_20260623_102219.md) |
| 实验方案示例 | [experiment-cursor-churn.md](../examples/experiment-cursor-churn.md) |
| Mock 高频追问 | [09-mock-interview-qa.md](09-mock-interview-qa.md) |
| 运行 | [RUN.md](../RUN.md) |

---

## 联系方式 / 仓库

「待填：GitHub 链接 · 邮箱 · 录屏 URL」

---

*SignalLoop — 真实问题 → Agent 执行 → 证据可追溯 → 人工审批 → 评测迭代*
