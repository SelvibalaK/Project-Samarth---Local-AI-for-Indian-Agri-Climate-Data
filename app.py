# app.py
import re
import streamlit as st
import pandas as pd
import altair as alt
from merge_core import load_imd, rainfall_by_state, CITATIONS

import streamlit as st
if "history" not in st.session_state:
    st.session_state["history"] = []


st.set_page_config(page_title="Project Samarth – Agri + Climate Q&A", layout="wide")

# ---- Minimal styling (dual-tone blue/green) ----
st.markdown("""
<style>
:root{
  --pri:#0ea5e9; /* blue */
  --sec:#10b981; /* green */
}
.block-container{padding-top:1.5rem; padding-bottom:2rem;}
h1,h2,h3{letter-spacing:.2px}
button[kind="primary"]{background:linear-gradient(90deg,var(--pri),var(--sec))!important;border:0!important}
div[data-testid="stAlert"]{border-left:4px solid var(--pri)!important}
.card{border:1px solid #e6e8eb;border-radius:12px;padding:1rem 1.1rem;background:#fff}
.card h4{margin:0 0 .4rem 0}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,"Liberation Mono","Courier New",monospace}
.footer{opacity:.7;font-size:.86rem}
</style>
""", unsafe_allow_html=True)

st.title("🌾 Project Samarth – Agri + Climate Q&A")

# ---------- History (last 5) ----------
if "history" not in st.session_state: st.session_state["history"] = []
def add_history(q): 
    st.session_state["history"].insert(0, q)
    st.session_state["history"] = st.session_state["history"][:5]

# ---------- Prompt row ----------
default_q = "Show rainfall trend for Tamil Nadu from 2000 to 2015"
colA, colB = st.columns([3,1])
with colA:
    user_q = st.text_input("Ask anything (e.g., “Compare rainfall in TN vs KA, last 10 years”)", default_q)
with colB:
    go = st.button("Submit", use_container_width=True)

# ---------- Data load (IMD only for now) ----------
@st.cache_data(show_spinner=False)
def _load_imd():
    return load_imd()
imd = _load_imd()

# ---------- Light NLP parsing ----------
STATE_CANON = [
 "Andaman and Nicobar Islands","Andhra Pradesh","Arunachal Pradesh","Assam","Bihar","Chandigarh","Chhattisgarh",
 "Dadra and Nagar Haveli","Goa","Gujarat","Haryana","Himachal Pradesh","Jammu and Kashmir","Jharkhand","Karnataka",
 "Kerala","Madhya Pradesh","Maharashtra","Manipur","Meghalaya","Mizoram","Nagaland","Odisha","Puducherry","Punjab",
 "Rajasthan","Sikkim","Tamil Nadu","Telangana","Tripura","Uttar Pradesh","Uttarakhand","West Bengal"
]
ALIASES = {
 "tn":"Tamil Nadu","tamilnadu":"Tamil Nadu","tamil nadu":"Tamil Nadu",
 "ka":"Karnataka","karnataka":"Karnataka",
 "ap":"Andhra Pradesh","andhrapradesh":"Andhra Pradesh",
 "up":"Uttar Pradesh","mp":"Madhya Pradesh","wb":"West Bengal","odisha":"Odisha","orissa":"Odisha"
}

def normalize_state(tok:str):
    t = tok.strip().lower()
    if t in ALIASES: return ALIASES[t]
    # exact match
    for s in STATE_CANON:
        if t==s.lower(): return s
    # partial contains
    for s in STATE_CANON:
        if t in s.lower() or s.lower() in t: return s
    return None

def parse_years(text:str):
    text = text.lower()
    m = re.search(r"(\d{4})\s*(?:to|-|–|—)\s*(\d{4})", text)
    if m:
        a,b = int(m.group(1)), int(m.group(2))
        if a>b: a,b=b,a
        return ("range", a, b)
    m2 = re.search(r"last\s+(\d+)\s+years?", text)
    if m2:
        return ("last", int(m2.group(1)))
    return None

def extract_states(text:str):
    # capture tokens around vs/and/&, commas
    tokens = re.split(r"[,/&]| vs | versus | and ", text, flags=re.I)
    found = []
    for t in tokens:
        n = normalize_state(t)
        if n and n not in found: found.append(n)
    return found[:2]  # we support 1 or 2 states

# ---------- Run query ----------
def handle_rainfall_trend(state:str, years_sel):
    series = rainfall_by_state(imd, state)
    if series.empty: return None, "No rainfall data for that state."
    # narrow years
    if years_sel:
        mode = years_sel[0]
        if mode=="range":
            a,b = years_sel[1], years_sel[2]
            idx = [y for y in series.index if a<=y<=b]
            series = series.loc[idx] if len(idx) else series.iloc[0:0]
        elif mode=="last":
            n = years_sel[1]
            series = series.tail(n)
    if series.empty: return None, "No overlapping years for this selection."
    df = pd.DataFrame({"Year":series.index.astype(int),"Rainfall (mm)":series.values})
    return df, None

def make_line(df, title):
    return alt.Chart(df).mark_line(point=True).encode(
        x=alt.X("Year:O", title="Year"),
        y=alt.Y("Rainfall (mm):Q", title="Rainfall (mm)"),
        tooltip=["Year","Rainfall (mm)"]
    ).properties(height=300, title=title).configure_title(color="#0ea5e9").configure_axis(labelColor="#334155", titleColor="#334155")

# ---------- Controller ----------
if go and user_q.strip():
    add_history(user_q)
    years_sel = parse_years(user_q)
    states = extract_states(user_q)
    st.markdown("### 📊 Results")
    # if only one state -> trend; if two -> show both trends stacked quickly
    if len(states)==0:
        st.warning("Please mention at least one state (e.g., Tamil Nadu).")
    elif len(states)==1:
        st.caption(f"Query understood → **Rainfall trend**, State: **{states[0]}**, Years: **{years_sel or 'all available'}**")
        df, err = handle_rainfall_trend(states[0], years_sel)
        if err: st.warning(err)
        else:
            st.altair_chart(make_line(df, f"Rainfall Trend – {states[0]}"), use_container_width=True)
            st.dataframe(df.tail(10), use_container_width=True)
    else:
        st.caption(f"Query understood → **Rainfall comparison**, States: **{states[0]} vs {states[1]}**, Years: **{years_sel or 'all available'}**")
        c1, c2 = st.columns(2)
        dfA, errA = handle_rainfall_trend(states[0], years_sel)
        dfB, errB = handle_rainfall_trend(states[1], years_sel)
        if errA: c1.warning(errA)
        else: c1.altair_chart(make_line(dfA, f"{states[0]}"), use_container_width=True); c1.dataframe(dfA.tail(10), use_container_width=True)
        if errB: c2.warning(errB)
        else: c2.altair_chart(make_line(dfB, f"{states[1]}"), use_container_width=True); c2.dataframe(dfB.tail(10), use_container_width=True)

# ---------- History + Citations ----------
st.markdown("### 🕘 History (last 5)")
if st.session_state["history"]:
    for q in st.session_state["history"]:
        st.markdown(f"- {q}")
else:
    st.caption("No queries yet.")

st.markdown("### 🔗 Sources / Citations")
for c in CITATIONS:
    st.markdown(f"- {c['label']}")
st.markdown('<div class="footer">Built for the Public Tech Challenge • Accuracy & Traceability first</div>', unsafe_allow_html=True)
