import json
import os
from pathlib import Path

from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from llm import embed_texts

load_dotenv()

CHUNKS_PATH = Path("data/processed/chunks.jsonl")
COLLECTION = "finreg_chunks"
VECTOR_SIZE = 1024
BATCH_SIZE = 32

client = QdrantClient(url=os.environ["QDRANT_URL"], api_key=os.environ["QDRANT_API_KEY"])


def recreate_collection() -> None:
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    client.create_collection(
        collection_name=COLLECTION,
        vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
    )


def upload(chunks_path: Path = CHUNKS_PATH) -> int:
    chunks = [json.loads(line) for line in chunks_path.open(encoding="utf-8")]
    for start in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[start:start + BATCH_SIZE]
        vectors = embed_texts([c["text"] for c in batch])
        points = [
            PointStruct(id=c["id"], vector=v, payload={"page": c["page"], "text": c["text"]})
            for c, v in zip(batch, vectors)
        ]
        client.upsert(collection_name=COLLECTION, points=points)
        print(f"uploaded {start + len(batch)} / {len(chunks)}")
    return len(chunks)


def search(question: str, top_k: int = 3) -> list[dict]:
    vector = embed_texts([question])[0]
    hits = client.query_points(collection_name=COLLECTION, query=vector, limit=top_k).points
    return [{"id": h.id, "score": h.score, "page": h.payload["page"], "text": h.payload["text"]} for h in hits]


if __name__ == "__main__":
    recreate_collection()
    print(f"uploaded {upload()} vectors")
    for hit in search("How are big banks supervised?"):
        print(f"[cosine {hit['score']:.3f}] page {hit['page']}: {hit['text'][:160]}...")
