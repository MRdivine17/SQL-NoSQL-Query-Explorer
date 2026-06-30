"""Node 3 — Validation.

Two layers of defense:
 1. A hard, non-LLM regex guard that blocks destructive operations outright.
 2. A Gemini review pass for syntax / intent ("is this safe and valid?").

Sets state["validation_status"] = "ok" | "rejected". The graph's conditional
edge routes "rejected" to the error node — there is NO path to execution unless
this node approves.
"""
import re

from agent.llm import generate
from agent.state import AgentState

# Layer 1: destructive keyword guard (whole-word, case-insensitive).
_BANNED_SQL = re.compile(
    r"\b(DROP|DELETE|TRUNCATE|UPDATE|INSERT|ALTER|CREATE|GRANT|REVOKE|REPLACE)\b",
    re.IGNORECASE,
)
_BANNED_MONGO = re.compile(
    r"\$(out|merge)\b|\b(drop|deleteOne|deleteMany|remove|insert|update|replace)\b",
    re.IGNORECASE,
)

_REVIEW_PROMPT = """Review this {engine} query. Reply with EXACTLY one line:
- "OK" if it is syntactically valid AND read-only (no data modification).
- "REJECT: <reason>" otherwise.

Query:
{query}
"""


def validation(state: AgentState) -> AgentState:
    engine = state.get("engine", "sql")
    query = state.get("query", "")
    banned = _BANNED_MONGO if engine == "nosql" else _BANNED_SQL

    # Layer 1 — hard guard.
    if banned.search(query):
        return {"validation_status": "rejected",
                "validation_reason": "Destructive or write operation detected — blocked."}

    # SQL must be a SELECT.
    if engine == "sql" and not query.lstrip().upper().startswith(("SELECT", "WITH")):
        return {"validation_status": "rejected",
                "validation_reason": "Only SELECT queries are allowed."}

    # Layer 2 — LLM review.
    verdict = generate(_REVIEW_PROMPT.format(engine=engine.upper(), query=query))
    if verdict.strip().upper().startswith("OK"):
        return {"validation_status": "ok", "validation_reason": ""}

    reason = verdict.split(":", 1)[-1].strip() if ":" in verdict else verdict.strip()
    return {"validation_status": "rejected", "validation_reason": reason}
