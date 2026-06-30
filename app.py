"""Obsidian Analyst Console — Streamlit frontend.

Live pipeline tracker (real per-node SSE streaming from FastAPI), editorial
typography, inline SVG icons (Lucide, no emoji), dark refined theme.

Run (backend must be up):  streamlit run app.py
"""
import json
import os

import pandas as pd
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Lumen · Query Console", page_icon=None,
                   layout="wide", initial_sidebar_state="collapsed")

# ─────────────────────────────────────────────────────────────────────────────
# Inline SVG icons (Lucide, MIT). currentColor so CSS controls hue.
# ─────────────────────────────────────────────────────────────────────────────
def _svg(body: str, size: int = 22) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
            f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>')

ICON = {
    "database": _svg('<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/>'),
    "code":     _svg('<path d="m18 16 4-4-4-4"/><path d="m6 8-4 4 4 4"/><path d="m14.5 4-5 16"/>'),
    "shield":   _svg('<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>'),
    "terminal": _svg('<path d="m4 17 6-6-6-6"/><path d="M12 19h8"/>'),
    "sparkles": _svg('<path d="M9.94 15.5A2 2 0 0 0 8.5 14.06l-6.13-1.58a.5.5 0 0 1 0-.96L8.5 9.94A2 2 0 0 0 9.94 8.5l1.58-6.13a.5.5 0 0 1 .96 0L14.06 8.5A2 2 0 0 0 15.5 9.94l6.13 1.58a.5.5 0 0 1 0 .96L15.5 14.06a2 2 0 0 0-1.44 1.44l-1.58 6.13a.5.5 0 0 1-.96 0z"/>'),
    "check":    _svg('<path d="M20 6 9 17l-5-5"/>', 14),
    "x":        _svg('<path d="M18 6 6 18"/><path d="m6 6 12 12"/>', 14),
    "leaf":     _svg('<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/><path d="M2 21c0-3 1.85-5.36 5.08-6"/>'),
    "spark":    _svg('<path d="M9.94 15.5A2 2 0 0 0 8.5 14.06l-6.13-1.58a.5.5 0 0 1 0-.96L8.5 9.94A2 2 0 0 0 9.94 8.5l1.58-6.13a.5.5 0 0 1 .96 0L14.06 8.5A2 2 0 0 0 15.5 9.94l6.13 1.58a.5.5 0 0 1 0 .96L15.5 14.06a2 2 0 0 0-1.44 1.44l-1.58 6.13a.5.5 0 0 1-.96 0z"/>', 18),
    "bolt":     _svg('<path d="M13 2 3 14h9l-1 8 10-12h-9z"/>', 28),
    "rows":     _svg('<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M3 9h18"/><path d="M3 15h18"/><path d="M9 3v18"/>', 18),
}

PIPELINE = [
    ("schema_lookup", "Schema",   "ChromaDB lookup",  "database"),
    ("text2sql",      "Generate", "Gemini writes query", "code"),
    ("validation",    "Validate", "Safety + syntax",  "shield"),
    ("execution",     "Execute",  "Run on database",  "terminal"),
    ("summary",       "Summarize","Plain-English answer", "sparkles"),
]
NODE_INDEX = {p[0]: i for i, p in enumerate(PIPELINE)}

# ─────────────────────────────────────────────────────────────────────────────
# Theme
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=IBM+Plex+Sans:wght@300;400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap');

