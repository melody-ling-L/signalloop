"""Reddit 采集器(W2):官方 OAuth app-only 流程,只读公开帖子。

- 需要 REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET(在 reddit.com/prefs/apps 注册 "script" 应用);
  未配置则整源优雅跳过,不阻塞管道。
- 在指定 subreddit 内按关键词 + sort=new 搜索;时间窗由客户端 created<since 精确兜底
  (Reddit search 在 sort=new 下会忽略 t 参数,故不传 t,避免误导)。
- 单页 limit 上限 100(无翻页;调大 max_per_source 会被钳制并告警)。
- 解析逻辑 _parse_listing 与网络分离,便于 fixture 单测。"""

from __future__ import annotations

from datetime import datetime, timezone

from ..config import Config
from ..http import get_json, post_form
from ..schema import Signal, make_signal_id

TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
API = "https://oauth.reddit.com"
PERMALINK = "https://www.reddit.com{}"
LISTING_LIMIT_MAX = 100  # Reddit listing/search 单页硬上限


def _is_relevant(text: str, terms: list[str]) -> bool:
    low = text.lower()
    return any(t in low for t in terms)


def _parse_listing(data: dict, cfg: Config, since: datetime) -> list[Signal]:
    """把一个 subreddit search 的 listing 解析成 Signal 列表(纯函数,可测)。"""
    out: list[Signal] = []
    if not isinstance(data, dict):
        return out
    children = (data.get("data") or {}).get("children") or []
    for ch in children:
        if not isinstance(ch, dict):
            continue
        d = ch.get("data") or {}
        ts = d.get("created_utc")
        created = (
            datetime.fromtimestamp(ts, tz=timezone.utc)
            if isinstance(ts, (int, float)) else None
        )
        if created and created < since:  # 精确时间窗兜底
            continue
        title = (d.get("title") or "").strip()
        body = (d.get("selftext") or "").strip()
        if not _is_relevant(title + " " + body, cfg.reddit_relevance_terms):
            continue
        permalink = d.get("permalink") or ""
        url = PERMALINK.format(permalink) if permalink else (d.get("url") or "")
        oid = str(d.get("id") or permalink or url)
        try:
            score = int(d.get("score") or 0)
        except (TypeError, ValueError):
            score = 0
        out.append(
            Signal(
                id=make_signal_id("reddit", oid),
                source="reddit",
                product=cfg.product,
                url=url,
                title=title,
                text=body[: cfg.signal_text_max_chars],
                author=d.get("author") or "",
                created_at=created,
                score=score,
                extra={"subreddit": d.get("subreddit"), "num_comments": d.get("num_comments")},
            )
        )
    return out


def _get_token(cfg: Config, session) -> str:
    """走共享重试层(post_form)获取 app-only token,带 429/5xx 退避。"""
    data = post_form(
        session, TOKEN_URL,
        data={"grant_type": "client_credentials"},
        auth=(cfg.reddit_client_id, cfg.reddit_client_secret),
        headers={"User-Agent": cfg.reddit_user_agent},
    )
    return (data or {}).get("access_token", "") if isinstance(data, dict) else ""


def collect_reddit(cfg: Config, session, since: datetime, log=print) -> list[Signal]:
    if not (cfg.reddit_client_id and cfg.reddit_client_secret):
        log("  ℹ️  未配置 REDDIT_CLIENT_ID/SECRET,跳过 Reddit 源")
        return []
    try:
        token = _get_token(cfg, session)
    except Exception as e:  # noqa: BLE001
        log(f"  ⚠️  Reddit 取 token 失败,跳过整源: {e}")
        return []
    if not token:
        log("  ⚠️  Reddit 未返回 access_token(检查 client id/secret),跳过整源")
        return []

    limit = min(LISTING_LIMIT_MAX, cfg.max_per_source)
    if cfg.max_per_source > LISTING_LIMIT_MAX:
        log(f"  ⚠️  Reddit 单页上限 {LISTING_LIMIT_MAX},max_per_source={cfg.max_per_source} 被钳制(本源未翻页)")

    headers = {"Authorization": f"bearer {token}", "User-Agent": cfg.reddit_user_agent}
    seen: set[str] = set()
    signals: list[Signal] = []

    for sub in cfg.reddit_subreddits:
        try:
            data = get_json(
                session,
                f"{API}/r/{sub}/search",
                params={
                    "q": cfg.reddit_query,
                    "restrict_sr": "true",
                    "sort": "new",  # 最新优先;时间窗由 _parse_listing 客户端精确兜底
                    "limit": limit,
                },
                headers=headers,
            )
        except Exception as e:  # noqa: BLE001 - 单 sub 失败不阻塞其余
            log(f"  ⚠️  Reddit r/{sub} 搜索失败,跳过: {e}")
            continue
        for sig in _parse_listing(data, cfg, since):
            if sig.id in seen:
                continue
            seen.add(sig.id)
            signals.append(sig)
    return signals
