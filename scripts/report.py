#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def collect(pattern: str) -> list[dict]:
    database = Path.home() / ".local/share/opencode/opencode.db"
    connection = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    results = []
    for path in sorted((ROOT / "challenges").glob(pattern)):
        metadata_path = path / "challenge.json"
        if not metadata_path.exists():
            continue
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        sessions = connection.execute(
            "SELECT id, model, tokens_input, tokens_output, tokens_reasoning, tokens_cache_read, tokens_cache_write, cost, time_created, time_updated FROM session WHERE directory = ?",
            (str(path),),
        ).fetchall()
        models: dict[str, dict[str, float | int]] = {}
        for session in sessions:
            model_data = json.loads(session["model"]) if session["model"] else {}
            model = model_data.get("id", "unknown")
            aggregate = models.setdefault(model, {"sessions": 0, "input": 0, "output": 0, "reasoning": 0, "cache_read": 0, "cache_write": 0, "cost_usd": 0.0})
            aggregate["sessions"] += 1
            aggregate["input"] += session["tokens_input"]
            aggregate["output"] += session["tokens_output"]
            aggregate["reasoning"] += session["tokens_reasoning"]
            aggregate["cache_read"] += session["tokens_cache_read"]
            aggregate["cache_write"] += session["tokens_cache_write"]
            aggregate["cost_usd"] += session["cost"]
        results.append({
            "challenge": path.name,
            "category": metadata.get("category"),
            "status": metadata.get("status", "in_progress"),
            "flag_present": (path / "FLAG.txt").exists(),
            "scripts": len([item for item in (path / "solve_scripts").iterdir() if item.is_file() and item.name != ".gitkeep"]),
            "sessions": len(sessions),
            "seconds": round(sum(max(0, item["time_updated"] - item["time_created"]) for item in sessions) / 1000, 1),
            "models": models,
            "cost_usd": round(sum(item["cost"] for item in sessions), 6),
            "input": sum(item["tokens_input"] for item in sessions),
            "output": sum(item["tokens_output"] + item["tokens_reasoning"] for item in sessions),
            "cache_read": sum(item["tokens_cache_read"] for item in sessions),
            "cache_write": sum(item["tokens_cache_write"] for item in sessions),
        })
    connection.close()
    return results


def markdown(results: list[dict], exchange_rate: float) -> str:
    lines = [
        "# CTF 运行与成本报告", "",
        "| 题目 | 状态 | Flag | 会话 | 累计会话时长(秒) | 输入 | 缓存 | 输出/推理 | 成本(USD) | 成本(CNY) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for item in results:
        lines.append(
            f"| {item['challenge']} | {item['status']} | {'是' if item['flag_present'] else '否'} | {item['sessions']} | {item['seconds']} | "
            f"{item['input']} | {item['cache_read']} | {item['output']} | {item['cost_usd']:.4f} | {item['cost_usd'] * exchange_rate:.2f} |"
        )
    totals = {key: sum(item[key] for item in results) for key in ["sessions", "seconds", "input", "cache_read", "output", "cost_usd"]}
    lines.extend([
        "", "## 合计", "",
        f"- 题目：{len(results)}",
        f"- 会话：{totals['sessions']}",
        f"- 累计会话时长：{totals['seconds']} 秒（并行会话会重复累计）",
        f"- 输入：{totals['input']}；缓存：{totals['cache_read']}；输出/推理：{totals['output']}",
        f"- 成本：${totals['cost_usd']:.4f}，约 ¥{totals['cost_usd'] * exchange_rate:.2f}（汇率 {exchange_rate}）",
        "", "成本来自 OpenCode 记录；实际账单以模型服务商为准。", "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="CTF 会话、Token 与成本报告")
    parser.add_argument("pattern", nargs="?", default="*")
    parser.add_argument("--output")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--exchange-rate", type=float, default=7.1)
    args = parser.parse_args()
    results = collect(args.pattern)
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        text = markdown(results, args.exchange_rate)
        if args.output:
            Path(args.output).write_text(text, encoding="utf-8")
            print(args.output)
        else:
            print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
