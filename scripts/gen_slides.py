"""Generate a professional 10-slide PDF deck for the SQL/NoSQL Query Explorer.

Obsidian + amber theme to match the app. Pure fpdf2 (latin-1/cp1252 safe — no
exotic glyphs). Run:  python -m scripts.gen_slides
Output: docs/Lumen_Query_Explorer_Deck.pdf
"""
import os
from fpdf import FPDF

# ── palette (RGB) ────────────────────────────────────────────────────────────
BG     = (11, 12, 14)
PANEL  = (21, 24, 29)
PANEL2 = (27, 30, 36)
LINE   = (45, 50, 59)
INK    = (233, 230, 223)
MUTED  = (154, 160, 168)
FAINT  = (107, 113, 120)
AMBER  = (240, 169, 59)
AMBERD = (224, 154, 44)
GREEN  = (95, 207, 128)
RED    = (239, 107, 107)
TEAL   = (72, 201, 192)

W, H = 297, 210            # A4 landscape (mm)
ML = 20                    # left margin
CW = W - 2 * ML            # content width

SUB = "\x95"  # bullet in cp1252


class Deck(FPDF):
    def __init__(self):
        super().__init__(orientation="L", unit="mm", format="A4")
        self.set_auto_page_break(False)
        self.set_margins(ML, 16, ML)
        self.n = 0

    # background + chrome for every slide
    def slide(self, kicker):
        self.add_page()
        self.n += 1
        # bg
        self.set_fill_color(*BG); self.rect(0, 0, W, H, "F")
        # top hairline + amber tick
        self.set_draw_color(*LINE); self.set_line_width(0.3)
        self.line(ML, 26, W - ML, 26)
        self.set_fill_color(*AMBER); self.rect(ML, 25.4, 26, 1.2, "F")
        # kicker
        self.set_xy(ML, 14); self.set_font("Helvetica", "B", 8.5)
        self.set_text_color(*FAINT)
        self.cell(0, 5, kicker.upper())
        # slide number top-right
        self.set_xy(W - ML - 30, 14); self.set_font("Helvetica", "B", 8.5)
        self.set_text_color(*AMBER)
        self.cell(30, 5, f"{self.n:02d} / 10", align="R")
        # footer
        self.set_draw_color(*LINE); self.line(ML, H - 14, W - ML, H - 14)
        self.set_xy(ML, H - 12); self.set_font("Helvetica", "", 7.5)
        self.set_text_color(*FAINT)
        self.cell(0, 4, "LUMEN  " + SUB + "  Natural-Language SQL/NoSQL Query Explorer")
        self.set_xy(W - ML - 60, H - 12)
        self.cell(60, 4, "LangGraph " + SUB + " Gemini " + SUB + " ChromaDB", align="R")

    def h1(self, title, y=34, color=INK, size=30):
        self.set_xy(ML, y); self.set_font("Helvetica", "B", size)
        self.set_text_color(*color); self.cell(0, 12, title)

    def h1_amber(self, a, b, y=34, size=30):
        self.set_xy(ML, y); self.set_font("Helvetica", "B", size)
        self.set_text_color(*INK); w = self.get_string_width(a + " ")
        self.cell(w, 12, a + " ")
        self.set_text_color(*AMBER); self.cell(0, 12, b)

    def sub(self, text, y, color=MUTED, size=11):
        self.set_xy(ML, y); self.set_font("Helvetica", "", size)
        self.set_text_color(*color); self.multi_cell(CW, 6, text)

    def card(self, x, y, w, h, fill=PANEL, border=LINE):
        self.set_fill_color(*fill); self.set_draw_color(*border)
        self.set_line_width(0.3); self.rect(x, y, w, h, "DF")

    def chip(self, x, y, text, fg=MUTED, bdr=LINE):
        self.set_font("Helvetica", "B", 8)
        w = self.get_string_width(text) + 8
        self.set_draw_color(*bdr); self.set_fill_color(*PANEL)
        self.set_line_width(0.3); self.rect(x, y, w, 7, "DF")
        self.set_xy(x, y); self.set_text_color(*fg)
        self.cell(w, 7, text, align="C")
        return w

    def bullet(self, x, y, text, lead=None, w=None, gap=5.0, size=10):
        w = w or (CW - (x - ML))
        # dot
        self.set_fill_color(*AMBER); self.ellipse(x, y + 1.7, 1.6, 1.6, "F")
        self.set_xy(x + gap, y - 0.5)
        if lead:
            self.set_font("Helvetica", "B", size); self.set_text_color(*INK)
            lw = self.get_string_width(lead + "  ")
            self.cell(lw, 5, lead)
            self.set_font("Helvetica", "", size); self.set_text_color(*MUTED)
            self.set_xy(x + gap + lw, y - 0.5)
            self.multi_cell(w - gap - lw, 5, text)
        else:
            self.set_font("Helvetica", "", size); self.set_text_color(*MUTED)
            self.multi_cell(w - gap, 5, text)

    def code(self, x, y, w, lines, title=None):
        lh = 4.6
        h = len(lines) * lh + (8 if title else 5) + 3
        self.card(x, y, w, h, fill=(15, 17, 21), border=LINE)
        cy = y + 3
        if title:
            self.set_xy(x + 4, cy); self.set_font("Helvetica", "B", 7.5)
            self.set_text_color(*FAINT); self.cell(0, 4, title.upper()); cy += 6
        self.set_font("Courier", "", 8)
        for ln in lines:
            color = AMBER if ln.strip().startswith("#") else INK
            self.set_text_color(*color)
            self.set_xy(x + 4, cy); self.cell(0, lh, ln)
            cy += lh
        return h

    def check(self, x, y, color=GREEN):
        self.set_draw_color(*color); self.set_line_width(0.7)
        self.line(x, y + 1.4, x + 1.2, y + 2.6)
        self.line(x + 1.2, y + 2.6, x + 3.2, y - 0.2)

    def arrow_down(self, x, y, length=7):
        self.set_draw_color(*AMBER); self.set_line_width(0.5)
        self.line(x, y, x, y + length)
        self.set_fill_color(*AMBER)
        self.poly([(x - 1.4, y + length - 1.6), (x + 1.4, y + length - 1.6), (x, y + length + 0.6)])

    def arrow_right(self, x, y, length=8):
        self.set_draw_color(*AMBER); self.set_line_width(0.5)
        self.line(x, y, x + length, y)
        self.set_fill_color(*AMBER)
        self.poly([(x + length - 1.6, y - 1.4), (x + length - 1.6, y + 1.4), (x + length + 0.6, y)])

    def poly(self, pts):
        with self.new_path() as p:
            p.style.fill_color = self.fill_color
            p.move_to(*pts[0])
            for q in pts[1:]:
                p.line_to(*q)
            p.close()


