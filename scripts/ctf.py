#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EXPORT = Path("/mnt/d/CTF")


def run_json(command: list[str]) -> Any:
    process = subprocess.run(command, cwd=ROOT, capture_output=True, check=True)
    stdout = process.stdout.decode("utf-8")
    text = "\n".join(line for line in stdout.splitlines() if not line.startswith("[plugin]")).strip()
    if not text:
        return []
    return json.loads(text)


def direct_export(session_id: str) -> dict[str, Any]:
    database = Path(os.environ.get("OPENCODE_DB", Path.home() / ".local/share/opencode/opencode.db"))
    connection = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    row = connection.execute("SELECT * FROM session WHERE id = ?", (session_id,)).fetchone()
    if row is None:
        connection.close()
        raise SystemExit(f"OpenCode 数据库中不存在会话：{session_id}")
    info: dict[str, Any] = {
        "id": row["id"], "slug": row["slug"], "projectID": row["project_id"],
        "directory": row["directory"], "path": row["path"], "title": row["title"],
        "agent": row["agent"], "model": json.loads(row["model"]) if row["model"] else None,
        "version": row["version"],
        "summary": {"additions": row["summary_additions"], "deletions": row["summary_deletions"], "files": row["summary_files"]},
        "cost": row["cost"],
        "tokens": {"input": row["tokens_input"], "output": row["tokens_output"], "reasoning": row["tokens_reasoning"],
                   "cache": {"read": row["tokens_cache_read"], "write": row["tokens_cache_write"]}},
        "permission": json.loads(row["permission"]) if row["permission"] else None,
        "time": {"created": row["time_created"], "updated": row["time_updated"]},
    }
    if row["parent_id"]:
        info["parentID"] = row["parent_id"]
    messages = []
    message_rows = connection.execute("SELECT * FROM message WHERE session_id = ? ORDER BY time_created, id", (session_id,)).fetchall()
    for message in message_rows:
        data = json.loads(message["data"])
        data.update({"id": message["id"], "sessionID": session_id})
        part_rows = connection.execute("SELECT * FROM part WHERE message_id = ? ORDER BY time_created, id", (message["id"],)).fetchall()
        parts = []
        for part in part_rows:
            part_data = json.loads(part["data"])
            part_data.update({"id": part["id"], "sessionID": session_id, "messageID": message["id"]})
            parts.append(part_data)
        messages.append({"info": data, "parts": parts})
    connection.close()
    return {"info": info, "messages": messages}


def safe_component(value: str, fallback: str = "untitled") -> str:
    value = re.sub(r"[<>:\"/\\|?*\x00-\x1f]", "-", value.strip())
    value = re.sub(r"\s+", "-", value).strip(" .-")
    return value[:100] or fallback


def replace_tokens(path: Path, values: dict[str, str]) -> None:
    for file in path.rglob("*"):
        if file.is_file() and file.suffix.lower() in {".md", ".json", ".txt", ".py"}:
            text = file.read_text(encoding="utf-8")
            for key, value in values.items():
                text = text.replace("{{" + key + "}}", value)
            file.write_text(text, encoding="utf-8")


def new_challenge(args: argparse.Namespace) -> None:
    identifier = safe_component(args.id, "misc")
    title = safe_component(args.title)
    name = f"{identifier}-{title}"
    destination = ROOT / "challenges" / name
    if destination.exists():
        raise SystemExit(f"题目目录已存在：{destination}")
    shutil.copytree(ROOT / "templates" / "challenge", destination)
    values = {
        "ID": args.id,
        "TITLE": args.title,
        "CATEGORY": args.category,
        "TARGET": args.target,
        "FLAG_FORMAT": args.flag_format,
        "CREATED_AT": dt.datetime.now().astimezone().isoformat(),
    }
    replace_tokens(destination, values)
    (destination / "attachments" / "请把原始附件放在这里.txt").unlink(missing_ok=True)
    print(destination)


def command_status(command: str) -> str | None:
    return shutil.which(command)


