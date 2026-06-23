"""端到端管道:采集 → 去重 → DeepSeek 抽取 → 渲染周报 → 记录运行历史。

健壮性:每个采集器独立 try/except(单源失败不阻塞其余);抽取失败降级为
"仅原始信号周报"而非崩溃丢弃已采集数据——保证"采集成功就一定有产出"。

用法:
    python -m w1_slice.pipeline                 # 完整运行(需 DEEPSEEK_API_KEY)
    python -m w1_slice.pipeline --no-llm        # 仅采集+原始信号周报(无需密钥)
    python -m w1_slice.pipeline --days 14       # 自定义时间窗
    python -m w1_slice.pipeline --quiet         # 安静模式(供 cron/定时)
"""

from __future__ import annotations

import argparse
import re
import time
from datetime import timedelta
from pathlib import Path

from .collectors.github import collect_github_issues, collect_github_search
from .collectors.hackernews import collect_hackernews
from .collectors.reddit import collect_reddit
from .config import default_config
from .http import get_session
from .observability import maybe_langfuse_trace, record_run, repair_report_paths
from .process import normalize_and_dedup, source_breakdown
from .report import evidence_coverage, render_report
from .schema import Signal, utcnow

_RUN_ID_RE = re.compile(r"`(run_\d{8}_\d{6})`")


def _archive_previous_latest(latest_path: Path) -> Path | None:
    """若日期版 latest 尚未归档,从报告正文解析 run id 并保存不可变快照。"""
    if not latest_path.exists():
        return None
    text = latest_path.read_text(encoding="utf-8")
    match = _RUN_ID_RE.search(text)
    if not match:
        return None
    snapshot = latest_path.with_name(
        f"{latest_path.stem}-{match.group(1)}{latest_path.suffix}"
    )
    if not snapshot.exists():
        snapshot.write_text(text, encoding="utf-8")
    return snapshot


def run(
    days: int | None = None,
    no_llm: bool = False,
    max_per_source: int | None = None,
    quiet: bool = False,
) -> str:
    log = (lambda *a, **k: None) if quiet else print
    cfg = default_config()
    if days:
        cfg.window_days = days
    if max_per_source:
        cfg.max_per_source = max_per_source

    window_end = utcnow()
    window_start = window_end - timedelta(days=cfg.window_days)
    run_id = "run_" + window_end.strftime("%Y%m%d_%H%M%S")
    session = get_session()
    timings: dict[str, float] = {}

    log(f"▶ SignalLoop · 产品={cfg.product} · 窗口={cfg.window_days}天 · run={run_id}")

    def collect_safely(name: str, fn, *args) -> list[Signal]:
        try:
            return fn(*args, log=log)  # 透传静默开关,--quiet 下采集器也不打印
        except Exception as e:  # noqa: BLE001
            log(f"  ⚠️ 采集器 {name} 整体失败,跳过: {e}")
            return []

    # 1) 采集(逐源隔离)
    t0 = time.time()
    signals: list[Signal] = []
    signals += collect_safely("github_issues", collect_github_issues, cfg, session, window_start)
    signals += collect_safely("github_search", collect_github_search, cfg, session, window_start)
    signals += collect_safely("hackernews", collect_hackernews, cfg, session, window_start)
    signals += collect_safely("reddit", collect_reddit, cfg, session, window_start)
    timings["采集"] = round(time.time() - t0, 2)
    log(f"  采集到 {len(signals)} 条原始信号({timings['采集']}s)")

    # 2) 去重 + 质量门
    t0 = time.time()
    signals = normalize_and_dedup(signals, cfg.min_signal_chars)
    signals = signals[: cfg.max_per_source * 2]  # 给 LLM 的总量上限,控成本
    timings["去重"] = round(time.time() - t0, 2)
    counts = source_breakdown(signals)
    log(f"  去重+质量门后 {len(signals)} 条:{counts}")

    # 3) 抽取(失败降级,不丢已采集信号)
    insights = []
    llm_stats = None
    if no_llm:
        log("  ⏭  --no-llm:跳过 DeepSeek 抽取,仅输出原始信号周报")
    else:
        from .extract import extract_insights

        t0 = time.time()
        try:
            insights, llm_stats = extract_insights(cfg, signals, log=log)
            timings["抽取"] = round(time.time() - t0, 2)
            log(f"  抽取 {len(insights)} 条结论({timings['抽取']}s, 成本≈${llm_stats.get('est_cost_usd')})")
        except Exception as e:  # noqa: BLE001
            timings["抽取"] = round(time.time() - t0, 2)
            insights, llm_stats = [], {"error": str(e)}
            log(f"  ⚠️ DeepSeek 抽取失败,降级为仅原始信号周报: {e}")

    # 4) 渲染
    md = render_report(
        cfg, signals, insights,
        run_id=run_id, window_start=window_start, window_end=window_end,
        source_counts=counts, llm_stats=llm_stats, timings=timings,
    )
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    latest_path = cfg.output_dir / f"{cfg.product}-weekly-{window_end.date()}.md"
    _archive_previous_latest(latest_path)
    repair_report_paths(cfg, latest_path)
    snapshot_path = cfg.output_dir / (
        f"{cfg.product}-weekly-{window_end.date()}-{run_id}.md"
    )
    snapshot_path.write_text(md, encoding="utf-8")
    latest_path.write_text(md, encoding="utf-8")
    log(f"✅ 周报快照已生成:{snapshot_path}")
    log(f"  latest:{latest_path}")

    # 5) 记录运行历史(始终)+ 可选 Langfuse
    mode = "no_llm" if no_llm else "full"  # --no-llm 是预览模式,趋势会将其过滤
    run_record = _build_run_record(
        cfg, run_id, window_start, window_end, signals, insights, counts, llm_stats, timings,
        str(snapshot_path), str(latest_path), mode,
    )
    record_run(cfg, run_record)
    maybe_langfuse_trace(cfg, run_record, log=log)

    return str(snapshot_path)


