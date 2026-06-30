"""MongoDB connection helpers (NoSQL backend). Pure pymongo — no LLM here."""
import os

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

_client = None


def get_db():
    """Return the Mongo database handle (lazy singleton client)."""
    global _client
    if _client is None:
        uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
        _client = MongoClient(uri)
    return _client[os.getenv("MONGO_DB", "sql_explorer")]


def run_pipeline(collection: str, pipeline: list[dict]) -> list[dict]:
    """Run a read-only aggregation pipeline and return documents.

    Caller validates the pipeline first (see validation node). _id is dropped
    from output rows for clean JSON.
    """
    db = get_db()
    rows = list(db[collection].aggregate(pipeline))
    for r in rows:
        r.pop("_id", None)
    return rows
