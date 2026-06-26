# SignalLoop 架构框架 × Anthropic 原则(面试版)

> 用法:先抛 §0 总纲(workflow 不是 agent),再用 §2 表格逐步讲,被追问时用 §3/§4 深挖,收尾用 §6 金句。
> 引用来源:[Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents) · [Effective Context Engineering for AI Agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) · [Writing Tools for Agents](https://www.anthropic.com/engineering/writing-tools-for-agents)

---

## 0. 总纲:我刻意做成 workflow,不是 autonomous agent ⭐ 先讲这个

Anthropic《Building Effective Agents》核心区分:
- **Workflow** = LLM 与工具走**预定义代码路径**,可预测、一致;
- **Agent** = LLM **自主决定**流程与工具用法,灵活但贵、慢、难审计。
- 第一原则:**从最简方案开始,只在必要时增复杂度——甚至可以不上 agent。**

**周频竞品情报是一个 well-defined task** → 我选确定性 workflow(可预测、可复现、单次半美分、每步可审计),而不是自主 agent。**"知道什么时候不该上 agent"本身就是对这条原则的实践。**

---

## 1. 框架全景(一行记住)

```
⏰定时 → 📥采集 → 🧹去重/质量门 → 📦结构化压缩进 prompt → 🤖DeepSeek抽取
   → ✅代码侧校验/合并 → 📊排序 → 📄带证据周报 → 🧑‍⚖️人工 gate → 🔁驳回回流评测
                         (📡 Langfuse 可观测 贯穿全程)
```

---

## 2. 每一步:作用 + 对应 Anthropic 原则 + 我的落地

| 步骤 | 作用 | 对应原则 | 我项目里怎么体现 |
|---|---|---|---|
| **⏰ 定时(cron/launchd)** | 固定节奏触发,不让模型决定何时跑 | **Workflow = 预定义代码路径**(Building Effective Agents) | cron/launchd,非模型自主调度;周频而非实时(降本 50–100×) |
| **📥 多源采集(GitHub/HN 官方 API)** | 把外部世界变成干净结构化输入 | **精心设计 ACI / 工具要 token 高效**(Building Effective Agents + Writing Tools) | 每个采集器是**窄而专一的工具**,只取时间窗内公开数据、返回统一 `Signal` schema |
| **🧹 去重 + 质量门** | **进模型前**砍掉噪声/重复/垃圾 | **Context Engineering 第一律:找最小的高信号 token 集**;context 是稀缺资源 | 62→57(剥引用垃圾/Show HN 误判);把模型的注意力预算只花在该看的信号上 |
| **📦 结构化压缩进 prompt** | 用 token 高效表示 + 隔离不可信文本 | **token 高效**;**right-altitude system prompt** | 信号以 JSON 数组 + `<signals>` 标签传入;**prompt injection 纵深防御**(数据≠指令) |
| **🤖 DeepSeek 单次抽取** | 一次受约束的 LLM 调用,不堆 agent | **Simplicity first**(能简则简) | 单次 JSON 调用 + "无证据不出结论";没上多 agent(还没到那复杂度) |
| **✅ 代码侧二次校验/合并** | 不信模型自判对错,确定性兜底 | **能确定性就别靠模型判断**(workflow over model-driven) | 证据白名单二次校验(剔幻觉引用)+ Jaccard 合并(22→19)+ 注入降权 |
| **📊 机会排序** | 可解释、可质疑的优先级 | **Transparency:显式暴露推理/打分** | `置信度 × 类型权重 × log(证据量)`,公式写在周报里 |
| **📄 带证据周报** | 把上万 token 浓缩成可决策摘要 | **Compaction / 浓缩摘要**(Context Engineering) | 57 信号→19 结论的 digest,每条挂可点击原文 |
| **🧑‍⚖️ 人工审批 gate** | 高风险动作必须人把关 | **Human oversight / 护栏**(Building Effective Agents) | Agent 只产**草稿**;**审批前对外动作 = 0** |
| **🔁 驳回回流评测** | 用真实失败驱动迭代 | **Evaluator-optimizer 模式 + eval 匹配任务** | 驳回样本→评测集→重跑 T1;eval 随真实使用变难 |
| **📡 Langfuse + history.jsonl** | 每步可审计、可复现 | **Transparency + 可复现契约** | 每次 LLM 调用的 token/延迟/成本入 trace;不可变快照 + 运行历史 |

---

## 3. Context Engineering 三大技术 → 我项目里的对应(被追问时讲)

Anthropic 给的三招:**compaction、structured note-taking(外部记忆)、multi-agent(干净上下文)**。我的映射:

- **最小高信号 token 集** → 去重 + 质量门(62→57)+ 结构化 JSON 信号:**让模型只读该读的**。
- **Compaction(浓缩)** → 周报本身就是 57→19 的浓缩摘要;输出是 distilled digest,不是原始转录。
- **外部记忆 / note-taking** → `runs/history.jsonl`(跨周记忆)+ 不可变周报快照 + 不断增长的 `eval_set.jsonl`。
- **Just-in-time context** → 只在运行时拉时间窗内公开数据、用 url/id 做引用,不预载全量。
- **Sub-agents 我没上**(诚实):单次调用 + 确定性后处理已达 100% 证据覆盖 / 0 幻觉 ——**按 simplicity 原则,多 agent 还不值得**;它在我的"目标架构"里、标注为未接入。

---

## 4. Harness / Agent 原则 → 我项目里的对应

- **Simplicity first** → workflow 而非 agent;单次 LLM 调用 + 确定性兜底。
- **Transparency** → 可解释打分 + 带证据周报 + Langfuse trace。
- **ACI / 好工具**(少而精、token 高效、文档清晰)→ 采集器窄、返回统一 schema、只读公开 API。
- **Human oversight** → 人工 gate,审批前 0 对外动作。
- **Eval 驱动**(评测匹配任务、从小处 scale)→ 18 条种子 sanity check → 回流硬样本逐步变难。

---

## 5. 两个"被原则验证"的真实发现(讲故事最打动人)

1. **"prompt 修不掉过度碎片化"** → 同一事实被拆成多条,跨运行重复率 12–38% 剧烈波动;加一步**确定性 Jaccard 合并**后高重叠对每次归零。
   → 印证 Anthropic:**能用确定性代码路径就别交给模型判断**(workflow > model-driven)。
2. **"审核者的知识可能比 Agent 现采的数据更旧"** → 一条 90% 置信的"SpaceX 收购 Cursor"真新闻,我(知识过时)差点当假新闻驳回,是证据链让我点开 SEC 8-K 核实没误杀。
   → 印证:**human-in-the-loop + evidence grounding 的真实价值——证据链不只给模型纠错,也给人纠错**。

---

## 6. 三句可背的面试金句

1. **"我刻意把它做成 workflow 不是 agent"** —— 按 Anthropic《Building Effective Agents》,周频情报是 well-defined task,确定性管道在可预测性、成本、可审计上都赢;**知道什么时候不上 agent,也是工程判断。**
2. **"整条线就是 context engineering"** —— 62 条噪声信号在进模型前压成 57 条高信号,模型的注意力预算只花在该看的东西上;输出再用代码二次校验,不让模型自己判对错。
3. **"证据链 + 人工 gate 不是为了好看"** —— 它真救过我一次:一条真新闻差点被我当假新闻误杀,是证据让我没驳错。**护栏既防模型出错,也防人出错。**

---

## 真实数字锚(背 3 个)

`57 信号 → 19 结论` · 证据覆盖 **100%** · 无效引用率 **0%** · 单次 **≈$0.005 / ~19s** · **98 项单测** · 两轮对抗式复查 **36 项(27+9)** 全修 · run `20260623_102219`
