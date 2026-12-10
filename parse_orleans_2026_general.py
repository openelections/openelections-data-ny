"""Orleans County NY 2026 general -> 2026/counties/20261103__ny__general__orleans__precinct.csv

The source PDF is image-only.  Its 16 pages were read by Claude from page images and
transcribed into ``orleans_2026_general_transcription.txt`` (no PaddleOCR).  Every table
was checked on transcription: each precinct row's cells sum to its Total column and each
column's precinct sum equals the printed TOTAL row.  This script re-runs those checks and
emits the 7-column CSV.
"""
import csv, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "2026/counties/20261103__ny__general__orleans__precinct.csv"
T = HERE / "orleans_2026_general_transcription.txt"

H = "Kathy C. Hochul"; B = "Bruce A. Blakeman"
TAIL = [("Write-in", ""), ("Over Votes", ""), ("Under Votes", "")]
def lst(*pairs): return list(pairs)

# key -> (office, district, [(candidate, party)...] before the tail, tail columns)
SPEC = {
 "d02": ("Governor", "", [(H,"DEM"),(H,"WOR"),(B,"REP"),(B,"CON"),(B,"Vote Affordable")], TAIL),
 "d03": ("Comptroller", "", [("Thomas P. DiNapoli","DEM"),("Thomas P. DiNapoli","WOR"),("Joseph Hernandez","REP"),("Joseph Hernandez","CON")], TAIL),
 "d04": ("Attorney General", "", [("Letitia A. James","DEM"),("Letitia A. James","WOR"),("Saritha Komatireddy","REP"),("Saritha Komatireddy","CON")], TAIL),
 "d05": ("U.S. House", "24", [("Alissa J. Ellman","DEM"),("Alissa J. Ellman","WOR"),("Claudia Tenney","REP"),("Claudia Tenney","CON")], TAIL),
 "d06": ("State Senate", "62", [("Thomas E. Arida","DEM"),("Thomas E. Arida","WOR"),("Robert G. Ortt","REP"),("Robert G. Ortt","CON")], TAIL),
 "d07": ("State Assembly", "139", [("Sarah R. Wolcott","DEM"),("Stephen M. Hawley","REP"),("Stephen M. Hawley","CON")], TAIL),
 "d08": ("County Legislator", "At Large West", [("Merle L. Skip Draper","REP")], TAIL),
 "d09": ("County Legislator", "At Large Central", [("Marlene Seielstad","DEM"),("Donald J. Allport","REP")], TAIL),
 "d10": ("County Legislator", "At Large East", [("Edward F. Morgan","REP")], TAIL),
 "d11a": ("County Legislator", "1", [("William Eick","REP")], TAIL),
 "d11b": ("County Legislator", "2", [("Lynne M. Johnson","REP")], TAIL),
 "d11c": ("County Legislator", "3", [("Fred Miller","DEM")], TAIL),
 "d12a": ("County Legislator", "4", [("John M. Fitzak","REP")], TAIL),
 "d12b": ("Albion Supervisor", "", [("F. Richard Remley","REP")], TAIL),
 "d12c": ("Albion Town Justice", "", [("Joseph Fuller","REP"),("Gary Moore","REP")], TAIL),
 "d13a": ("Barre Supervisor", "", [("Stephen F. Coville, II","REP")], TAIL),
 "d13b": ("Clarendon Supervisor", "", [("Frederick F. Seeman","REP"),("Frederick F. Seeman","LaLife")], TAIL),
 "d13c": ("Gaines Supervisor", "", [("Tyler James Allport","REP")], TAIL),
 "d13d": ("Gaines Superintendent of Highways (one year to fill vacancy)", "", [("Robert F. Verhagen","REP")], TAIL),
 "d14a": ("Kendall Supervisor", "", [("Anthony Cammarata","REP")], TAIL),
 "d14b": ("Kendall Superintendent of Highways", "", [("Eric Maxon","REP")], TAIL),
 "d14c": ("Murray Supervisor", "", [("Gerald Rightmyer","REP")], TAIL),
 "d15a": ("Shelby Supervisor", "", [("Jim Heminway","REP")], TAIL),
 "d15b": ("Shelby Proposition 1", "", [("Yes",""),("No","")], TAIL[1:]),
 "d15c": ("Shelby Proposition 2", "", [("Yes",""),("No","")], TAIL[1:]),
 "d15d": ("Yates Supervisor", "", [("Susan Hrovat","REP")], TAIL),
 "d16": ("State Supreme Court Justice", "8",
   [("Craig R. Bucki","DEM"),("Craig R. Bucki","WOR"),("Anne E. Joynt","DEM"),("Anne E. Joynt","WOR"),
    ("Michael L. Amodeo","DEM"),("Michael L. Amodeo","REP"),("Michael L. Amodeo","WOR"),
    ("Robert N. Richardson","DEM"),("Robert N. Richardson","REP"),("Robert N. Richardson","CON"),
    ("Deanne M. Tripi","REP"),("Deanne M. Tripi","CON"),("Jonathan S. Hickey","REP"),("Jonathan S. Hickey","CON"),
    ("Robert R. Vario","CON")], TAIL),
}

def sections():
    cur = None; d = {}
    for l in T.read_text().splitlines():
        if l.startswith("#") and not l.startswith("##"): continue
        if l.startswith("## "): cur = l[3:].strip(); d[cur] = []; continue
        if l.strip(): n, v = l.split("|"); d[cur].append((n, list(map(int, v.split(",")))))
    return d

def main():
    secs = sections(); rows = []; bad = 0
    for key, (office, dist, cands, tail) in SPEC.items():
        cols = cands + tail
        data = [(n, v) for n, v in secs[key] if n != "TOTAL"]
        tot = [v for n, v in secs[key] if n == "TOTAL"][0]
        for n, v in data:                          # row sum == Total column
            if sum(v[:-1]) != v[-1]: bad += 1; print("ROW", key, n)
        for i in range(len(tot)):                  # column sum == TOTAL row
            if sum(v[i] for _, v in data) != tot[i]: bad += 1; print("COL", key, i)
        assert len(data[0][1]) == len(cols) + 1, key
        for n, v in data:
            for (cand, party), x in zip(cols, v[:-1]):
                rows.append(["Orleans", n, office, dist, cand, party, x])
    print(f"orleans: {len(rows)} rows, {len({r[1] for r in rows})} precincts, {bad} check failures")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["county","precinct","office","district","candidate","party","votes"]); w.writerows(rows)
    return bad
sys.exit(1 if main() else 0)
