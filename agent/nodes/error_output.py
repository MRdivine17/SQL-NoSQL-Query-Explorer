"""Error node — terminal path when validation rejects the query."""
from agent.state import AgentState


def error_output(state: AgentState) -> AgentState:
    reason = state.get("validation_reason", "Query rejected.")
    return {"error": f"Query rejected by validation: {reason}"}
