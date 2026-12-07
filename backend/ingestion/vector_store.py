"""The vector DB: one ChromaDB per repo with 4 collections (code, docs, images, logs_sql)."""

import hashlib
import json
import math
import re

import chromadb

from .common import Chunk, Segment
from .config import Settings

# ---------------------------------------------------------------- embeddings


class LocalEmbedder:
    """all-MiniLM-L6-v2 running on this machine (downloads ~80 MB once, no API key)."""

    name = "local"

    def __init__(self):
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
        self._model = DefaultEmbeddingFunction()

    def __call__(self, texts: list[str]) -> list[list[float]]:
        return [[float(x) for x in vector] for vector in self._model(texts)]


class HashEmbedder:
    """Offline mock: hashes words into a 384-number vector. Good for tests, weak for meaning."""

    name = "hash"

    def __call__(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            vector = [0.0] * 384
            for word in re.findall(r"[a-z0-9]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", text).lower()):
                vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % 384] += 1.0
            norm = math.sqrt(sum(v * v for v in vector)) or 1.0
            vectors.append([v / norm for v in vector])
        return vectors


def get_embedder(name: str):
    return HashEmbedder() if name == "hash" else LocalEmbedder()


# ---------------------------------------------------------------- vector store


class VectorStore:
    def __init__(self, repo_id: str, settings: Settings | None = None):
        settings = settings or Settings()
        self.repo_dir = settings.data_dir / "repos" / repo_id
        self.repo_dir.mkdir(parents=True, exist_ok=True)

        # query with the same embedder the repo was indexed with (saved in manifest.json)
        manifest = self.repo_dir / "manifest.json"
        embedder_name = json.loads(manifest.read_text())["embeddings"] if manifest.exists() else settings.embeddings
        self.embed = get_embedder(embedder_name)

        self.client = chromadb.PersistentClient(path=str(self.repo_dir / "chroma"))
        for segment in Segment:  # make sure all 4 collections exist
            self.collection(segment)

    def collection(self, segment: Segment):
        return self.client.get_or_create_collection(f"codesense_{segment.value}", metadata={"hnsw:space": "cosine"})

    def clear(self, segment: Segment) -> None:
        self.client.delete_collection(f"codesense_{segment.value}")
        self.collection(segment)

    def add(self, segment: Segment, chunks: list[Chunk], repo_id: str, commit: str = "", batch: int = 64) -> None:
        collection = self.collection(segment)
        for i in range(0, len(chunks), batch):
            part = chunks[i:i + batch]
            collection.upsert(
                ids=[c.id for c in part],
                embeddings=self.embed([c.embed_text() for c in part]),
                documents=[c.text for c in part],
                metadatas=[c.metadata(repo_id, commit) for c in part],
            )

    def search(self, query: str, segments: list[Segment] | None = None, k: int = 5) -> list[dict]:
        """Semantic search in one or more segments. Returns the best k hits overall."""
        vector = self.embed([query])[0]
        hits = []
        for segment in segments or list(Segment):
            collection = self.collection(segment)
            if collection.count() == 0:
                continue
            result = collection.query(query_embeddings=[vector], n_results=min(k, collection.count()))
            for cid, text, meta, distance in zip(result["ids"][0], result["documents"][0],
                                                 result["metadatas"][0], result["distances"][0]):
                hits.append({"id": cid, "score": round(1 - distance, 4), "location": meta["location"],
                             "text": text, "metadata": meta})
        return sorted(hits, key=lambda h: h["score"], reverse=True)[:k]

    def get(self, chunk_ids: list[str]) -> list[dict]:
        """Map evidence IDs (cited by the AI) back to their text and path:line."""
        found = []
        for segment in Segment:
            result = self.collection(segment).get(ids=chunk_ids)
            for cid, text, meta in zip(result["ids"], result["documents"], result["metadatas"]):
                found.append({"id": cid, "location": meta["location"], "text": text, "metadata": meta})
        return found

    def count(self) -> dict[str, int]:
        return {segment.value: self.collection(segment).count() for segment in Segment}