d = Deck()

# ════════════════════════════════════════════════════════════ 1 TITLE
d.add_page(); d.n = 1
d.set_fill_color(*BG); d.rect(0, 0, W, H, "F")
# amber glow band
d.set_fill_color(18, 18, 22); d.rect(0, 0, W, 70, "F")
d.set_fill_color(*AMBER); d.rect(ML, 60, 40, 1.6, "F")
d.set_xy(ML, 24); d.set_font("Helvetica", "B", 9)
d.set_text_color(*FAINT); d.cell(0, 5, "NATURAL LANGUAGE  " + SUB + "  DATA INTELLIGENCE AGENT")
d.set_xy(ML, 30); d.set_font("Helvetica", "B", 54)
d.set_text_color(*INK); d.cell(0, 20, "LUMEN")
d.set_xy(ML, 64); d.set_font("Helvetica", "", 17)
d.set_text_color(*AMBER); d.cell(0, 8, "SQL / NoSQL Query Explorer")
d.set_xy(ML, 78); d.set_font("Helvetica", "", 11.5)
d.set_text_color(*MUTED)
d.multi_cell(CW, 6,
    "A data-analyst sidekick. Non-technical managers ask plain-English questions; a\n"
    "LangGraph agent retrieves schema context, writes the query, validates it for safety,\n"
    "executes it on a containerized database, and explains the result.")
