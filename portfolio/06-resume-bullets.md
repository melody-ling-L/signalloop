# 简历段落 · AI 应用 / Agent 产品 PM

> 用法：主项目占 4–5 行 bullet；辅线 1–2 行；数字均来自真实运行，面试时区分「已达」vs「目标」。

---

## SignalLoop（主项目）

**SignalLoop — AI 产品竞品与用户之声情报自动化** | Python · DeepSeek · Langfuse · cron/launchd  
*个人作品集 · 2026*

- 为 AI 应用 PM 构建**周频竞品情报管道**：GitHub Issues + Hacker News 公开信号自动采集 → DeepSeek 抽取痛点/竞品动作 → **带可点击原文证据**的 Markdown 周报；真实运行 **57 信号 → 19 结论**，证据覆盖率 **100%**，引用二次校验幻觉率 **0%**，单次 LLM 成本 **≈$0.005**、总耗时 **≈20s**
- 设计**宁缺毋滥**质量门与主题去重（Jaccard 合并重叠结论，22→19）；人工 Approve/Reject gate + 驳回样本经 `review.py` **硬回流评测集**；T1 分类种子集 **18 条 sanity check 100%**（明确不包装成大样本结论）
- 工程化：**89 项单测**（零网络/零密钥）；可观测双轨——本地 `runs/history.jsonl` + **Langfuse v4** 云端 trace（`signalloop-weekly`）；单源失败隔离、LLM 失败降级为原始信号周报
- 合规与 scoping：官方 API 优先、Prompt injection 纵深防御、**审批前零对外动作**；Reddit 源已实现但**主动跳过接入**（Responsible Builder Policy 留存成本 > 作品集收益——可主动讲取舍）

**可量化亮点（背 3 个）**：100% 证据覆盖 · 0 幻觉 · 89 测试 · 两轮对抗式复查 36 项加固（27+9）

---

## AIIntel（辅线 · Lab）

**AIIntel — Daily AI PM 情报简报（OpenClaw Lab）** | OpenClaw · Cron · Standing Order  
*与 SignalLoop 互补 · 2026*

- 搭建 **Standing Order + 持久 Session + Cron** 的日频情报架构：X List 只读扫描 → 专家源过滤 → 中国市场补充 → PM 弹药草稿（**DRAFT 待人工 3 分钟确认**，不外包判断）
- Markdown 为唯一可信原始记录；飞书推送摘要；确认后可选 Notion API 同步（不用浏览器自动化写 Notion）

*面试一句带过即可：「SignalLoop 是周频深度竞品闭环；AIIntel 是日频行业雷达，同一 PM 工作流的两条时间粒度。」*

---

## 可选：项目一句话（LinkedIn / 求职信）

> Built SignalLoop, a weekly AI product intelligence pipeline that turns 57 public signals into 19 evidence-backed insights in ~20s—with 100% citation coverage, human-in-the-loop approval, and Langfuse observability. Designed for AI PM workflows, not another agent demo.

---

## 面试主动讲的「取舍」故事（Reddit 跳过）

| 问法 | 答法要点 |
|---|---|
| 为什么没接 Reddit？ | 代码已就绪（OAuth + 单测），但 Reddit API **数据留存/删除合规**对作品集 ROI 不划算；HN + GitHub 已覆盖 Cursor 窗口；**主动 scoping** 比堆数据源更像 PM |
| 会不会显得功能不全？ | 架构图保留 Reddit 位，README 写清「已实现、配置即启用」；评测与管道不因缺源而崩——**graceful degradation** |
