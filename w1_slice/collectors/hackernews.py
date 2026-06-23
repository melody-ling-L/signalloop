"""Hacker News 采集器:用官方 Algolia Search API 按关键词 + 时间窗检索。

要点:
- 用 search_by_date 端点 + numericFilters 控时间窗;hitsPerPage 上限 1000。
- HN "cursor" 高度歧义(文本光标 vs Cursor 编辑器),用 relevance_terms 轻量消歧。
- story 的 url 由提交者自填,落库前做 scheme 白名单(防钓鱼/恶意链接)。
- 非 dict 响应、单条脏数据都不阻塞整源;缺时间戳记为未知(None)而非伪造。"""

from __future__ import annotations

import html
import re
from datetime import datetime, timezone
from urllib.parse import urlparse

from ..config import Config
from ..http import get_json
from ..schema import Signal, make_signal_id

ALGOLIA = "https://hn.algolia.com/api/v1/search_by_date"
HN_ITEM = "https://news.ycombinator.com/item?id={}"
HITS_MAX = 1000
_TAG_RE = re.compile(r"<[^>]+>")


def _clean_html(text: str) -> str:
    text = _TAG_RE.sub("", text or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _is_relevant(text: str, terms: list[str]) -> bool:
    low = text.lower()
    if "cursor" not in low:
        return False
    return any(t in low for t in terms)


def _safe_url(raw: str, fallback: str) -> str:
    """只接受 http(s) 且带 netloc 的 URL,否则回退到可信的 HN permalink。"""
    try:
        p = urlparse(raw or "")
    except Exception:  # noqa: BLE001
        return fallback
    return raw if p.scheme in ("http", "https") and p.netloc else fallback


def collect_hackernews(cfg: Config, session, since: datetime, log=print) -> list[Signal]:
    since_ts = int(since.replace(tzinfo=timezone.utc).timestamp())
    seen: set[str] = set()
    signals: list[Signal] = []

    for query in cfg.hn_queries:
        try:
            data = get_json(
                session,
                ALGOLIA,
                params={
                    "query": query,
                    "tags": "(story,comment)",
                    "numericFilters": f"created_at_i>{since_ts}",
                    "hitsPerPage": min(cfg.max_per_source, HITS_MAX),
                },
            )
        except Exception as e:  # noqa: BLE001
            log(f"  ⚠️  HN 查询 '{query}' 失败,跳过: {e}")
            continue

        if not isinstance(data, dict) or not isinstance(data.get("hits"), list):
            log(f"  ⚠️  HN 查询 '{query}' 返回异常,跳过")
            continue

        for h in data["hits"]:
            try:
                if not isinstance(h, dict):
                    continue
                object_id = str(h.get("objectID", ""))
                if not object_id or object_id in seen:
                    continue
                raw = h.get("title") or h.get("story_text") or h.get("comment_text") or ""
                text = _clean_html(raw)
                if not _is_relevant(text, cfg.hn_relevance_terms):
                    continue  # 过滤掉"文本光标"等无关命中
                seen.add(object_id)

                ts = h.get("created_at_i")
                created = (
                    datetime.fromtimestamp(ts, tz=timezone.utc)
                    if isinstance(ts, (int, float))
                    else None  # 缺失记为未知,不伪造窗口起点
                )
                is_story = "story" in (h.get("_tags") or [])
                permalink = HN_ITEM.format(object_id)
                url = _safe_url(h.get("url") or "", permalink)
                try:
                    score = int(h.get("points") or 0)
                except (TypeError, ValueError):
                    score = 0

                signals.append(
                    Signal(
                        id=make_signal_id("hackernews", object_id),
                        source="hackernews",
                        product=cfg.product,
                        url=url,
                        title=(text[:120] if is_story else "[HN 评论]"),
                        text=text[: cfg.signal_text_max_chars],
                        author=h.get("author") or "",
                        created_at=created,
                        score=score,
                        extra={
                            "hn_permalink": permalink,
                            "kind": "story" if is_story else "comment",
                            "num_comments": h.get("num_comments"),
                        },
                    )
                )
            except Exception as e:  # noqa: BLE001 - 单条脏数据不阻塞整源
                log(f"  ⚠️  HN 命中解析失败,跳过一条: {e}")
                continue
    return signals