# stack chips
chips = ["FastAPI", "LangGraph", "Gemini 2.5 Flash", "PostgreSQL", "MongoDB",
         "ChromaDB", "Streamlit", "Docker"]
cx = ML; cy = 104
for c in chips:
    w = d.chip(cx, cy, c, fg=INK)
    cx += w + 4
    if cx > W - ML - 30:
        cx = ML; cy += 10
# bottom info cards
d.card(ML, 150, 80, 40); d.set_xy(ML + 6, 156)
d.set_font("Helvetica", "B", 9); d.set_text_color(*AMBER); d.cell(0, 5, "DELIVERABLE")
d.set_xy(ML + 6, 163); d.set_font("Helvetica", "", 9); d.set_text_color(*MUTED)
d.multi_cell(70, 5, '"Who was our top-performing\nsalesperson last month?"\n-> SQL + raw row + summary')
d.card(ML + 90, 150, 80, 40); d.set_xy(ML + 96, 156)
d.set_font("Helvetica", "B", 9); d.set_text_color(*AMBER); d.cell(0, 5, "ARCHITECTURE")
d.set_xy(ML + 96, 163); d.set_font("Helvetica", "", 9); d.set_text_color(*MUTED)
d.multi_cell(70, 5, "5-node LangGraph pipeline\nwith a safety-gated\nconditional edge")
d.card(ML + 180, 150, CW - 180, 40); d.set_xy(ML + 186, 156)
d.set_font("Helvetica", "B", 9); d.set_text_color(*AMBER); d.cell(0, 5, "AUTHOR")
d.set_xy(ML + 186, 163); d.set_font("Helvetica", "", 9); d.set_text_color(*MUTED)
d.multi_cell(CW - 186, 5, "Yoga Dharsan\nMini-Project\n2026")
d.set_draw_color(*LINE); d.line(ML, H - 14, W - ML, H - 14)
d.set_xy(ML, H - 12); d.set_font("Helvetica", "", 7.5); d.set_text_color(*FAINT)
d.cell(0, 4, "LUMEN  " + SUB + "  Project Deck")
d.set_xy(W - ML - 30, H - 12); d.cell(30, 4, "01 / 10", align="R")

# ════════════════════════════════════════════════════════════ 2 CONCEPT
d.slide("The Concept")
d.h1_amber("The", "Problem & Idea")
d.sub("Managers know the questions. They do not know SQL. Lumen is the translator in between.", 48)
# two columns
d.card(ML, 60, 122, 120); d.set_xy(ML + 7, 66)
d.set_font("Helvetica", "B", 11); d.set_text_color(*RED); d.cell(0, 6, "THE PROBLEM")
items = [
    ("Non-technical users", "cannot write SQL or MongoDB queries to inspect business data."),
    ("Raw DB access is unsafe", "one wrong DELETE / DROP can destroy production data."),
    ("Results are cryptic", "even a correct query returns rows, not an answer."),
]
yy = 78
for lead, t in items:
    d.bullet(ML + 7, yy, t, lead=lead, w=110); yy += 18
d.card(ML + 130, 60, CW - 130, 120); d.set_xy(ML + 137, 66)
d.set_font("Helvetica", "B", 11); d.set_text_color(*GREEN); d.cell(0, 6, "THE SOLUTION")
items2 = [
    ("Ask in English", "the agent securely translates intent into a real query."),
    ("Safety gate", "a validation node blocks destructive commands before they run."),
    ("Explained output", "Gemini turns raw rows into a human-friendly sentence."),
    ("Containerized DB", "Postgres + MongoDB run in Docker; one toggle switches engine."),
]
yy = 78
for lead, t in items2:
    d.bullet(ML + 137, yy, t, lead=lead, w=110); yy += 16

