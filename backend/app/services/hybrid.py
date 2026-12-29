"""按生效文档快照增量同步。向量服务故障时保留关键词结果。"""
import hashlib
import logging
from functools import lru_cache
from threading import Lock

import httpx
from app.core.config import get_settings
from app.services.retrieval import fragments, rank

lock = Lock()


@lru_cache(maxsize=16)
def collection(scope="all"):
    import chromadb
    from chromadb.config import Settings
    s = get_settings()
    client = chromadb.HttpClient(host=s.chroma_host, port=s.chroma_port,
                                 settings=Settings(anonymized_telemetry=False))
    key = hashlib.sha256((s.embedding_model_name + scope).encode() if scope != "all" else s.embedding_model_name.encode()).hexdigest()[:12]
    return client.get_or_create_collection("qa_" + key, metadata={"hnsw:space": "cosine"},
                                           embedding_function=None)


def embed(texts):
    s = get_settings()
    r = httpx.post(s.model_gateway_base_url.rstrip("/") + "/embeddings",
                   headers={"Authorization": "Bearer " + s.model_gateway_api_key},
                   json={"model": s.embedding_model_name, "input": texts}, timeout=12)
    r.raise_for_status()
    return [d["embedding"] for d in sorted(r.json()["data"], key=lambda d: d["index"])]


def pieces_for(rows):
    pieces = {}
    for row in rows:
        for piece in fragments(row["content"]):
            key = hashlib.sha256(str((row["id"], row["title"], piece)).encode()).hexdigest()
            pieces[key] = (row, piece)
    return pieces


def sync_index(rows):
    pieces = pieces_for(rows)
    with lock:
        store = collection("shared-v2")
        existing = set(store.get(include=[])["ids"])
        stale = existing - pieces.keys()
        if stale:
            store.delete(ids=list(stale))
        missing = list(pieces.keys() - existing)
        for start in range(0, len(missing), 10):
            batch = missing[start:start+10]
            vectors = embed([pieces[k][0]["title"] + " " + pieces[k][1] for k in batch])
            store.upsert(ids=batch, embeddings=vectors,
                         metadatas=[{"doc": pieces[k][0]["id"]} for k in batch])


def semantic(query, rows, scope="all"):
    pieces = pieces_for(rows)
    if not pieces:
        return []
    store = collection("shared-v2")
    if store.count():
        result = store.query(query_embeddings=embed([query]), n_results=min(25, len(pieces)),
                             where={"doc": {"$in": [r["id"] for r in rows]}}, include=["distances"])
    else:
        return []
    return [(pieces[k], 1 - dist) for k, dist in zip(result["ids"][0], result["distances"][0])
            if k in pieces]


def search(query, rows, scope="all"):
    ranked = rank(query, rows)
    if not rows:
        return [], "关键词"
    try:
        vectors = semantic(query, rows, scope)
    except Exception as exc:
        logging.getLogger(__name__).warning("向量检索不可用 %s", type(exc).__name__)
        return ranked, "关键词（向量服务不可用）"
    merged = {r["id"]: r for r in ranked}
    seen = set()
    for (row, piece), sim in vectors:
        key = row["id"]
        if key in seen or sim < 0.55:
            continue
        seen.add(key)
        prior = merged.get(key)
        score = min(1, 0.55 * (prior["score"] if prior else 0) + 0.45 * sim)
        merged[key] = {**row, "snippet": prior["snippet"] if prior and prior["score"] >= sim else piece,
                       "score": round(max(score, prior["score"] if prior else 0), 2)}
    if not vectors:
        return ranked, "关键词（索引待同步或无向量匹配）"
    return sorted(merged.values(), key=lambda r: -r["score"])[:20], "关键词 + Chroma 向量"
