"""评测 + 回流单测:指标计算、评测集结构、报告解析、回流。零网络零密钥。
运行:python3 -m w1_slice.tests.test_eval"""

from __future__ import annotations

from ..eval import compute_metrics, load_eval_set
from ..generate import _gather, render_proposal_md
from ..review import backflow, parse_appendix, parse_decisions
from ..schema import INSIGHT_TYPES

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


def test_eval_set_integrity():
    print("[1] 评测集结构:金标合法 + 文本非空")
    items = load_eval_set()
    check("至少 15 条", len(items) >= 15, str(len(items)))
    bad = [it["id"] for it in items if it.get("gold_type") not in INSIGHT_TYPES]
    check("所有金标合法", not bad, str(bad))
    check("所有文本非空", all(it.get("text") for it in items))
    check("覆盖 ≥4 个类型", len({it["gold_type"] for it in items}) >= 4)


def test_compute_metrics():
    print("[2] 指标计算(纯函数)")
    items = [
        {"id": "a", "gold_type": "pain_point"},
        {"id": "b", "gold_type": "positive"},
        {"id": "c", "gold_type": "pain_point"},
    ]
    preds = {"a": "pain_point", "b": "pain_point", "c": "pain_point"}  # b 错
    m = compute_metrics(items, preds)
    check("准确率 2/3", abs(m["accuracy"] - 0.6667) < 0.001, str(m["accuracy"]))
    check("pain_point recall=1.0", m["per_class"]["pain_point"]["recall"] == 1.0)
    check("pain_point precision=2/3", abs(m["per_class"]["pain_point"]["precision"] - 0.667) < 0.01)
    check("positive support=1", m["per_class"]["positive"]["support"] == 1)
    check("宏平均 F1=0.4", abs(m["macro_f1"] - 0.4) < 0.001, str(m["macro_f1"]))
    check("误分类 1 条且是 b", len(m["confusion"]) == 1 and m["confusion"][0]["id"] == "b")


SAMPLE_REPORT = """# 📡 SignalLoop 周报 · Cursor

> 窗口:2026-06-16 → 2026-06-23  ·  运行 `run_20260101_120000`  ·  生成于 ...

### 1. 😖 痛点 · 编辑器卡顿严重
- **证据**:[HN·sig_aaaa1111](https://news.ycombinator.com/item?id=1) · [GH·sig_bbbb2222](https://github.com/x/y/issues/1)
- **审核状态**:🟡 待人工审核
  - [ ] 采纳 `ins_001`
  - [x] 驳回(→ 回流评测集) `ins_001`

### 2. 👍 正面 · Tab 很好用
- **证据**:[HN·sig_cccc3333](https://news.ycombinator.com/item?id=3)
- **审核状态**:🟡 待人工审核
  - [x] 采纳 `ins_002`
  - [ ] 驳回(→ 回流评测集) `ins_002`

### 3. 💰 定价 · 太贵
- **证据**:[HN·sig_dddd4444](https://news.ycombinator.com/item?id=4)
  - [ ] 采纳 `ins_003`
  - [ ] 驳回(→ 回流评测集) `ins_003`

---
## 附录:原始信号清单

| id | 来源 | 热度 | 日期 | 摘要 |
|---|---|---|---|---|
| `sig_aaaa1111` | hackernews | 0 | 2026-06-20 | [\\[HN评论\\] 卡顿严重,打开大文件就转圈](https://news.ycombinator.com/item?id=1) |
| `sig_bbbb2222` | github_issue | 2 | 2026-06-20 | [插件删除后仍显示](https://github.com/x/y/issues/1) |
"""


def test_parse_decisions():
    print("[3] 解析决策:采纳/驳回/待决 + 类型 + 证据")
    decs = parse_decisions(SAMPLE_REPORT)
    check("解析出 3 条结论", len(decs) == 3, str(len(decs)))
    by_id = {d["ins_id"]: d for d in decs}
    check("ins_001 驳回", by_id["ins_001"]["decision"] == "rejected")
    check("ins_001 类型 pain_point", by_id["ins_001"]["type"] == "pain_point")
    check("ins_001 证据 2 条", by_id["ins_001"]["evidence"] == ["sig_aaaa1111", "sig_bbbb2222"])
    check("ins_002 采纳", by_id["ins_002"]["decision"] == "approved")
    check("ins_003 待决", by_id["ins_003"]["decision"] == "pending")