def _build_run_record(
    cfg, run_id, ws, we, signals, insights, counts, llm_stats, timings,
    report_path, latest_report_path, mode,
):
    stats = llm_stats or {}
    return {
        "run_id": run_id,
        "ts": we.isoformat(),
        "mode": mode,
        "product": cfg.product,
        "window_start": ws.date().isoformat(),
        "window_end": we.date().isoformat(),
        "window_days": cfg.window_days,
        "signals": len(signals),
        "source_counts": counts,
        "insights": len(insights),
        "evidence_coverage": round(evidence_coverage(insights), 4),
        "hallucination_rate": stats.get("hallucination_rate"),
        "insights_before_merge": stats.get("insights_before_merge"),
        "insights_merged": stats.get("insights_merged"),
        "theme_repetition_rate": stats.get("theme_repetition_rate"),
        "timings_s": timings,
        "report_path": report_path,
        "latest_report_path": latest_report_path,
        "report_retention": "snapshot",
        "llm": {
            "model": stats.get("model"),
            "prompt_tokens": stats.get("prompt_tokens"),
            "completion_tokens": stats.get("completion_tokens"),
            "total_tokens": stats.get("total_tokens"),
            "est_cost_usd": stats.get("est_cost_usd"),
            "latency_s": stats.get("latency_s"),
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="SignalLoop:Cursor 情报周报")
    ap.add_argument("--days", type=int, default=None, help="时间窗天数(默认 7)")
    ap.add_argument("--no-llm", action="store_true", help="跳过 DeepSeek,仅输出原始信号")
    ap.add_argument("--max-per-source", type=int, default=None, help="每源最大抓取条数")
    ap.add_argument("--quiet", action="store_true", help="安静模式(供 cron/定时调度)")
    args = ap.parse_args()
    run(days=args.days, no_llm=args.no_llm, max_per_source=args.max_per_source, quiet=args.quiet)


if __name__ == "__main__":
    main()