:root{
  --bg:#0b0c0e; --bg2:#111317; --panel:#15181d; --panel2:#1b1e24;
  --line:#23272e; --line2:#2d323b;
  --ink:#e9e6df; --muted:#9aa0a8; --faint:#6b7178;
  --amber:#f0a93b; --amber-soft:#f0a93b22; --amber-line:#f0a93b55;
  --teal:#48c9c0; --teal-soft:#48c9c022;
  --green:#5fcf80; --red:#ef6b6b;
}
.stApp{
  background:
    radial-gradient(1200px 600px at 78% -8%, #1a1c22 0%, rgba(26,28,34,0) 55%),
    radial-gradient(900px 500px at 8% 4%, #14161b 0%, rgba(20,22,27,0) 50%),
    var(--bg);
  color:var(--ink);
  font-family:'IBM Plex Sans',sans-serif;
}
#MainMenu, header[data-testid="stHeader"], footer{display:none;}
.block-container{max-width:1180px; padding-top:2.2rem; padding-bottom:5rem;}

/* faint grid texture */
.stApp::before{
  content:""; position:fixed; inset:0; pointer-events:none; z-index:0; opacity:.5;
  background-image:linear-gradient(var(--line) 1px,transparent 1px),
                   linear-gradient(90deg,var(--line) 1px,transparent 1px);
  background-size:46px 46px; mask-image:radial-gradient(circle at 50% 0%,#000 0%,transparent 70%);
}
.block-container > *{position:relative; z-index:1;}

/* Masthead */
.mast{display:flex; align-items:center; gap:16px; margin-bottom:2px;}
.mast .mark{
  width:54px;height:54px;border-radius:15px;display:grid;place-items:center;
  color:var(--amber);
  background:linear-gradient(160deg,#1c1f25,#101216);
  border:1px solid var(--line2);
  box-shadow:0 0 0 1px #000 inset, 0 14px 40px -18px var(--amber);
}
.title{
  font-family:'Instrument Serif',serif; font-size:58px; line-height:.95;
  letter-spacing:.4px; color:var(--ink); margin:0;
}
.title em{font-style:italic; color:var(--amber);}
.kicker{
  font-family:'IBM Plex Mono',monospace; font-size:11px; letter-spacing:.32em;
  text-transform:uppercase; color:var(--faint); margin:0 0 6px 2px;
}
.lede{color:var(--muted); font-size:15px; max-width:640px; margin:14px 0 26px 2px; font-weight:300;}
.lede b{color:var(--ink); font-weight:500;}

/* Section labels */
.seclabel{
  font-family:'IBM Plex Mono',monospace; font-size:11px; letter-spacing:.26em;
  text-transform:uppercase; color:var(--faint);
  display:flex; align-items:center; gap:9px; margin:0 0 12px 2px;
}
.seclabel .dot{width:6px;height:6px;border-radius:50%;background:var(--amber);box-shadow:0 0 10px var(--amber);}

/* Engine segmented control (styling the radio) */
div[role="radiogroup"]{gap:10px;}
div[role="radiogroup"] label{
  background:var(--panel); border:1px solid var(--line); border-radius:12px;
  padding:11px 18px 11px 14px; transition:.18s; color:var(--muted);
  font-family:'IBM Plex Sans'; font-weight:500; font-size:14px;
}
div[role="radiogroup"] label:hover{border-color:var(--line2); color:var(--ink);}
div[role="radiogroup"] label:has(input:checked){
  border-color:var(--amber-line); color:var(--ink);
  background:linear-gradient(180deg,var(--amber-soft),transparent), var(--panel);
  box-shadow:0 0 0 1px var(--amber-line), 0 12px 30px -20px var(--amber);
}
div[role="radiogroup"] label > div:first-child{display:none;}  /* hide native dot */

/* Text input */
.stTextInput > div > div{
  background:var(--panel); border:1px solid var(--line); border-radius:13px;
}
.stTextInput input{
  color:var(--ink); font-family:'IBM Plex Sans'; font-size:16px; padding:14px 16px;
}
.stTextInput input::placeholder{color:var(--faint);}
.stTextInput > div > div:focus-within{
  border-color:var(--amber-line); box-shadow:0 0 0 3px var(--amber-soft);
}

/* Primary (Analyze) button */
.stButton > button[kind="primary"]{
  background:linear-gradient(180deg,#f4b54e,#e09a2c); color:#1a1206;
  border:none; border-radius:12px; font-weight:600; font-size:15px;
  font-family:'IBM Plex Sans'; padding:13px 26px; letter-spacing:.2px;
  box-shadow:0 14px 34px -16px var(--amber), 0 1px 0 #ffffff55 inset; transition:.16s;
}
.stButton > button[kind="primary"]:hover{transform:translateY(-1px); filter:brightness(1.05);}
.stButton > button[kind="primary"]:active{transform:translateY(0);}
/* Secondary (sample chips) */
.stButton > button[kind="secondary"]{
  background:var(--panel); color:var(--muted); border:1px solid var(--line);
  border-radius:999px; font-family:'IBM Plex Mono',monospace; font-size:12px;
  font-weight:400; padding:8px 14px; letter-spacing:.02em; transition:.16s;
}
.stButton > button[kind="secondary"]:hover{
  border-color:var(--amber-line); color:var(--ink); background:var(--amber-soft);
}

/* Pipeline tracker */
.pipe{display:flex; align-items:flex-start; gap:0; margin:6px 0 4px;}
.pstep{flex:1; display:flex; flex-direction:column; align-items:center; gap:9px; position:relative;}
.pstep .ring{
  width:52px;height:52px;border-radius:50%;display:grid;place-items:center;
  background:var(--panel); border:1px solid var(--line); color:var(--faint);
  transition:.3s; position:relative; z-index:2;
}
.pstep .lbl{font-size:12.5px; font-weight:500; color:var(--faint); transition:.3s;}
.pstep .sub{font-family:'IBM Plex Mono',monospace; font-size:9.5px; letter-spacing:.08em;
  text-transform:uppercase; color:#4a4f57; transition:.3s; text-align:center;}
.pstep .bar{position:absolute; top:26px; left:50%; width:100%; height:2px; background:var(--line); z-index:1;}
.pstep:last-child .bar{display:none;}
/* done */
.pstep.done .ring{border-color:var(--amber-line); color:var(--amber);
  background:linear-gradient(180deg,var(--amber-soft),var(--panel)); box-shadow:0 0 24px -6px var(--amber);}
.pstep.done .lbl{color:var(--ink);} .pstep.done .sub{color:var(--muted);}
.pstep.done .bar{background:linear-gradient(90deg,var(--amber),var(--amber-line));}
.pstep.done .badge{position:absolute; top:-4px; right:calc(50% - 30px); width:19px;height:19px;border-radius:50%;
  background:var(--amber); color:#1a1206; display:grid;place-items:center; z-index:3; box-shadow:0 4px 10px -2px var(--amber);}
/* active */
.pstep.active .ring{border-color:var(--amber); color:var(--amber);
  animation:pulse 1.25s ease-in-out infinite; background:var(--panel);}
.pstep.active .lbl{color:var(--ink);} .pstep.active .sub{color:var(--amber);}
/* rejected */
.pstep.bad .ring{border-color:#7a2b2b; color:var(--red); background:#23151580;}
.pstep.bad .badge{position:absolute; top:-4px; right:calc(50% - 30px); width:19px;height:19px;border-radius:50%;
  background:var(--red); color:#1a0606; display:grid;place-items:center; z-index:3;}
.pstep.bad .lbl{color:var(--red);}
@keyframes pulse{0%,100%{box-shadow:0 0 0 0 var(--amber-soft);}50%{box-shadow:0 0 0 9px transparent;}}

/* slim progress line */
.prog{height:3px; background:var(--line); border-radius:3px; overflow:hidden; margin:22px 0 4px;}
.prog > span{display:block; height:100%; background:linear-gradient(90deg,var(--amber),#f4cf86);
  border-radius:3px; transition:width .4s cubic-bezier(.4,0,.2,1); box-shadow:0 0 12px var(--amber);}
.progcap{font-family:'IBM Plex Mono',monospace; font-size:11px; color:var(--muted); letter-spacing:.05em;}

/* stat pills */
.stats{display:flex; gap:10px; flex-wrap:wrap; margin:4px 0 18px;}
.pill{display:flex; align-items:center; gap:8px; background:var(--panel); border:1px solid var(--line);
  border-radius:10px; padding:8px 13px; font-size:13px; color:var(--muted);}
.pill b{color:var(--ink); font-weight:600; font-family:'IBM Plex Mono';}
.pill.ok{border-color:#2f5a3c; color:var(--green);} .pill.ok b{color:var(--green);}
.pill.bad{border-color:#5a2f2f; color:var(--red);} .pill.bad b{color:var(--red);}

/* card */
.card{background:linear-gradient(180deg,var(--panel),#101216); border:1px solid var(--line);
  border-radius:16px; padding:20px 22px; margin-bottom:16px;}
.cardhead{display:flex; align-items:center; gap:10px; margin-bottom:14px; color:var(--amber);}
.cardhead h4{margin:0; font-family:'IBM Plex Sans'; font-weight:600; font-size:14px;
  letter-spacing:.02em; color:var(--ink);}
.cardhead .tag{margin-left:auto; font-family:'IBM Plex Mono'; font-size:10px; letter-spacing:.18em;
  text-transform:uppercase; color:var(--faint); border:1px solid var(--line2); border-radius:6px; padding:3px 8px;}

/* answer */
.answer{background:linear-gradient(135deg,#1a1710,#121317); border:1px solid var(--amber-line);
  border-left:3px solid var(--amber); border-radius:16px; padding:22px 24px; display:flex; gap:16px;
  box-shadow:0 24px 60px -34px var(--amber);}
.answer .ic{color:var(--amber); flex-shrink:0; margin-top:2px;}
.answer .txt{font-family:'Instrument Serif',serif; font-size:23px; line-height:1.4; color:var(--ink);}

/* code + dataframe */
.stCode, pre, code{font-family:'IBM Plex Mono',monospace !important;}
[data-testid="stCode"]{border:1px solid var(--line); border-radius:12px;}
[data-testid="stDataFrame"]{border:1px solid var(--line); border-radius:12px; overflow:hidden;}

/* error */
.errbox{background:#1f1413; border:1px solid #5a2f2f; border-left:3px solid var(--red);
  border-radius:14px; padding:18px 20px; color:#f0c0bd; display:flex; gap:14px; align-items:flex-start;}
.errbox .ic{color:var(--red); flex-shrink:0;}

/* sample chips */
.chiprow{display:flex; gap:8px; flex-wrap:wrap; margin:2px 0 0;}
hr.div{border:none; border-top:1px solid var(--line); margin:30px 0 24px;}
</style>
""", unsafe_allow_html=True)


def render_pipeline(done: set, active, rejected: bool) -> str:
    cells = []
    for i, (_, label, sub, icon) in enumerate(PIPELINE):
        cls = "pstep"
        badge = ""
        if rejected and i == 2 and 2 in done:
            cls += " bad"; badge = f'<div class="badge">{ICON["x"]}</div>'
        elif i in done:
            cls += " done"; badge = f'<div class="badge">{ICON["check"]}</div>'
        elif i == active:
            cls += " active"
        cells.append(
            f'<div class="{cls}"><div class="bar"></div>{badge}'
            f'<div class="ring">{ICON[icon]}</div>'
            f'<div class="lbl">{label}</div><div class="sub">{sub}</div></div>'
        )
    return f'<div class="pipe">{"".join(cells)}</div>'


def render_progress(done: set, caption: str) -> str:
    pct = int(len(done) / len(PIPELINE) * 100)
    return (f'<div class="prog"><span style="width:{pct}%"></span></div>'
            f'<div class="progcap">{caption}</div>')


# ─────────────────────────────────────────────────────────────────────────────
# Masthead
# ─────────────────────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="kicker">Natural Language · Data Intelligence</div>
<div class="mast">
  <div class="mark">{ICON['bolt']}</div>
  <div>
    <h1 class="title">Lumen <em>Query Console</em></h1>
  </div>
</div>
<p class="lede">Ask in plain English. The agent retrieves schema context, writes the query,
<b>validates it for safety</b>, runs it on Postgres or MongoDB, and explains the result —
every step shown live.</p>
""", unsafe_allow_html=True)

# State
if "engine" not in st.session_state: st.session_state.engine = "PostgreSQL · SQL"
if "q" not in st.session_state: st.session_state.q = ""

# Engine selector
st.markdown('<div class="seclabel"><span class="dot"></span>Data Source</div>', unsafe_allow_html=True)
engine_label = st.radio("engine", ["PostgreSQL · SQL", "MongoDB · NoSQL"],
                        horizontal=True, label_visibility="collapsed",
                        key="engine")
engine = "sql" if engine_label.startswith("Postgre") else "nosql"

# Question
st.markdown('<div class="seclabel" style="margin-top:20px;"><span class="dot"></span>Your Question</div>',
            unsafe_allow_html=True)
col_in, col_btn = st.columns([5, 1])
with col_in:
    question = st.text_input("q", key="q", label_visibility="collapsed",
                             placeholder="Who was our top-performing salesperson last month?")
with col_btn:
    go = st.button("Analyze", width="stretch", type="primary")

# Sample chips
st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)
samples = ["Top 5 products by revenue",
           "How many employees are in the Sales department?",
           "Average sale amount per category"]
cols = st.columns(len(samples))
for c, s in zip(cols, samples):
    if c.button(s, key="s_" + s, width="stretch"):
        st.session_state.q = s
        question = s
        go = True

st.markdown('<hr class="div"/>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# Run + live stream
# ─────────────────────────────────────────────────────────────────────────────
if go and question.strip():
    track = st.empty()
    done, active, rejected, result = set(), 0, False, None

    track.markdown(render_pipeline(done, active, rejected)
                   + render_progress(done, "Initializing pipeline…"),
                   unsafe_allow_html=True)
    try:
        with requests.post(f"{API_URL}/ask/stream",
                           json={"question": question, "engine": engine},
                           stream=True, timeout=180) as r:
            r.raise_for_status()
            for raw in r.iter_lines():
                if not raw:
                    continue
                line = raw.decode("utf-8")
                if not line.startswith("data: "):
                    continue
                evt = json.loads(line[6:])

                if "final" in evt:
                    result = evt["final"]
                    break

                node = evt.get("node")
                if node == "error_output":
                    done.add(2); rejected = True; active = None
                    cap = "Query rejected by validation — halting."
                elif node in NODE_INDEX:
                    idx = NODE_INDEX[node]
                    done.add(idx)
                    active = idx + 1 if idx + 1 < len(PIPELINE) else None
                    cap = f"Completed · {PIPELINE[idx][1]}"
                else:
                    cap = "Working…"
                track.markdown(render_pipeline(done, active, rejected)
                               + render_progress(done, cap),
                               unsafe_allow_html=True)
    except Exception as e:
        st.markdown(f'<div class="errbox"><span class="ic">{ICON["x"]}</span>'
                    f'<div><b>Backend unreachable.</b><br>{e}</div></div>',
                    unsafe_allow_html=True)
        st.stop()

    # final tracker frame
    final_done = set(range(len(PIPELINE))) if not rejected else {0, 1, 2}
    track.markdown(render_pipeline(final_done, None, rejected)
                   + render_progress(final_done if not rejected else {0, 1, 2},
                                     "Rejected." if rejected else "Pipeline complete."),
                   unsafe_allow_html=True)

    if not result:
        st.stop()

    st.markdown('<div style="height:18px"></div>', unsafe_allow_html=True)

    # Rejected / error
    if result.get("error"):
        st.markdown(
            f'<div class="errbox"><span class="ic">{ICON["shield"]}</span>'
            f'<div><b>{result["error"]}</b><br>'
            f'<span style="color:#c9a;">The agent refused to run an unsafe or invalid query. '
            f'No data was modified.</span></div></div>', unsafe_allow_html=True)

    # Stat pills
    vstat = result.get("validation_status")
    vcls = "ok" if vstat == "ok" else ("bad" if vstat == "rejected" else "")
    nrows = len(result.get("rows") or [])
    st.markdown(
        f'<div class="stats">'
        f'<div class="pill">{ICON["leaf"] if engine=="nosql" else ICON["database"]}'
        f'&nbsp;Engine&nbsp;<b>{"MongoDB" if engine=="nosql" else "PostgreSQL"}</b></div>'
        f'<div class="pill {vcls}">{ICON["shield"]}&nbsp;Validation&nbsp;<b>{vstat or "—"}</b></div>'
        f'<div class="pill">{ICON["rows"]}&nbsp;Rows&nbsp;<b>{nrows}</b></div>'
        f'</div>', unsafe_allow_html=True)

    # Answer
    if result.get("summary"):
        st.markdown(
            f'<div class="answer"><span class="ic">{ICON["spark"]}</span>'
            f'<div class="txt">{result["summary"]}</div></div>',
            unsafe_allow_html=True)

    st.markdown('<div style="height:18px"></div>', unsafe_allow_html=True)
    left, right = st.columns(2)

    with left:
        st.markdown(
            f'<div class="cardhead">{ICON["code"]}<h4>Generated Query</h4>'
            f'<span class="tag">{"MQL" if engine=="nosql" else "SQL"}</span></div>',
            unsafe_allow_html=True)
        st.code(result.get("query") or "—", language="json" if engine == "nosql" else "sql")

    with right:
        st.markdown(
            f'<div class="cardhead">{ICON["rows"]}<h4>Raw Result</h4>'
            f'<span class="tag">{nrows} rows</span></div>', unsafe_allow_html=True)
        rows = result.get("rows") or []
        if rows:
            st.dataframe(pd.DataFrame(rows), width="stretch", height=min(360, 80 + 34 * len(rows)))
        else:
            st.markdown('<div class="card" style="color:var(--faint);text-align:center;">'
                        'No rows returned.</div>', unsafe_allow_html=True)
