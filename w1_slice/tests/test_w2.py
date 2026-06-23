"""W2 单测:Reddit 解析、可观测往返、趋势构建、Langfuse no-op。零网络零密钥。
运行:python3 -m w1_slice.tests.test_w2"""

from __future__ import annotations

import os
import sys
import tempfile
import types
from datetime import datetime, timezone
from pathlib import Path

from ..collectors.reddit import _parse_listing
from ..config import Config
from ..observability import maybe_langfuse_trace, read_history, record_run, repair_report_paths
from ..trend import build_trend_md

PASS = 0
FAIL = 0


def check(name: str, cond: bool, detail: str = "") -> None:
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  ✅ {name}")
    else:
        FAIL += 1
        print(f"  ❌ {name} :: {detail}")


def _ts(y, m, d) -> float:
    return datetime(y, m, d, tzinfo=timezone.utc).timestamp()


def test_reddit_parse():
    print("[1] Reddit _parse_listing:相关性过滤 + 时间窗 + 字段映射")
    cfg = Config()
    since = datetime(2026, 6, 16, tzinfo=timezone.utc)
    listing = {
        "data": {
            "children": [
                {"data": {"id": "a1", "title": "Cursor autocomplete is great", "selftext": "",
                          "permalink": "/r/cursor/comments/a1/x/", "score": 12, "num_comments": 3,
                          "created_utc": _ts(2026, 6, 20), "subreddit": "cursor", "author": "u1"}},
                {"data": {"id": "a2", "title": "My cat photos", "selftext": "unrelated",
                          "permalink": "/r/pics/p/", "score": 99, "created_utc": _ts(2026, 6, 20),
                          "subreddit": "pics", "author": "u2"}},
                {"data": {"id": "a3", "title": "Cursor editor old post", "selftext": "",
                          "permalink": "/r/cursor/old/", "score": 5, "created_utc": _ts(2026, 6, 1),
                          "subreddit": "cursor", "author": "u3"}},
            ]
        }
    }
    sigs = _parse_listing(listing, cfg, since)
    check("只保留 1 条(相关 + 在窗口内)", len(sigs) == 1, f"got {len(sigs)}")
    if sigs:
        s = sigs[0]
        check("source=reddit", s.source == "reddit")
        check("permalink 拼成完整 URL", s.url == "https://www.reddit.com/r/cursor/comments/a1/x/", s.url)
        check("score 映射", s.score == 12)
        check("subreddit 进 extra", s.extra.get("subreddit") == "cursor")
    check("不相关帖被过滤(猫)", all("cat" not in s.title.lower() for s in sigs))
    check("窗口外帖被过滤(old)", all("old" not in s.title.lower() for s in sigs))


def test_observability_roundtrip():
    print("[3] 可观测:record_run → read_history 往返 + 损坏行容错")
    with tempfile.TemporaryDirectory() as tmp:
        cfg = Config()
        cfg.runs_dir = Path(tmp)
        record_run(cfg, {"run_id": "run_1", "signals": 10, "insights": 3})
        record_run(cfg, {"run_id": "run_2", "signals": 12, "insights": 4})
        # 写入一行损坏内容
        (Path(tmp) / "history.jsonl").open("a", encoding="utf-8").write("{坏的 json\n")
        hist = read_history(cfg)
        check("读回 2 条有效记录(跳过损坏行)", len(hist) == 2, f"got {len(hist)}")
        check("顺序保留", hist[0]["run_id"] == "run_1" and hist[1]["run_id"] == "run_2")


def test_report_path_migration():
    print("[3b] 报告留存:latest 路径迁移为不可变快照")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        cfg = Config()
        cfg.runs_dir = root / "runs"
        cfg.output_dir = root / "reports"
        cfg.output_dir.mkdir()
        latest = cfg.output_dir / "cursor-weekly-2026-06-23.md"
        latest.write_text("latest", encoding="utf-8")
        snapshot = cfg.output_dir / "cursor-weekly-2026-06-23-run_20260623_020000.md"
        snapshot.write_text("snapshot", encoding="utf-8")
        record_run(cfg, {"run_id": "run_20260623_010000", "report_path": str(latest)})
        record_run(cfg, {"run_id": "run_20260623_020000", "report_path": str(latest)})
        changed = repair_report_paths(cfg, latest)
        hist = read_history(cfg)
        check("迁移 2 条旧 latest 记录", changed == 2, str(changed))
        check("有快照的记录改指向快照", hist[1]["report_path"] == str(snapshot))
        check("无法恢复的旧记录不再假指向 latest", hist[0]["report_path"] is None)
        check(
            "无法恢复状态显式标记",
            hist[0]["report_retention"] == "overwritten_before_versioning",
        )


