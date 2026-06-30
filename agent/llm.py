"""LLM wrapper — Gemini 2.5 Flash via OpenRouter (OpenAI-compatible API).

OpenRouter speaks the OpenAI chat-completions protocol, so we use the `openai`
SDK pointed at OpenRouter's base URL. Embeddings are NOT done here — OpenRouter
is chat-only; ChromaDB uses its own local embedding model (see chroma_client).
"""
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

_API_KEY = os.getenv("OPENROUTER_API_KEY")
CHAT_MODEL = os.getenv("OPENROUTER_MODEL", "google/gemini-2.5-flash")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

if not _API_KEY:
    raise RuntimeError("OPENROUTER_API_KEY not set. Copy .env.example to .env and fill it in.")

client = OpenAI(api_key=_API_KEY, base_url=BASE_URL)


def generate(prompt: str) -> str:
    """Single-shot text generation. Returns the model's text response."""
    resp = client.chat.completions.create(
        model=CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    return (resp.choices[0].message.content or "").strip()
