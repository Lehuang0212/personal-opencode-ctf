from __future__ import annotations

import hashlib
import re
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    source TEXT PRIMARY KEY,
    category TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    title TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    category TEXT NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    tokens TEXT NOT NULL
);
"""
CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
WORD = re.compile(r"[a-zA-Z0-9_][a-zA-Z0-9_.+/-]{1,80}")


def tokenize(text: str) -> list[str]:
    tokens = {match.group(0).lower().strip("./-_") for match in WORD.finditer(text)}
    tokens.discard("")
    cjk_runs = re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]+", text)
    for run in cjk_runs:
        if len(run) == 1:
            tokens.add(run)
        else:
            tokens.update(run[index:index + 2] for index in range(len(run) - 1))
    return sorted(tokens)


def split_chunks(text: str, maximum: int = 5000) -> list[tuple[str, str]]:
    lines = text.splitlines()
    title = next((line.lstrip("# ").strip() for line in lines if line.startswith("# ")), "Untitled")
    sections: list[tuple[str, list[str]]] = []
    heading = title
    buffer: list[str] = []
    for line in lines:
        if line.startswith("## ") and buffer:
            sections.append((heading, buffer))
            heading = line.lstrip("# ").strip()
            buffer = []
        else:
            buffer.append(line)
    if buffer:
        sections.append((heading, buffer))

    result: list[tuple[str, str]] = []
    for section_title, section_lines in sections:
        body = "\n".join(section_lines).strip()
        if not body:
            continue
        for start in range(0, len(body), maximum):
            piece = body[start:start + maximum]
            if piece.strip():
                result.append((section_title, piece))
    return result


def connect(root: Path) -> sqlite3.Connection:
    data = root / "cybersec"
    data.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(data / "index.sqlite3")
    connection.row_factory = sqlite3.Row
    connection.executescript(SCHEMA)
    connection.execute(
        "CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(tokens, content='chunks', content_rowid='rowid', tokenize='unicode61')"
    )
    return connection


def build(root: Path) -> dict[str, int]:
    sources = root / "sources"
    connection = connect(root)
    files = sorted(sources.rglob("*.md"))
    seen: set[str] = set()
    documents = 0
    chunk_count = 0
    with connection:
        for file in files:
            source = file.relative_to(sources).as_posix()
            seen.add(source)
            raw = file.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            text = raw.decode("utf-8")
            category = file.relative_to(sources).parts[0] if len(file.relative_to(sources).parts) > 1 else "general"
            title = next((line.lstrip("# ").strip() for line in text.splitlines() if line.startswith("# ")), file.stem)
            previous = connection.execute("SELECT sha256 FROM documents WHERE source = ?", (source,)).fetchone()
            if previous and previous["sha256"] == digest:
                documents += 1
                chunk_count += connection.execute("SELECT count(*) FROM chunks WHERE source = ?", (source,)).fetchone()[0]
                continue
            old_rows = connection.execute("SELECT rowid FROM chunks WHERE source = ?", (source,)).fetchall()
            connection.executemany("DELETE FROM chunks_fts WHERE rowid = ?", [(row[0],) for row in old_rows])
            connection.execute("DELETE FROM chunks WHERE source = ?", (source,))
            connection.execute(
                "INSERT OR REPLACE INTO documents(source, category, sha256, title) VALUES (?, ?, ?, ?)",
                (source, category, digest, title),
            )
            documents += 1
            for number, (section, content) in enumerate(split_chunks(text), 1):
                chunk_id = f"{source}#{number:04d}"
                tokens = " ".join(tokenize(section + "\n" + content))
                cursor = connection.execute(
                    "INSERT INTO chunks(chunk_id, source, category, title, content, tokens) VALUES (?, ?, ?, ?, ?, ?)",
                    (chunk_id, source, category, section, content, tokens),
                )
                connection.execute("INSERT INTO chunks_fts(rowid, tokens) VALUES (?, ?)", (cursor.lastrowid, tokens))
                chunk_count += 1
        stale = connection.execute("SELECT source FROM documents").fetchall()
        for row in stale:
            if row["source"] in seen:
                continue
            old_rows = connection.execute("SELECT rowid FROM chunks WHERE source = ?", (row["source"],)).fetchall()
            connection.executemany("DELETE FROM chunks_fts WHERE rowid = ?", [(item[0],) for item in old_rows])
            connection.execute("DELETE FROM chunks WHERE source = ?", (row["source"],))
            connection.execute("DELETE FROM documents WHERE source = ?", (row["source"],))
    connection.close()
    return {"documents": documents, "chunks": chunk_count}


def search(root: Path, query: str, limit: int = 5, category: str | None = None) -> list[dict[str, object]]:
    terms = tokenize(query)
    if not terms:
        return []
    connection = connect(root)
    if not connection.execute("SELECT count(*) FROM chunks").fetchone()[0]:
        connection.close()
        build(root)
        connection = connect(root)
    match = " OR ".join('"' + term.replace('"', '') + '"' for term in terms)
    sql = """
        SELECT c.chunk_id, c.source, c.category, c.title, c.content, c.tokens,
               bm25(chunks_fts) AS rank
        FROM chunks_fts JOIN chunks c ON c.rowid = chunks_fts.rowid
        WHERE chunks_fts MATCH ?
    """
    parameters: list[object] = [match]
    if category and category != "auto":
        sql += " AND c.category = ?"
        parameters.append(category)
    sql += " ORDER BY rank LIMIT ?"
    parameters.append(max(1, min(int(limit), 20)))
    rows = connection.execute(sql, parameters).fetchall()
    connection.close()
    return [
        {
            "chunk_id": row["chunk_id"],
            "source": row["source"],
            "category": row["category"],
            "title": row["title"],
            "score": round(len(set(terms) & set(row["tokens"].split())) / len(set(terms)), 6),
            "rank": float(row["rank"]),
            "text": row["content"],
        }
        for row in rows
    ]
