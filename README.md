# LUMEN — Natural-Language SQL / NoSQL Query Explorer

> A data-analyst sidekick. Non-technical managers ask plain-English questions about
> business performance; a **LangGraph + Gemini** agent retrieves schema context, writes
> the query, **validates it for safety**, executes it on a containerized **PostgreSQL** or
> **MongoDB**, and explains the result — every step shown live.

**Deliverable example:**
> *"Who was our top-performing salesperson last month?"*
> → generated SQL · raw data row · natural-language summary
> → **"Christine Wright was your top-performing salesperson last month, with a total revenue of ₹162,003.40 from 1 sale."**

A 10-slide explainer deck lives at [`docs/Lumen_Query_Explorer_Deck.pdf`](docs/Lumen_Query_Explorer_Deck.pdf).

---

## Table of contents
1. [What it does](#1-what-it-does)
2. [Architecture](#2-architecture)
3. [What is LangGraph? (the core concept)](#3-what-is-langgraph-the-core-concept)
4. [The 5-node pipeline](#4-the-5-node-pipeline)
5. [The validation safety gate](#5-the-validation-safety-gate)
6. [Data layers — where data & search live](#6-data-layers--where-data--search-live)
7. [Where every piece of code lives](#7-where-every-piece-of-code-lives)
8. [Request lifecycle (end-to-end)](#8-request-lifecycle-end-to-end)
9. [Setup & run](#9-setup--run)
10. [API reference](#10-api-reference)
11. [Troubleshooting](#11-troubleshooting)

---

## 1. What it does

| | |
|---|---|
| **Problem** | Managers know the questions; they don't know SQL. Raw DB access is unsafe (one `DROP` can wipe data), and even a correct query returns cryptic rows, not an answer. |
| **Solution** | Ask in English → the agent securely translates intent into a real query → a safety node blocks destructive commands → it runs on a containerized DB → Gemini explains the rows. |
| **Engines** | Toggle between **PostgreSQL (SQL)** and **MongoDB (NoSQL)** — same questions, same UI. |

---

## 2. Architecture

```
 Streamlit UI ──POST /ask/stream (SSE)──► FastAPI ──► LangGraph Agent ──► query + rows + answer
   (app.py)                               (api/main.py)   (agent/graph.py)

                       the agent calls three services:
   ┌────────────────────────┬──────────────────────────┬────────────────────────────┐
   │ ChromaDB (vector DB)   │ Gemini 2.5 Flash (LLM)    │ PostgreSQL / MongoDB        │
   │ schema descriptions,   │ via OpenRouter — writes,  │ containerized data,         │
   │ semantic column lookup │ validates, summarizes     │ executes the query          │
   └────────────────────────┴──────────────────────────┴────────────────────────────┘
```

The pipeline itself:

```
schema_lookup ─► text2sql ─► validation ──(ok)──► execution ─► summary ─► END
                                  │
                                  └──(rejected)──► error_output ─► END
```

The `validation → execution` link is a **conditional edge** — there is no path to
execution unless validation approves.

---

## 3. What is LangGraph? (the core concept)

LangGraph models an AI workflow as a **directed graph**. Three primitives:

| Primitive | Meaning | File |
|---|---|---|
| **State** | A typed dict (`AgentState`) carried through every node. Each node reads it and returns a *partial update* that LangGraph merges in. | `agent/state.py` |
| **Node** | A plain Python function: `state in → state-update out`. Five of them here. | `agent/nodes/*.py` |
| **Edge** | A directed link. Normal edges run in sequence; a **conditional edge** branches on the state. | `agent/graph.py` |

Why LangGraph instead of a single prompt or a plain chain:
- **Deterministic order** — each stage is explicit and inspectable.
- **Safety routing** — the graph *structurally* cannot reach execution unless validation says `ok`.
- **Streamable** — `AGENT.stream()` yields after each node, which powers the live progress tracker.

```python
# agent/graph.py — the graph is built once and reused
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
g.add_conditional_edges(
    "validation",
    lambda s: s["validation_status"],     # "ok" or "rejected"
    {"ok": "execution", "rejected": "error_output"},
)
g.add_edge("execution", "summary")
g.add_edge("summary", END)
```

---

## 4. The 5-node pipeline

| # | Node | File | Uses | What it does |
|---|------|------|------|--------------|
| 1 | **Schema Lookup** | `agent/nodes/schema_lookup.py` | ChromaDB | Embeds the question, semantic-searches the schema docs, returns the top-5 relevant table/column descriptions. |
| 2 | **Text2SQL** | `agent/nodes/text2sql.py` | Gemini | Feeds Gemini the question + schema context. Outputs a raw `SELECT` (SQL) or a Mongo aggregation pipeline (JSON). Generation only. |
| 3 | **Validation** | `agent/nodes/validation.py` | regex + Gemini | Two-layer safety check; sets `validation_status`. See §5. |
| 4 | **Execution** | `agent/nodes/execution.py` | psycopg2 / pymongo | **Pure Python, no LLM.** Runs the query and returns rows as a list of dicts. |
| 5 | **Summary** | `agent/nodes/summary.py` | Gemini | Hands Gemini the rows + original question; returns a natural-language answer. |

---

## 5. The validation safety gate

The most important design choice. **Two layers of defense:**

1. **Hard regex guard** (no LLM): blocks `DROP / DELETE / TRUNCATE / UPDATE / INSERT /
   ALTER` and Mongo `$out` / `$merge` outright. SQL must start with `SELECT`/`WITH`.
2. **Gemini review**: the model checks syntax and read-only intent, replying `OK` or
   `REJECT: <reason>`.

The node sets `state["validation_status"]`, and the **conditional edge** routes on it:

```python
g.add_conditional_edges(
    "validation",
    lambda s: s["validation_status"],
    {"ok": "execution", "rejected": "error_output"},
)
```

Because routing is part of the graph, a rejected query *cannot* reach execution.

**Verified:** `"delete all sales records"` → `rejected`, zero execution, no rows touched.

---

## 6. Data layers — where data & search live

| Store | Seeded by | Contents |
|---|---|---|
| **PostgreSQL** | `db/seed.py` | `products(product_id, name, category, price)`, `employees(employee_id, name, department, hire_date)`, `sales(sale_id, product_id, employee_id, quantity, total_amount, sale_date)` — ~100 rows each via **Faker**. |
| **MongoDB** | `db/seed_mongo.py` | Same 3 collections, mirrored from the Postgres seed so SQL and NoSQL answers match. |
| **ChromaDB** | `db/populate_chroma.py` | 16 plain-English schema descriptions (e.g. *"sales.total_amount is a NUMERIC column: revenue in rupees…"*). Embedded **locally** with an offline MiniLM model — no embedding API key needed. |

`agent/nodes/schema_lookup.py` queries ChromaDB so Gemini understands what each column
*means* before writing a query.

---

## 7. Where every piece of code lives

```
sql-explorer/
├── agent/
│   ├── llm.py              # Gemini client (OpenRouter, OpenAI-compatible) — generate()
│   ├── state.py            # AgentState (shared typed dict)
│   ├── graph.py            # StateGraph wiring + conditional edge + run_agent/stream_agent
│   └── nodes/
│       ├── schema_lookup.py   # node 1 — ChromaDB semantic search
│       ├── text2sql.py        # node 2 — Gemini generates query
│       ├── validation.py      # node 3 — safety gate
│       ├── execution.py       # node 4 — runs on Postgres/Mongo
│       ├── summary.py         # node 5 — Gemini summarizes
│       └── error_output.py    # rejected-path terminal node
├── db/
│   ├── postgres.py         # psycopg2 CONNECTION + run_query()
│   ├── mongo.py            # pymongo CONNECTION + run_pipeline()
│   ├── chroma_client.py    # ChromaDB client + local embedding function (SEARCH layer)
│   ├── seed.py             # seed Postgres (Faker)
│   ├── seed_mongo.py       # seed Mongo
│   └── populate_chroma.py  # schema descriptions -> embeddings
├── api/main.py             # FastAPI: /health, /ask, /ask/stream (SSE)
├── app.py                  # Streamlit UI (live tracker, SVG icons, dark theme)
├── setup.py                # one-shot: seed Postgres + Mongo + ChromaDB
├── scripts/gen_slides.py   # generates the PDF deck in docs/
├── docker-compose.yml      # PostgreSQL + MongoDB containers
├── requirements.txt
└── .env                    # secrets + connection config (copy from .env.example)
```

**Quick "where is X" index:**
- **DB connection code** → `db/postgres.py`, `db/mongo.py`
- **Semantic search / vectors** → `db/chroma_client.py`, `agent/nodes/schema_lookup.py`
- **LLM calls** → `agent/llm.py` (used by text2sql, validation, summary)
- **Graph wiring / safety routing** → `agent/graph.py`
- **API + live streaming** → `api/main.py`

---

## 8. Request lifecycle (end-to-end)

| # | Step | File |
|---|------|------|
| 1 | Manager types a question; UI opens an SSE stream | `app.py` |
| 2 | FastAPI receives `/ask/stream`, calls `stream_agent()`, emits one event per node | `api/main.py` |
| 3 | Schema Lookup — embed question, semantic search | `agent/nodes/schema_lookup.py` |
| 4 | Text2SQL — Gemini writes the query | `agent/nodes/text2sql.py` + `agent/llm.py` |
| 5 | Validation — regex + Gemini; conditional edge decides routing | `agent/nodes/validation.py` |
| 6 | Execution — psycopg2 / pymongo run the query | `db/postgres.py` / `db/mongo.py` |
| 7 | Summary — Gemini turns rows into a sentence | `agent/nodes/summary.py` |
| 8 | UI renders — tracker fills in; query + rows + answer shown | `app.py` |

---

## 9. Setup & run

**Prereqts:** Docker Desktop, Python 3.11+ (tested on 3.14), an OpenRouter API key.

```bash
# 1. start BOTH databases (PostgreSQL + MongoDB containers, together)
docker compose up -d
#    check they are up:
docker compose ps

# 2. config — copy and add your key
cp .env.example .env
#   set OPENROUTER_API_KEY=...   (https://openrouter.ai/keys)

# 3. install deps
pip install -r requirements.txt

# 4. seed Postgres + Mongo + ChromaDB
python setup.py

# 5. start the BACKEND (FastAPI)
uvicorn api.main:app --host 127.0.0.1 --port 8000

# 6. start the FRONTEND (Streamlit UI) — in a second terminal
streamlit run app.py --server.port 8501
```

Open **http://localhost:8501**, pick SQL or NoSQL, ask a question.

### Command quick-reference

```bash
# Databases (both, in one command)
docker compose up -d            # start PostgreSQL + MongoDB
docker compose ps               # status
docker compose down             # stop both
docker compose logs -f mongo    # tail a container's logs

# Backend (FastAPI)
uvicorn api.main:app --host 127.0.0.1 --port 8000
#   docs at  http://localhost:8000/docs

# Frontend (Streamlit UI)
streamlit run app.py --server.port 8501
#   UI at    http://localhost:8501
```

> Windows note: if `₹`/Unicode errors appear in a terminal, prefix the backend command with
> `PYTHONIOENCODING=utf-8` (bash) or `$env:PYTHONIOENCODING="utf-8"` (PowerShell).

### Adding your own data

`add_data.py` **appends** rows into **both** databases at once (Postgres + Mongo, kept
in sync — Postgres assigns the id, the same id is mirrored to Mongo). It does **not** wipe
existing data.

```bash
# Option A — edit DEFAULT_DATA at the top of add_data.py, then:
python add_data.py

# Option B — put your rows in a JSON file (template: sample_data.json) and pass it:
python add_data.py sample_data.json
```

JSON shape (any section can be omitted):
```json
{
  "products":  [ { "name": "Wireless Mouse", "category": "Electronics", "price": 799.00 } ],
  "employees": [ { "name": "Priya Nair", "department": "Sales", "hire_date": "2025-01-10" } ],
  "sales":     [ { "product_id": 1, "employee_id": 1, "quantity": 2,
                   "total_amount": 1598.00, "sale_date": "2026-06-20" } ]
}
```

- For `sales`, `product_id` / `employee_id` must reference rows that already exist
  (seeded, or added earlier in the same run — products/employees are inserted first).
- Data persists in the Docker volumes (`pgdata`, `mongodata`).
- To wipe and re-seed instead of append: `python -m db.seed` and `python -m db.seed_mongo`
  (these **drop** existing data).

**Regenerate the slide deck:** `python -m scripts.gen_slides`

### Configuration (`.env`)
```
OPENROUTER_API_KEY=...                 # required
OPENROUTER_MODEL=google/gemini-2.5-flash
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
POSTGRES_HOST=localhost
POSTGRES_PORT=5433                     # 5433 to avoid a native Postgres on 5432
POSTGRES_DB=sql_explorer
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
MONGO_URI=mongodb://localhost:27017
MONGO_DB=sql_explorer
CHROMA_PATH=./chroma_store
API_URL=http://localhost:8000
```

---

## 10. API reference

`POST /ask` — run the agent, return the full result:
```bash
curl -s localhost:8000/ask -H "Content-Type: application/json" \
  -d '{"question":"top 5 products by revenue","engine":"sql"}'
```
```json
{ "engine": "sql", "query": "SELECT ...", "rows": [ ... ],
  "summary": "The top 5 products ...", "validation_status": "ok", "error": null }
```

`POST /ask/stream` — Server-Sent Events; one event per node, then a `final` event.
This powers the live progress tracker in the UI.

`GET /health` → `{"status":"ok"}`

`engine` is `"sql"` (PostgreSQL) or `"nosql"` (MongoDB).

---

## 11. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `password authentication failed for user "postgres"` | A native Postgres owns `localhost:5432`. This project maps the container to **5433** (`POSTGRES_PORT=5433`). Keep it that way, or stop the native service. |
| Mongo container exits with `exec format error` / `input/output error` | Docker's storage was corrupted by a past disk-full. Run `docker system prune -af`, then `docker compose up -d` to re-pull clean layers. |
| `OPENROUTER_API_KEY not set` | Copy `.env.example` → `.env` and add your key. |
| First ChromaDB run is slow | It downloads a ~80 MB local embedding model once to `~/.cache/chroma/`; cached afterward. |
| `₹` looks wrong in a terminal test | Windows console (cp1252). The app/UI handle UTF-8 fine; set `PYTHONIOENCODING=utf-8` for CLI scripts. |

---

### Stack
FastAPI · LangGraph · Gemini 2.5 Flash (via OpenRouter) · PostgreSQL 16 · MongoDB · ChromaDB (embedded) · Streamlit · Docker Compose.

> Note: the original spec named the legacy `google-generativeai` SDK. This build reaches
> Gemini through OpenRouter's OpenAI-compatible API; ChromaDB uses a local embedding model
> (OpenRouter is chat-only), so no separate embedding key is required.
