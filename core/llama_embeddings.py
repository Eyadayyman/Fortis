"""Torch-free embeddings using llama.cpp and a small GGUF model.

Added because Windows Smart App Control blocks torch_python.dll,
so the default sentence-transformers backend cannot load.
"""
import os
from functools import lru_cache
from typing import List

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_PATH = os.path.join(_ROOT, "models", "bge-small-en-v1.5-q8_0.gguf")


@lru_cache(maxsize=1)
def _get_llama():
    from llama_cpp import Llama
    path = os.getenv("EMBEDDING_GGUF_PATH", DEFAULT_PATH)
    return Llama(model_path=path, embedding=True, verbose=False)


def embed_texts_llama(texts: List[str]) -> List[List[float]]:
    return _get_llama().embed(texts, normalize=True)