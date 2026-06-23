"""配置:watchlist、数据源参数、模型与费率。

可通过环境变量覆盖密钥。支持读取项目根目录的 .env(零依赖手写解析)。"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_dotenv(path: Path | None = None) -> None:
    """极简 .env 加载:仅在 key 未存在于环境时写入,不覆盖已有环境变量。"""
    path = path or (PROJECT_ROOT / ".env")
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key, val = key.strip(), val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


@dataclass
class Config:
    product: str = "cursor"

    # --- GitHub ---
    # Cursor 主仓库 cursor/cursor 已关闭 Issues(反馈转官方论坛),
    # 故默认抓 Cursor 官方组织下仍开放 issues、且有真实用户反馈的子仓库。
    github_repos: list[str] = field(
        default_factory=lambda: [
            "cursor/cookbook",
            "cursor/agent-trace",
            "cursor/plugins",
            "cursor/community-plugins",
        ]
    )
    # 可选:GitHub 全网搜索 "cursor" 相关 issue(更广的用户之声,但更噪)。
    github_search_terms: list[str] = field(default_factory=list)  # 例: ["cursor ai"]

    # --- Hacker News (Algolia Search) ---
    hn_queries: list[str] = field(default_factory=lambda: ["Cursor AI", "Cursor editor"])
    # HN "cursor" 高度歧义(文本光标),用相关词做轻量消歧;命中其一即保留。
    hn_relevance_terms: list[str] = field(
        default_factory=lambda: [
            "ai", "editor", "ide", "anysphere", "copilot", "vscode",
            "autocomplete", "code", "tab", "agent", "llm",
        ]
    )
    # 强相关词:命中则视为高价值,渲染进主清单而非"弱相关"折叠区。
    strong_terms: list[str] = field(
        default_factory=lambda: ["anysphere", "ide", "autocomplete", "编辑器", "补全", "copilot"]
    )

    # --- Reddit (W2 新增,OAuth app-only;无 REDDIT_CLIENT_ID/SECRET 则自动跳过) ---
    reddit_subreddits: list[str] = field(default_factory=lambda: ["cursor", "ChatGPTCoding"])
    reddit_query: str = "cursor"
    reddit_relevance_terms: list[str] = field(
        default_factory=lambda: [
            "cursor", "anysphere", "editor", "ide", "autocomplete", "agent",
            "tab", "补全", "编辑器",
        ]
    )

    # --- 通用 ---
    window_days: int = 7
    max_per_source: int = 40  # 每源最大条数;分页会翻页直到补齐到此上限
    github_max_pages: int = 5  # GitHub 翻页上限(防失控)
    signal_text_max_chars: int = 1200
    min_signal_chars: int = 10  # 内容质量门:清洗后实词少于此值视为垃圾(如 "> > > Ish")

    # --- DeepSeek ---
    deepseek_base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-chat"
    temperature: float = 0.2
    max_output_tokens: int = 8192  # deepseek-chat 输出上限,降低 JSON 被截断概率
    merge_jaccard_threshold: float = 0.5  # 抽取后:证据集合 Jaccard ≥ 此值的结论合并(0 关闭)
    # 费率(美元 / 百万 token),仅用于成本"估算"。请按 DeepSeek 最新定价校准。
    price_in_per_mtok: float = 0.27
    price_out_per_mtok: float = 1.10

    output_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "reports")
    runs_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "runs")  # 运行历史

    # --- 密钥(从环境读取)---
    @property
    def deepseek_api_key(self) -> str:
        return os.environ.get("DEEPSEEK_API_KEY", "")

    @property
    def github_token(self) -> str:
        return os.environ.get("GITHUB_TOKEN", "")

    @property
    def reddit_client_id(self) -> str:
        return os.environ.get("REDDIT_CLIENT_ID", "")

    @property
    def reddit_client_secret(self) -> str:
        return os.environ.get("REDDIT_CLIENT_SECRET", "")

    @property
    def reddit_user_agent(self) -> str:
        """Reddit 对 User-Agent 极严,占位/通用 UA 易被 401/429。
        强烈建议在 .env 设 REDDIT_USER_AGENT,格式 'python:signalloop:0.1 (by /u/你的reddit用户名)'。"""
        return os.environ.get("REDDIT_USER_AGENT", "python:signalloop:0.1 (by /u/unknown)")

    @property
    def langfuse_keys(self) -> dict[str, str]:
        """有 public+secret 才算配置;base_url 可选(默认云端)。

        LANGFUSE_HOST 作为旧配置名继续兼容。"""
        return {
            "public_key": os.environ.get("LANGFUSE_PUBLIC_KEY", ""),
            "secret_key": os.environ.get("LANGFUSE_SECRET_KEY", ""),
            "base_url": os.environ.get(
                "LANGFUSE_BASE_URL",
                os.environ.get("LANGFUSE_HOST", "https://cloud.langfuse.com"),
            ),
        }


def default_config() -> Config:
    load_dotenv()
    return Config()