# ════════════════════════════════════════════════════════════ 3 ARCHITECTURE
d.slide("System Architecture")
d.h1_amber("How It", "Fits Together")
d.sub("A linear request path with three data services feeding the agent.", 48)

def box(x, y, w, h, title, sub, col=PANEL, tcol=INK):
    d.card(x, y, w, h, fill=col)
    d.set_xy(x, y + h/2 - 6); d.set_font("Helvetica", "B", 9.5)
    d.set_text_color(*tcol); d.cell(w, 5, title, align="C")
    d.set_xy(x, y + h/2 + 0.5); d.set_font("Helvetica", "", 7.2)
    d.set_text_color(*MUTED); d.cell(w, 4, sub, align="C")

# main horizontal flow
fy = 70; bh = 24; bw = 50
xs = ML
box(xs, fy, bw, bh, "Streamlit UI", "manager asks", PANEL2)
d.arrow_right(xs + bw + 1, fy + bh/2, 8)
xs += bw + 10
box(xs, fy, bw, bh, "FastAPI", "/ask/stream (SSE)", PANEL2)
d.arrow_right(xs + bw + 1, fy + bh/2, 8)
xs += bw + 10
box(xs, fy, bw + 30, bh, "LangGraph Agent", "5-node state machine", (26, 22, 14), AMBER)
# agent feeds DB
d.arrow_right(xs + bw + 30 + 1, fy + bh/2, 8)
box(xs + bw + 30 + 10, fy, 45, bh, "Result", "query+rows+answer", PANEL2)

# services row below agent
sy = 120
d.set_xy(ML, 104); d.set_font("Helvetica", "B", 8.5); d.set_text_color(*FAINT)
d.cell(0, 5, "THE AGENT CALLS THREE SERVICES")
svc = [
    ("ChromaDB", "Vector DB. Stores schema descriptions; semantic search for column context.", TEAL),
    ("Gemini 2.5 Flash", "LLM via OpenRouter. Writes the query, validates it, summarizes rows.", AMBER),
    ("PostgreSQL / MongoDB", "Containerized data. 3 tables x ~100 rows. Executes the query.", GREEN),
]
sw = (CW - 16) / 3
for i, (t, txt, col) in enumerate(svc):
    x = ML + i * (sw + 8)
    d.card(x, sy, sw, 50)
    d.set_fill_color(*col); d.rect(x, sy, sw, 1.4, "F")
    d.set_xy(x + 6, sy + 7); d.set_font("Helvetica", "B", 11)
    d.set_text_color(*col); d.cell(0, 6, t)
    d.set_xy(x + 6, sy + 17); d.set_font("Helvetica", "", 8.7)
    d.set_text_color(*MUTED); d.multi_cell(sw - 12, 5, txt)
    # connector from agent down
    d.arrow_down(x + sw/2, fy + bh + 1, 8)

