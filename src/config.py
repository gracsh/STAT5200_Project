"""Shared paths and constants for the project.

All scripts import from here so that paths and sample definitions are set in
one place.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
FIG = ROOT / "output" / "figures"
TAB = ROOT / "output" / "tables"

for _p in (RAW, PROC, FIG, TAB):
    _p.mkdir(parents=True, exist_ok=True)

# 50 states + DC (postal codes, lower case as used in LEHD file paths)
STATES = [
    "al", "ak", "az", "ar", "ca", "co", "ct", "de", "dc", "fl", "ga", "hi", "id",
    "il", "in", "ia", "ks", "ky", "la", "me", "md", "ma", "mi", "mn", "ms", "mo",
    "mt", "ne", "nv", "nh", "nj", "nm", "ny", "nc", "nd", "oh", "ok", "or", "pa",
    "ri", "sc", "sd", "tn", "tx", "ut", "vt", "va", "wa", "wv", "wi", "wy",
]

# QWI age groups (agegrp codes)
AGE_LABELS = {
    "A03": "22-24",
    "A04": "25-34",
    "A05": "35-44",
    "A06": "45-54",
}
YOUNG = "A03"           # main early-career group (Tucker 2026)
OLDER = ["A05", "A06"]  # comparison groups for the triple difference

# Sample window and event date
START_YEAR = 2017
EVENT_YEAR, EVENT_Q = 2022, 4   # ChatGPT released 30 Nov 2022 -> 2022q4 is event quarter 0
REF_K = -1                      # omitted event time (2022q3)

# QWI indicators used
QWI_VARS = ["Emp", "HirA", "Sep", "EarnS"]

# OJT months implied by BLS "typical on-the-job training" categories
OJT_MONTHS = {
    "None": 0.0,
    "Short-term on-the-job training": 0.5,      # 1 month or less
    "Moderate-term on-the-job training": 6.5,   # 1 to 12 months
    "Long-term on-the-job training": 18.0,      # more than 12 months
    "Internship/residency": 24.0,
    "Apprenticeship": 48.0,                     # typically 3-5 years
}

# NAICS 2017 -> 2022 at the 3-digit level, for subsectors whose codes changed.
# QWI (R2026) uses NAICS 2022; OEWS May 2019 uses NAICS 2017. Each 2022 code
# gets the employment-weighted average of its 2017 components. Nonstore
# retailers (454) were split across many 2022 codes and are not mapped.
NAICS17_TO_22 = {
    "449": ["442", "443"],   # furniture/home furnishings + electronics/appliance
    "455": ["452"],          # general merchandise
    "456": ["446"],          # health and personal care
    "457": ["447"],          # gasoline stations (and fuel dealers)
    "458": ["448"],          # clothing and accessories
    "459": ["451", "453"],   # sporting goods/hobby/books + miscellaneous
    "513": ["511"],          # publishing industries
    "516": ["515"],          # broadcasting and content providers
}
