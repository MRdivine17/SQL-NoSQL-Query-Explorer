r"""Wire the five nodes into a LangGraph StateGraph with a validation branch.

Flow:
  schema_lookup -> text2sql -> validation --(ok)--> execution -> summary -> END
                                         \--(rejected)--> error_output -> END
"""
from langgraph.graph import END, StateGraph

from agent.state import AgentState
from agent.nodes.schema_lookup import schema_lookup
from agent.nodes.text2sql import text2sql
from agent.nodes.validation import validation
from agent.nodes.execution import execution
from agent.nodes.summary import summary
from agent.nodes.error_output import error_output


def build_graph():
    g = StateGraph(AgentState)

    g.add_node("schema_lookup", schema_lookup)
    g.add_node("text2sql", text2sql)
    g.add_node("validation", validation)
    g.add_node("execution", execution)
    g.add_node("summary", summary)
    g.add_node("error_output", error_output)

    g.set_entry_point("schema_lookup")
    g.add_edge("schema_lookup", "text2sql")
    g.add_edge("text2sql", "validation")

    # Conditional edge — the safety gate. No path to execution unless "ok".
    g.add_conditional_edges(
        "validation",
        lambda state: state["validation_status"],
        {"ok": "execution", "rejected": "error_output"},
    )

    g.add_edge("execution", "summary")
    g.add_edge("summary", END)
    g.add_edge("error_output", END)

    return g.compile()


# Compile once at import; reused by the API.
AGENT = build_graph()


def run_agent(question: str, engine: str = "sql") -> AgentState:
    """Invoke the agent end-to-end and return the final state."""
    return AGENT.invoke({"question": question, "engine": engine})


def stream_agent(question: str, engine: str = "sql"):
    """Stream node-by-node. Yields (node_name, merged_state_so_far) after each
    node completes, so the UI can show a live pipeline progress tracker.
    """
    merged: AgentState = {"question": question, "engine": engine}
    for chunk in AGENT.stream({"question": question, "engine": engine},
                              stream_mode="updates"):
        # chunk == {node_name: state_delta}
        for node_name, delta in chunk.items():
            if delta:
                merged.update(delta)
            yield node_name, dict(merged)