# ════════════════════════════════════════════════════════════ 4 STACK
d.slide("Technology Stack")
d.h1_amber("The", "Stack & Why")
d.sub("Each layer chosen for a specific job. Gemini is reached through OpenRouter's OpenAI-compatible API.", 48)
rows = [
    ("Agent framework", "LangGraph", "State machine of nodes + a conditional safety edge."),
    ("LLM", "Gemini 2.5 Flash (OpenRouter)", "Text-to-SQL, validation review, result summary."),
    ("Backend API", "FastAPI", "/ask + /ask/stream (SSE) drive the live UI."),
    ("Relational DB", "PostgreSQL 16 (Docker)", "Products / Employees / Sales, ~100 rows each."),
    ("Document DB", "MongoDB (Docker)", "Same data as collections; NoSQL aggregation path."),
    ("Vector DB", "ChromaDB (embedded)", "Schema docs + local MiniLM embeddings, offline."),
    ("Frontend", "Streamlit", "Live pipeline tracker, SVG icons, dark theme."),
    ("Containers", "Docker Compose", "Postgres + Mongo brought up together."),
]
ty = 60; rh = 16
# header
d.set_fill_color(*PANEL2); d.rect(ML, ty, CW, 9, "F")
d.set_font("Helvetica", "B", 8); d.set_text_color(*AMBER)
d.set_xy(ML + 4, ty + 2); d.cell(55, 5, "LAYER")
d.set_xy(ML + 62, ty + 2); d.cell(70, 5, "TECHNOLOGY")
d.set_xy(ML + 150, ty + 2); d.cell(0, 5, "ROLE")
ty += 9
for i, (layer, tech, role) in enumerate(rows):
    if i % 2 == 0:
        d.set_fill_color(*PANEL); d.rect(ML, ty, CW, rh, "F")
    d.set_xy(ML + 4, ty + 4); d.set_font("Helvetica", "B", 9); d.set_text_color(*MUTED)
    d.cell(55, 5, layer)
    d.set_xy(ML + 62, ty + 4); d.set_font("Helvetica", "B", 9); d.set_text_color(*INK)
    d.cell(86, 5, tech)
    d.set_xy(ML + 150, ty + 4); d.set_font("Helvetica", "", 8.7); d.set_text_color(*MUTED)
    d.cell(0, 5, role)
    ty += rh

# ════════════════════════════════════════════════════════════ 5 LANGGRAPH
d.slide("Core Concept")
d.h1_amber("What Is", "LangGraph?")
d.sub("LangGraph models an AI workflow as a directed graph: a shared State flows through Nodes, "
      "and Edges decide what runs next. Conditional edges let the graph branch on data.", 48)
# concept cards
cc = [
    ("STATE", "A typed dictionary (AgentState) carried through every node. Each node reads it and "
              "returns a partial update that is merged in.", "agent/state.py"),
    ("NODE", "A plain Python function: state in, state-update out. Five nodes here: schema lookup, "
             "text2sql, validation, execution, summary.", "agent/nodes/*.py"),
    ("EDGE", "A directed connection. Normal edges run in sequence; the CONDITIONAL edge after "
             "validation routes ok -> execution or rejected -> error.", "agent/graph.py"),
]
cy = 70
for t, txt, fileref in cc:
    d.card(ML, cy, CW, 26)
    d.set_fill_color(*AMBER); d.rect(ML, cy, 1.6, 26, "F")
    d.set_xy(ML + 7, cy + 5); d.set_font("Helvetica", "B", 12); d.set_text_color(*AMBER)
    d.cell(35, 6, t)
    d.set_xy(ML + 50, cy + 4.5); d.set_font("Helvetica", "", 9.3); d.set_text_color(*MUTED)
    d.multi_cell(CW - 95, 5, txt)
    d.set_xy(W - ML - 42, cy + 10); d.set_font("Courier", "", 8); d.set_text_color(*TEAL)
    d.cell(38, 5, fileref, align="R")
    cy += 30
d.set_xy(ML, cy + 1); d.set_font("Helvetica", "", 9.5); d.set_text_color(*FAINT)
d.cell(0, 5, "Why LangGraph here: deterministic order, inspectable steps, streamable progress, and a "
             "routing guarantee \x97 there is no path to execution unless validation approves.")

