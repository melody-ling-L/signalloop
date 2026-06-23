"""人工审核回流(闭合"评测驱动"):解析一份人工勾选过的周报 →

1) 把 采纳/驳回 决策写入 runs/decisions.jsonl;
2) 把**被驳回结论**的证据信号回流为待标注评测候选 eval/candidates.jsonl
   (predicted_type = 被驳回结论的类型,gold_type 待人工确认 → 标好后并入 eval_set.jsonl)。

解析函数为纯函数,便于单测。
用法:python -m w1_slice.review [reviewed_report.md]   # 省略则取 reports/ 最新快照
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from .config import PROJECT_ROOT, default_config
from .schema import INSIGHT_TYPES, utcnow

_SIG_RE = re.compile(r"sig_[0-9a-f]{8}")
_INS_RE = re.compile(r"ins_\d+")
_HEAD_RE = re.compile(r"^### \d+\.\s+(.*)")
_APPENDIX_ROW_RE = re.compile(r"^\|\s*`(sig_[0-9a-f]{8})`\s*\|.*\|\s*\[(.*?)\]\((.*?)\)\s*\|")
_RUNID_RE = re.compile(r"运行\s+`(run_[0-9_]+)`")


def _type_from_heading(heading: str) -> str:
    for key, label in INSIGHT_TYPES.items():
        if label in heading:
            return key
    return "unknown"


def parse_appendix(md: str) -> dict[str, dict[str, str]]:
    """从附录表格抽 {sig_id: {text, url}}。"""
    out: dict[str, dict[str, str]] = {}
    for line in md.splitlines():
        m = _APPENDIX_ROW_RE.match(line)
        if m:
            sid, label, url = m.group(1), m.group(2), m.group(3)
            text = label.replace("\\", "").replace("[HN评论] ", "").strip()
            out[sid] = {"text": text, "url": url}
    return out


def parse_decisions(md: str) -> list[dict[str, Any]]:
    """解析每条结论块:ins_id、类型、证据 sig_ids、决策(approved/rejected/pending)。"""
    decisions: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None

    def flush():
        if cur and cur.get("ins_id"):
            decisions.append(cur)

    for line in md.splitlines():
        head = _HEAD_RE.match(line)
        if head:
            flush()
            cur = {"ins_id": None, "type": _type_from_heading(head.group(1)),
                   "summary": head.group(1).split("·", 1)[-1].strip(),
                   "evidence": [], "decision": "pending"}
            continue
        if cur is None:
            continue
        if "**证据**" in line:
            cur["evidence"] = list(dict.fromkeys(_SIG_RE.findall(line)))
        ins = _INS_RE.search(line)
        if ins:
            cur["ins_id"] = ins.group(0)
            checked = "[x]" in line.lower()
            if checked and "采纳" in line:
                cur["decision"] = "approved"
            elif checked and "驳回" in line:
                cur["decision"] = "rejected"
    flush()
    return decisions


def backflow(md: str, run_id: str) -> tuple[list[dict], list[dict]]:
    """返回 (决策记录, 评测候选)。候选仅来自被驳回结论的证据信号。"""
    sig_map = parse_appendix(md)
    decisions = parse_decisions(md)
    ts = utcnow().isoformat()
    decision_records = [
        {"run_id": run_id, "ts": ts, "ins_id": d["ins_id"], "type": d["type"],
         "decision": d["decision"], "evidence": d["evidence"], "summary": d["summary"]}
        for d in decisions if d["decision"] in ("approved", "rejected")
    ]
    candidates: list[dict] = []
    seen: set[str] = set()
    for d in decisions:
        if d["decision"] != "rejected":
            continue
        for sid in d["evidence"]:
            if sid in seen:
                continue
            seen.add(sid)
            info = sig_map.get(sid, {})
            candidates.append({
                "id": sid,
                "url": info.get("url", ""),
                "text": info.get("text", ""),
                "predicted_type": d["type"],   # 被驳回结论给出的类型(可能就是错的)
                "gold_type": None,             # 待人工确认
                "status": "needs_label",
                "source": "backflow",
                "from_run": run_id,
                "from_insight": d["ins_id"],
            })
    return decision_records, candidates


def _existing_ids(*paths: Path) -> set[str]:
    ids: set[str] = set()
    for p in paths:
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                ids.add(json.loads(line).get("id"))
            except json.JSONDecodeError:
                continue
    return ids


def main() -> None:
    ap = argparse.ArgumentParser(description="SignalLoop 审核回流")
    ap.add_argument("report", nargs="?", help="人工勾选过的周报 md(省略取最新快照)")
    args = ap.parse_args()
    cfg = default_config()

    if args.report:
        report_path = Path(args.report)
    else:
        snaps = sorted((cfg.output_dir).glob("cursor-weekly-*-run_*.md"))
        if not snaps:
            print("找不到报告快照,请显式传入路径。")
            return
        report_path = snaps[-1]
    md = report_path.read_text(encoding="utf-8")
    rid_m = _RUNID_RE.search(md)
    run_id = rid_m.group(1) if rid_m else report_path.stem

    decisions, candidates = backflow(md, run_id)
    n_app = sum(1 for d in decisions if d["decision"] == "approved")
    n_rej = sum(1 for d in decisions if d["decision"] == "rejected")
    print(f"▶ 解析 {report_path.name}:采纳 {n_app} · 驳回 {n_rej} · 待决 {len(decisions)-n_app-n_rej}")

    if not decisions:
        print("  未发现已勾选(- [x])的决策。请在报告里勾选采纳/驳回后再跑。")
        return

    # 写决策日志
    cfg.runs_dir.mkdir(parents=True, exist_ok=True)
    dec_path = cfg.runs_dir / "decisions.jsonl"
    with dec_path.open("a", encoding="utf-8") as f:
        for d in decisions:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    print(f"  ✅ 决策写入 {dec_path}({len(decisions)} 条)")

    # 回流候选(去重:已在 eval_set 或 candidates 里的 id 跳过)
    eval_set = PROJECT_ROOT / "eval" / "eval_set.jsonl"
    cand_path = PROJECT_ROOT / "eval" / "candidates.jsonl"
    known = _existing_ids(eval_set, cand_path)
    fresh = [c for c in candidates if c["id"] not in known]
    if fresh:
        cand_path.parent.mkdir(parents=True, exist_ok=True)
        with cand_path.open("a", encoding="utf-8") as f:
            for c in fresh:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")
        print(f"  ✅ 回流 {len(fresh)} 条待标注候选 → {cand_path}")
        print(f"     (人工把 gold_type 标好后,移入 eval/eval_set.jsonl 即纳入评测)")
    else:
        print("  无新增候选(被驳回结论的证据已在评测集/候选中)。")


if __name__ == "__main__":
    main()
