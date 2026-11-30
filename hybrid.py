from index_store import search as keyword_search
from qdrant_store import search as vector_search

K = 60


def fuse(question: str, top_k: int = 5, pool: int = 10) -> list[dict]:
    fused: dict[int, dict] = {}
    for name, results in (("keyword", keyword_search(question, top_k=pool)), ("vector", vector_search(question, top_k=pool))):
        for rank, hit in enumerate(results, start=1):
            entry = fused.setdefault(
                hit["id"], {"id": hit["id"], "page": hit["page"], "text": hit["text"], "score": 0.0, "found_by": []}
            )
            entry["score"] += 1 / (K + rank)
            entry["found_by"].append(f"{name}:{rank}")
    return sorted(fused.values(), key=lambda h: h["score"], reverse=True)[:top_k]


if __name__ == "__main__":
    for hit in fuse("How are big banks supervised?"):
        print(f"[rrf {hit['score']:.4f}] ranks {hit['found_by']} page {hit['page']}: {hit['text'][:140]}...")
