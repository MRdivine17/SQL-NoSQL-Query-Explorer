"""Node 4 — Execution. Pure Python, no LLM.

Runs the validated query against the chosen backend and returns raw rows.
 - sql   -> psycopg2 against Postgres
 - nosql -> pymongo aggregation against Mongo
"""
import json
import re

from agent.state import AgentState
from db.postgres import run_query
from db.mongo import run_pipeline


def _decode_mongo_dates(obj):
    """Turn {"$date": "..."} markers into ISO strings pymongo accepts as datetimes."""
    from datetime import datetime
    if isinstance(obj, dict):
        if set(obj.keys()) == {"$date"}:
            return datetime.fromisoformat(obj["$date"].replace("Z", "+00:00"))
        return {k: _decode_mongo_dates(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_decode_mongo_dates(v) for v in obj]
    return obj


def execution(state: AgentState) -> AgentState:
    engine = state.get("engine", "sql")
    query = state["query"]
    try:
        if engine == "nosql":
            spec = _decode_mongo_dates(json.loads(query))
            rows = run_pipeline(spec["collection"], spec["pipeline"])
        else:
            rows = run_query(query)
        # JSON-safe (Decimal, date -> str)
        return {"rows": json.loads(json.dumps(rows, default=str))}
    except Exception as e:
        return {"exec_error": str(e), "rows": []}
