from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from rag_service.index import search

ROOT = Path(os.environ.get("RAG_KB_ROOT", Path(__file__).resolve().parent.parent / "knowledge"))
TOOL = {
    "name": "ctf_rag",
    "description": "检索本地离线 CTF 技术知识库。使用 2–4 个具体技术锚点；返回 source、chunk_id 和原文证据。",
    "inputSchema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "具体原语、协议、错误、文件格式或利用技术"},
            "top_k": {"type": "integer", "minimum": 1, "maximum": 20, "default": 5},
            "limit": {"type": "integer", "minimum": 1, "maximum": 20},
            "category": {"type": "string", "description": "web、pwn、rev、crypto、forensics、misc、aisec 或 general"},
            "knowledge_base": {"type": "string", "description": "仅支持 cybersec", "default": "cybersec"},
        },
        "required": ["query"],
    },
}


def response(identifier: object, result: object = None, error: object = None) -> None:
    message: dict[str, object] = {"jsonrpc": "2.0", "id": identifier}
    if error is not None:
        message["error"] = error
    else:
        message["result"] = result
    sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main() -> None:
    for line in sys.stdin:
        request = None
        try:
            request = json.loads(line)
            method = request.get("method")
            identifier = request.get("id")
            if method == "initialize":
                response(identifier, {
                    "protocolVersion": request.get("params", {}).get("protocolVersion", "2024-11-05"),
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "ctf-offline-rag", "version": "1.0.0"},
                })
            elif method == "tools/list":
                response(identifier, {"tools": [TOOL]})
            elif method == "tools/call":
                params = request.get("params", {})
                if params.get("name") != "ctf_rag":
                    response(identifier, error={"code": -32602, "message": "Unknown tool"})
                    continue
                arguments = params.get("arguments") or {}
                query = str(arguments.get("query", "")).strip()
                limit = arguments.get("limit", arguments.get("top_k", 5))
                results = search(ROOT, query, int(limit), arguments.get("category"))
                payload = {"query": query, "count": len(results), "results": results, "degraded": False}
                response(identifier, {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}], "isError": False})
            elif method == "ping":
                response(identifier, {})
            elif method in {"notifications/initialized", "notifications/cancelled"}:
                continue
            elif identifier is not None:
                response(identifier, error={"code": -32601, "message": f"Method not found: {method}"})
        except Exception as error:
            response(request.get("id") if isinstance(request, dict) else None, error={"code": -32603, "message": str(error)})


if __name__ == "__main__":
    main()
