"""Node 5 — Summary.

Hand Gemini the original question + raw rows; get a natural-language answer.
"""
import json

from agent.llm import generate
from agent.state import AgentState

_PROMPT = """Answer the user's question in 1-3 natural sentences using ONLY the data rows.
Be specific (names, numbers). Format money in rupees (₹) when relevant.
If the rows are empty, say no matching data was found.

Question: {question}

Rows (JSON):
{rows}
"""


def summary(state: AgentState) -> AgentState:
    if state.get("exec_error"):
        return {"summary": f"The query ran but failed: {state['exec_error']}"}

    rows = state.get("rows", [])
    prompt = _PROMPT.format(question=state["question"],
                            rows=json.dumps(rows, default=str)[:6000])
    return {"summary": generate(prompt)}