def doctor(args: argparse.Namespace) -> int:
    commands = {
        "core": ["python3", "node", "opencode", "git", "file", "strings", "readelf", "objdump", "curl", "jq", "unzip", "7z"],
        "pwn": ["gdb", "gdbserver", "checksec", "ROPgadget", "ropper", "socat", "docker", "qemu-system-x86_64", "vmlinux-to-elf"],
        "rev": ["r2", "ghidra", "jadx", "apktool", "java", "upx"],
        "web": ["nmap", "ffuf", "gobuster", "sqlmap"],
        "forensics": ["binwalk", "foremost", "exiftool", "tshark", "vol.py"],
        "misc": ["steghide", "zbarimg", "qrencode", "ffmpeg", "convert"],
        "export": ["rsync"],
    }
    modules = ["pwn", "Crypto", "z3", "PIL", "numpy", "sympy", "requests", "capstone", "unicorn", "pefile", "magic", "volatility3", "angr", "scapy", "gmpy2", "ecdsa", "fpylll", "torch", "sklearn", "pandas", "xgboost"]
    import importlib.util
    report: dict[str, Any] = {
        "root": str(ROOT),
        "platform": sys.platform,
        "commands": {group: {name: command_status(name) for name in names} for group, names in commands.items()},
        "python_modules": {name: bool(importlib.util.find_spec(name)) for name in modules},
        "opencode_version": subprocess.run(["opencode", "--version"], text=True, capture_output=True).stdout.strip(),
        "plugin_config": str(ROOT / "opencode-for-ctf.jsonc"),
        "rag_env": {name: bool(os.environ.get(name)) for name in ["CTF_RAG_PYTHON", "CTF_RAG_ROOT", "CTF_RAG_KB_ROOT"]},
        "export_root": {"path": str(DEFAULT_EXPORT), "available": DEFAULT_EXPORT.parent.is_dir()},
    }
    report["critical_ok"] = all(report["commands"]["core"][name] for name in ["python3", "node", "opencode", "git"])
    report["critical_ok"] = report["critical_ok"] and report["opencode_version"] == "1.19.4"
    if args.write:
        output = ROOT / "runtime" / "environment.json"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["critical_ok"] else 1


def find_children(document: Any, parents: set[str]) -> set[str]:
    found: set[str] = set()

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            normalized = {str(key).lower().replace("_", ""): item for key, item in value.items()}
            parent = next((normalized[key] for key in ["parentid", "parentsessionid"] if key in normalized), None)
            identifier = next((normalized[key] for key in ["id", "sessionid"] if key in normalized), None)
            if isinstance(parent, str) and parent in parents and isinstance(identifier, str):
                found.add(identifier)
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(document)
    return found


def audit_session(document: Any) -> dict[str, Any]:
    counts = {"reasoning": 0, "tool": 0, "text": 0}
    ids: list[str] = []

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            if isinstance(value.get("id"), str) and value["id"].startswith("ses_"):
                ids.append(value["id"])
            kind = str(value.get("type", "")).lower()
            if "reason" in kind:
                counts["reasoning"] += 1
            if "tool" in kind:
                counts["tool"] += 1
            if kind == "text":
                counts["text"] += 1
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(document)
    return {"part_counts": counts, "contains_reasoning": counts["reasoning"] > 0, "contains_tools": counts["tool"] > 0, "contains_text": counts["text"] > 0, "session_ids_seen": sorted(set(ids))}


