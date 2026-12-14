"""Opt-in, local static embedding search for small workspaces."""
from functools import lru_cache
import os
from pathlib import Path


@lru_cache(maxsize=1)
def _encoder():
    path = os.getenv("MIRSAD_MODEL")
    if not path or not Path(path).is_dir():
        raise ValueError("Set MIRSAD_MODEL to a local Model2Vec directory")
    try:
        from model2vec import StaticModel
    except ImportError as exc:
        raise RuntimeError("Install mirsad-mcp with the semantic extra") from exc
    return StaticModel.from_pretrained(str(Path(path).resolve()))


def similarities(query, documents):
    if not query.strip() or not documents:
        return []
    encoder = _encoder()
    import numpy as np
    embeddings = encoder.encode([query, *documents])
    vectors = embeddings / np.maximum(np.linalg.norm(embeddings, axis=1, keepdims=True), 1e-12)
    return vectors[1:] @ vectors[0]
