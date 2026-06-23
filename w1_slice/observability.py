"""可观测层(W2):

- 始终把每次运行的结构化指标追加到 runs/history.jsonl(本地 trace,零依赖、可复现、可做趋势)。
- 可选:若安装了 Langfuse SDK 且配置了 LANGFUSE_* key,则额外推送一条 trace 到 Langfuse。
  任何 SDK/网络问题都降级为告警 + no-op,绝不阻塞主流程。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def record_run(cfg, run_record: dict[str, Any]) -> Path:
    """把一次运行的指标追加到 history.jsonl,返回文件路径。"""
    cfg.runs_dir.mkdir(parents=True, exist_ok=True)
    path = cfg.runs_dir / "history.jsonl"
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(run_record, ensure_ascii=False) + "\n")
    return path


def read_history(cfg) -> list[dict[str, Any]]:
    """读取全部历史运行记录(损坏行跳过)。"""
    path = cfg.runs_dir / "history.jsonl"
    if not path.exists():
        return []
    out: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def repair_report_paths(cfg, latest_path: Path) -> int:
    """把旧历史中指向可变 latest 的路径迁移为不可变快照。

    能找到 `<latest-stem>-<run_id>.md` 的记录改指向快照；找不到说明它在
    引入版本化前已被覆盖，清空 report_path 并显式标记，避免错误溯源。
    返回被修改的记录数。损坏行原样保留。"""
    history_path = cfg.runs_dir / "history.jsonl"
    if not history_path.exists():
        return 0
    latest_s = str(latest_path)
    changed = 0
    out_lines: list[str] = []
    for raw in history_path.read_text(encoding="utf-8").splitlines():
        try:
            record = json.loads(raw)
        except json.JSONDecodeError:
            out_lines.append(raw)
            continue
        if record.get("report_path") == latest_s and record.get("run_id"):
            snapshot = latest_path.with_name(
                f"{latest_path.stem}-{record['run_id']}{latest_path.suffix}"
            )
            if snapshot.exists():
                record["report_path"] = str(snapshot)
                record["report_retention"] = "snapshot"
            else:
                record["report_path"] = None
                record["report_retention"] = "overwritten_before_versioning"
            changed += 1
        out_lines.append(json.dumps(record, ensure_ascii=False))
    if changed:
        tmp = history_path.with_suffix(".jsonl.tmp")
        tmp.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
        tmp.replace(history_path)
    return changed


def maybe_langfuse_trace(cfg, run_record: dict[str, Any], log=print) -> bool:
    """有 Langfuse SDK + key 才推送;否则静默 no-op。返回是否成功推送。

    优先支持当前 SDK(v4)的 observations API，同时兼容旧 v2 的 trace API。"""
    keys = cfg.langfuse_keys
    if not (keys["public_key"] and keys["secret_key"]):
        return False
    try:
        from langfuse import Langfuse  # 延迟导入,未安装则走 except
    except ImportError:
        log("  ℹ️  已配置 LANGFUSE key 但未安装 SDK(pip install langfuse),跳过云端追踪")
        return False
    try:
        llm = run_record.get("llm", {})
        kwargs = {
            "public_key": keys["public_key"],
            "secret_key": keys["secret_key"],
        }
        try:
            client = Langfuse(**kwargs, base_url=keys["base_url"])
        except TypeError:
            # 兼容旧版构造参数。
            client = Langfuse(**kwargs, host=keys["base_url"])

        if hasattr(client, "start_observation"):
            root = client.start_observation(
                name="signalloop-weekly",
                as_type="span",
                input={"run_id": run_record.get("run_id")},
                metadata=run_record,
            )
            # 嵌套 generation 单独兜底:即使 span 级 start_observation 的签名有出入,
            # 也保证 root span 一定 end+flush → 云端至少出现一条 trace(满足验收标准)。
            try:
                if llm.get("total_tokens") and hasattr(root, "start_observation"):
                    generation = root.start_observation(
                        name="deepseek-extract",
                        as_type="generation",
                        model=llm.get("model"),
                        usage_details={
                            "input": llm.get("prompt_tokens", 0),
                            "output": llm.get("completion_tokens", 0),
                            "total": llm.get("total_tokens", 0),
                        },
                        metadata={
                            "est_cost_usd": llm.get("est_cost_usd"),
                            "latency_s": llm.get("latency_s"),
                        },
                    )
                    if hasattr(generation, "end"):
                        generation.end()
            except Exception as ge:  # noqa: BLE001 - generation 失败不应丢掉 root trace
                log(f"  ⚠️  Langfuse generation 子节点记录失败(root trace 仍上报): {ge}")
            finally:
                root.end()
        elif hasattr(client, "trace"):
            trace = client.trace(
                name="signalloop-weekly",
                id=run_record.get("run_id"),
                metadata=run_record,
                tags=[run_record.get("product", "unknown"), "signalloop"],
            )
            if llm.get("total_tokens"):
                trace.generation(
                    name="deepseek-extract",
                    model=llm.get("model"),
                    usage={
                        "input": llm.get("prompt_tokens", 0),
                        "output": llm.get("completion_tokens", 0),
                        "total": llm.get("total_tokens", 0),
                    },
                    metadata={
                        "est_cost_usd": llm.get("est_cost_usd"),
                        "latency_s": llm.get("latency_s"),
                    },
                )
        else:
            log("  ⚠️  未识别当前 Langfuse SDK 的追踪 API,跳过云端追踪")
            return False
        client.flush()
        log("  📊 已推送一条 trace 到 Langfuse")
        return True
    except Exception as e:  # noqa: BLE001 - 可观测不应阻塞主流程
        log(f"  ⚠️  Langfuse 推送失败,已降级跳过: {e}")
        return False
