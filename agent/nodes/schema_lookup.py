"""Node 1 — Schema Lookup.

Query ChromaDB with the user's question (Chroma embeds it with its local model)
and return the top-k schema descriptions as context for the Text2SQL node.
"""
from agent.state import AgentState
from db.chroma_client import get_collection

TOP_K = 5


def schema_lookup(state: AgentState) -> AgentState:
    question = state["question"]
    col = get_collection()
    res = col.query(query_texts=[question], n_results=TOP_K)
    docs = res.get("documents", [[]])[0]
    return {"schema_context": docs}
