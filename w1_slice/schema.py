"""核心数据结构:Signal(原始信号)与 Insight(抽取结论)。

设计要点:Insight.evidence 在抽取层会被二次校验,只保留能在本次 Signal 集合里
找到的 id;被剔除的(LLM 编造的)证据条数会被统计为"幻觉证据",写入报告。"""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any


# 结论类型 → 机会排序时的权重(痛点/功能请求更值得 PM 关注)
INSIGHT_TYPES = {
    "pain_point": "😖 痛点",
    "feature_request": "💡 功能请求",
    "competitor_move": "🏁 竞品动作",
    "pricing": "💰 定价",
    "positive": "👍 正面",
}

TYPE_WEIGHT = {
    "pain_point": 1.0,
    "feature_request": 0.9,
    "competitor_move": 0.7,
    "pricing": 0.6,
    "positive": 0.3,
}

_FAKE_ID_RE = re.compile(r"\[?sig_[0-9a-f]{8}\]?")
_WS_RE = re.compile(r"\s+")


def make_signal_id(source: str, key: str) -> str:
    """基于来源 + 唯一键生成稳定短 id,保证多次运行可复现、跨源可去重。"""
    digest = hashlib.sha1(f"{source}:{key}".encode("utf-8")).hexdigest()[:8]
    return f"sig_{digest}"


def sanitize_for_prompt(text: str, max_chars: int) -> str:
    """对喂给 LLM 的不可信文本做去指令化预处理(prompt injection 纵深防御):
    - 移除攻击者照抄的伪 sig_id(防止伪造证据引用);
    - 去反引号,降低伪代码块/伪指令的"可信感";
    - 折叠换行与空白;截断长度。"""
    text = _FAKE_ID_RE.sub("[ref]", text or "")
    text = text.replace("`", "'")
    text = _WS_RE.sub(" ", text).strip()
    if len(text) > max_chars:
        text = text[:max_chars] + "…"
    return text


@dataclass
class Signal:
    """一条原始公开信号。"""

    id: str
    source: str  # github_issue | github_search | hackernews
    product: str  # 命中的 watchlist 对象,如 "cursor"
    url: str  # 原文链接(证据)
    title: str
    text: str
    author: str = ""
    created_at: datetime | None = None
    score: int = 0  # 互动度:GitHub=评论+反馈数;HN=points
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["created_at"] = self.created_at.isoformat() if self.created_at else None
        return d


@dataclass
class Insight:
    """从信号中抽取出的一条结论。"""

    id: str
    type: str  # 见 INSIGHT_TYPES
    summary: str
    evidence: list[str] = field(default_factory=list)  # 已校验、确在信号集中的 Signal.id
    confidence: float = 0.0  # 0~1
    reasoning: str = ""
    status: str = "pending"  # pending | approved | rejected
    opportunity_score: float = 0.0
    flagged_injection: bool = False  # 命中疑似注入特征,需人工复核

    def compute_score(self) -> float:
        """机会分 = 置信度 × 类型权重 × 证据量加成(对数,避免被刷量)。"""
        weight = TYPE_WEIGHT.get(self.type, 0.5)
        evidence_boost = 1.0 + math.log10(max(1, len(self.evidence)))
        self.opportunity_score = round(self.confidence * weight * evidence_boost, 3)
        return self.opportunity_score

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)
