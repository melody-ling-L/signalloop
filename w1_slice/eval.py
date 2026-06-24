"""评测 runner(T1 分类):衡量 PRD 里的"分类准确率"KPI。

把 eval/eval_set.jsonl 的每条信号让 DeepSeek 分到一个类型,与人工金标对比,
算 准确率 / 各类 P-R-F1 / 宏平均 / 混淆明细,写 reports/eval-results.md。
分类 prompt 与抽取层同一套类型 taxonomy,并显式带上"Show HN=生态/竞品动作"这条
失败模式修复规则——于是评测能验证该修复在真实困难样本上的效果。

用法:python -m w1_slice.eval            # 完整跑(需 DEEPSEEK_API_KEY)
      python -m w1_slice.eval --dry     # 不调模型,仅校验评测集结构
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .config import PROJECT_ROOT, default_config
from .extract import _parse_content
from .http import get_session, post_json
from .schema import INSIGHT_TYPES

EVAL_SET = PROJECT_ROOT / "eval" / "eval_set.jsonl"

CLASSIFY_SYSTEM = (
    "你是 AI 产品情报分类器。把每条公开信号分到且仅分到以下一个类型:\n"
    "- pain_point:用户抱怨/问题/bug/体验差\n"
    "- feature_request:用户希望新增的功能/配置/文档\n"
    "- competitor_move:竞品动作、并购、用户迁移到其他工具;**Show HN / 第三方发布的工具也算生态/竞品动作,不是用户需求**\n"
    "- pricing:价格/订阅成本相关\n"
    "- positive:正面评价/称赞\n"
    "只输出 JSON 对象,键为信号 id,值为类型字符串,不要解释。"
)


def load_eval_set(path: Path = EVAL_SET) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        items.append(json.loads(line))
    return items


def classify_signals(cfg, items: list[dict[str, Any]]) -> dict[str, str]:
    """批量分类:一次调用分完全部信号,返回 {id: predicted_type}。"""
    if not cfg.deepseek_api_key:
        raise RuntimeError("未设置 DEEPSEEK_API_KEY,无法跑分类评测(可用 --dry 仅校验结构)。")
    payload = [{"id": it["id"], "text": it["text"]} for it in items]
    user = (
        f"对以下 {len(payload)} 条信号分类。类型只能取:{', '.join(INSIGHT_TYPES)}。\n"
        f"返回 JSON,如 {{\"sig_x\": \"pain_point\"}}。\n"
        f"signals = {json.dumps(payload, ensure_ascii=False)}"
    )
    session = get_session()
    resp = post_json(
        session,
        f"{cfg.deepseek_base_url}/chat/completions",
        json_body={
            "model": cfg.model,
            "messages": [
                {"role": "system", "content": CLASSIFY_SYSTEM},
                {"role": "user", "content": user},
            ],
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
            "stream": False,
        },
        headers={"Authorization": f"Bearer {cfg.deepseek_api_key}", "Content-Type": "application/json"},
    )
    content = resp["choices"][0]["message"]["content"]
    cleaned = content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    data = json.loads(cleaned)
    if not isinstance(data, dict):  # 兜底:某些模型会回 {"results":[...]}
        data = {}
    return {k: (v if v in INSIGHT_TYPES else "unknown") for k, v in data.items()}


def compute_metrics(items: list[dict[str, Any]], preds: dict[str, str]) -> dict[str, Any]:
    """纯函数:由金标 + 预测算 准确率/各类 P-R-F1/宏平均/混淆。便于单测。"""
    types = list(INSIGHT_TYPES)
    tp = {t: 0 for t in types}
    fp = {t: 0 for t in types}
    fn = {t: 0 for t in types}
    support = {t: 0 for t in types}
    correct = 0
    confusion: list[dict[str, str]] = []
    for it in items:
        gold = it["gold_type"]
        pred = preds.get(it["id"], "unknown")
        support[gold] = support.get(gold, 0) + 1
        if pred == gold:
            correct += 1
            if gold in tp:
                tp[gold] += 1
        else:
            if pred in fp:
                fp[pred] += 1
            if gold in fn:
                fn[gold] += 1
            confusion.append({"id": it["id"], "gold": gold, "pred": pred})

    per_class = {}
    f1s = []
    for t in types:
        p = tp[t] / (tp[t] + fp[t]) if (tp[t] + fp[t]) else 0.0
        r = tp[t] / (tp[t] + fn[t]) if (tp[t] + fn[t]) else 0.0
        f1 = 2 * p * r / (p + r) if (p + r) else 0.0
        per_class[t] = {"precision": round(p, 3), "recall": round(r, 3),
                        "f1": round(f1, 3), "support": support[t]}
        if support[t]:  # 宏平均只计有样本的类
            f1s.append(f1)
    total = len(items)
    return {
        "total": total,
        "accuracy": round(correct / total, 4) if total else 0.0,
        "macro_f1": round(sum(f1s) / len(f1s), 4) if f1s else 0.0,
        "per_class": per_class,
        "confusion": confusion,
    }


def render_eval_md(metrics: dict[str, Any], n_seed: int, n_backflow: int) -> str:
    L = ["# 🧪 SignalLoop 评测结果 · T1 分类", ""]
    L.append(f"- 样本:**{metrics['total']}** 条(种子 {n_seed} + 回流 {n_backflow})")
    L.append(f"- **准确率:{metrics['accuracy']:.1%}**  ·  宏平均 F1:{metrics['macro_f1']:.3f}")
    L.append("- 口径:这是种子集 sanity check,用于验证 taxonomy 与已知失败修复,不包装成大样本结论。")
    L.append("")
    L.append("| 类型 | Precision | Recall | F1 | 样本数 |")
    L.append("|---|---|---|---|---|")
    for t, m in metrics["per_class"].items():
        label = INSIGHT_TYPES.get(t, t)
        sup = m["support"]
        flag = " ⚠️小样本" if 0 < sup < 3 else ("" if sup else " —无样本")
        L.append(f"| {label} | {m['precision']:.2f} | {m['recall']:.2f} | {m['f1']:.2f} | {sup}{flag} |")
    L.append("")
    if metrics["confusion"]:
        L.append("## 误分类明细")
        L.append("")
        L.append("| 信号 | 金标 | 预测 |")
        L.append("|---|---|---|")
        for c in metrics["confusion"]:
            L.append(f"| `{c['id']}` | {INSIGHT_TYPES.get(c['gold'],c['gold'])} | {INSIGHT_TYPES.get(c['pred'],c['pred'])} |")
    else:
        L.append("_无误分类。_")
    L.append("")
    L.append(
        "_类别分布反映真实采集窗口(本期竞品/并购信号偏多、定价偏少);小样本类指标仅供参考,"
        "评测集会随人工驳回回流(`review.py`)持续扩充并变难。_"
    )
    return "\n".join(L)


def run(dry: bool = False) -> dict[str, Any]:
    cfg = default_config()
    items = load_eval_set()
    n_seed = sum(1 for it in items if it.get("labeler") == "seed")
    n_backflow = len(items) - n_seed
    print(f"▶ 评测集 {len(items)} 条(种子 {n_seed} + 回流 {n_backflow})")
    if dry:
        bad = [it["id"] for it in items if it.get("gold_type") not in INSIGHT_TYPES]
        print(f"  --dry:结构校验,非法金标 {len(bad)} 条 {bad}")
        return {"dry": True, "items": len(items), "invalid": bad}

    preds = classify_signals(cfg, items)
    metrics = compute_metrics(items, preds)
    print(f"  准确率 {metrics['accuracy']:.1%} · 宏平均F1 {metrics['macro_f1']:.3f} · 误分类 {len(metrics['confusion'])} 条")
    md = render_eval_md(metrics, n_seed, n_backflow)
    out = cfg.output_dir / "eval-results.md"
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    out.write_text(md, encoding="utf-8")
    print(f"✅ 评测报告:{out}")
    return metrics


def main() -> None:
    ap = argparse.ArgumentParser(description="SignalLoop T1 分类评测")
    ap.add_argument("--dry", action="store_true", help="不调模型,仅校验评测集结构")
    ap.add_argument("--json", action="store_true", help="额外打印指标 JSON")
    args = ap.parse_args()
    m = run(dry=args.dry)
    if args.json:
        print(json.dumps(m, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
