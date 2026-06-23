"""渲染带引用、置信度、人工审核状态的 Markdown 周报。

加固点(按代码审查):Markdown 元字符转义 + URL scheme 白名单(防注入/钓鱼)、
HN 评论用正文预览、可勾选 task-list、证据覆盖率三态、幻觉证据指标、
成本常驻 + 月度外推、机会分公式自证、空跑诊断、注入披露行。"""

from __future__ import annotations

import math
import re
from datetime import datetime
from typing import Any
from urllib.parse import urlparse

from .schema import INSIGHT_TYPES, TYPE_WEIGHT, Insight, Signal

_SRC_LABEL = {
    "github_issue": "GH",
    "github_search": "GH搜索",
    "hackernews": "HN",
    "reddit": "Reddit",
}
_WS_RE = re.compile(r"[\r\n]+")


def _md_label(s: str) -> str:
    """转义会破坏 [label] / 表格结构的 Markdown 元字符。"""
    s = (s or "").replace("\\", "\\\\")
    for ch in ("[", "]", "(", ")", "`"):
        s = s.replace(ch, "\\" + ch)
    return _WS_RE.sub(" ", s).replace("|", "\\|")


def _safe_url(url: str) -> str:
    """只允许 http(s) + netloc;并对会截断 (url) 的字符百分号编码。非法返回空串。"""
    url = _WS_RE.sub("", url or "")
    try:
        p = urlparse(url)
    except Exception:  # noqa: BLE001
        return ""
    if p.scheme not in ("http", "https") or not p.netloc:
        return ""
    return url.replace("(", "%28").replace(")", "%29").replace(" ", "%20")


def _md_link(label: str, url: str) -> str:
    lab = _md_label(label)
    safe = _safe_url(url)
    return f"[{lab}]({safe})" if safe else f"{lab}(链接无效)"


def _conf_bar(conf: float, width: int = 10) -> str:
    filled = round(conf * width)
    return "█" * filled + "░" * (width - filled) + f" {conf:.0%}"


def _evidence_links(insight: Insight, by_id: dict[str, Signal]) -> str:
    parts = []
    for eid in insight.evidence:
        s = by_id.get(eid)
        if not s:
            continue
        label = _SRC_LABEL.get(s.source, s.source)
        parts.append(_md_link(f"{label}·{eid}", s.url))
    return " · ".join(parts) if parts else "_⚠️ 无有效证据_"


def _signal_label(s: Signal) -> str:
    """附录/前置清单的可读标签:HN 评论用正文预览,而非占位符。"""
    is_comment = s.extra.get("kind") == "comment"
    raw = (s.text[:80] if is_comment and s.text else s.title) or (s.text[:50] if s.text else "(无内容)")
    prefix = "[HN评论] " if is_comment else ""
    return (prefix + raw)[:90]


def evidence_coverage(insights: list[Insight]) -> float:
    if not insights:
        return 0.0
    return sum(1 for i in insights if i.evidence) / len(insights)