# ════════════════════════════════════════════════════════════ 6 NODES
d.slide("The Pipeline")
d.h1_amber("The", "Five Nodes")
d.sub("Each node is one file. Three call Gemini; execution is pure Python; schema lookup hits ChromaDB.", 48)
nodes = [
    ("1", "Schema Lookup", "schema_lookup.py", TEAL,
     "Embeds the question, queries ChromaDB, returns top-5 schema descriptions as context."),
    ("2", "Text2SQL", "text2sql.py", AMBER,
     "Feeds Gemini the question + schema context. Outputs raw SQL (or a Mongo pipeline)."),
    ("3", "Validation", "validation.py", AMBER,
     "Regex guard + Gemini review. Blocks DROP/DELETE/UPDATE. Sets validation_status."),
    ("4", "Execution", "execution.py", GREEN,
     "Pure Python. Runs SQL via psycopg2 or the pipeline via pymongo. No LLM."),
    ("5", "Summary", "summary.py", AMBER,
     "Hands Gemini the rows + question; returns a natural-language answer."),
]
ny = 62; nh = 24
for num, name, fl, col, txt in nodes:
    d.card(ML, ny, CW, nh)
    # number disc
    d.set_fill_color(*col); d.ellipse(ML + 6, ny + nh/2 - 5, 10, 10, "F")
    d.set_xy(ML + 6, ny + nh/2 - 4.2); d.set_font("Helvetica", "B", 12); d.set_text_color(*BG)
    d.cell(10, 8, num, align="C")
    d.set_xy(ML + 22, ny + 5); d.set_font("Helvetica", "B", 11.5); d.set_text_color(*INK)
    d.cell(60, 6, name)
    d.set_xy(ML + 22, ny + 13); d.set_font("Helvetica", "", 9); d.set_text_color(*MUTED)
    d.cell(0, 5, txt)
    # file ref + LLM tag
    d.set_xy(W - ML - 70, ny + 6); d.set_font("Courier", "", 8); d.set_text_color(*TEAL)
    d.cell(66, 5, "nodes/" + fl, align="R")
    tag = "GEMINI" if col == AMBER else ("CHROMADB" if col == TEAL else "PYTHON")
    d.set_xy(W - ML - 70, ny + 13); d.set_font("Helvetica", "B", 7.5); d.set_text_color(*col)
    d.cell(66, 5, tag, align="R")
    ny += nh + 4.5

# ════════════════════════════════════════════════════════════ 7 VALIDATION
d.slide("Safety By Design")
d.h1_amber("The", "Validation Gate")
d.sub("The single most important design choice: the graph physically cannot execute a destructive query.", 48)
# left: two layers
d.card(ML, 60, 120, 118); d.set_xy(ML + 7, 66)
d.set_font("Helvetica", "B", 11); d.set_text_color(*AMBER); d.cell(0, 6, "TWO LAYERS OF DEFENSE")
d.bullet(ML + 7, 80, "A regex blocks DROP, DELETE, TRUNCATE, UPDATE, INSERT, ALTER and Mongo "
         "$out/$merge before any LLM is even consulted.", lead="1. Hard guard", w=108, size=9.3)
d.bullet(ML + 7, 104, "Gemini reviews the query for syntax and read-only intent, replying OK or "
         "REJECT with a reason.", lead="2. LLM review", w=108, size=9.3)
d.bullet(ML + 7, 124, "SQL must start with SELECT/WITH. Anything else is rejected outright.",
         lead="3. SELECT-only", w=108, size=9.3)
d.set_xy(ML + 7, 150); d.set_font("Courier", "", 8); d.set_text_color(*TEAL)
d.cell(0, 5, "agent/nodes/validation.py")
# right: the conditional edge code
d.code(ML + 128, 60, CW - 128, [
    "graph.add_conditional_edges(",
    '    \"validation\",',
    "    lambda s: s[\"validation_status\"],",
    "    {",
    '        \"ok\":       \"execution\",',
    '        \"rejected\": \"error_output\",',
    "    },",
    ")",
], title="The conditional edge  (agent/graph.py)")
d.set_xy(ML + 128, 120); d.set_font("Helvetica", "", 9.3); d.set_text_color(*MUTED)
d.multi_cell(CW - 128, 5.4,
    "Because routing is defined by the graph itself, there is NO edge from validation to "
    "execution unless the status is exactly \"ok\". A rejected query is sent to the error "
    "node and the run ends. Safety is structural, not just a prompt instruction.")
# proof chip
d.card(ML + 128, 150, CW - 128, 24)
d.set_xy(ML + 134, 155); d.set_font("Helvetica", "B", 9); d.set_text_color(*GREEN)
d.cell(0, 5, "VERIFIED")
d.set_xy(ML + 134, 162); d.set_font("Helvetica", "", 9); d.set_text_color(*MUTED)
d.multi_cell(CW - 140, 5, '"delete all sales records"  ->  rejected, zero execution, no rows.')

