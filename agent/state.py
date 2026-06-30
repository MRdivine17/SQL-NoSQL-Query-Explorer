"""Shared LangGraph state object passed between all nodes."""
from typing import Literal, TypedDict


class AgentState(TypedDict, total=False):
    # Input
    question: str                       # user's natural-language question
    engine: Literal["sql", "nosql"]     # which backend to target

    # Node 1 — Schema Lookup
    schema_context: list[str]           # top-k schema descriptions from ChromaDB

    # Node 2 — Text2SQL
    query: str                          # raw SQL string, OR Mongo query JSON

    # Node 3 — Validation
    validation_status: Literal["ok", "rejected"]
    validation_reason: str              # why rejected (or "" if ok)

    # Node 4 — Execution
    rows: list[dict]                    # raw result rows
    exec_error: str                     # set if execution itself failed

    # Node 5 — Summary
    summary: str                        # natural-language answer

    # Error output path
    error: str                          # surfaced to the user