def export_sessions(challenge: Path, initial: list[str]) -> list[dict[str, Any]]:
    if not initial:
        sessions = run_json(["opencode", "session", "list", "--format", "json"])
        matches = [item for item in sessions if item.get("directory") == str(challenge)]
        if not matches:
            raise SystemExit(f"未找到目录对应的 OpenCode 会话：{challenge}")
        initial = [item["id"] for item in sorted(matches, key=lambda item: item.get("updated", 0))]
    destination = challenge / "logs"
    destination.mkdir(parents=True, exist_ok=True)
    pending = list(dict.fromkeys(initial))
    known = set(pending)
    done: set[str] = set()
    records: list[dict[str, Any]] = []
    while pending:
        session = pending.pop(0)
        if session in done:
            continue
        method = "opencode-export"
        export_error = None
        try:
            document = run_json(["opencode", "export", session])
        except (json.JSONDecodeError, UnicodeDecodeError, subprocess.CalledProcessError) as error:
            method = "sqlite-readonly-fallback"
            export_error = str(error)
            document = direct_export(session)
        output = destination / f"{session}.json"
        output.write_text(json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8")
        children = find_children(document, known | {session})
        for child in children:
            if child not in known:
                known.add(child)
                pending.append(child)
        records.append({"session_id": session, "parent": session in initial, "file": output.name,
                        "export_method": method, "export_error": export_error, "audit": audit_session(document)})
        done.add(session)
    mapping_path = destination / "session-map.json"
    mapping = json.loads(mapping_path.read_text(encoding="utf-8")) if mapping_path.exists() else {}
    previous_records = mapping.get("sessions", [])
    merged = {item["session_id"]: item for item in previous_records}
    merged.update({item["session_id"]: item for item in records})
    parent_sessions = sorted(set(mapping.get("parent_sessions", [])) | set(initial))
    mapping.update({
        "challenge": challenge.name,
        "parent_session": initial[-1] if initial else mapping.get("parent_session"),
        "parent_sessions": parent_sessions,
        "sessions": list(merged.values()),
    })
    mapping_path.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
    return records


def safe_copy(source: str, destination: str) -> str:
    source_path = Path(source)
    destination_path = Path(destination)
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copy2(source_path, destination_path)
        with destination_path.open("rb") as handle:
            while handle.read(1024 * 1024):
                pass
        for suffix in [".b64", ".b64.json", ".enc", ".enc.json"]:
            Path(destination + suffix).unlink(missing_ok=True)
        return destination
    except OSError:
        destination_path.unlink(missing_ok=True)
        from Crypto.Cipher import AES
        raw = source_path.read_bytes()
        key = os.urandom(32)
        nonce = os.urandom(12)
        cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
        ciphertext, tag = cipher.encrypt_and_digest(raw)
        encoded_path = Path(destination + ".enc")
        encoded_path.write_bytes(nonce + tag + ciphertext)
        metadata = {
            "original_name": source_path.name,
            "algorithm": "AES-256-GCM",
            "key_hex": key.hex(),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "reason": "Windows destination rejected the original payload; use scripts/decode_payload.py",
        }
        Path(destination + ".enc.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
        return str(encoded_path)


def copy_path(source: Path, destination: Path) -> None:
    if not source.exists():
        return
    if source.is_dir():
        shutil.copytree(source, destination, dirs_exist_ok=True, copy_function=safe_copy,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "node_modules", ".git"))
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        safe_copy(str(source), str(destination))


def sha256_manifest(root: Path) -> None:
    target = root / "校验清单.sha256"
    state_path = root / ".校验状态.json"
    previous = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    current: dict[str, dict[str, object]] = {}
    lines: list[str] = []
    for file in sorted(item for item in root.rglob("*") if item.is_file() and item not in {target, state_path}):
        relative = file.relative_to(root).as_posix()
        stat = file.stat()
        cached = previous.get(relative)
        if cached and cached.get("size") == stat.st_size and cached.get("mtime_ns") == stat.st_mtime_ns:
            hex_digest = cached["sha256"]
        else:
            digest = hashlib.sha256()
            try:
                with file.open("rb") as handle:
                    for block in iter(lambda: handle.read(1024 * 1024), b""):
                        digest.update(block)
            except (FileNotFoundError, OSError) as error:
                if isinstance(error, OSError) and error.errno not in {2, 22}:
                    raise
                if file.exists():
                    raise
                continue
            hex_digest = digest.hexdigest()
        current[relative] = {"size": stat.st_size, "mtime_ns": stat.st_mtime_ns, "sha256": hex_digest}
        lines.append(f"{hex_digest}  {relative}")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    state_path.write_text(json.dumps(current, ensure_ascii=False), encoding="utf-8")


def export_challenge(args: argparse.Namespace) -> None:
    challenge = Path(args.challenge).resolve()
    if not challenge.is_relative_to(ROOT / "challenges") or not (challenge / "challenge.json").exists():
        raise SystemExit("必须是 challenges/ 下由 new 创建的有效题目目录")
    records = export_sessions(challenge, args.session)
    export_root = Path(args.root)
    delivery = export_root / "交付" / challenge.name
    for name in ["FLAG.txt", "攻击链解析.md", "人工复现详细步骤.md", "Evidence.md", "challenge.json"]:
        copy_path(challenge / name, delivery / name)
    copy_path(challenge / "solve_scripts", delivery / "solve_scripts")
    copy_path(challenge / "logs", export_root / "日志" / challenge.name)
    if args.full:
        copy_path(challenge, export_root / "题目工作区" / challenge.name)
        public = export_root / "环境与知识库"
        for name in ["AGENTS.md", "操作指南.md", "opencode.jsonc", "opencode-for-ctf.jsonc", "requirements.txt", "ctf", ".gitignore", ".gitattributes"]:
            copy_path(ROOT / name, public / name)
        for name in ["scripts", "skills", "templates", "rag_service", ".opencode", "licenses"]:
            copy_path(ROOT / name, public / name)
        copy_path(ROOT / "tools" / "bin", public / "tools" / "bin")
        copy_path(ROOT / "knowledge" / "sources", public / "knowledge" / "sources")
    sha256_manifest(export_root)
    print(json.dumps({"challenge": challenge.name, "sessions": records, "export_root": str(export_root), "full": args.full}, ensure_ascii=False, indent=2))


def backup(args: argparse.Namespace) -> None:
    subprocess.run(["git", "add", "-A"], cwd=ROOT, check=True)
    staged = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode
    if staged == 0:
        print("没有需要提交的变化")
        return
    subprocess.run(["git", "commit", "-m", args.message], cwd=ROOT, check=True)


def delegate(script: str, arguments: list[str]) -> None:
    subprocess.run([sys.executable, str(ROOT / "scripts" / script), *arguments], cwd=ROOT, check=True)


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] in {"batch", "report"}:
        delegate("batch.py" if sys.argv[1] == "batch" else "report.py", sys.argv[2:])
        return 0
    parser = argparse.ArgumentParser(prog="ctf", description="长城杯 CTF 工作区工具")
    sub = parser.add_subparsers(dest="command", required=True)
    new = sub.add_parser("new", help="创建独立题目工作区")
    new.add_argument("id")
    new.add_argument("title")
    new.add_argument("--category", default="auto", choices=["auto", "web", "pwn", "rev", "crypto", "forensics", "misc", "aisec"])
    new.add_argument("--target", default="")
    new.add_argument("--flag-format", default="flag{...}")
    new.set_defaults(func=new_challenge)
    check = sub.add_parser("doctor", help="检查工具和模型环境")
    check.add_argument("--write", action="store_true")
    check.set_defaults(func=doctor)
    export = sub.add_parser("export", help="导出日志与交付物到 D 盘")
    export.add_argument("challenge")
    export.add_argument("--session", action="append", default=[])
    export.add_argument("--root", default=str(DEFAULT_EXPORT))
    export.add_argument("--full", action="store_true")
    export.set_defaults(func=export_challenge)
    save = sub.add_parser("backup", help="提交可公开的工作区源码")
    save.add_argument("--message", default="Update CTF workspace")
    save.set_defaults(func=backup)
    batch = sub.add_parser("batch", help="状态驱动批量解题", add_help=False)
    batch.add_argument("args", nargs=argparse.REMAINDER)
    batch.set_defaults(func=lambda args: delegate("batch.py", args.args))
    report = sub.add_parser("report", help="会话 Token 和成本报告", add_help=False)
    report.add_argument("args", nargs=argparse.REMAINDER)
    report.set_defaults(func=lambda args: delegate("report.py", args.args))
    args = parser.parse_args()
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
