"""Local embeddings via fastembed (ONNX runtime, no torch).

Copied and trimmed from enterprise-rag-assistant/app/services/embeddings.py.
"""

from functools import lru_cache

from fastembed import TextEmbedding

from assistant.config import EMBEDDING_MODEL


@lru_cache(maxsize=1)
def get_embedder() -> TextEmbedding:
    return TextEmbedding(model_name=EMBEDDING_MODEL)


def embed_texts(texts: list[str]) -> list[list[float]]:
    model = get_embedder()
    return [vec.tolist() for vec in model.embed(texts)]


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]


@lru_cache(maxsize=1)
def embedding_dim() -> int:
    return len(embed_query("dimension probe"))