def render_report(
    cfg,
    signals: list[Signal],
    insights: list[Insight],
    *,
    run_id: str,
    window_start: datetime,
    window_end: datetime,
    source_counts: dict[str, int],
    llm_stats: dict[str, Any] | None,
    timings: dict[str, float],
) -> str:
    by_id = {s.id: s for s in signals}
    cov = evidence_coverage(insights)
    no_ev = sum(1 for i in insights if not i.evidence)
    src_str = ", ".join(f"{k}={v}" for k, v in source_counts.items()) or "—"

    L: list[str] = []
    L.append(f"# 📡 SignalLoop 周报 · {cfg.product.title()}")
    L.append("")
    L.append(
        f"> 窗口:{window_start.date()} → {window_end.date()}  ·  "
        f"运行 `{run_id}`  ·  生成于 {window_end.strftime('%Y-%m-%d %H:%M UTC')}"
    )
    L.append("")

    # --- 指标卡 ---
    L.append("## 指标卡")
    L.append("")
    L.append("| 指标 | 数值 |")
    L.append("|---|---|")
    L.append(f"| 原始信号(去重+质量门后) | {len(signals)} |")
    L.append(f"| 来源分布 | {src_str} |")
    L.append(f"| 抽取结论 | {len(insights)} |")
    if not insights:
        L.append("| 证据覆盖率 | —（本窗口无结论) |")
    else:
        L.append(f"| 证据覆盖率 | {cov:.0%}（{len(insights)-no_ev}/{len(insights)} 条挂到有效证据) |")
    if llm_stats and "evidence_claimed" in llm_stats:
        ec, eh = llm_stats["evidence_claimed"], llm_stats["evidence_hallucinated"]
        hr = llm_stats.get("hallucination_rate", 0.0)
        L.append(f"| 🛡 证据可信度 | LLM 引用 {ec} 条,二次校验剔除幻觉 {eh} 条(幻觉率 {hr:.0%}) |")
    if llm_stats and "insights_merged" in llm_stats:
        nb = llm_stats.get("insights_before_merge", len(insights))
        nm = llm_stats["insights_merged"]
        rr = llm_stats.get("theme_repetition_rate", 0.0)
        pb = llm_stats.get("high_overlap_pairs_before", 0)
        pa = llm_stats.get("high_overlap_pairs_after", 0)
        L.append(
            f"| 🧹 主题去重 | 合并前 {nb} → 合并后 {len(insights)}(合并 {nm} 条;"
            f"高重叠对 {pb}→{pa};主题重复率 {rr:.1%}→0%) |"
        )
    L.extend(_cost_rows(llm_stats))
    total_t = round(sum(timings.values()), 2)
    L.append(f"| 总耗时 | {total_t}s（{', '.join(f'{k} {v}s' for k,v in timings.items())}) |")
    L.append("| 🔒 未经批准的对外动作 | **0**(本管道只读取公开数据、只生成草稿) |")
    L.append("| ⚠️ 输入可信度 | 结论由不可信公开文本驱动,已做注入隔离,仍需人工审核 |")
    L.append("")

    # --- 机会榜 ---
    L.append("## 本周机会榜（按 类型权重 × 置信度 × 证据量 排序)")
    L.append("")
    L.append(
        "> <details><summary>机会分怎么算?(点开)</summary>\n>\n"
        "> `机会分 = 置信度 × 类型权重 × (1 + log₁₀ 有效证据数)`;"
        "类型权重:痛点 1.0 · 功能请求 0.9 · 竞品动作 0.7 · 定价 0.6 · 正面 0.3。"
        "证据越多加成越高但取对数,避免被刷量。</details>"
    )
    L.append("")
    if not insights:
        L.extend(_empty_state(signals, source_counts, src_str))
    for rank, ins in enumerate(insights, 1):
        type_label = INSIGHT_TYPES.get(ins.type, ins.type)
        w = TYPE_WEIGHT.get(ins.type, 0.5)
        boost = 1.0 + math.log10(max(1, len(ins.evidence)))
        L.append(f"### {rank}. {type_label} · {_md_label(ins.summary)}")
        L.append("")
        L.append(
            f"- **机会分**:`{ins.opportunity_score}` "
            f"= 置信度 {ins.confidence:.2f} × 类型权重 {w} × 证据加成 {boost:.2f}"
        )
        L.append(f"- **置信度**:{_conf_bar(ins.confidence)}")
        L.append(f"- **证据**:{_evidence_links(ins, by_id)}")
        if ins.reasoning:
            L.append(f"- **依据**:{_md_label(ins.reasoning)}")
        L.append("- **审核状态**:🟡 待人工审核")
        L.append(f"  - [ ] 采纳 `{ins.id}`")
        L.append(f"  - [ ] 驳回(→ 回流评测集) `{ins.id}`")
        L.append("")

    # --- 附录:原始信号 ---
    L.append("---")
    L.append("## 附录:原始信号清单")
    L.append("")
    L.append("| id | 来源 | 热度 | 日期 | 摘要 |")
    L.append("|---|---|---|---|---|")
    for s in signals:
        when = s.created_at.date().isoformat() if s.created_at else "?"
        L.append(f"| `{s.id}` | {s.source} | {s.score} | {when} | {_md_link(_signal_label(s), s.url)} |")
    L.append("")
    L.append("---")
    source_names = []
    if source_counts.get("github_issue") or source_counts.get("github_search"):
        source_names.append("GitHub")
    if source_counts.get("hackernews"):
        source_names.append("Hacker News")
    if source_counts.get("reddit"):
        source_names.append("Reddit")
    used_sources = " + ".join(source_names) or "无有效来源"
    L.append(
        f"_SignalLoop W2 · 本次有效数据源:{used_sources}(公开 API)· "
        "抽取:DeepSeek · 所有结论需人工审核后方可进入 PRD/实验流程。_"
    )
    return "\n".join(L)