# ════════════════════════════════════════════════════════════ 8 DATA LAYERS
d.slide("Data & Search")
d.h1_amber("Where The", "Data Lives")
d.sub("Three data services, each seeded by its own script. ChromaDB is the 'semantic search' layer.", 48)
cols = [
    ("PostgreSQL", GREEN, "db/seed.py", [
        "products(product_id, name,",
        "         category, price)",
        "employees(employee_id, name,",
        "          department, hire_date)",
        "sales(sale_id, product_id,",
        "      employee_id, quantity,",
        "      total_amount, sale_date)",
        "",
        "~100 rows each, via Faker.",
    ]),
    ("MongoDB", TEAL, "db/seed_mongo.py", [
        "Same 3 collections, mirrored",
        "from the Postgres seed so SQL",
        "and NoSQL answers match.",
        "",
        "Connection: db/mongo.py",
        "run_pipeline() executes a",
        "read-only aggregation via",
        "pymongo on localhost:27017.",
    ]),
    ("ChromaDB", AMBER, "db/populate_chroma.py", [
        "16 plain-English schema docs:",
        '  \"sales.total_amount is a',
        '   NUMERIC column: revenue...\"',
        "",
        "Embedded locally (MiniLM).",
        "schema_lookup.py queries it",
        "to give Gemini column meaning",
        "BEFORE writing the query.",
    ]),
]
cw3 = (CW - 16) / 3
for i, (name, col, fileref, lines) in enumerate(cols):
    x = ML + i * (cw3 + 8)
    d.card(x, 60, cw3, 118)
    d.set_fill_color(*col); d.rect(x, 60, cw3, 1.6, "F")
    d.set_xy(x + 6, 66); d.set_font("Helvetica", "B", 12); d.set_text_color(*col)
    d.cell(0, 6, name)
    d.set_xy(x + 6, 74); d.set_font("Courier", "", 7.6); d.set_text_color(*TEAL)
    d.cell(0, 4, fileref)
    cy = 84; d.set_font("Courier", "", 7.8); d.set_text_color(*INK)
    for ln in lines:
        d.set_xy(x + 6, cy); d.cell(0, 4.4, ln); cy += 4.4

# ════════════════════════════════════════════════════════════ 9 LIFECYCLE
d.slide("End-to-End")
d.h1_amber("Request", "Lifecycle")
d.sub("One question, traced through every file it touches.", 48)
steps = [
    ("Manager types a question", "app.py opens an SSE stream to the backend.", "app.py"),
    ("FastAPI receives /ask/stream", "calls stream_agent(); emits one event per node.", "api/main.py"),
    ("Schema Lookup", "embeds question, semantic search in ChromaDB.", "nodes/schema_lookup.py"),
    ("Text2SQL", "Gemini writes SQL/Mongo using schema context.", "nodes/text2sql.py + agent/llm.py"),
    ("Validation gate", "regex + Gemini; conditional edge decides routing.", "nodes/validation.py"),
    ("Execution", "psycopg2 / pymongo run the query on the DB.", "db/postgres.py + db/mongo.py"),
    ("Summary", "Gemini turns rows into a sentence.", "nodes/summary.py"),
    ("UI renders", "live tracker fills in; query + rows + answer shown.", "app.py"),
]
ly = 60; lh = 17
for i, (t, sub, fileref) in enumerate(steps):
    # number
    d.set_fill_color(*PANEL2); d.ellipse(ML, ly, 9, 9, "F")
    d.set_xy(ML, ly + 0.6); d.set_font("Helvetica", "B", 9); d.set_text_color(*AMBER)
    d.cell(9, 8, str(i + 1), align="C")
    d.set_xy(ML + 14, ly + 0.3); d.set_font("Helvetica", "B", 9.7); d.set_text_color(*INK)
    d.cell(70, 5, t)
    d.set_xy(ML + 14, ly + 5.3); d.set_font("Helvetica", "", 8.6); d.set_text_color(*MUTED)
    d.cell(0, 4, sub)
    d.set_xy(W - ML - 95, ly + 2.4); d.set_font("Courier", "", 8); d.set_text_color(*TEAL)
    d.cell(95, 5, fileref, align="R")
    if i < len(steps) - 1:
        d.set_draw_color(*LINE); d.set_line_width(0.3)
        d.line(ML + 4.5, ly + 9, ML + 4.5, ly + lh)
    ly += lh

