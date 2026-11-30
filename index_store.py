import json
import re
import sqlite3
from pathlib import Path

CHUNKS_PATH = Path("data/processed/chunks.jsonl")
DB_PATH = Path("data/processed/index.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY,
    page INTEGER NOT NULL,
    start INTEGER NOT NULL,
    text TEXT NOT NULL
);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    text,
    content='chunks',
    content_rowid='id'
);
"""


def build(chunks_path: Path = CHUNKS_PATH, db_path: Path = DB_PATH) -> int:
    rows = [json.loads(line) for line in chunks_path.open(encoding="utf-8")]
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    try:
        con.executescript(SCHEMA)
        con.execute("DELETE FROM chunks")
        con.executemany(
            "INSERT INTO chunks (id, page, start, text) VALUES (?, ?, ?, ?)",
            [(c["id"], c["page"], c["start"], c["text"]) for c in rows],
        )
        con.execute("INSERT INTO chunks_fts(chunks_fts) VALUES('rebuild')")
        con.commit()
    finally:
        con.close()
    return len(rows)


def to_match_query(question: str) -> str:
    words = re.findall(r"[a-z0-9]+", question.lower())
    return " OR ".join(words)


def search(question: str, db_path: Path = DB_PATH, top_k: int = 3) -> list[dict]:
    con = sqlite3.connect(db_path)
    try:
        cur = con.execute(
            """
            SELECT c.id, c.page, c.text, bm25(chunks_fts) AS rank
            FROM chunks_fts
            JOIN chunks c ON c.id = chunks_fts.rowid
            WHERE chunks_fts MATCH ?
            ORDER BY rank
            LIMIT ?
            """,
            (to_match_query(question), top_k),
        )
        return [{"id": r[0], "page": r[1], "text": r[2], "score": r[3]} for r in cur]
    finally:
        con.close()


if __name__ == "__main__":
    count = build()
    print(f"indexed {count} chunks into {DB_PATH}")
    for hit in search("What are joint supervisory teams?"):
        print(f"[bm25 {hit['score']:.2f}] page {hit['page']}: {hit['text'][:160]}...")
