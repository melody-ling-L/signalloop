# 架构 · SignalLoop

> **目标架构 vs 已落地(如实声明)**:本文是 SignalLoop 的**完整目标架构**。当前已实现并测试的是其**核心纵切**——单次 DeepSeek 抽取 + 确定性合并 + T1 评测 + 带证据周报,由 **Python 管道 + cron / launchd** 驱动(见 [`w1_slice/`](w1_slice/)、[RUN.md](RUN.md))。图中的 **OpenClaw 编排 / 浏览器采集 / 多子 Agent 评审** 是完整版设计选型、**尚未接入**。投递版只呈现"可运行纵切 + 清晰目标架构",不把规划当已交付。

## 1. 工作流总览

```mermaid
flowchart TD
    CRON["⏰ OpenClaw 定时任务<br/>每周一 08:00"] --> COLLECT

    subgraph COLLECT["采集层 (子 Agent · 官方 API 优先)"]
        GH["GitHub<br/>issues/releases"]
        HN["Hacker News API"]
        RD["Reddit API"]
        RSS["changelog / 定价页<br/>RSS + 快照"]
    end

    COLLECT --> NORM["归一化 → 原始信号表<br/>(source, url, text, ts)"]
    NORM --> DEDUP["去重 + 分类 + 聚类<br/>(embedding + 规则)"]
    DEDUP --> EXTRACT["DeepSeek 抽取<br/>痛点 / 功能请求 / 竞品动作<br/>★ 每条强制挂原文证据"]

    EXTRACT --> REVIEW
    subgraph REVIEW["多子 Agent 评审 (并行)"]
        U["👤 用户视角"]
        B["💰 商业视角"]
        T["🔧 技术视角"]
        R["⚠️ 风险视角"]
    end

    REVIEW --> RANK["机会排序<br/>影响 × 置信度 × 时效"]
    RANK --> REPORT["带证据周报 (Markdown)"]
    REPORT --> GATE{"🧑‍⚖️ 人工审批<br/>Approve / Reject"}
    GATE -->|Approve| PRD["PRD / 实验方案草稿"]
    GATE -->|Reject| EVAL[("驳回样本<br/>→ 评测集")]

    EXTRACT -.trace.-> LF[["📊 Langfuse<br/>调用/token/成本/耗时"]]
    REVIEW -.trace.-> LF
    RANK -.trace.-> LF
```

> ★ = 核心设计点:**无证据不出结论**。
> 虚线 = 可观测埋点。**审批之前没有任何对外动作。**

## 2. 组件职责

| 组件 | 用什么 | 职责 |
|---|---|---|
| 编排 / 定时 / 浏览器 | **OpenClaw** | `sessions_spawn` 起采集与评审子 Agent;定时;需登录时用浏览器 |
| 抽取 / 评审 / 排序 | **DeepSeek** | 痛点抽取、四视角评审、机会打分、草稿生成 |
| 存储 | SQLite / JSON「待定」 | 原始信号、去重后事件、结论、证据、审批记录 |
| 可观测 / 评测 | **Langfuse** | trace 每次 LLM 调用;承载评测跑分 |
| 审批 UI | Markdown + CLI / 轻网页「待定」 | 人工 Approve/Reject,Reject 写回评测集 |

## 3. 数据模型(核心表)

```jsonc
// signal — 一条原始公开信号
{
  "id": "sig_001",
  "source": "hackernews",          // github | hackernews | reddit | rss
  "url": "https://...",            // 原文链接(证据)
  "product": "perplexity",         // 命中的 watchlist 对象
  "text": "...",                   // 原文摘录
  "collected_at": "2026-06-22T08:01:00Z"
}

// insight — 一条抽取出的结论
{
  "id": "ins_007",
  "type": "pain_point",            // pain_point | feature_request | competitor_move | pricing | positive
  "summary": "用户反复抱怨 X 在长文档下变慢",
  "evidence": ["sig_001", "sig_014", "sig_031"],  // ★ 必须非空
  "confidence": 0.82,
  "reviews": { "user": "...", "business": "...", "tech": "...", "risk": "..." },
  "score": 7.4,                    // 影响 × 置信度 × 时效
  "status": "pending"              // pending | approved | rejected
}
```

## 4. 单次运行时序

```mermaid
sequenceDiagram
    participant Cron as OpenClaw 定时
    participant Orc as 编排 Agent
    participant Col as 采集子 Agent(×N)
    participant DS as DeepSeek
    participant Rev as 评审子 Agent(×4)
    participant Human as PM

    Cron->>Orc: 触发本周运行
    Orc->>Col: spawn 各源采集
    Col-->>Orc: 原始信号
    Orc->>Orc: 去重 / 分类 / 聚类
    Orc->>DS: 抽取痛点(要求挂证据)
    DS-->>Orc: insights + evidence
    Orc->>Rev: spawn 四视角评审(并行)
    Rev-->>Orc: 各视角意见 + 置信度
    Orc->>Orc: 排序 → 生成周报
    Orc->>Human: 提交周报(等待审批)
    Human-->>Orc: Approve / Reject
    Note over Human,Orc: Reject → 写入评测集<br/>Approve → 生成 PRD 草稿
```

## 5. Agent 名册

| Agent | 输入 | 输出 | 关键 prompt 意图 |
|---|---|---|---|
| 编排 | watchlist + 配置 | 调度结果 | 起子 Agent、聚合、容错降级 |
| 采集 ×N | 单个数据源 | 原始信号 | 只取公开数据,带 url 与时间戳 |
| 抽取 | 去重后事件 | insights | **无证据则输出"证据不足",禁止编造** |
| 评审·用户 | insight | 意见+置信 | 是否真实痛点?影响多少用户? |
| 评审·商业 | insight | 意见+置信 | 与商业目标/付费意愿的关系 |
| 评审·技术 | insight | 意见+置信 | 实现成本与可行性 |
| 评审·风险 | insight | 意见+置信 | 合规/误判/反例 |

## 6. 可观测与评测挂钩

- 每个 LLM 调用打 Langfuse trace:`run_id / agent / 模型 / token / 耗时 / 成本`。
- 评测时按 `run_id` 回放,对照 [评测集](03-eval-set.md) 计算证据覆盖率、分类准确率、幻觉率。
- 护栏:任何"对外动作"类工具调用在审批前被拦截并计数(目标恒为 0)。
