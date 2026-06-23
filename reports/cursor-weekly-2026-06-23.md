# 📡 SignalLoop 周报 · Cursor

> 窗口:2026-06-16 → 2026-06-23  ·  运行 `run_20260623_102219`  ·  生成于 2026-06-23 10:22 UTC

## 指标卡

| 指标 | 数值 |
|---|---|
| 原始信号(去重+质量门后) | 57 |
| 来源分布 | github_issue=4, hackernews=53 |
| 抽取结论 | 19 |
| 证据覆盖率 | 100%（19/19 条挂到有效证据) |
| 🛡 证据可信度 | LLM 引用 31 条,二次校验剔除幻觉 0 条(幻觉率 0%) |
| 🧹 主题去重 | 合并前 22 → 合并后 19(合并 3 条;高重叠对 3→0;主题重复率 13.6%→0%) |
| LLM 成本(估算) | $0.00506(in 11291 / out 1831 tok, deepseek-chat) |
| 成本外推 | 单次≈$0.00506 → 按日跑月度≈$0.1518 |
| LLM 耗时 | 15.13s |
| 总耗时 | 19.37s（采集 4.22s, 去重 0.0s, 抽取 15.15s) |
| 🔒 未经批准的对外动作 | **0**(本管道只读取公开数据、只生成草稿) |
| ⚠️ 输入可信度 | 结论由不可信公开文本驱动,已做注入隔离,仍需人工审核 |

## 本周机会榜（按 类型权重 × 置信度 × 证据量 排序)

> <details><summary>机会分怎么算?(点开)</summary>
>
> `机会分 = 置信度 × 类型权重 × (1 + log₁₀ 有效证据数)`;类型权重:痛点 1.0 · 功能请求 0.9 · 竞品动作 0.7 · 定价 0.6 · 正面 0.3。证据越多加成越高但取对数,避免被刷量。</details>

### 1. 🏁 竞品动作 · Claude Code和Codex成为Cursor的主要竞争对手，用户从Cursor迁移到这些工具

