"""共享 HTTP 客户端:requests.Session(自带 certifi,避开 python.org 构建的 SSL 证书坑)
+ 分级重试。所有外部请求只读公开数据。

重试策略(修复审查发现):
- 仅对 429 与 5xx 重试;其余 4xx(401/403/404…)是确定性错误,立即抛出,不浪费重试。
- 优先尊重服务器的 Retry-After / X-RateLimit-Reset 头。
- 退避封顶 + 抖动,避免参数调大后挂死或惊群。
- GitHub 限流以 403 + X-RateLimit-Remaining:0 表达,识别为限流而非普通 4xx。"""

from __future__ import annotations

import random
import time
from typing import Any

import requests

USER_AGENT = "SignalLoop/0.1 (+https://github.com/your/repo; portfolio project)"
MAX_BACKOFF = 60.0  # 退避上限(秒),防止 reset 窗口过大把进程挂死


def get_session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
    return s


def _is_rate_limited(resp: requests.Response) -> bool:
    if resp.status_code == 429:
        return True
    # GitHub 用 403 + 剩余配额 0 表达限流
    return resp.status_code == 403 and resp.headers.get("X-RateLimit-Remaining") == "0"


def _retry_delay(err: Exception, attempt: int, backoff: float) -> float:
    """优先按服务器指示等待,否则指数退避 + 抖动,统一封顶。"""
    base = min(MAX_BACKOFF, backoff * (2 ** attempt)) + random.uniform(0, 0.5)
    resp = getattr(err, "response", None)
    if resp is not None:
        ra = resp.headers.get("Retry-After")
        if ra and ra.isdigit():
            return min(MAX_BACKOFF, max(base, float(ra)))
        reset = resp.headers.get("X-RateLimit-Reset")
        if reset and reset.isdigit():
            return min(MAX_BACKOFF, max(base, int(reset) - time.time()))
    return base


def _request_json(method: str, session, url, *, params=None, headers=None, json_body=None,
                  data=None, auth=None, timeout, retries, backoff):
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            resp = session.request(
                method, url, params=params, headers=headers, json=json_body,
                data=data, auth=auth, timeout=timeout,
            )
            # 限流 / 5xx → 可重试
            if _is_rate_limited(resp) or resp.status_code >= 500:
                raise requests.HTTPError(f"{resp.status_code} {resp.reason}", response=resp)
            # 其余 4xx → 确定性错误,立即抛出(raise_for_status 抛 HTTPError)
            resp.raise_for_status()
            return resp.json()
        except requests.HTTPError as e:
            last_err = e
            code = e.response.status_code if e.response is not None else None
            retriable = code is None or _is_rate_limited(e.response) or code >= 500
            if not retriable or attempt >= retries - 1:
                if not retriable:
                    raise RuntimeError(f"{method} 不可重试错误 {code}: {url} :: {e}") from e
                break
            time.sleep(max(0.0, _retry_delay(e, attempt, backoff)))
        except (requests.ConnectionError, requests.Timeout, ValueError) as e:
            # 网络层错误 + JSON 解析错误 → 可重试
            last_err = e
            if attempt >= retries - 1:
                break
            time.sleep(max(0.0, _retry_delay(e, attempt, backoff)))
    raise RuntimeError(f"{method} 失败({retries} 次重试后): {url} :: {last_err}")


def get_json(
    session: requests.Session,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 20,
    retries: int = 3,
    backoff: float = 1.0,
) -> Any:
    return _request_json(
        "GET", session, url, params=params, headers=headers, json_body=None,
        timeout=timeout, retries=retries, backoff=backoff,
    )


def post_json(
    session: requests.Session,
    url: str,
    *,
    json_body: dict[str, Any],
    headers: dict[str, str] | None = None,
    timeout: int = 90,
    retries: int = 3,
    backoff: float = 2.0,
) -> Any:
    return _request_json(
        "POST", session, url, params=None, headers=headers, json_body=json_body,
        timeout=timeout, retries=retries, backoff=backoff,
    )


def post_form(
    session: requests.Session,
    url: str,
    *,
    data: dict[str, Any],
    auth: tuple[str, str] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 20,
    retries: int = 3,
    backoff: float = 2.0,
) -> Any:
    """表单 POST(支持 HTTP Basic auth),复用同一套限流/重试/4xx 处理。"""
    return _request_json(
        "POST", session, url, headers=headers, data=data, auth=auth,
        timeout=timeout, retries=retries, backoff=backoff,
    )
