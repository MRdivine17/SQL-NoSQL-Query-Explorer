"""Node 2 — Text2SQL.

Feed Gemini the question + schema context. Output a raw query string only.
 - engine == "sql"  -> a single PostgreSQL SELECT statement
 - engine == "nosql" -> a JSON object {"collection": ..., "pipeline": [...]} for Mongo
"""
import datetime

from agent.llm import generate
from agent.state import AgentState

_SQL_PROMPT = """You are a PostgreSQL expert. Write ONE SQL query that answers the question.

Today's date is {today}. "Last month" means the previous calendar month.

Schema context:
{context}

Tables: products(product_id, name, category, price),
employees(employee_id, name, department, hire_date),
sales(sale_id, product_id, employee_id, quantity, total_amount, sale_date).

Question: {question}

Rules:
- Return ONLY the SQL. No markdown fences, no explanation.
- SELECT queries only.
- Always select the relevant aggregated metric(s) alongside the entity (e.g. the
  name AND SUM(total_amount) AS total_revenue and COUNT(*) AS num_sales), so the
  answer is meaningful — never return a bare name with no numbers.
"""

_MONGO_PROMPT = """You are a MongoDB expert. Write ONE aggregation pipeline that answers the question.

Today's date is {today}. "Last month" means the previous calendar month.

Schema context:
{context}

Collections mirror these fields:
products(product_id, name, category, price),
employees(employee_id, name, department, hire_date),
sales(sale_id, product_id, employee_id, quantity, total_amount, sale_date).
Use $lookup to join (localField/foreignField on the *_id fields). Dates are ISODate.

Question: {question}

Rules:
- Return ONLY a JSON object: {{"collection": "<start_collection>", "pipeline": [ ... ]}}
- No markdown fences, no explanation.
- Read-only stages only ($match,$group,$lookup,$sort,$limit,$project,$unwind). Never $out or $merge.
- For dates use ISO strings like {{"$date": "2026-05-01T00:00:00Z"}}.
"""


def _clean(text: str) -> str:
    """Strip accidental markdown fences."""
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[-1]
        if t.endswith("```"):
            t = t.rsplit("```", 1)[0]
    return t.strip()


def text2sql(state: AgentState) -> AgentState:
    engine = state.get("engine", "sql")
    context = "\n".join(f"- {d}" for d in state.get("schema_context", []))
    today = datetime.date.today().isoformat()

    template = _MONGO_PROMPT if engine == "nosql" else _SQL_PROMPT
    prompt = template.format(today=today, context=context, question=state["question"])

    return {"query": _clean(generate(prompt))}