def test_langfuse_noop():
    print("[3] Langfuse:无 key 时安全 no-op")
    cfg = Config()  # 无 LANGFUSE_* 环境(测试环境)
    sent = maybe_langfuse_trace(cfg, {"run_id": "x"})
    check("无 key 返回 False 且不抛异常", sent is False)


def _with_fake_langfuse(client_factory, run_record):
    """注入假 langfuse 模块 + 临时 key,调用 maybe_langfuse_trace,返回结果并清理。"""
    fake = types.ModuleType("langfuse")
    fake.Langfuse = client_factory
    prev_mod = sys.modules.get("langfuse")
    sys.modules["langfuse"] = fake
    os.environ["LANGFUSE_PUBLIC_KEY"] = "pk_test"
    os.environ["LANGFUSE_SECRET_KEY"] = "sk_test"
    try:
        return maybe_langfuse_trace(Config(), run_record, log=lambda *a, **k: None)
    finally:
        if prev_mod is not None:
            sys.modules["langfuse"] = prev_mod
        else:
            sys.modules.pop("langfuse", None)
        os.environ.pop("LANGFUSE_PUBLIC_KEY", None)
        os.environ.pop("LANGFUSE_SECRET_KEY", None)


def test_langfuse_version_compat():
    print("[4] Langfuse 当前/旧版 SDK 兼容")
    rec = {"run_id": "r", "product": "cursor", "llm": {"model": "deepseek-chat", "total_tokens": 100,
           "prompt_tokens": 80, "completion_tokens": 20}}

    class FakeTrace:
        def generation(self, **kw):
            return None

    class FakeV2Client:  # 有 .trace → v2 路径,应成功
        def __init__(self, **kw):
            pass
        def trace(self, **kw):
            return FakeTrace()
        def flush(self):
            pass

    class FakeObservation:
        ended = 0
        def start_observation(self, **kw):
            return FakeObservation()
        def end(self):
            FakeObservation.ended += 1

    class FakeV4Client:  # 当前 API:observations
        def __init__(self, **kw):
            pass
        def start_observation(self, **kw):
            return FakeObservation()
        def flush(self):
            pass

    class FakeUnknownClient:
        def __init__(self, **kw):
            pass

    check("当前客户端(start_observation)推送成功", _with_fake_langfuse(FakeV4Client, rec) is True)
    check("当前客户端正确结束 generation/root", FakeObservation.ended == 2, str(FakeObservation.ended))
    check("旧 v2 客户端(trace)仍可推送", _with_fake_langfuse(FakeV2Client, rec) is True)
    check("未知 API 安全降级 False", _with_fake_langfuse(FakeUnknownClient, rec) is False)


def test_trend_build():
    print("[5] 趋势:build_trend_md 含对比与 None 容错")
    history = [
        {"run_id": "run_1", "window_end": "2026-06-16", "signals": 50, "insights": 12,
         "evidence_coverage": 1.0, "hallucination_rate": 0.0, "theme_repetition_rate": 0.125,
         "llm": {"est_cost_usd": 0.0045}},
        {"run_id": "run_2", "window_end": "2026-06-23", "signals": 57, "insights": 10,
         "evidence_coverage": 1.0, "hallucination_rate": 0.0, "theme_repetition_rate": 0.0,
         "llm": {"est_cost_usd": 0.0047}},
    ]
    md = build_trend_md(history)
    check("含运行趋势标题", "运行趋势" in md)
    check("含信号变化箭头", "▲7" in md, md)
    check("含结论下降箭头", "▼2" in md, md)
    check("空历史不崩", "暂无" in build_trend_md([]))
    # --no-llm 预览运行应被趋势过滤
    only_preview = build_trend_md([{"run_id": "p", "mode": "no_llm", "window_end": "x",
                                    "signals": 5, "insights": 0, "llm": {}}])
    check("纯 --no-llm 历史视为无完整运行", "暂无" in only_preview)
    # None 字段容错
    md2 = build_trend_md([{"run_id": "r", "window_end": "x", "signals": 1, "insights": None,
                           "evidence_coverage": None, "llm": {}}])
    check("None 字段渲染为 —", "—" in md2)


def main():
    for fn in [test_reddit_parse, test_observability_roundtrip,
               test_report_path_migration,
               test_langfuse_noop, test_langfuse_version_compat, test_trend_build]:
        fn()
    print(f"\n结果:{PASS} 通过 / {FAIL} 失败")
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