# ════════════════════════════════════════════════════════════ 10 FILES + RUN
d.slide("Reference")
d.h1_amber("Files,", "Run & Proof")
# left file map
d.card(ML, 56, 130, 122); d.set_xy(ML + 6, 60)
d.set_font("Helvetica", "B", 9.5); d.set_text_color(*AMBER); d.cell(0, 5, "PROJECT MAP")
tree = [
    ("agent/llm.py", "Gemini client (OpenRouter)"),
    ("agent/state.py", "shared AgentState"),
    ("agent/graph.py", "wiring + conditional edge"),
    ("agent/nodes/", "the 5 node functions"),
    ("db/postgres.py", "psycopg2 connection"),
    ("db/mongo.py", "pymongo connection"),
    ("db/chroma_client.py", "vector store + embeddings"),
    ("db/seed*.py", "seed Postgres / Mongo"),
    ("db/populate_chroma.py", "schema docs -> vectors"),
    ("api/main.py", "FastAPI /ask + /ask/stream"),
    ("app.py", "Streamlit UI"),
    ("docker-compose.yml", "Postgres + Mongo"),
]
ty = 70
for f, desc in tree:
    d.set_xy(ML + 6, ty); d.set_font("Courier", "", 8); d.set_text_color(*INK)
    d.cell(48, 4.5, f)
    d.set_font("Helvetica", "", 8); d.set_text_color(*MUTED)
    d.set_xy(ML + 56, ty); d.cell(0, 4.5, desc)
    ty += 8.7
# right: run + proof + checklist
d.code(ML + 138, 56, CW - 138, [
    "# 1  start the databases",
    "docker compose up -d",
    "# 2  seed data + vectors",
    "python setup.py",
    "# 3  backend",
    "uvicorn api.main:app --port 8000",
    "# 4  frontend",
    "streamlit run app.py",
], title="Run it")
# proof
d.card(ML + 138, 116, CW - 138, 26)
d.set_xy(ML + 144, 120); d.set_font("Helvetica", "B", 9); d.set_text_color(*AMBER)
d.cell(0, 5, "DELIVERABLE PROOF")
d.set_xy(ML + 144, 127); d.set_font("Helvetica", "", 9); d.set_text_color(*INK)
d.multi_cell(CW - 150, 5, '"Top salesperson last month" -> Christine Wright,\nINR 162,003.40 from 1 sale  (SQL + raw row + summary).')
# checklist
d.set_xy(ML + 138, 146); d.set_font("Helvetica", "B", 8.5); d.set_text_color(*FAINT)
d.cell(0, 5, "REQUIREMENTS MET")
checks = ["Text2SQL node", "Validation (DROP/DELETE) node", "Execution on Postgres/Mongo",
          "3 tables x ~100 rows", "ChromaDB schema context", "Deliverable: query+row+summary"]
cy = 154
for i, c in enumerate(checks):
    x = ML + 138 + (i % 2) * 62
    if i % 2 == 0 and i > 0:
        cy += 8
    yy = 154 + (i // 2) * 8
    d.check(x, yy + 1, GREEN)
    d.set_xy(x + 6, yy - 1.4); d.set_font("Helvetica", "", 8); d.set_text_color(*MUTED)
    d.cell(56, 5, c)

# ── output ───────────────────────────────────────────────────────────────────
os.makedirs("docs", exist_ok=True)
out = os.path.join("docs", "Lumen_Query_Explorer_Deck.pdf")
d.output(out)
print("WROTE", out)
