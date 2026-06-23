"""趋势报告(W2):从 runs/history.jsonl 计算跨运行的变化,输出 Markdown。

用法:python -m w1_slice.trend          # 打印并写入 reports/trend.md
随运行历史积累(配合定时调度),可看信号量/结论量/成本/重复率的周对比。"""

from __future__ import annotations

from .config import default_config
from .observability import read_history


def _delta(cur, prev) -> str:
    if not isinstance(cur, (int, float)) or not isinstance(prev, (int, float)):
        return ""
    d = round(cur - prev, 4)
    if d == 0:
        return " (—)"
    return f" ({'▲' if d > 0 else '▼'}{abs(d)})"


def _fmt_pct(x) -> str:
    return f"{x:.0%}" if isinstance(x, (int, float)) else "—"


def build_trend_md(history: list[dict]) -> str:
    L: list[str] = ["# 📈 SignalLoop 运行趋势", ""]
    # 过滤掉 --no-llm 预览运行(无结论/成本,计入趋势会误导)
    previews = sum(1 for r in history if r.get("mode") == "no_llm")
    history = [r for r in history if r.get("mode") != "no_llm"]
    if not history:
        L.append("_暂无完整运行历史。先跑几次 `python -m w1_slice.pipeline` 再来。_")
        return "\n".join(L)

    recent = history[-8:]
    note = f"(另有 {previews} 次 --no-llm 预览未计入)" if previews else ""
    L.append(f"共 {len(history)} 次完整运行{note}。最近 {len(recent)} 次:")
    L.append("")
    L.append("| 运行 | 窗口结束 | 信号 | 结论 | 证据覆盖 | 幻觉率 | 合并前主题重复率 | 成本$ |")
    L.append("|---|---|---|---|---|---|---|---|")
    for i, r in enumerate(recent):
        prev = recent[i - 1] if i > 0 else None
        cost = (r.get("llm") or {}).get("est_cost_usd")
        cost_s = str(cost) if cost is not None else "—"
        L.append(
            f"| `{r.get('run_id','?')}` | {r.get('window_end','?')} | "
            f"{r.get('signals')}{_delta(r.get('signals'), prev.get('signals') if prev else None)} | "
            f"{r.get('insights')}{_delta(r.get('insights'), prev.get('insights') if prev else None)} | "
            f"{_fmt_pct(r.get('evidence_coverage'))} | {_fmt_pct(r.get('hallucination_rate'))} | "
            f"{_fmt_pct(r.get('theme_repetition_rate'))} | {cost_s} |"
        )
    L.append("")
    if len(history) >= 2:
        cur, prev = history[-1], history[-2]
        L.append("## 最近一次 vs 上一次")
        L.append("")
        for label, key in [("信号数", "signals"), ("结论数", "insights")]:
            L.append(f"- {label}:{prev.get(key)} → {cur.get(key)}{_delta(cur.get(key), prev.get(key))}")
    return "\n".join(L)


def main() -> None:
    cfg = default_config()
    history = read_history(cfg)
    md = build_trend_md(history)
    print(md)
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    out = cfg.output_dir / "trend.md"
    out.write_text(md, encoding="utf-8")
    print(f"\n✅ 趋势已写入:{out}")


if __name__ == "__main__":
    main()
