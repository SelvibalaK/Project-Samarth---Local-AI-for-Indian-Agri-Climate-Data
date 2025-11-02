#test3.py
import pandas as pd
imd_raw = pd.read_csv(r"D:\User1\samarth\sub-division_rainfall_act_dep_1901-2015.csv", encoding="utf-8")

imd_raw.columns = [c.strip().upper().replace(" ", "_") for c in imd_raw.columns]

imd = imd_raw[imd_raw["PARAMETER"].str.upper() == "ACTUAL"].copy()

use_cols = ["SUBDIVISION", "YEAR", "ANNUAL"]
imd = imd[use_cols]

imd["YEAR"] = pd.to_numeric(imd["YEAR"], errors="coerce")
imd["ANNUAL"] = pd.to_numeric(imd["ANNUAL"], errors="coerce")
imd = imd.dropna()

print("Cleaned IMD shape:", imd.shape)
print(imd.head())
print(imd["SUBDIVISION"].unique()[:10])


tn_subs = {"TAMIL NADU"}
ka_subs = {"COASTAL KARNATAKA", "NORTH INTERIOR KARNATAKA", "SOUTH INTERIOR KARNATAKA"}

tn_rain = imd[imd["SUBDIVISION"].str.upper().isin(tn_subs)].groupby("YEAR")["ANNUAL"].mean()
ka_rain = imd[imd["SUBDIVISION"].str.upper().isin(ka_subs)].groupby("YEAR")["ANNUAL"].mean()

print("TN last 5:\n", tn_rain.tail())
print("KA last 5:\n", ka_rain.tail())


