"""GitHub 采集器:抓取仓库 Issues 与(可选)全网 Issue 搜索。

要点:
- /issues 端点会把 PR 也算进去,必须过滤掉(带 `pull_request` 键的项)。
- 未带 token 时限速 60 次/小时;带 GITHUB_TOKEN 时 5000 次/小时。
- per_page 上限 100;_paginate 翻页补齐到 max_per_source(上限 github_max_pages 页)。
- 单仓库 / 单条 item 失败都不阻塞整体运行。"""

from __future__ import annotations

from datetime import datetime, timezone

from ..config import Config
from ..http import get_json
from ..schema import Signal, make_signal_id

API = "https://api.github.com"
PER_PAGE_MAX = 100


def _auth_headers(cfg: Config) -> dict[str, str]:
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if cfg.github_token:
        h["Authorization"] = f"Bearer {cfg.github_token}"
    return h


def _paginate(session, url, base_params, headers, max_items, max_pages, items_key=None):
    """翻页抓取直到补齐 max_items / 无下一页 / 触达 max_pages。
    items_key=None 表示响应本身是列表(/issues);否则从 dict[items_key] 取(/search)。"""
    out: list = []
    per_page = min(PER_PAGE_MAX, max_items)
    for page in range(1, max_pages + 1):
        resp = get_json(
            session, url, params={**base_params, "per_page": per_page, "page": page}, headers=headers
        )
        batch = resp if items_key is None else (resp.get(items_key, []) if isinstance(resp, dict) else [])
        if not isinstance(batch, list) or not batch:
            break
        out.extend(batch)
        if len(batch) < per_page or len(out) >= max_items:
            break
    return out[:max_items]


def _parse_dt(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


def collect_github_issues(cfg: Config, session, since: datetime, log=print) -> list[Signal]:
    """抓取 cfg.github_repos 各仓库在时间窗内创建的 Issues(已剔除 PR)。"""
    signals: list[Signal] = []
    headers = _auth_headers(cfg)
    since_iso = since.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    for repo in cfg.github_repos:
        try:
            items = _paginate(
                session,
                f"{API}/repos/{repo}/issues",
                # since 基于 updated_at,故下方按 created_at 二次过滤
                {"state": "all", "since": since_iso, "sort": "created", "direction": "desc"},
                headers,
                cfg.max_per_source,
                cfg.github_max_pages,
            )
        except Exception as e:  # noqa: BLE001 - 单仓库失败不应中断整体
            log(f"  ⚠️  GitHub 仓库 {repo} 采集失败,跳过: {e}")
            continue

        for it in items:
            try:
                if not isinstance(it, dict) or "pull_request" in it:  # 过滤 PR / 脏项
                    continue
                created = _parse_dt(it.get("created_at"))
                url = it.get("html_url")
                if created is None or not url or created < since:
                    continue
                reactions = (it.get("reactions") or {}).get("total_count", 0)
                signals.append(
                    Signal(
                        id=make_signal_id("github", url),
                        source="github_issue",
                        product=cfg.product,
                        url=url,
                        title=it.get("title") or "",
                        text=(it.get("body") or "").strip()[: cfg.signal_text_max_chars],
                        author=(it.get("user") or {}).get("login", ""),
                        created_at=created,
                        score=int(it.get("comments", 0)) + int(reactions),
                        extra={"repo": repo, "number": it.get("number"), "state": it.get("state")},
                    )
                )
            except Exception as e:  # noqa: BLE001 - 单条脏数据只丢一条
                log(f"  ⚠️  GitHub 仓库 {repo} 单条解析失败,跳过: {e}")
                continue
    return signals


def collect_github_search(cfg: Config, session, since: datetime, log=print) -> list[Signal]:
    """可选:全网搜索包含关键词的 open issue(更广的用户之声)。"""
    if not cfg.github_search_terms:
        return []
    signals: list[Signal] = []
    headers = _auth_headers(cfg)
    since_date = since.astimezone(timezone.utc).date().isoformat()

    for term in cfg.github_search_terms:
        q = f'{term} in:title,body type:issue created:>={since_date}'
        try:
            items = _paginate(
                session,
                f"{API}/search/issues",
                {"q": q, "sort": "created", "order": "desc"},
                headers,
                cfg.max_per_source,
                cfg.github_max_pages,
                items_key="items",
            )
        except Exception as e:  # noqa: BLE001
            log(f"  ⚠️  GitHub 搜索 '{term}' 失败,跳过: {e}")
            continue

        for it in items:
            try:
                if not isinstance(it, dict) or "pull_request" in it:
                    continue
                created = _parse_dt(it.get("created_at"))
                url = it.get("html_url")
                # 日粒度查询 created:>={date} 会含边界当天早于精确 since 的项,这里二次过滤(与 issues 分支对称)
                if created is None or not url or created < since:
                    continue
                signals.append(
                    Signal(
                        id=make_signal_id("github", url),
                        source="github_search",
                        product=cfg.product,
                        url=url,
                        title=it.get("title") or "",
                        text=(it.get("body") or "").strip()[: cfg.signal_text_max_chars],
                        author=(it.get("user") or {}).get("login", ""),
                        created_at=created,
                        score=int(it.get("comments", 0)),
                        extra={"query": term, "repo_url": it.get("repository_url", "")},
                    )
                )
            except Exception as e:  # noqa: BLE001
                log(f"  ⚠️  GitHub 搜索 '{term}' 单条解析失败,跳过: {e}")
                continue
    return signals
