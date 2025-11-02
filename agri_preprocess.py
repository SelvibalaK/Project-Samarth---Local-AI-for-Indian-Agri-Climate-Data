#test6.py
import os, requests, pandas as pd
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("DATA_GOV_API_KEY")
RID = "35be999b-0208-4354-b557-f6ca9a5355de"
BASE = f"https://api.data.gov.in/resource/{RID}"

def fetch_all(max_pages=40, page_size=10000):
    rows, offset = [], 0
    for _ in range(max_pages):
        r = requests.get(BASE, params={
            "api-key": API_KEY, "format": "json",
            "limit": page_size, "offset": offset
        }, timeout=60)
        j = r.json()
        recs = j.get("records", [])
        if not recs: break
        rows.extend(recs)
        offset += page_size
    df = pd.DataFrame(rows)
    if df.empty: return df
    df.columns = [c.lower().replace(" ", "_") for c in df.columns]
    df = df.rename(columns={"crop_year":"year", "production_":"production", "area_":"area"})
    for c in ("year","area","production"):
        if c in df.columns: df[c] = pd.to_numeric(df[c], errors="coerce")
    return df

agri = fetch_all()
print("AGRI shape:", agri.shape)
print("Columns:", list(agri.columns))

def uniq(df, col, n=30):
    vals = sorted({str(x).strip() for x in df[col].dropna().unique()})
    print(f"\n{col} — unique: {len(vals)}; first {min(n,len(vals))}: {vals[:n]}")
    return vals

if not agri.empty:
    states  = uniq(agri, "state_name", n=50)
    seasons = uniq(agri, "season", n=20)
    crops   = uniq(agri, "crop", n=50)
    years   = sorted(int(x) for x in agri["year"].dropna().unique())
    print("\nYear range:", years[:5], "...", years[-5:])

    pd.Series(states).to_csv("agri_states.csv", index=False, header=["state_name"])
    pd.Series(seasons).to_csv("agri_seasons.csv", index=False, header=["season"])
    pd.Series(crops).to_csv("agri_crops.csv", index=False, header=["crop"])
    pd.Series(years).to_csv("agri_years.csv", index=False, header=["year"])

    # optional cache to speed up dev
    agri.to_parquet("agri_cache.parquet", index=False)
