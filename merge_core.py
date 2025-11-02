# merge_core.py
import os, time, requests, pandas as pd
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("DATA_GOV_API_KEY")

IMD_CSV = r"D:\User1\samarth\sub-division_rainfall_act_dep_1901-2015.csv"
AGRI_RID = "35be999b-0208-4354-b557-f6ca9a5355de"
AGRI_BASE = f"https://api.data.gov.in/resource/{AGRI_RID}"
AGRI_CACHE = "data/agri_cache.parquet"

# ---------- IMD ----------
def load_imd(imd_csv=IMD_CSV):
    df = pd.read_csv(imd_csv, encoding="utf-8")
    df.columns = [c.strip().upper().replace(" ", "_") for c in df.columns]
    df = df[df["PARAMETER"].str.upper().eq("ACTUAL")][["SUBDIVISION","YEAR","ANNUAL"]].copy()
    df["YEAR"] = pd.to_numeric(df["YEAR"], errors="coerce")
    df["ANNUAL"] = pd.to_numeric(df["ANNUAL"], errors="coerce")
    return df.dropna()

SUB_TO_STATE_OVERRIDES = {
    "SAURASHTRA & KUTCH":"Gujarat","GUJARAT REGION":"Gujarat",
    "WEST UTTAR PRADESH":"Uttar Pradesh","EAST UTTAR PRADESH":"Uttar Pradesh",
    "EAST MADHYA PRADESH":"Madhya Pradesh","WEST MADHYA PRADESH":"Madhya Pradesh",
    "HARYANA DELHI & CHANDIGARH":"Haryana","JAMMU & KASHMIR":"Jammu and Kashmir",
    "HIMACHAL PRADESH":"Himachal Pradesh","COASTAL ANDHRA PRADESH":"Andhra Pradesh",
    "RAYALASEEMA":"Andhra Pradesh","TELANGANA":"Telangana","KERALA":"Kerala",
    "COASTAL KARNATAKA":"Karnataka","NORTH INTERIOR KARNATAKA":"Karnataka","SOUTH INTERIOR KARNATAKA":"Karnataka",
    "TAMIL NADU":"Tamil Nadu","MARATHWADA":"Maharashtra","VIDARBHA":"Maharashtra",
    "MADHYA MAHARASHTRA":"Maharashtra","KONKAN & GOA":"Maharashtra",
    "GANG. WEST BENGAL":"West Bengal","SUB HIMALAYAN W. BENGAL & SIKKIM":"West Bengal",
    "ORISSA":"Odisha","CHHATTISGARH":"Chhattisgarh","EAST RAJASTHAN":"Rajasthan","WEST RAJASTHAN":"Rajasthan",
    "ASSAM & MEGHALAYA":"Assam","NAGA MANI MIZO TRIPURA":"Tripura",
    "ARUNACHAL PRADESH":"Arunachal Pradesh","ANDAMAN & NICOBAR ISLANDS":"Andaman and Nicobar Islands",
    "LAKSHADWEEP":"Lakshadweep","PUNJAB":"Punjab","UTTARAKHAND":"Uttarakhand","HARYANA":"Haryana"
}

def rainfall_by_state(imd_df, state_name):
    target = state_name.strip().upper()
    def to_state(sub):
        su = str(sub).strip().upper()
        if su in SUB_TO_STATE_OVERRIDES: return SUB_TO_STATE_OVERRIDES[su]
        return state_name if target in su else None
    tmp = imd_df.copy()
    tmp["_STATE"] = tmp["SUBDIVISION"].map(to_state)
    tmp = tmp[tmp["_STATE"].notna()]
    if tmp.empty: return pd.Series(dtype=float)
    return tmp.groupby("YEAR")["ANNUAL"].mean().sort_index()

# ---------- Agri (kept for later extensibility) ----------
def fetch_state_agri(state_name, max_pages=8, page_size=10000, retries=2):
    rows, offset = [], 0
    for _ in range(max_pages):
        params = {"api-key": API_KEY, "format": "json", "limit": page_size,
                  "offset": offset, "filters[state_name]": state_name}
        ok = False
        for attempt in range(retries+1):
            try:
                r = requests.get(AGRI_BASE, params=params, timeout=60)
                r.raise_for_status()
                recs = r.json().get("records", [])
                rows.extend(recs)
                ok = True
                break
            except Exception:
                time.sleep(1.25*(attempt+1))
        if not ok or len(recs) < page_size: break
        offset += page_size
    df = pd.DataFrame(rows)
    if df.empty: return df
    df.columns = [c.lower().replace(" ", "_") for c in df.columns]
    df = df.rename(columns={"crop_year":"year","production_":"production","area_":"area"})
    for c in ("year","area","production"):
        if c in df.columns: df[c] = pd.to_numeric(df[c], errors="coerce")
    return df

CITATIONS = [
    {"label":"IMD: Subdivision wise Rainfall & departure (1901–2015) – CSV, data.gov.in", "url":"https://data.gov.in"},
    {"label":"MoA&FW: District-wise, season-wise crop production (1997–2015) – API RID 35be999b-0208-4354-b557-f6ca9a5355de", "url":"https://data.gov.in"},
]
