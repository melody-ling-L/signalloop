# 运行 SignalLoop W1/W2

最小可运行管道:**采集(GitHub Issues + Hacker News + 可选 Reddit)→ 去重 → DeepSeek 抽取 → 带证据周报**。

## 1. 安装

```bash
cd "SignalLoop"
python3 -m pip install -r requirements.txt
```

## 2. 配置密钥

```bash
cp .env.example .env
# 编辑 .env,至少填入 DEEPSEEK_API_KEY(GITHUB_TOKEN 可选)
```

## 3. 运行

```bash
# 不需要密钥:只采集 + 输出原始信号周报(用来先验证数据源跑通)
python3 -m w1_slice.pipeline --no-llm

# 完整运行:采集 + DeepSeek 抽取 + 带证据/置信度/审核状态的周报
python3 -m w1_slice.pipeline

# 自定义时间窗(默认 7 天)
python3 -m w1_slice.pipeline --days 14
```

每次运行输出不可变快照
`reports/cursor-weekly-YYYY-MM-DD-run_YYYYMMDD_HHMMSS.md`，并同步更新
`reports/cursor-weekly-YYYY-MM-DD.md` 作为 latest。运行历史始终指向快照，避免同日重跑覆盖证据。

## 你会看到什么

- **指标卡**:信号数、来源分布、证据覆盖率、LLM 成本估算与耗时、护栏行(对外动作=0)。
- **机会榜**:按「影响 × 置信度 × 证据量」排序,每条带置信度条 + 可点击原文证据 + 人工审核 checkbox。
- **附录**:全部原始信号清单(可溯源)。

## 关于数据源的真实约束(写进了作品集叙事)

- **Cursor 主仓库 `cursor/cursor` 已关闭 GitHub Issues**(反馈转到官方论坛)。
  因此 GitHub 采集器默认抓 Cursor 官方组织下仍开放 issues 的子仓库
  (`cursor/cookbook`、`cursor/agent-trace`、`cursor/plugins`、`cursor/community-plugins`)。
  如需更广的"全网用户之声",在 `config.py` 设 `github_search_terms=["cursor ai"]` 启用 GitHub Search 模式。
- **HN 里 "cursor" 高度歧义**(文本光标 vs Cursor 编辑器),采集器用 `hn_relevance_terms` 做轻量消歧。
- 数据源优先官方/稳定 API(GitHub REST、HN Algolia Search),不爬登录墙后内容。

## 调参入口

全部在 [`w1_slice/config.py`](w1_slice/config.py):watchlist 仓库、HN 查询词、时间窗、每源条数、模型、费率。

## 测试

```bash
python3 -m w1_slice.tests.test_w1   # W1:LLM 路径 + 安全/健壮性加固(39 项)
python3 -m w1_slice.tests.test_w2   # W2:Reddit 解析 + 可观测 + 趋势(24 项)
```

## W2 新增能力

### 多源 + 分页
- **GitHub 分页**:翻页补齐到 `max_per_source`(不再只取首页),上限 `github_max_pages`。
- **Reddit 源**(可选):OAuth app-only。在 [reddit.com/prefs/apps](https://www.reddit.com/prefs/apps) 注册 "script" 应用,
  把 `REDDIT_CLIENT_ID/SECRET` 填进 `.env`;不填则自动跳过。监控的 subreddit 在 `config.py` 的 `reddit_subreddits`。

### 可观测 + 趋势
- 每次运行把结构化指标追加到 `runs/history.jsonl`(信号/结论/证据覆盖/幻觉率/重复率/成本/耗时)。
- 可选 Langfuse 云端追踪:`pip install langfuse` + 在 `.env` 填 `LANGFUSE_*`;不配则只写本地历史。实现支持当前 v4 observations API,并兼容旧 v2 trace API。
- 趋势报告:`python3 -m w1_slice.trend`(打印 + 写 `reports/trend.md`,随运行累积出周对比)。

### 定时调度
安静模式供无人值守运行:
```bash
python3 -m w1_slice.pipeline --quiet
```
**cron(每周一 08:00):**
```cron
0 8 * * 1 cd "/Users/melody/AI gen/SignalLoop" && /Library/Frameworks/Python.framework/Versions/3.14/bin/python3 -m w1_slice.pipeline --quiet >> "/Users/melody/AI gen/SignalLoop/runs/cron.log" 2>&1
```

同一行已保存为 [`deploy/signalloop.cron`](deploy/signalloop.cron)，可复制进 `crontab -e`。

**macOS launchd**:已提供可直接安装的
[`deploy/com.signalloop.weekly.plist`](deploy/com.signalloop.weekly.plist):

```bash
cp deploy/com.signalloop.weekly.plist ~/Library/LaunchAgents/
launchctl bootstrap "gui/$(id -u)" ~/Library/LaunchAgents/com.signalloop.weekly.plist

# 需要立即试跑时
launchctl kickstart -k "gui/$(id -u)/com.signalloop.weekly"
```

cron/launchd 都按机器本地时区运行。配置固定使用本项目已验证的 Python 3.14，
而不是系统自带的 `/usr/bin/python3` 3.9。

> 也可用 Claude Code 的 `/schedule` 起一个云端 routine 定时跑——但产品本身的调度建议用 cron/launchd,不依赖客户端在线。

## 已知局限(主动讲,体现工程判断)

这些是**有意识的取舍**:

- **相关性/质量过滤是启发式**:关键词消歧 + 全源最小内容质量门(剥引用行/GitHub 引用样板),能挡明显垃圾,弱相关靠人工审核兜底。
- **去重是证据重叠级**:消除"同证据不同 type"碎片,但抓不住"不同证据、同语义"近重复(需嵌入聚类,后续)。
- **Prompt injection 纵深防御但非绝对**:`<signals>` 数据隔离 + system 声明 + 去指令化 + 输出侧降权/标记,以人工审核为最终防线。
- **成本是估算**:按 `config.py` 费率换算,请对照 DeepSeek 最新定价校准。
- **健壮性**:单源/单条失败隔离,抽取失败自动降级为"仅原始信号周报"(采集成功就一定有产出)。