def test_parse_appendix():
    print("[4] 解析附录:sig → {text, url}")
    m = parse_appendix(SAMPLE_REPORT)
    check("抽到 2 条信号", len(m) == 2, str(len(m)))
    check("文本去掉 [HN评论] 前缀与转义", m["sig_aaaa1111"]["text"] == "卡顿严重,打开大文件就转圈", repr(m.get("sig_aaaa1111")))
    check("url 正确", m["sig_aaaa1111"]["url"].endswith("id=1"))


def test_backflow():
    print("[5] 回流:仅被驳回结论的证据 → 候选")
    decisions, candidates = backflow(SAMPLE_REPORT, "run_20260101_120000")
    check("决策记录 2 条(待决不计)", len(decisions) == 2, str(len(decisions)))
    check("候选来自被驳回的 ins_001", all(c["from_insight"] == "ins_001" for c in candidates))
    check("候选 2 条(ins_001 的两条证据)", len(candidates) == 2, str(len(candidates)))
    cand = {c["id"]: c for c in candidates}
    check("候选 predicted_type=pain_point", cand["sig_aaaa1111"]["predicted_type"] == "pain_point")
    check("候选 gold_type 待标注(None)", cand["sig_aaaa1111"]["gold_type"] is None)
    check("候选带回原文文本", cand["sig_aaaa1111"]["text"] == "卡顿严重,打开大文件就转圈")
    check("采纳的 ins_002 不进候选", "sig_cccc3333" not in cand)


def test_generate_gather():
    print("[6] generate._gather:默认只取已采纳 + --insight 可指定")
    run_id, targets = _gather(SAMPLE_REPORT, None)
    check("run_id 解析", run_id == "run_20260101_120000")
    check("默认只返回已采纳的 ins_002", len(targets) == 1 and targets[0]["ins_id"] == "ins_002")
    _, t2 = _gather(SAMPLE_REPORT, "ins_001")  # 指定可绕过审批
    check("--insight 指定返回 ins_001", len(t2) == 1 and t2[0]["ins_id"] == "ins_001")
    ev = {e["id"]: e for e in t2[0]["evidence_signals"]}
    check("证据带回原文文本(从附录)", ev.get("sig_aaaa1111", {}).get("text") == "卡顿严重,打开大文件就转圈")


def test_render_proposal():
    print("[7] generate.render_proposal_md:证据由代码插入 + 草稿标记 + checkbox")
    insight = {
        "ins_id": "ins_001", "type": "pain_point", "summary": "编辑器卡顿",
        "evidence_signals": [{"id": "sig_x", "url": "https://example.com/x", "text": "卡顿"}],
    }
    proposal = {
        "decision_type": "prd", "title": "解决大文件卡顿", "hypothesis": "若优化渲染则卡顿下降",
        "target_users": "重度大文件用户", "interventions": ["虚拟滚动", "增量渲染"],
        "north_star": "大文件下 P95 输入延迟", "guardrails": ["小文件不退化"],
        "success_criteria": "延迟降至「目标」", "risks": ["样本偏技术用户"],
        "open_questions": ["North Star 用 P95 还是 P99?"],
    }
    md = render_proposal_md(insight, proposal, "run_20260101_120000")
    check("证据 url 由代码插入", "https://example.com/x" in md)
    check("标注为自动生成 + 草稿", "自动生成" in md and "草稿" in md)
    check("含审批前零对外动作声明", "未触发任何对外动作" in md)
    check("开放问题渲染为 checkbox", "- [ ] North Star 用 P95 还是 P99?" in md)
    check("零幻觉引用声明", "证据链接由代码插入" in md)


def main():
    for fn in [test_eval_set_integrity, test_compute_metrics, test_parse_decisions,
               test_parse_appendix, test_backflow, test_generate_gather, test_render_proposal]:
        fn()
    print(f"\n结果:{PASS} 通过 / {FAIL} 失败")
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
