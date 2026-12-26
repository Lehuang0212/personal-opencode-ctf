#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from rag_service.index import build, connect, search


def main() -> int:
    parser = argparse.ArgumentParser(description="离线 CTF 知识库")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build")
    sub.add_parser("stats")
    query = sub.add_parser("search")
    query.add_argument("query")
    query.add_argument("--limit", type=int, default=5)
    query.add_argument("--category")
    args = parser.parse_args()
    knowledge = ROOT / "knowledge"
    if args.command == "build":
        print(json.dumps(build(knowledge), ensure_ascii=False))
    elif args.command == "stats":
        connection = connect(knowledge)
        print(json.dumps({
            "documents": connection.execute("SELECT count(*) FROM documents").fetchone()[0],
            "chunks": connection.execute("SELECT count(*) FROM chunks").fetchone()[0],
        }, ensure_ascii=False))
        connection.close()
    else:
        print(json.dumps({"query": args.query, "results": search(knowledge, args.query, args.limit, args.category)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