- **机会分**:`0.951` = 置信度 0.80 × 类型权重 0.7 × 证据加成 1.70
- **置信度**:████████░░ 80%
- **证据**:[HN·sig_59993d88](https://news.ycombinator.com/item?id=48568188) · [HN·sig_daa2d02b](https://news.ycombinator.com/item?id=48558285) · [HN·sig_bcaa3fa6](https://news.ycombinator.com/item?id=48558036) · [HN·sig_c34c9773](https://news.ycombinator.com/item?id=48558367) · [HN·sig_30c0e228](https://news.ycombinator.com/item?id=48554711)
- **依据**:多条HN评论明确表示从Cursor转向Claude Code或Codex，原因包括性能、成本、体验等
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_013`
  - [ ] 驳回(→ 回流评测集) `ins_013`

### 2. 😖 痛点 · Cursor作为编辑器体验不佳，默认打开代理窗口而非编辑界面，弹出提示烦人

- **机会分**:`0.781` = 置信度 0.60 × 类型权重 1.0 × 证据加成 1.30
- **置信度**:██████░░░░ 60%
- **证据**:[HN·sig_56e60c8a](https://news.ycombinator.com/item?id=48564578) · [HN·sig_bcaa3fa6](https://news.ycombinator.com/item?id=48558036)
- **依据**:两条HN评论均抱怨Cursor的编辑器模式体验差，一条说默认只开代理窗口，另一条说弹出提示烦人
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_007`
  - [ ] 驳回(→ 回流评测集) `ins_007`

### 3. 🏁 竞品动作 · SpaceX宣布收购Cursor，引发市场关注和用户担忧

- **机会分**:`0.724` = 置信度 0.70 × 类型权重 0.7 × 证据加成 1.48
- **置信度**:███████░░░ 70%
- **证据**:[HN·sig_157eb151](https://www.forbes.com/sites/tylerroush/2026/06/18/spacex-stock-plunge-wipes-out-600-billion-after-cursor-deal-spooks-investors/) · [HN·sig_9b8764a6](https://news.ycombinator.com/item?id=48571728) · [HN·sig_338debd6](https://news.ycombinator.com/item?id=48564945)
- **依据**:多条HN信号提及SpaceX收购Cursor，包括独立新闻和用户评论，用户表示可能因此迁移到其他编辑器
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_012`
  - [ ] 驳回(→ 回流评测集) `ins_012`

### 4. 🏁 竞品动作 · Zed编辑器通过ACP协议支持Claude Code等CLI工具，成为Cursor的轻量替代

- **机会分**:`0.62` = 置信度 0.60 × 类型权重 0.7 × 证据加成 1.48
- **置信度**:██████░░░░ 60%
- **证据**:[HN·sig_570c272e](https://news.ycombinator.com/item?id=48560515) · [HN·sig_a7d2542d](https://news.ycombinator.com/item?id=48560353) · [HN·sig_daa2d02b](https://news.ycombinator.com/item?id=48558285)
- **依据**:多条HN评论推荐Zed作为Cursor替代，强调其快速、低资源占用及ACP集成
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_014`
  - [ ] 驳回(→ 回流评测集) `ins_014`

### 5. 😖 痛点 · 插件删除后仍显示在列表中，删除功能存在服务端bug

- **机会分**:`0.3` = 置信度 0.30 × 类型权重 1.0 × 证据加成 1.00
- **置信度**:███░░░░░░░ 30%
- **证据**:[GH·sig_927d2d30](https://github.com/cursor/community-plugins/issues/413)
- **依据**:单条GitHub issue报告删除插件后仍可见，且已排除缓存问题，但仅此一条信号
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_001`
  - [ ] 驳回(→ 回流评测集) `ins_001`

### 6. 😖 痛点 · 缺少插件安装/禁用/卸载生命周期文档，导致用户误判插件状态

- **机会分**:`0.3` = 置信度 0.30 × 类型权重 1.0 × 证据加成 1.00
- **置信度**:███░░░░░░░ 30%
- **证据**:[GH·sig_587d083f](https://github.com/cursor/plugins/issues/136)
- **依据**:单条GitHub issue请求补充文档，描述了用户常见误解\(已合并同主题结论 ins_008;含💡 功能请求视角\)
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_002`
  - [ ] 驳回(→ 回流评测集) `ins_002`

### 7. 😖 痛点 · 在Electron和pnpm环境下无法启用文件系统沙箱，因路径发现机制失效

- **机会分**:`0.3` = 置信度 0.30 × 类型权重 1.0 × 证据加成 1.00
- **置信度**:███░░░░░░░ 30%
- **证据**:[GH·sig_0802391a](https://github.com/cursor/cookbook/issues/42)
- **依据**:单条GitHub issue详细描述了根因和复现步骤\(已合并同主题结论 ins_009;含💡 功能请求视角\)
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_003`
  - [ ] 驳回(→ 回流评测集) `ins_003`

### 8. 😖 痛点 · 新UI体验差，应用慢、内存占用高、不可预测的卡顿

- **机会分**:`0.3` = 置信度 0.30 × 类型权重 1.0 × 证据加成 1.00
- **置信度**:███░░░░░░░ 30%
- **证据**:[HN·sig_bfa33fff](https://news.ycombinator.com/item?id=48629466)
- **依据**:单条HN评论抱怨Cursor新UI及性能问题，但与其他工具对比提及
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_004`
  - [ ] 驳回(→ 回流评测集) `ins_004`

### 9. 😖 痛点 · 使用Cursor时内部代码会发送给多个AI公司，存在数据安全风险

- **机会分**:`0.3` = 置信度 0.30 × 类型权重 1.0 × 证据加成 1.00
- **置信度**:███░░░░░░░ 30%
- **证据**:[HN·sig_e28d5cce](https://news.ycombinator.com/item?id=48567218)
- **依据**:单条HN评论指出私有代码经Cursor发送给所选模型的公司
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_005`
  - [ ] 驳回(→ 回流评测集) `ins_005`

### 10. 😖 痛点 · Cursor成本高昂，尤其使用前沿模型时每月花费$500-$1000，且对子模型收取路由溢价

- **机会分**:`0.3` = 置信度 0.30 × 类型权重 1.0 × 证据加成 1.00
- **置信度**:███░░░░░░░ 30%
- **证据**:[HN·sig_30c0e228](https://news.ycombinator.com/item?id=48554711)
- **依据**:单条HN评论详细描述了成本问题，并对比Claude Code更便宜\(已合并同主题结论 ins_016;含💰 定价视角\)
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_006`
  - [ ] 驳回(→ 回流评测集) `ins_006`

### 11. 💡 功能请求 · 希望Cursor提供统一的跨工具使用量追踪功能

- **机会分**:`0.27` = 置信度 0.30 × 类型权重 0.9 × 证据加成 1.00
- **置信度**:███░░░░░░░ 30%
- **证据**:[HN·sig_71b72c86](https://news.ycombinator.com/item?id=48609047)
- **依据**:单条HN评论提到用户自建工具追踪Cursor等工具的使用量，暗示需求
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_010`
  - [ ] 驳回(→ 回流评测集) `ins_010`

### 12. 💡 功能请求 · 希望Cursor支持持久化记忆功能，基于真实基准

- **机会分**:`0.27` = 置信度 0.30 × 类型权重 0.9 × 证据加成 1.00
- **置信度**:███░░░░░░░ 30%
- **证据**:[HN·sig_954dab99](https://news.ycombinator.com/item?id=48621590)
- **依据**:单条HN评论提及持久化记忆需求，但未明确是Cursor独有
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_011`
  - [ ] 驳回(→ 回流评测集) `ins_011`

### 13. 🏁 竞品动作 · Pi工具因其扩展性模型受到关注，用户从Codex/Cursor转向Pi

- **机会分**:`0.21` = 置信度 0.30 × 类型权重 0.7 × 证据加成 1.00
- **置信度**:███░░░░░░░ 30%
- **证据**:[HN·sig_cb660fc6](https://news.ycombinator.com/item?id=48571422)
- **依据**:单条HN评论提到因Pi的扩展性而开源ctx，并提及SpaceX收购Cursor
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_015`
  - [ ] 驳回(→ 回流评测集) `ins_015`

### 14. 👍 正面 · Cursor的Composer 2.5模型便宜、快速且高效，Cloud Agents设置维护简单，Bugbot代码审查和Security Agent效果好且便宜

- **机会分**:`0.09` = 置信度 0.30 × 类型权重 0.3 × 证据加成 1.00
- **置信度**:███░░░░░░░ 30%
- **证据**:[HN·sig_eaf63430](https://news.ycombinator.com/item?id=48567240)
- **依据**:单条HN评论详细列举了Cursor的多项优点
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_017`
  - [ ] 驳回(→ 回流评测集) `ins_017`

### 15. 👍 正面 · Cursor的Plan Mode可靠，支持灵活切换模型，权限管理和子代理循环出色

- **机会分**:`0.09` = 置信度 0.30 × 类型权重 0.3 × 证据加成 1.00
- **置信度**:███░░░░░░░ 30%
- **证据**:[HN·sig_e76ae213](https://news.ycombinator.com/item?id=48559714)
- **依据**:单条HN评论称赞Cursor的Plan Mode和代理管理
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_018`
  - [ ] 驳回(→ 回流评测集) `ins_018`

### 16. 👍 正面 · Cursor的Debug功能强大，可实时调试真实设备日志

- **机会分**:`0.09` = 置信度 0.30 × 类型权重 0.3 × 证据加成 1.00
- **置信度**:███░░░░░░░ 30%
- **证据**:[HN·sig_584c5c41](https://news.ycombinator.com/item?id=48559265)
- **依据**:单条HN评论称赞Cursor的调试工具
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_019`
  - [ ] 驳回(→ 回流评测集) `ins_019`

### 17. 👍 正面 · Cursor的Tab自动补全仍是最好用的AI补全

- **机会分**:`0.09` = 置信度 0.30 × 类型权重 0.3 × 证据加成 1.00
- **置信度**:███░░░░░░░ 30%
- **证据**:[HN·sig_338debd6](https://news.ycombinator.com/item?id=48564945)
- **依据**:单条HN评论称赞Tab补全功能
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_020`
  - [ ] 驳回(→ 回流评测集) `ins_020`

### 18. 👍 正面 · Cursor CLI客户端可用，且Composer 2.5模型性价比高

- **机会分**:`0.09` = 置信度 0.30 × 类型权重 0.3 × 证据加成 1.00
- **置信度**:███░░░░░░░ 30%
- **证据**:[HN·sig_d0090e8c](https://news.ycombinator.com/item?id=48559347)
- **依据**:单条HN评论提到使用Cursor CLI和Composer 2.5
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_021`
  - [ ] 驳回(→ 回流评测集) `ins_021`

### 19. 👍 正面 · Cursor通过ACP协议可在JetBrains IDE中使用，满足偏好传统IDE的用户

- **机会分**:`0.09` = 置信度 0.30 × 类型权重 0.3 × 证据加成 1.00
- **置信度**:███░░░░░░░ 30%
- **证据**:[HN·sig_18300bbe](https://news.ycombinator.com/item?id=48561142)
- **依据**:单条HN评论提到公司通过ACP在JetBrains中使用Cursor
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_022`
  - [ ] 驳回(→ 回流评测集) `ins_022`

---
## 附录:原始信号清单

| id | 来源 | 热度 | 日期 | 摘要 |
|---|---|---|---|---|
| `sig_927d2d30` | github_issue | 2 | 2026-06-23 | [Delete shows "Plugin deleted." toast but the plugin stays live](https://github.com/cursor/community-plugins/issues/413) |
| `sig_36c626ad` | hackernews | 0 | 2026-06-23 | [\[HN评论\] SpaceX + Twitter + XAi + Cursor is the perfect combo to collect government contr](https://news.ycombinator.com/item?id=48639876) |
| `sig_7b34fa8d` | github_issue | 0 | 2026-06-23 | [Selvedge is a compatible Agent Trace v0.1.0 producer \(export + import\)](https://github.com/cursor/agent-trace/issues/32) |
| `sig_587d083f` | github_issue | 0 | 2026-06-22 | [Docs: plugin install vs disable vs uninstall lifecycle and enabled-state ground truth](https://github.com/cursor/plugins/issues/136) |
| `sig_03add417` | hackernews | 0 | 2026-06-22 | [\[HN评论\] on paper, i write all the major and important parts, words, functions, system, a](https://news.ycombinator.com/item?id=48634497) |
| `sig_0802391a` | github_issue | 0 | 2026-06-22 | [Allow overriding \`cursorsandbox\` helper path or expose \`sandboxBinaryPath\` configuration f](https://github.com/cursor/cookbook/issues/42) |
| `sig_bfa33fff` | hackernews | 0 | 2026-06-22 | [\[HN评论\] Claude code \(desktop\) and Codex \(desktop\) are both absolutely dogshit pieces of ](https://news.ycombinator.com/item?id=48629466) |
| `sig_715fbb4a` | hackernews | 0 | 2026-06-22 | [\[HN评论\] You pay $200/month to Anthropic, $200/month to OpenAI, $200/month to Cursor, $20](https://news.ycombinator.com/item?id=48625597) |
| `sig_954dab99` | hackernews | 0 | 2026-06-21 | [\[HN评论\] #1 Persistent memory for AI coding agents based on real-world benchmarks.Persist](https://news.ycombinator.com/item?id=48621590) |
| `sig_c9a3dafb` | hackernews | 0 | 2026-06-21 | [\[HN评论\] What I'm hearing is "thoroughly reviewing AI generated code would defeat the pur](https://news.ycombinator.com/item?id=48621170) |
| `sig_6ab5be07` | hackernews | 0 | 2026-06-21 | [\[HN评论\] This resonates a lot with me. I often use AI for the plan and let it propose mul](https://news.ycombinator.com/item?id=48616606) |
| `sig_bec6439f` | hackernews | 0 | 2026-06-21 | [\[HN评论\] Sure.https://www.theregister.com/software/2026/02/13/anthropics-a...https://pivo](https://news.ycombinator.com/item?id=48615386) |
| `sig_c9e6ace2` | hackernews | 0 | 2026-06-20 | [\[HN评论\] It's named throughout our main website, the RL is on Kimi K2.6, benchmarks are v](https://news.ycombinator.com/item?id=48613275) |
| `sig_38f9c1d5` | hackernews | 0 | 2026-06-20 | [\[HN评论\] Relevant: https://news.ycombinator.com/item?id=48016224 what's the differnce bet](https://news.ycombinator.com/item?id=48612952) |
| `sig_71b72c86` | hackernews | 0 | 2026-06-20 | [\[HN评论\] I use multiple AI tools for work and also my side projects, and the annoying par](https://news.ycombinator.com/item?id=48609047) |
| `sig_157eb151` | hackernews | 7 | 2026-06-20 | [SpaceX Loses $600B After Announcing Acquisition of Cursor AI Coding Agent](https://www.forbes.com/sites/tylerroush/2026/06/18/spacex-stock-plunge-wipes-out-600-billion-after-cursor-deal-spooks-investors/) |
| `sig_9fae16d1` | hackernews | 0 | 2026-06-20 | [\[HN评论\] Atheon is a new open source project I've been working on. It’s a community drive](https://news.ycombinator.com/item?id=48606126) |
| `sig_bd5dc180` | hackernews | 0 | 2026-06-19 | [\[HN评论\] Hi HN! — I built Unpuzzld, a tool for making small escape-room-style puzzles and](https://news.ycombinator.com/item?id=48604722) |
| `sig_d3db3f65` | hackernews | 0 | 2026-06-19 | [\[HN评论\] Not sure how this counts as "trying to launch cursor" 8 times when 4 of them see](https://news.ycombinator.com/item?id=48603419) |
| `sig_063b7cab` | hackernews | 0 | 2026-06-19 | [\[HN评论\] Probably looks like this:- teams blitz through Jira tickets- developers figure o](https://news.ycombinator.com/item?id=48603405) |
| `sig_520682a1` | hackernews | 0 | 2026-06-19 | [\[HN评论\] Ah, that reminded me to check up on these "AI wonder projects".Cursor's Web Brow](https://news.ycombinator.com/item?id=48597058) |
| `sig_9cf37a91` | hackernews | 0 | 2026-06-18 | [\[HN评论\] Revenue is not a metric of success at all.Grabbing market-share if you have inve](https://news.ycombinator.com/item?id=48591034) |
| `sig_29b8e5e4` | hackernews | 2 | 2026-06-18 | [Show HN: Pi Extension to Maximize AI credits across Cursor, Codex, ClaudeCode](https://github.com/sathish316/pi-omniagent-extensions/) |
| `sig_f9f78455` | hackernews | 0 | 2026-06-18 | [\[HN评论\] "Is anyone still using emacs?"Of course. Emacs has been my stable editor over ma](https://news.ycombinator.com/item?id=48586888) |
| `sig_1af02a0d` | hackernews | 0 | 2026-06-18 | [\[HN评论\] I’m not sure Sam is actually well-regarded around the YC block? Didn’t he lie ab](https://news.ycombinator.com/item?id=48579539) |
| `sig_6acdad44` | hackernews | 1 | 2026-06-17 | [Show HN: Leakproof – local secret-egress firewall for Claude Code/Cursor/aider](https://github.com/acunningham-ship-it/leakproof) |
| `sig_80f0d624` | hackernews | 2 | 2026-06-17 | [Omnigent: Meta-Harness for Coding Agents \(Claude Code, Codex, Cursor, Pi\)](https://github.com/omnigent-ai/omnigent) |
| `sig_9b8764a6` | hackernews | 0 | 2026-06-17 | [\[HN评论\] Till the minute I clicked on this I couldn't decide if it was satire or not.But ](https://news.ycombinator.com/item?id=48571728) |
| `sig_cb660fc6` | hackernews | 0 | 2026-06-17 | [\[HN评论\] Hi HN, OP here. We posted here back in April and the most common request was to ](https://news.ycombinator.com/item?id=48571422) |
| `sig_7126d1e3` | hackernews | 0 | 2026-06-17 | [\[HN评论\] I’ve been seeing more and more people build impressive applications with Claude ](https://news.ycombinator.com/item?id=48569111) |
| `sig_f390f770` | hackernews | 0 | 2026-06-17 | [\[HN评论\] Guess it's about cursor own git hosting with AI capabilities. They already have ](https://news.ycombinator.com/item?id=48568891) |
| `sig_59993d88` | hackernews | 0 | 2026-06-17 | [\[HN评论\] i moved all my AI coding over to claude code when claude 4 came out, but kept cu](https://news.ycombinator.com/item?id=48568188) |
| `sig_eaf63430` | hackernews | 0 | 2026-06-17 | [\[HN评论\] I primarily use Cursor, compared against Claude and haven't used Codex before - ](https://news.ycombinator.com/item?id=48567240) |
| `sig_e28d5cce` | hackernews | 0 | 2026-06-17 | [\[HN评论\] My company has all the code in a private GitLab instance \(almost everything else](https://news.ycombinator.com/item?id=48567218) |
| `sig_f170e1d5` | hackernews | 0 | 2026-06-17 | [\[HN评论\] I've used AI but not through Cursor to implement a high-performance serializatio](https://news.ycombinator.com/item?id=48567013) |
| `sig_f96e9bb9` | hackernews | 0 | 2026-06-17 | [\[HN评论\] Literally the opposite is true. Being a text editor at its core, and by spending](https://news.ycombinator.com/item?id=48566093) |
| `sig_ca24dc25` | hackernews | 0 | 2026-06-17 | [\[HN评论\] Exactly. People here still think that Cursor is just a vscode fork while it has ](https://news.ycombinator.com/item?id=48565132) |
| `sig_338debd6` | hackernews | 0 | 2026-06-17 | [\[HN评论\] Yes, I use it as my daily driver at Discourse, the Cursor Tab autocompletion is ](https://news.ycombinator.com/item?id=48564945) |
| `sig_56e60c8a` | hackernews | 0 | 2026-06-17 | [\[HN评论\] Cursor is mostly no longer an editor. By default it now opens an agent window on](https://news.ycombinator.com/item?id=48564578) |
| `sig_4e3895b8` | hackernews | 0 | 2026-06-16 | [\[HN评论\] Yes, I tried to use Cursor as an editor. Terrible idea in hindsight.So your work](https://news.ycombinator.com/item?id=48563141) |
| `sig_5e9afda1` | hackernews | 0 | 2026-06-16 | [\[HN评论\] I am pissed off by people calling Cursor an IDE.VSCode it is based on is text ed](https://news.ycombinator.com/item?id=48562489) |
| `sig_cac0e29e` | hackernews | 0 | 2026-06-16 | [\[HN评论\] I’m very comfortable with the terminal, but let’s be honest. It’s not very good ](https://news.ycombinator.com/item?id=48562339) |
| `sig_ed96e5d7` | hackernews | 0 | 2026-06-16 | [\[HN评论\] You know you can open the same project in cursor so agent does its own stuff and](https://news.ycombinator.com/item?id=48562098) |
| `sig_18300bbe` | hackernews | 0 | 2026-06-16 | [\[HN评论\] It is possible to use Cursor via ACP, so you can use it in any editor that suppo](https://news.ycombinator.com/item?id=48561142) |
| `sig_570c272e` | hackernews | 0 | 2026-06-16 | [\[HN评论\] cursor feels so 2025 to me guys. these days zed is just way better for my macboo](https://news.ycombinator.com/item?id=48560515) |
| `sig_a7d2542d` | hackernews | 0 | 2026-06-16 | [\[HN评论\] Zed is pretty good these days. With a claude subscription, you get close to the ](https://news.ycombinator.com/item?id=48560353) |
| `sig_e76ae213` | hackernews | 0 | 2026-06-16 | [\[HN评论\] I use cursor 8+ hours/day at work, and have full \(and effectively unlimited\) acc](https://news.ycombinator.com/item?id=48559714) |
| `sig_cb8c759e` | hackernews | 0 | 2026-06-16 | [\[HN评论\] I think I'm late to the party with cursor but I don't use it as an editor at all](https://news.ycombinator.com/item?id=48559516) |
| `sig_d0090e8c` | hackernews | 0 | 2026-06-16 | [\[HN评论\] I use cursor \(through a work subscription\), only the cli \(https://cursor.com/cli](https://news.ycombinator.com/item?id=48559347) |
| `sig_584c5c41` | hackernews | 0 | 2026-06-16 | [\[HN评论\] I would also add that Cursor's "Debug" harness is incredible. Hit "Tab" in the A](https://news.ycombinator.com/item?id=48559265) |
| `sig_fdb4ed50` | hackernews | 0 | 2026-06-16 | [\[HN评论\] I don’t really understand what the value prop of cursor is, it must be the data ](https://news.ycombinator.com/item?id=48558410) |
| `sig_c34c9773` | hackernews | 0 | 2026-06-16 | [\[HN评论\] Same.When I first used Cursor, I hadn't used any of the "Vibe Code" tools out th](https://news.ycombinator.com/item?id=48558367) |
| `sig_daa2d02b` | hackernews | 0 | 2026-06-16 | [\[HN评论\] Everyone I work with who used Cursor stopped using Cursor when Claude Code came ](https://news.ycombinator.com/item?id=48558285) |
| `sig_bcaa3fa6` | hackernews | 0 | 2026-06-16 | [\[HN评论\] I stopped using Cursor when I started getting comfortable with Codex/Claude. Cur](https://news.ycombinator.com/item?id=48558036) |
| `sig_0423b5da` | hackernews | 0 | 2026-06-16 | [\[HN评论\] Why don't they just make their own in-house development environment? Cursor's co](https://news.ycombinator.com/item?id=48556667) |
| `sig_a93b8aff` | hackernews | 0 | 2026-06-16 | [\[HN评论\] There's a lot of investment in AI for its potential.An AI editor company might n](https://news.ycombinator.com/item?id=48554742) |
| `sig_30c0e228` | hackernews | 0 | 2026-06-16 | [\[HN评论\] My whole team was on cursor for a few months. I enjoyed using it and thought it ](https://news.ycombinator.com/item?id=48554711) |

---
_SignalLoop W2 · 本次有效数据源:GitHub + Hacker News(公开 API)· 抽取:DeepSeek · 所有结论需人工审核后方可进入 PRD/实验流程。_