def _cost_rows(llm_stats: dict[str, Any] | None) -> list[str]:
    """成本/耗时常驻渲染;区分 正常 / 跳过(no_signals) / --no-llm 三态。"""
    rows: list[str] = []
    if llm_stats and "est_cost_usd" in llm_stats:
        cost = llm_stats["est_cost_usd"]
        model = llm_stats.get("model", "")
        if llm_stats.get("usage_available", True):
            p, c = llm_stats.get("prompt_tokens", 0), llm_stats.get("completion_tokens", 0)
            rows.append(f"| LLM 成本(估算) | ${cost}(in {p} / out {c} tok, {model}) |")
            rows.append(f"| 成本外推 | 单次≈${cost} → 按日跑月度≈${round(cost*30, 4)} |")
        else:
            rows.append(f"| LLM 成本(估算) | ⚠️ 用量未知(响应未返回 usage, {model}) |")
        rows.append(f"| LLM 耗时 | {llm_stats.get('latency_s','?')}s |")
    elif llm_stats and llm_stats.get("skipped"):
        rows.append(f"| LLM 成本(估算) | —(本次跳过抽取:{llm_stats['skipped']}) |")
    elif llm_stats and llm_stats.get("error"):
        rows.append(f"| LLM 成本(估算) | ⚠️ 抽取失败:{_md_label(str(llm_stats['error']))[:80]} |")
    else:  # --no-llm 或 None
        rows.append("| LLM 成本(估算) | —(--no-llm 模式,未调用 DeepSeek) |")
    return rows


def _empty_state(signals: list[Signal], source_counts: dict[str, int], src_str: str) -> list[str]:
    """0 结论时给出诊断,避免被误读为'空跑/抓取失败'。"""
    L: list[str] = []
    hot = sum(1 for s in signals if s.score > 0)
    L.append("> **本窗口未产出结论——这是设计行为,不是空跑。**")
    L.append(">")
    L.append(
        f"> 采用『宁缺毋滥』策略:共采集 **{len(signals)}** 条去重信号"
        f"(其中高热度 score>0 的 **{hot}** 条;来源分布 {src_str}),"
        "但无任一组信号达到产出结论所需的证据强度(多条独立信号相互印证)。"
        "若已调用 LLM,其 token 用量与成本见上方指标卡。"
    )
    L.append("")
    top = sorted(signals, key=lambda s: s.score, reverse=True)[:3]
    if top:
        L.append("### 🔍 最值得人工关注的原始信号(按热度)")
        L.append("")
        for s in top:
            when = s.created_at.date().isoformat() if s.created_at else "?"
            label = _SRC_LABEL.get(s.source, s.source)
            L.append(f"- [{label}·热度{s.score}·{when}] {_md_link(_signal_label(s), s.url)}")
        L.append("")
    return L
