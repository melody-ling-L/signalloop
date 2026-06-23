"""归一化 / 去重 / 质量门。把多源 Signal 合并、过滤垃圾、去重、排序。

- 质量门:全源统一应用(关键:GitHub issues 路径也会经过,能挡住 "> > > Ish" 这类纯引用符垃圾)。
- 去重:同 url 视为重复;标题+正文归一化哈希一致视为近重复(跨源同一事件)。"""

from __future__ import annotations

import hashlib
import re

from .schema import Signal

_NORM_RE = re.compile(r"[^\w一-鿿]+")
_QUOTE_LINE_RE = re.compile(r"^\s*>+")  # Markdown 引用行
_LEAD_QUOTE_RE = re.compile(r"^[\s>]+")
_REF_LINE_RE = re.compile(r"originally posted by", re.I)  # GitHub 自动跨仓库引用样板,非用户之声
_HN_PLACEHOLDER = "[HN 评论]"


def _is_noise_line(ln: str) -> bool:
    return bool(_QUOTE_LINE_RE.match(ln) or _REF_LINE_RE.search(ln))


def is_low_quality(s: Signal, min_chars: int) -> bool:
    """启发式垃圾过滤:剥掉纯引用行 / GitHub 引用样板行后,实词过短即丢弃。
    - 必须基于正文判定——HN 评论 title 恒为占位符,按 title 判会误杀所有评论;
    - 剥引用行 + 'Originally posted by' 样板能挡住 '> > > Ish' 这类只有引用/转贴、无原创内容的灌水 issue。"""
    title = "" if s.title == _HN_PLACEHOLDER else _LEAD_QUOTE_RE.sub("", s.title)
    body_lines = [ln for ln in s.text.splitlines() if not _is_noise_line(ln)]
    text = (title + " " + " ".join(body_lines)).strip()
    stripped = re.sub(r"[\W_]+", "", text)  # 仅留字母/数字/汉字
    return len(stripped) < min_chars


def _norm_key(s: Signal) -> str:
    text = (s.title + " " + s.text).lower()
    text = _NORM_RE.sub(" ", text).strip()
    return hashlib.sha1(text[:300].encode("utf-8")).hexdigest()


def normalize_and_dedup(signals: list[Signal], min_chars: int = 10) -> list[Signal]:
    signals = [s for s in signals if not is_low_quality(s, min_chars)]  # 统一质量门

    by_url: dict[str, Signal] = {}
    by_text: dict[str, Signal] = {}
    out: list[Signal] = []

    # 按热度降序优先保留高互动版本
    for s in sorted(signals, key=lambda x: x.score, reverse=True):
        if s.url in by_url:
            continue
        tkey = _norm_key(s)
        if tkey in by_text:
            continue
        by_url[s.url] = s
        by_text[tkey] = s
        out.append(s)

    # 最终按时间倒序(created_at 可能为 None,用元组把 None 排到末尾,避免 None 比较崩溃)
    out.sort(key=lambda x: (x.created_at is not None, x.created_at), reverse=True)
    return out


def source_breakdown(signals: list[Signal]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for s in signals:
        counts[s.source] = counts.get(s.source, 0) + 1
    return counts
