"""Download raw data.

1. QWI (LEHD, U.S. Census Bureau): state x NAICS 3-digit x sex*age files,
   private ownership, for all 50 states + DC, from the latest release.
2. OEWS May 2019 national industry-specific staffing patterns (BLS), used to
   convert occupation-level AI exposure into industry-level exposure.

The Eloundou et al. (2024) exposure scores and the BLS Employment Projections
education/training table are taken from the authors' public repository
(https://github.com/openai/GPTs-are-GPTs) and stored in data/raw/.

Files that already exist are not downloaded again.
"""
import re
import sys
import zipfile

import requests

from config import RAW, STATES

QWI_BASE = "https://lehd.ces.census.gov/data/qwi/latest_release"
OEWS_URL = "https://www.bls.gov/oes/special-requests/oesm19in4.zip"
HEADERS = {"User-Agent": "Mozilla/5.0 (academic research project)"}


def fetch(url: str, dest) -> None:
    """Stream a URL to disk unless the file already exists."""
    if dest.exists() and dest.stat().st_size > 0:
        return
    with requests.get(url, headers=HEADERS, stream=True, timeout=120) as r:
        r.raise_for_status()
        tmp = dest.with_suffix(dest.suffix + ".part")
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
        tmp.rename(dest)


def qwi_filename(state: str) -> str:
    """Find the sex*age / state / NAICS-3 / private / unadjusted file for a state.

    The file name is read from the release's directory listing so that the
    script keeps working across releases.
    """
    listing = requests.get(f"{QWI_BASE}/{state}/", headers=HEADERS, timeout=60).text
    pat = rf"qwi_{state}_sa_f_gs_n3_op_u\.csv\.gz"
    m = re.search(pat, listing)
    if not m:
        raise FileNotFoundError(f"No file matching {pat} in {QWI_BASE}/{state}/")
    return m.group(0)


def main() -> None:
    qdir = RAW / "qwi"
    qdir.mkdir(exist_ok=True)
    for st in STATES:
        name = qwi_filename(st)
        print(f"QWI {st}: {name}", flush=True)
        fetch(f"{QWI_BASE}/{st}/{name}", qdir / name)

    zpath = RAW / "oesm19in4.zip"
    print("OEWS May 2019 industry staffing patterns", flush=True)
    fetch(OEWS_URL, zpath)
    with zipfile.ZipFile(zpath) as z:
        for member in z.namelist():
            if re.search(r"nat3d.*\.xlsx$", member):
                (RAW / "oews_nat3d_2019.xlsx").write_bytes(z.read(member))
                print("  extracted", member)

    for f in ("occ_level.csv", "occupation_2023_final.xlsx"):
        if not (RAW / f).exists():
            sys.exit(f"Missing {f}: copy it from github.com/openai/GPTs-are-GPTs/data")
    print("Done.")


if __name__ == "__main__":
    main()
