"""ChromaDB persistent client (embedded — no server). One collection: schema_docs.

Embeddings use Chroma's built-in local model (DefaultEmbeddingFunction, an ONNX
all-MiniLM that runs offline). No API key, no network at query time.
"""
import os

import chromadb
from chromadb.utils import embedding_functions
from dotenv import load_dotenv

load_dotenv()

COLLECTION = "schema_docs"
CHROMA_PATH = os.getenv("CHROMA_PATH", "./chroma_store")

_client = chromadb.PersistentClient(path=CHROMA_PATH)
_embed_fn = embedding_functions.DefaultEmbeddingFunction()


def get_collection():
    """Return (creating if needed) the schema_docs collection with the local embedder."""
    return _client.get_or_create_collection(name=COLLECTION, embedding_function=_embed_fn)
