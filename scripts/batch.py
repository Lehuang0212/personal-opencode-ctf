#!/usr/bin/env python3
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import os
from pathlib import Path
import signal
import subprocess
import time

ROOT = Path(__file__).resolve().parent.parent
TERMINAL = {"solved", "local_proof", "core_solved", "blocked", "not_solved"}
PROMPT = ("阅读 TASK.md、challenge.json、Evidence.md 和现有 solve_scripts，自主解决当前题目。"
          "禁止自动提交。大输出写入 work/，每阶段结束更新 challenge.json 的 status。"
          "没有官方 oracle 时区分 local_proof/core_solved/blocked，不伪造 Flag。")
EXPERT_PROMPT = ("继续当前题目。读取 Evidence 和已有脚本，复用证据，不重复环境普查。"
                 "使用 ctf-expert、必要的本地 RAG 和独立子 Agent。完成真实验证、中文交付和状态更新。")
GLM_PROMPT = ("你是 GLM 破局会话。只读取 TASK.md、Evidence.md 和与当前阻塞直接相关的核心文件。"
              "针对 Evidence 中的最强证据和下一实验提出并实际验证新路线。禁止联网搜索旧题 WP。"
              "成功后保存脚本、Evidence、中文文档并更新状态；无进展时明确停止原因。")


def status(path: Path) -> str:
    try:
        value = json.loads((path / "challenge.json").read_text(encoding="utf-8")).get("status", "in_progress")
        return value if isinstance(value, str) else "in_progress"
    except (OSError, json.JSONDecodeError):
        return "in_progress"


def invoke(path: Path, stage: str, agent: str, model: str, prompt: str, timeout: int) -> dict:
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    log = path / "logs" / f"{stage}-{stamp}.log"
    started = time.monotonic()
    env = os.environ.copy()
    with log.open("w", encoding="utf-8") as output:
        process = subprocess.Popen(
            [str(ROOT / "ctf"), "run", "--model", model, "--agent", agent, prompt],
            cwd=path, stdout=output, stderr=subprocess.STDOUT, env=env, start_new_session=True,
        )
        try:
            code = process.wait(timeout=timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(process.pid, signal.SIGTERM)
            try:
                code = process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                code = process.wait()
    return {"stage": stage, "agent": agent, "model": model, "returncode": code,
            "timed_out": timed_out, "seconds": round(time.monotonic() - started, 1),
            "log": log.name, "status_after": status(path)}


def solve(path: Path, args: argparse.Namespace) -> dict:
    started = dt.datetime.now().astimezone().isoformat()
    initial = status(path)
    runs = []
    if initial in TERMINAL and not args.retry_terminal:
        runs = []
    else:
        runs.append(invoke(path, "fast", "ctf-fast", args.flash_model, PROMPT, args.fast_timeout))
        if status(path) not in TERMINAL:
            runs.append(invoke(path, "expert", "ctf-expert", args.flash_model, EXPERT_PROMPT, args.expert_timeout))
        if status(path) not in TERMINAL and args.glm:
            runs.append(invoke(path, "glm", "ctf-expert", args.glm_model, GLM_PROMPT, args.glm_timeout))
    export_command = [str(ROOT / "ctf"), "export", str(path)]
    if args.full:
        export_command.append("--full")
    try:
        exported = subprocess.run(export_command, cwd=ROOT, capture_output=True, timeout=600)
        export_code = exported.returncode
        export_error = (exported.stdout + exported.stderr).decode("utf-8", errors="replace")[-1500:] if export_code else None
    except subprocess.TimeoutExpired:
        export_code = -1
        export_error = "export timeout"
    result = {"challenge": path.name, "started": started, "initial_status": initial,
              "final_status": status(path), "flag_present": (path / "FLAG.txt").exists(),
              "runs": runs, "export_returncode": export_code, "export_error": export_error}
    (path / "logs" / "batch-latest.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="状态驱动的 CTF 批量执行器")
    parser.add_argument("pattern", help="challenges/ 下的目录 glob，例如 '2025-*'")
    parser.add_argument("--workers", type=int, default=2, choices=range(1, 4))
    parser.add_argument("--fast-timeout", type=int, default=900)
    parser.add_argument("--expert-timeout", type=int, default=1200)
    parser.add_argument("--glm-timeout", type=int, default=1200)
    parser.add_argument("--flash-model", default="deepseek/deepseek-flash")
    parser.add_argument("--glm-model", default="zai/glm-5.4")
    parser.add_argument("--no-glm", action="store_false", dest="glm")
    parser.add_argument("--retry-terminal", action="store_true")
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    paths = sorted(path for path in (ROOT / "challenges").glob(args.pattern) if (path / "challenge.json").exists())
    if not paths:
        parser.error("没有匹配的题目目录")
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(solve, path, args): path for path in paths}
        for future in concurrent.futures.as_completed(futures):
            path = futures[future]
            try:
                result = future.result()
            except Exception as error:
                result = {"challenge": path.name, "error": str(error)}
            results.append(result)
            results.sort(key=lambda item: item["challenge"])
            print(json.dumps(result, ensure_ascii=False), flush=True)
            (ROOT / "runtime" / "batch-latest.json").write_text(
                json.dumps({"completed": len(results), "total": len(paths), "results": results}, ensure_ascii=False, indent=2),
                encoding="utf-8")
    return 0 if all("error" not in item and item.get("export_returncode") == 0 for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
