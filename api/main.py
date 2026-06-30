"""FastAPI backend for the NL -> SQL/NoSQL agent.

Single endpoint drives the LangGraph agent against either Postgres (SQL) or
Mongo (NoSQL), selected per-request via the `engine` field.

Run:  uvicorn api.main:app --reload
"""
import json
from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agent.graph import run_agent, stream_agent

app = FastAPI(title="NL → SQL/NoSQL Query Explorer")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str
    engine: Literal["sql", "nosql"] = "sql"


class AskResponse(BaseModel):
    engine: str
    query: str | None = None
    rows: list[dict] = []
    summary: str | None = None
    error: str | None = None
    validation_status: str | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    """Run the full agent and return generated query + raw rows + NL summary."""
    state = run_agent(req.question, req.engine)
    return AskResponse(
        engine=req.engine,
        query=state.get("query"),
        rows=state.get("rows", []),
        summary=state.get("summary"),
        error=state.get("error") or state.get("exec_error"),
        validation_status=state.get("validation_status"),
    )


@app.post("/ask/stream")
def ask_stream(req: AskRequest):
    """Server-Sent Events: emit one event per pipeline node as it completes,
    then a final event with the full result. Powers the live progress tracker.
    """
    def gen():
        final_state = {}
        for node_name, state in stream_agent(req.question, req.engine):
            final_state = state
            yield "data: " + json.dumps({"node": node_name}) + "\n\n"
        yield "data: " + json.dumps({
            "final": {
                "engine": req.engine,
                "query": final_state.get("query"),
                "rows": final_state.get("rows", []),
                "summary": final_state.get("summary"),
                "error": final_state.get("error") or final_state.get("exec_error"),
                "validation_status": final_state.get("validation_status"),
                "validation_reason": final_state.get("validation_reason"),
            }
        }) + "\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")
