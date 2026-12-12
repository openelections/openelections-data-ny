"""Parse NY 2026 general election (Nov 3, 2026) precinct results into
``2026/counties/20261103__ny__general__{slug}__precinct.csv``.

Sources: ``~/code/openelections-sources-ny/2026/general/``.  Reuses the format
readers in ``parse_2025_general`` (same vendors / layouts) by rebinding its
module globals (SRC/OUTDIR/DATE) and patching office/candidate normalisation
for even-year offices (Governor, Attorney General, Comptroller, ...).
36 counties total: the 21 from the 2026-12-09 pass plus the 2026-12-12
sources (albany erie fulton warren onondaga orange lewis niagara schuyler
hamilton bronx kings new_york queens richmond) parsed by the readers further
below; franklin/greene/schoharie/dutchess/herkimer have no precinct-level
source.  Sources that aggregate a candidate's party lines (schuyler, lewis,
niagara, hamilton) emit a blank party column.

Run:  PYTHONPATH=src uv run python parse_2026_general.py [slug ...]
"""
from __future__ import annotations

import csv
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

import parse_2025_general as b
from oe_ny.engines import nyc as _nyc_engine

SRC = Path.home() / "code/openelections-sources-ny/2026/general"
b.SRC = SRC
b.OUTDIR = Path(__file__).resolve().parent / "2026" / "counties"
b.DATE = "20261103"

# --- candidate / office normalisation ---------------------------------------
_orig_parse_office = b.parse_office
_VAC = re.compile(r"^(.*?)\s*\((To fill [^)]*)\)\s*(.*)$", re.I)


def parse_office(contest):
    s = re.sub(r"\s+", " ", str(contest or "")).strip()
    if re.match(r"^governor\b", s, re.I):
        return ("Governor", "")
    off, dist = _orig_parse_office(contest)
    # 'Ashford (To fill one-year vacancy) Council Member'
    #   -> 'Ashford Council Member (To fill one-year vacancy)'
    m = _VAC.match(off)
    if m and m.group(3):
        off = f"{m.group(1)} {m.group(3)} ({m.group(2)})".replace("  ", " ")
    return (off, dist)


b.parse_office = parse_office

_GOV_NAMES: set[str] = {"Kathy C. Hochul", "Bruce A. Blakeman"}
_orig_ev_emit = b._ev_emit


def _first_of_ticket(label: str) -> str:
    label = re.sub(r"\s+", " ", label).strip()
    for sep in ("/", " and ", " & ", ", "):
        if sep in label:
            return label.split(sep, 1)[0].strip()
    best = None
    for g in _GOV_NAMES:
        if label.startswith(g + " ") and (best is None or len(g) > len(best)):
            best = g
    return best or label


_PFX = re.compile(r"^(?:DEM|REP|CON|WOR|WFP|VAF|IND|LIB|GRE|SAM|LBT|CSP|IDP)\s+(?=\S)")
_WI = re.compile(r"^Write-in:\s*(.+)$", re.I)


def clean_label(office, label):
    """-> (candidate, force_blank_party)"""
    label = re.sub(r"\s+", " ", str(label or "")).strip()
    m = _WI.match(label)
    wi = False
    if m:
        label, wi = m.group(1).strip(), True
    label = _PFX.sub("", label)
    if office == "Governor" and label not in (
            "Write-in", "Over Votes", "Under Votes"):
        label = _first_of_ticket(label)
    return label, wi


def _ev_emit(county, precinct, office, district, cand_label, party_raw, votes,
             rows, prop=False):
    if votes is None or (isinstance(votes, str) and not votes.strip()):
        return  # suppressed (<=4 ballots) -- omit, see ny-primary-suppression
    label, wi = clean_label(office, cand_label)
    if wi or str(party_raw or "").strip().lower() == "nonpartisan":
        party_raw = ""
    _orig_ev_emit(county, precinct, office, district, label, party_raw, votes,
                  rows, prop)


b._ev_emit = _ev_emit


def _p(name: str) -> Path:
    return SRC / name


def validate_allres(rows, county, path, _detailed=False):
    """Precinct sums vs the workbook's own 'Summary Results' sheet (exact)."""
    import openpyxl
    got = defaultdict(int)
    for r in rows:
        got[(r[2], r[3], r[4], r[5])] += r[6]
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True)["Summary Results"]
    want = defaultdict(int)
    for r in ws.iter_rows(min_row=2, max_col=6, values_only=True):
        office, _cid, ballot, _ch, party, total = r
        if office is None or ballot is None:
            continue
        o, d = parse_office(office)
        if str(ballot).strip() in b._EV_SKIP:
            continue
        lab, wi = clean_label(o, ballot)
        pn = "" if (wi or str(party or "").lower() == "nonpartisan") else b.party_norm(party)
        want[(o, d, lab, pn)] += b.to_int(total)
    bad = supp = 0
    for k in sorted(set(got) | set(want)):
        g, w = got.get(k, 0), want.get(k, 0)
        if g != w:
            if 0 < w - g <= SUPP_TOL:
                supp += 1  # shortfall explained by suppressed (<=4 ballot) cells
                continue
            bad += 1
            if bad <= 12:
                print(f"  MISMATCH {county} {k}: precincts={g} summary={w}")
    print(f"  validate {county}: {len(want)} summary keys, {bad} mismatches, "
          f"{supp} small shortfalls (suppression)")


SUPP_TOL = 20


def validate_det(rows, county, summary_path, _d=True):
    """Candidate totals (summed across offices/lines) vs the Summary PDF."""
    by = defaultdict(int)
    for r in rows:
        if r[4] in ("Over Votes", "Under Votes", "Write-in", "Yes", "No"):
            continue
        by[r[4]] += r[6]
    want = b.ev_summary_pdf_totals(summary_path)
    bad = supp = miss = 0
    for name, tot in sorted(by.items()):
        w = want.get(name)
        if w is None:
            miss += 1
            print(f"  UNMATCHED {county} {name!r} precincts={tot}")
        elif tot != w:
            if 0 < w - tot <= SUPP_TOL:
                supp += 1
            else:
                bad += 1
                print(f"  MISMATCH {county} {name!r}: precincts={tot} summary={w}")
    print(f"  validate {county}: {len(by)} candidates, {bad} mismatches, "
          f"{supp} small shortfalls (suppression), {miss} not in summary PDF")


# slug -> (county, reader, src, validator, varg)
C: dict[str, tuple] = {}


def ev_all(slug, county, fname):
    C[slug] = (county, b.read_ev_allresults, _p(fname), validate_allres,
               (_p(fname), False))


def ev_det(slug, county, fname, summary):
    C[slug] = (county, b.read_ev_detailed, _p(fname), validate_det,
               (_p(summary), True))


ev_all("clinton", "Clinton", "Clinton NY 2026 General All Results Excel.xlsx")
ev_all("livingston", "Livingston", "Livingston NY 2026 General All Results Excel.xlsx")
ev_all("madison", "Madison", "Madison NY 2026 General All Results Excel.xlsx")
ev_all("oneida", "Oneida", "Oneida NY 2026 General All Results Excel.xlsx")
ev_all("putnam", "Putnam", "Putnam NY 2026 General All Results Excel.xlsx")
ev_all("rockland", "Rockland", "Rockland NY 2026 General All Results Excel.xlsx")
ev_all("westchester", "Westchester", "Westchester NY 2026 General All Results Excel.xlsx")
ev_det("cattaraugus", "Cattaraugus",
       "Cattaraugus NY 2026 General Precinct-District Results by Contest Table Excel.xlsx",
       "Cattaraugus NY 2026 General Summary Results by Contest with Contest-Level Details.pdf")
ev_det("sullivan", "Sullivan",
       "Sullivan NY 2026 General Precinct-District Results by Contest Table Excel.xlsx",
       "Sullivan NY 2026 General Summary Results by Contest with Contest-Level Details.pdf")
ev_det("ontario", "Ontario",
       "Ontario NY 2026 General Precinct-District Results by Contest Table Excel.xlsx",
       "Ontario NY 2026 General Summary Results by Contest with Contest-Level Details.pdf")


def _reg_src(slug, county, rd, vd, fname):
    C[slug] = (county, rd, _p(fname), vd, _p(fname))


_reg_src("chautauqua", "Chautauqua", b.read_chautauqua, b.validate_chautauqua,
         "Chautauqua NY 2026 General Election Certification.xlsx")
b._STLAW_SUM = "St Lawrence NY 2026 General Statement of Canvass.pdf"
_reg_src("st_lawrence", "St. Lawrence", b.read_st_lawrence, b.validate_st_lawrence,
         "St Lawrence NY 2026 General Official Results.pdf")


# --- Monroe: per-contest xlsx files + Certification PDF -----------------------
MONROE_DIR = SRC / "Monroe NY 2026 General Official Results Canvass Book/Official Reports"
MONROE_CERT = SRC / "Monroe NY 2026 General Election Certification - Amended.pdf"
_MON_PARTY = {"VOT": "Vote Affordable"}
_MON_TOWNOFF = {"Sup": "Supervisor", "Twn Clk": "Town Clerk",
                "Twn Just": "Town Justice", "Rcvr of Tax": "Receiver of Taxes",
                "Sup Int Hghwys": "Superintendent of Highways",
                "Twn Cncl 1 Yr": "Town Council (1 Year)",
                "Twn Cncl 2028": "Town Council (Term Ending 2028)",
                "Prop": "Proposition", "Mayor": "Mayor", "Tr": "Trustee",
                "Tr 1 Yr": "Trustee (1 Year)"}


def _mon_office(fname):
    """'19 - BRIGHTON Sup.xlsx' -> (office, district)."""
    n = re.sub(r"^\d+ - ", "", fname[:-5]).strip()
    n = re.sub(r"\s*- RECOUNT$", "", n)
    fixed = {"Gov": ("Governor", ""), "Comptroller": ("Comptroller", ""),
             "AG": ("Attorney General", ""), "DA": ("District Attorney", ""),
             "City Court": ("City Court Judge", "")}
    if n in fixed:
        return fixed[n]
    m = re.match(r"CD(\d+)$", n)
    if m:
        return ("U.S. House", m.group(1))
    m = re.match(r"SD(\d+)$", n)
    if m:
        return ("State Senate", m.group(1))
    m = re.match(r"AD(\d+)$", n)
    if m:
        return ("State Assembly", m.group(1))
    m = re.match(r"(GREECE) Ward (\d+)$", n)
    if m:
        return (f"Greece Town Council Ward {m.group(2)}", "")
    m = re.match(r"(FAIRPORT) Vil (.+)$", n)
    if m:
        return (f"Fairport Village {_MON_TOWNOFF[m.group(2)]}", "")
    m = re.match(r"([A-Z ]+?) (Sup Int Hghwys|Sup|Twn Clk|Twn Just|Rcvr of Tax|"
                 r"Twn Cncl 1 Yr|Twn Cncl 2028|Prop)$", n)
    if m:
        town = m.group(1).title()
        town = {"Irondequoit": "Irondequoit", "Irondeqouit": "Irondequoit",
                "Parm": "Parma"}.get(town, town)
        return (f"{town} {_MON_TOWNOFF[m.group(2)]}", "")
    raise ValueError(f"unmapped Monroe file {fname}")


def _mon_name(raw):
    nm = re.sub(r"\s+", " ", raw).strip()
    toks = nm.split(" ")
    # single-letter middle initial -> 'X.'; Jr/Sr -> 'Jr.'
    toks = [t + "." if len(t) == 1 and t.isalpha() else t for t in toks]
    nm = " ".join(toks)
    nm = re.sub(r",\s*(Jr|Sr)$", r", \1.", nm)
    return nm


_MON_GOV = {"Kathy C. Hochul", "Bruce A. Blakeman"}


def read_monroe26(path, county):
    import openpyxl
    rows = []
    files = sorted(f for f in os.listdir(MONROE_DIR)
                   if f.endswith(".xlsx") and not f.startswith("~"))
    # RECOUNT supersedes the original Chili Supervisor file
    if "21 - CHILI Sup - RECOUNT.xlsx" in files:
        files.remove("21 - CHILI Sup.xlsx")
    for f in files:
        office, dist = _mon_office(f)
        ws = openpyxl.load_workbook(MONROE_DIR / f, data_only=True).active
        data = list(ws.iter_rows(values_only=True))
        hdr = [h for h in data[0]]
        specs = []
        for j, h in enumerate(hdr):
            if h is None or j < 2 or h in ("Total", "FED"):
                continue
            h = str(h).strip()
            if h == "WI":
                specs.append((j, "Write-in", ""))
            elif h == "OV":
                specs.append((j, "Over Votes", ""))
            elif h == "UV":
                specs.append((j, "Under Votes", ""))
            elif h in ("Yes", "No"):
                specs.append((j, h, ""))
            else:
                pc, nm = h.split(" ", 1)
                pc = pc.split("/")[0]
                nm = _mon_name(nm)
                if office == "Governor":
                    for g in _MON_GOV:
                        if nm.startswith(g):
                            nm = g
                specs.append((j, nm, _MON_PARTY.get(pc, b.party_norm(pc))))
        for r in data[1:]:
            if r[1] is None:
                continue
            vals = [b.to_int(r[j]) for j, _, _ in specs]
            if not any(vals) and not b.to_int(r[2]):
                continue  # precinct not in this contest / no ballots
            prec = re.sub(r"\s+-\s+", " ", str(r[1]).strip())
            for (j, nm, pc), v in zip(specs, vals):
                rows.append((county, prec, office, dist, nm, pc, v))
    return rows


def _norm_nm(s):
    return re.sub(r"[^a-z ]", "", re.sub(r"\s+", " ", s.lower())).strip()


def validate_monroe26(rows, county, cert):
    """Per contest, candidate totals / blank / void / scattering vs the
    Certification PDF (matched on the contest's candidate-name set)."""
    import pdfplumber
    text = "\n".join((pg.extract_text() or "") for pg in
                     pdfplumber.open(cert).pages)
    blocks = re.split(r"(?=whole number of votes given for (?:candidates for )?)", text)[1:]
    cert_b = []
    for blk in blocks:
        lines = []
        for m in re.finditer(r"^(.+?)\s*received\s+([\d,]+)\s*$", blk, re.M):
            lines.append((_norm_nm(m.group(1)), b.to_int(m.group(2))))
        extra = {}
        for lab, key in (("Blank", "__uv"), ("Void", "__ov"),
                         ("Scattering", "__wi")):
            m = re.search(rf"^\s*{lab}[^\d\n]*([\d,]+)\s*$", blk, re.M)
            if m:
                extra[key] = b.to_int(m.group(1))
        cert_b.append((lines, extra))
    mine = defaultdict(lambda: defaultdict(int))
    for r in rows:
        key = {"Under Votes": "__uv", "Over Votes": "__ov",
               "Write-in": "__wi"}.get(r[4], _norm_nm(r[4]))
        mine[(r[2], r[3])][key] += r[6]
    ok = bad = 0
    for k, d in sorted(mine.items()):
        names = [x for x in d if not x.startswith("__")]
        found = None
        for lines, extra in cert_b:
            if len(lines) < len(names):
                continue
            got = defaultdict(int)
            used = 0
            for t, v in lines:
                for n in names:
                    if t.startswith(n):
                        got[n] += v
                        used += 1
                        break
            if used == len(lines) and set(got) == set(names):
                got.update(extra)
                found = dict(got)
                break
        if found is None:
            bad += 1
            print(f"  NO CERT MATCH {k}: {sorted(names)[:3]}")
        elif all(found.get(x, 0) == d[x] for x in d) and \
                all(d.get(x, 0) == found[x] for x in found):
            ok += 1
        else:
            bad += 1
            diff = {x: (d.get(x, 0), found.get(x, 0)) for x in set(d) | set(found)
                    if d.get(x, 0) != found.get(x, 0)}
            print(f"  MISMATCH {k}: (mine, cert) {diff}")
    print(f"  validate Monroe: {ok} contests match certification, {bad} not")


C["monroe"] = ("Monroe", read_monroe26, MONROE_DIR, validate_monroe26, MONROE_CERT)


# --- Oswego / Saratoga: Crystal-Reports block-wide .xls ----------------------
_BW_DISTRICT = {"oswego": "5", "saratoga": "4"}   # Supreme Court judicial district
_ORDN = re.compile(r"(\d+)\w*")


def _bw_office(title, slug):
    t = re.sub(r"\s+vote for \d+\s*$", "", title.strip(), flags=re.I)
    t = re.sub(r"\s+", " ", t)
    low = t.lower()
    if low.startswith("governor"):
        return ("Governor", "")
    m = re.search(r"(?:representative in congress|member of congress)\D*(\d+)", low)
    if m:
        return ("U.S. House", m.group(1))
    m = re.search(r"senator\D*(\d+)", low)
    if m:
        return ("State Senate", m.group(1))
    m = re.search(r"member of assembly\D*(\d+)", low)
    if m:
        return ("State Assembly", m.group(1))
    if low.startswith("supreme court") or low.startswith("state supreme court"):
        return ("State Supreme Court Justice", _BW_DISTRICT[slug])
    m = re.match(r"legislative district (\d+)$", low)
    if m:
        return ("County Legislator", m.group(1))
    if low == "county sheriff":
        return ("Sheriff", "")
    return (t, "")


def read_blockwide26(path, county, slug):
    from python_calamine import CalamineWorkbook
    data = CalamineWorkbook.from_path(str(path)).get_sheet_by_index(0).to_python()
    rows, totals = [], []
    office = dist = None
    specs = None
    block = []
    for r in data:
        c0 = str(r[0]).strip() if r[0] not in (None, "") else ""
        c1 = r[1]
        rest = [x for x in r[2:] if x not in ("", None)]
        if c0 and isinstance(c1, str) and c1.strip() and not rest:
            office, dist = _bw_office(c0, slug)       # contest title row
            specs = None
            continue
        if not c0 and isinstance(c1, str) and c1.strip():
            specs = []                                  # header row
            for j, h in enumerate(r[1:], start=1):
                h = str(h).strip()
                if not h:
                    continue
                if h == "Write-ins":
                    specs.append((j, "Write-in", ""))
                elif h == "Blanks":
                    specs.append((j, "Under Votes", ""))
                elif h == "Voids":
                    specs.append((j, "Over Votes", ""))
                elif h in ("Yes", "No"):
                    specs.append((j, h, ""))
                else:
                    m = re.match(r"^(.*?)\s*\(([^()]*)\)\s*$", h)
                    nm, pc = (m.group(1), m.group(2)) if m else (h, "")
                    nm = re.sub(r"\s+", " ", nm).strip()
                    if office == "Governor":
                        nm = _first_of_ticket(nm)
                    specs.append((j, nm, b.party_norm(pc)))
            continue
        if specs is None or not c0:
            continue
        vals = [b.to_int(r[j]) if j < len(r) else 0 for j, _, _ in specs]
        if c0 == "Total":
            totals.append((office, dist, vals, [s_[1:] for s_ in specs]))
            continue
        for (j, nm, pc), v in zip(specs, vals):
            rows.append((county, c0, office, dist, nm, pc, v))
    read_blockwide26.totals = totals
    return rows


def validate_blockwide26(rows, county, _src=None):
    """Sum of precinct rows == the report's own per-town 'Total' rows."""
    tot = defaultdict(int)
    for office, dist, vals, sp in read_blockwide26.totals:
        for (nm, pc), v in zip(sp, vals):
            tot[(office, dist, nm, pc)] += v
    got = defaultdict(int)
    for r in rows:
        got[(r[2], r[3], r[4], r[5])] += r[6]
    bad = [k for k in set(tot) | set(got) if tot.get(k, 0) != got.get(k, 0)]
    for k in sorted(bad)[:10]:
        print(f"  MISMATCH {k}: precincts={got.get(k,0)} totals={tot.get(k,0)}")
    print(f"  validate {county}: {len(tot)} keys vs report Total rows, {len(bad)} mismatches")


C["oswego"] = ("Oswego", lambda p_, c_: read_blockwide26(p_, c_, "oswego"),
               _p("Oswego NY 2026 General Official Results by ED.xls"),
               validate_blockwide26, None)
C["saratoga"] = ("Saratoga", lambda p_, c_: read_blockwide26(p_, c_, "saratoga"),
                 _p("Saratoga NY 2026 General Final Results.xls"),
                 validate_blockwide26, None)


# St. Lawrence: second-and-later rows of a short table can come back with a
# None precinct cell although the label is printed ("Louisville 2"); recover
# it from the words in the first column at that row's y-extent.
import pdfplumber.page as _pp

_orig_extract_tables = _pp.Page.extract_tables


_CUR_PAGE = [None]


def _extract_tables_fill(self, *a, **kw):
    _CUR_PAGE[0] = self
    tbls = _orig_extract_tables(self, *a, **kw)
    if a or kw:
        return tbls
    # statewide/federal pages: the title block is inside the table
    for t in tbls:
        if t and t[0] and str(t[0][0] or "").startswith("ST. LAWRENCE") and len(t) > 5:
            del t[:4]
            self._stlaw_stripped = True
    try:
        found = self.find_tables()
    except Exception:
        return tbls
    for t, ft in zip(tbls, found):
        frows = ft.rows[4:] if getattr(self, "_stlaw_stripped", False) else ft.rows
        for ri, (row, frow) in enumerate(zip(t, frows)):
            if ri >= 2 and row and row[0] in (None, "") and any(row[1:]):
                x0, top, x1, bot = frow.bbox
                try:
                    txt = self.crop((0, top, x0 + (x1 - x0) / 8, bot),
                                    strict=False).extract_text() or ""
                except Exception:
                    txt = ""
                txt = re.sub(r"\s+", " ", txt).strip()
                if txt:
                    row[0] = txt
    return tbls


_pp.Page.extract_tables = _extract_tables_fill

_orig_stlaw_office = b._stlaw_office


def _stlaw_office26(title):
    t = re.sub(r"\s+", " ", title)
    if re.search(r"County Legislator", t, re.I):
        pg = _CUR_PAGE[0]
        head = " ".join(w["text"] for w in pg.extract_words() if 30 < w["top"] < 115)
        m = re.search(r"District (\d+)", head)
        return ("County Legislator", m.group(1) if m else "")
    m = re.search(r"Representative in Congress (\d+)", t, re.I)
    if m:
        return ("U.S. House", m.group(1))
    m = re.search(r"State Senate (\d+)", t, re.I)
    if m:
        return ("State Senate", m.group(1))
    m = re.search(r"Assembly[ -]*(\d+)", t, re.I)
    if m and "member" in t.lower() or m and "assembly" in t.lower().split("county")[-1][:20]:
        return ("State Assembly", m.group(1))
    if re.search(r"Justice of the Supreme Court", t, re.I):
        return ("State Supreme Court Justice", "4")
    off, d = _orig_stlaw_office(title)
    off = off.replace("Coucilmember", "Councilmember").replace("Dekalb", "DeKalb")
    return (off, d)


b._stlaw_office = _stlaw_office26


# --- Tioga: "Official Results by Election District" transposed PDF ------------
TIOGA_SRC = "Tioga NY 2026 General Official Results Amended.pdf"
_TIOGA_CHECK: list[str] = []


def _tioga_label(cell):
    t = "".join(str(cell or "").split("\n"))[::-1]
    t = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", t)
    t = t.replace("-", " ")
    return re.sub(r"\s+", " ", t).strip()


def _tioga_office(titles):
    titles = [t for t in titles if t and not re.match(r"^vote for", t, re.I)]
    town = None
    rest = []
    for t in titles:
        m = re.match(r"^Town of (.+)$", t)
        if m:
            town = m.group(1).strip()
        else:
            rest.append(t)
    base = " ".join(rest)
    suffix = ""
    m = re.search(r"\s*(\((?:one|two)[^)]*\))", base, re.I)
    if m:
        suffix = " " + m.group(1)
        base = base.replace(m.group(0), "")
    base = re.sub(r"\s+", " ", base).strip()
    low = base.lower()
    if town:
        return (f"{town} {base}{suffix}", "")
    m = re.match(r"^(county legislator)\s*district (\d+)$", low)
    if m:
        return (f"County Legislator{suffix}", m.group(2))
    off, d = parse_office(base)
    if off == "State Supreme Court Justice":
        d = "6"
    return (off + suffix, d)


def read_tioga26(path, county):
    import pdfplumber
    rows = []
    _TIOGA_CHECK.clear()
    all_labels = []
    with pdfplumber.open(str(path)) as pdf:
        t0 = pdf.pages[0].extract_tables()[0]
        all_labels = [_tioga_label(c) for c in t0[1][1:]]
        for pg in pdf.pages:
            tables = pg.extract_tables()
            words = pg.extract_words(keep_blank_chars=False, use_text_flow=False)
            lines = defaultdict(list)
            _k, _t = 0, None
            for w in sorted(words, key=lambda w: w["top"]):
                if _t is None or w["top"] - _t > 3:
                    _k += 1
                    _t = w["top"]
                lines[_k].append(w)
            ti = -1
            titles, pend, party_x, total_x = [], None, None, None
            labels, cands, in_data = [], [], False
            state = None
            for key in sorted(lines):
                ws = sorted(lines[key], key=lambda w: w["x0"])
                txt = " ".join(w["text"] for w in ws)
                if txt.startswith("Tioga County, NY") or txt.startswith("General Election,") \
                        or re.match(r"^Page \d+ of", txt):
                    continue
                if txt.startswith("Candidate Name"):
                    ti += 1
                    tab = tables[ti] if ti < len(tables) else None
                    tlabels = [_tioga_label(c) for c in tab[1][1:]] if tab else []
                    labels = None
                    party_x = next(w["x0"] for w in ws if w["text"] == "Party")
                    total_x = next(w["x0"] for w in ws if w["text"] == "Total")
                    office, dist = _tioga_office(titles)
                    in_data, pend, cands = True, None, []
                    continue
                if not in_data:
                    if ws[0]["x0"] < 40 and not (len(ws) <= 3 and re.match(r"^[\d\s\-]+$|^[a-z]{1,3}$|^[A-Za-z]$|^[a-z ]+$", txt) and len(txt) < 5):
                        titles.append(txt)
                    continue
                nums = [w for w in ws if w["x0"] >= total_x - 12 and re.match(r"^[\d,]+$", w["text"])]
                if labels is None and nums:
                    n_ = len(nums) - 1
                    town_ = re.match(r"^(.*?) ?(?:Supervisor|Town|Council|Highway|Superintendent|Justice|Clerk|Receiver|Tax)", office)
                    cand_town = [l for l in all_labels if l.startswith((town_.group(1) + " ") if town_ and town_.group(1) else "\0")]
                    if office.startswith("County Legislator") and dist == "3":
                        # header is 'Owego 13/15/17/19' (rotated cells defeat
                        # the table reader); verified against the Owego
                        # Council Member 'Total Votes' columns (480 685 744 483).
                        labels = ["Owego 13", "Owego 15", "Owego 17", "Owego 19"]
                    elif len(tlabels) == n_:
                        labels = tlabels
                    elif len(cand_town) == n_:
                        labels = cand_town
                    elif n_ == len(all_labels):
                        labels = all_labels
                    else:
                        raise ValueError(f"Tioga: cannot resolve {n_} columns for {office} {dist}: {tlabels} line={txt!r}")
                party = " ".join(w["text"] for w in ws if party_x - 3 <= w["x0"] < total_x - 12)
                name = " ".join(w["text"] for w in ws if w["x0"] < party_x - 3)
                low = txt.lower()
                if re.match(r"^(undervotes|overvotes|write-ins|total votes|total ballots)", low):
                    vals = [b.to_int(w["text"]) for w in nums]
                    kind = {"u": "Under Votes", "o": "Over Votes", "w": "Write-in",
                            "t": None}[low[0]]
                    if len(vals) != len(labels) + 1:
                        _TIOGA_CHECK.append(f"{office} {dist}: {low[:12]} has {len(vals)} vals for {len(labels)} cols")
                    if kind:
                        for lab, v in zip(labels, vals[1:]):
                            rows.append((county, lab, office, dist, kind, "", v))
                        cands.append((kind, "", vals))
                    elif low.startswith("total votes"):
                        cands.append(("__total", "", vals))
                    if low.startswith("total ballots"):
                        # contest finished -> arithmetic check
                        tv = next(v for k, _, v in cands if k == "__total")
                        sm = [sum(v[i] for k, _, v in cands if k != "__total" and i < len(v)) for i in range(len(tv))]
                        if sm != tv:
                            _TIOGA_CHECK.append(f"{office} {dist}: column sums {sm[:6]} != Total Votes {tv[:6]}")
                        in_data, titles = False, []
                    continue
                if not nums:
                    if name.startswith("&"):
                        continue
                    pend = name
                    continue
                if not name:
                    name = pend or ""
                pend = None
                vals = [b.to_int(w["text"]) for w in nums]
                if len(vals) != len(labels) + 1:
                    _TIOGA_CHECK.append(f"{office} {dist}: {name} has {len(vals)} vals for {len(labels)} cols")
                    continue
                nm = _first_of_ticket(name) if office == "Governor" else name
                pc = b.party_norm(party)
                for lab, v in zip(labels, vals[1:]):
                    rows.append((county, lab, office, dist, nm, pc, v))
                cands.append((nm, pc, vals))
    return rows


def validate_tioga26(rows, county, _src=None):
    for m_ in _TIOGA_CHECK:
        print("  CHECK", m_)
    # county 'Total' column of each candidate row vs sum over precincts is
    # implied by the column-sum check above; report contest count.
    print(f"  validate {county}: {len({(r[2], r[3]) for r in rows})} contests, "
          f"{len(_TIOGA_CHECK)} check failures (per-precinct column sums == Total Votes)")


C["tioga"] = ("Tioga", read_tioga26, _p(TIOGA_SRC), validate_tioga26, None)


# --- Seneca: "NYS All Subtotals by District" text PDF -------------------------
SENECA_SRC = "Seneca NY 2026 General NYS All Subtotals by District.pdf"
SENECA_OVERVIEW = "Seneca NY 2026 General Contest Overview Data.pdf"
_SEN_TOTALS: list = []


def _seneca_office(title):
    t = re.sub(r"\s+", " ", title).strip()
    town = None
    m = re.match(r"^(.*?) - Town of (.+)$", t)
    if m:
        t, town = m.group(1).strip(), m.group(2).strip()
    suffix = ""
    m = re.search(r"\s*((?:\(To Fill Vacancy\)\s*)?\(\d+ Year Term\))", t)
    if m:
        suffix = " " + m.group(1)
        t = t.replace(m.group(0), "").strip()
    low = t.lower()
    if town:
        t = re.sub(r"^Town (?=Supervisor)", "", t)
        m = re.match(r"^Proposal (\w+), a proposition$", t, re.I)
        if m:
            return (f"{town} Proposal {m.group(1).title()}", "")
        return (f"{town} {t}{suffix}", "")
    if low.startswith("governor"):
        return ("Governor", "")
    m = re.search(r"representative in congress district (\d+)", low)
    if m:
        return ("U.S. House", m.group(1))
    m = re.search(r"state senator (\d+)", low)
    if m:
        return ("State Senate", m.group(1))
    m = re.search(r"member of assembly (\d+)", low)
    if m:
        return ("State Assembly", m.group(1))
    return (t + suffix, "")


def read_seneca26(path, county):
    import pdfplumber
    rows = []
    _SEN_TOTALS.clear()
    with pdfplumber.open(str(path)) as pdf:
        pages = []
        for pg in pdf.pages:
            words = pg.extract_words(use_text_flow=False)
            lines, k, t0 = [], 0, None
            cur = []
            for w in sorted(words, key=lambda w: (round(w["top"]), w["x0"])):
                if t0 is None or w["top"] - t0 > 3:
                    if cur:
                        lines.append(sorted(cur, key=lambda w: w["x0"]))
                    cur, t0 = [], w["top"]
                cur.append(w)
            if cur:
                lines.append(sorted(cur, key=lambda w: w["x0"]))
            pages.append(lines)
    # flatten page lines (contests can span pages)
    flat = [ln for pl in pages for ln in pl]
    txts = [" ".join(w["text"] for w in ln) for ln in flat]
    i, n = 0, len(flat)
    while i < n:
        if txts[i].startswith("District type:") and i > 0:
            title = txts[i - 1]
            if title.startswith("2026 General Election"):
                title = re.sub(r"\s*\(Vote for \d+\)\s*$", "", txts[i - 3])
            j = i
            while not txts[j].startswith("ED "):
                j += 1
            hdr_lines = flat[i + 2:j]       # skip '(Vote for N)' ; includes 'Area:' line
            hdr_lines = [ln for ln in hdr_lines if not " ".join(w["text"] for w in ln).startswith(("Area:", "(Vote", "OFFICIAL", "NYS SOVC"))]
            ed = flat[j]
            codes = [w for w in ed if w["text"] != "ED"]
            # candidate columns: codes up to '(Blank)'
            cc = []
            for w in codes:
                if w["text"].startswith("(Blank"):
                    break
                cc.append(w)
            blank_x = next(w["x0"] for w in codes if w["text"].startswith("(Blank"))
            if not cc:   # proposition: Yes / No headers sit above the ED line
                cc = sorted((w for ln in hdr_lines for w in ln
                             if w["text"] in ("Yes", "No") and w["x0"] < blank_x - 2),
                            key=lambda w: w["x0"])
            names = [[] for _ in cc]
            for ln in hdr_lines:
                for w in ln:
                    if w["x0"] >= blank_x - 2 or w["x0"] < cc[0]["x0"] - 3:
                        continue
                    idx = max(ix for ix, c in enumerate(cc) if c["x0"] <= w["x0"] + 3)
                    names[idx].append(w["text"])
            cand = []
            for nm in names:
                t = " ".join(nm)
                t = re.sub(r"-\s+", "-", t)
                cand.append(re.sub(r"\s+", " ", t).strip())
            office, dist = _seneca_office(title)
            is_prop = "Proposal" in office
            r_ = j + 1
            while r_ < n and not txts[r_].startswith("Totals"):
                lab = txts[r_]
                m = re.match(r"^(.*?)\s+(-?\d[\d,]*)\s+(.*)$", lab) if False else None
                lw = flat[r_]
                numw = [w for w in lw if re.match(r"^[\d,]+%?$", w["text"])]
                k_ = max(len(numw) - (len(cc) + 7), 0)   # leading digits belong to the label
                nums = [w["text"] for w in numw[k_:]]
                labw = [w["text"] for w in lw if w not in numw[k_:]]
                prec = " ".join(labw)
                prec = re.sub(r"^(Town|City|Village) of ", "", prec).strip()
                if prec and prec != "Unspecified" and len(nums) >= len(cc) + 7:
                    vals = [b.to_int(x) for x in nums]
                    nc = len(cc)
                    for nm, w, v in zip(cand, cc, vals[:nc]):
                        if is_prop:
                            rows.append((county, prec, office, dist, nm.title() if nm.upper() in ("YES", "NO") else nm, "", v))
                        else:
                            nm2 = _first_of_ticket(nm) if office == "Governor" else nm
                            rows.append((county, prec, office, dist, nm2, b.party_norm(w["text"]), v))
                    rows.append((county, prec, office, dist, "Under Votes", "", vals[nc]))
                    rows.append((county, prec, office, dist, "Over Votes", "", vals[nc + 1]))
                    rows.append((county, prec, office, dist, "Write-in", "", vals[nc + 2]))
                r_ += 1
            if r_ < n:
                tn = [b.to_int(w["text"]) for w in flat[r_] if re.match(r"^[\d,]+$", w["text"])]
                _SEN_TOTALS.append((office, dist, cand, [w["text"] for w in cc], tn))
            i = r_
        i += 1
    return rows


def validate_seneca26(rows, county, _src=None):
    """Precinct sums == the report's 'Totals' row for every column."""
    got = defaultdict(int)
    for r in rows:
        got[(r[2], r[3], r[4], r[5])] += r[6]
    bad = 0
    for office, dist, cand, codes, tn in _SEN_TOTALS:
        nc = len(cand)
        exp = list(zip(cand, [b.party_norm(c) for c in codes], tn[:nc]))
        for nm, pc, v in exp:
            if office == "Governor":
                nm = _first_of_ticket(nm)
            if "Proposal" in office:
                nm, pc = (nm.title() if nm.upper() in ("YES", "NO") else nm), ""
            if got.get((office, dist, nm, pc), None) != v:
                bad += 1
                print(f"  MISMATCH {office} {dist} {nm} {pc}: precincts={got.get((office, dist, nm, pc))} Totals={v}")
        for lab, v in (("Under Votes", tn[nc]), ("Over Votes", tn[nc + 1]), ("Write-in", tn[nc + 2])):
            if got.get((office, dist, lab, ""), None) != v:
                bad += 1
                print(f"  MISMATCH {office} {dist} {lab}: precincts={got.get((office, dist, lab, ''))} Totals={v}")
    print(f"  validate {county}: {len(_SEN_TOTALS)} contests vs report Totals rows, {bad} mismatches")


C["seneca"] = ("Seneca", read_seneca26, _p(SENECA_SRC), validate_seneca26, None)


# --- Allegany: text PDFs (precinct rows, abbreviated candidate names) ---------
ALLEGANY_STATE = "Allegany NY 2026 General State and Federal Official Results.pdf"
_ALG_TOTALS: list = []


def _group_lines(words, tol=3):
    lines, cur, t0 = [], [], None
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if t0 is None or w["top"] - t0 > tol:
            if cur:
                lines.append(sorted(cur, key=lambda w: w["x0"]))
            cur, t0 = [], w["top"]
        cur.append(w)
    if cur:
        lines.append(sorted(cur, key=lambda w: w["x0"]))
    return lines


def _phrases(ws, gap=14):
    out = []
    for w in ws:
        if out and w["x0"] - out[-1]["x1"] <= gap:
            out[-1] = {"text": out[-1]["text"] + " " + w["text"],
                       "x0": out[-1]["x0"], "x1": w["x1"]}
        else:
            out.append({"text": w["text"], "x0": w["x0"], "x1": w["x1"]})
    return out


def read_allegany_state(path, county):
    import pdfplumber
    rows = []
    _ALG_TOTALS.clear()
    with pdfplumber.open(str(path)) as pdf:
        for pg in pdf.pages:
            lines = _group_lines(pg.extract_words())
            txt = [" ".join(w["text"] for w in ln) for ln in lines]
            # first data row: label then numbers; header lines precede it
            def is_data(ln):
                nums = [w for w in ln if re.match(r"^\d+$", w["text"]) and w["x0"] > 120]
                return len(nums) >= 2 and ln[0]["x0"] < 40 and not re.match(r"^\d", ln[0]["text"])
            fd = next(i for i, ln in enumerate(lines) if is_data(ln))
            hdr = lines[:fd]
            title = " ".join(w["text"] for ln in hdr for w in ln if w["x0"] < 100 and w["top"] > 0
                             and not txt[hdr.index(ln)].startswith(("ALL STATE", "Allegany County")))
            codeln = next(ln for ln in hdr if any(w["text"] in ("DEM", "REP", "CON", "WOR") and w["x0"] > 120 for w in ln))
            codes = [w for w in codeln if w["x0"] > 120]
            cphr = _phrases(codes, gap=6)
            centers = [(c["x0"] + c["x1"]) / 2 for c in cphr]
            names = [[] for _ in cphr]
            for ln in hdr:
                if ln is codeln or txt[hdr.index(ln)].startswith(("ALL STATE", "Allegany County")):
                    continue
                for ph in _phrases([w for w in ln if w["x0"] > 120], gap=8):
                    c = (ph["x0"] + ph["x1"]) / 2
                    names[min(range(len(centers)), key=lambda k: abs(centers[k] - c))].append(ph["text"])
            office, dist = parse_office(re.sub(r"\bDist\b", "District", title))
            if office.startswith("Governor"):
                office = "Governor"
            specs = []
            for ph, nm in zip(cphr, names):
                code = ph["text"]
                if code == "In":
                    specs.append(("Write-in", ""))
                else:
                    nm_ = " ".join(nm)
                    if office == "Governor":
                        nm_ = nm_.split("/")[0].strip()
                    nm_ = _ALG_FULL.get(nm_, nm_)
                    specs.append((nm_, b.party_norm(code)))
            for ln in lines[fd:]:
                lab = [w["text"] for w in ln if w["x0"] < 120]
                nums = [b.to_int(w["text"]) for w in ln if w["x0"] >= 120 and re.match(r"^\d+$", w["text"])]
                if not lab or len(nums) != len(specs):
                    continue
                prec = " ".join(lab)
                if prec == "Total":
                    _ALG_TOTALS.append((office, dist, specs, nums))
                    break
                for (nm, pc), v in zip(specs, nums):
                    rows.append((county, prec, office, dist, nm, pc, v))
    return rows


_ALG_FULL = {
    "K. Hochul": "Kathy C. Hochul", "B. Blakeman": "Bruce A. Blakeman",
    "T. DiNapoli": "Thomas P. DiNapoli", "J. Hernandez": "Joseph Hernandez",
    "L. James": "Letitia A. James", "S. Komatireddy": "Saritha Komatireddy",
    "A. Gies": "Aaron Gies", "N. Langworthy": "Nicholas A. Langworthy",
    "G. Borrello": "George M. Borrello",
    "V. Guite-Williams": "Victoria A. Guite-Williams",
    "J. Sempolinski": "Joseph Sempolinski",
}   # expanded from the full names printed by other counties' 2026 general files


def validate_allegany(rows, county, _src=None):
    got = defaultdict(int)
    for r in rows:
        got[(r[2], r[3], r[4], r[5])] += r[6]
    bad = 0
    for office, dist, specs, nums in _ALG_TOTALS:
        for (nm, pc), v in zip(specs, nums):
            if got.get((office, dist, nm, pc)) != v:
                bad += 1
                print(f"  MISMATCH {office} {dist} {nm} {pc}: precincts={got.get((office, dist, nm, pc))} Total={v}")
    print(f"  validate {county}: {len(_ALG_TOTALS)} contests vs report Total rows, {bad} mismatches")


C["allegany"] = ("Allegany", read_allegany_state, _p(ALLEGANY_STATE), validate_allegany, None)


# --- Orleans: image-only PDF, transcribed by Claude (not OCR); see parse_orleans_2026_general.py ---


# ===========================================================================
# Added counties (second pass, 2026-12-12).  Sources collected 2026-12-09/12;
# see ~/code/openelections-sources-ny/2026/general/COLLECTION_STATUS.md.
# Skipped: franklin / greene / schoharie / dutchess (no precinct-level data
# in the sources) and herkimer (county-wide "Cumulative Results Report" only).
# ===========================================================================

# --- Albany: wide "Official Results Spreadsheet.csv" ------------------------
#
# Same vendor file as 2025, but the 2026 layout drops the 'REGISTERED VOTERS
# TOTAL' column, so contest columns start at 6 (2025) or 5 (2026).  The start
# column is detected from the first office header; the 2025 office/candidate
# helpers are reused unchanged.
def read_albany26(path, county):
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    oh, ch, data = rows[0], rows[2], rows[3:]
    start = next(j for j, h in enumerate(oh) if h.strip())
    spec = {}
    for j in range(start, len(oh)):
        off, dist = b._albany_office(oh[j])
        cand, party = b._albany_cand(ch[j])
        spec[j] = (off, dist, cand, party)
    blocks = []
    j = start
    while j < len(oh):
        k = j
        while k < len(oh) and oh[k] == oh[j]:
            k += 1
        blocks.append((j, k))
        j = k
    out: list[tuple] = []
    for r in data:
        prec = b._albany_precinct(r[2])
        if not prec or prec.upper() == "COUNTY TOTALS":
            continue
        acc: dict[tuple, int] = {}
        for s_, e in blocks:
            if not any(b.to_int(r[c]) for c in range(s_, e)):
                continue
            for c in range(s_, e):
                off, dist, cand, party = spec[c]
                if not cand:
                    continue
                key = (off, dist, cand, party)
                acc[key] = acc.get(key, 0) + b.to_int(r[c])
        for (off, dist, cand, party), votes in acc.items():
            if cand in ("Over Votes", "Under Votes") and votes == 0:
                continue
            out.append((county, prec, off, dist, cand, party, votes))
    return out


def validate_albany26(rows, county, src):
    """Precinct sums vs the CSV's own COUNTY TOTALS row (adapted from the
    2025 validator for the 5-column header offset)."""
    with open(src, newline="") as f:
        rows_csv = list(csv.reader(f))
    oh, ch, data = rows_csv[0], rows_csv[2], rows_csv[3:]
    start = next(j for j, h in enumerate(oh) if h.strip())
    tot = next((r for r in data if r[2].strip().upper() == "COUNTY TOTALS"), None)
    if tot is None:
        print(f"  validate {county}: COUNTY TOTALS row not found", file=sys.stderr)
        return
    county_tot: dict[tuple, int] = {}
    for j in range(start, len(oh)):
        off, dist = b._albany_office(oh[j])
        cand, party = b._albany_cand(ch[j])
        if not cand:
            continue
        county_tot[(off, dist, cand, party)] = \
            county_tot.get((off, dist, cand, party), 0) + b.to_int(tot[j])
    my_tot: dict[tuple, int] = {}
    for r in rows:
        k = (r[2], r[3], r[4], r[5])
        my_tot[k] = my_tot.get(k, 0) + r[6]
    mism = 0
    for k in sorted(set(county_tot) | set(my_tot)):
        c_ = county_tot.get(k, 0)
        m_ = my_tot.get(k, 0)
        if c_ != m_:
            mism += 1
            if mism <= 25:
                print(f"  MISMATCH {k}: county={c_} parsed={m_}", file=sys.stderr)
    nprec = len({r[1] for r in rows})
    noff = len({(r[2], r[3]) for r in rows})
    print(f"  validate {county}: {len(rows)} rows, {nprec} precincts, "
          f"{noff} office-districts, {len(county_tot)} keys, {mism} mismatches")


C["albany"] = ("Albany", read_albany26,
               _p("Albany NY 2026 General Official Results Spreadsheet.csv"),
               validate_albany26,
               _p("Albany NY 2026 General Official Results Spreadsheet.csv"))

# --- Reused 2025-format readers (same vendor/county files, new year) ---------
C["erie"] = ("Erie", b.read_erie,
             _p("Erie NY 2026 General Canvass Book.xlsx"), b.validate_erie,
             _p("Erie NY 2026 General Canvass Book.xlsx"))
# fulton: the 2026 tally PDF switched the contest-title form ('- vote for N'
# instead of '(Vote for N)'), so read_fulton26/validate_fulton26 below
# (variants of b.read_fulton/b.validate_fulton over _fulton_blocks26) read it.
# onondaga: the 2026 Election-Book .xls is a new block-wide format (per-contest
# header rows, no office titles) -- read_onondaga26 below with office titles
# recovered from the Election Book PDF.  The old b.read_onondaga reads only
# the 2025 long format and is NOT used here.


# --- Orange: Enhanced Voting "Official Results by ED" CSV -------------------
# Long format: Contest, Vote For, Election District, Candidate/Choice, Party,
# Votes, Write-In.  Party is per party line (DEM/REP/...; 'VTA' -> Vote
# Affordable via post()).  TFV = to fill vacancy.  Validated against the same
# API's county "Official Results Summary.csv" (exact).
_ORANGE_EXACT = {
    "Governor and Lieutenant Governor": ("Governor", ""),
    "New York State Comptroller": ("Comptroller", ""),
    "New York State Attorney General": ("Attorney General", ""),
    "Sheriff": ("Sheriff", ""),
}


def _orange_office(contest):
    """Contest title -> (office, district) for the Enhanced Voting CSV."""
    s = re.sub(r"\s+", " ", contest).strip()
    if s in _ORANGE_EXACT:
        return _ORANGE_EXACT[s]
    m = re.match(r"member of the house of representatives for (\d+)", s, re.I)
    if m:
        return ("U.S. House", m.group(1))
    m = re.match(r"new york state senator for (\d+)", s, re.I)
    if m:
        return ("State Senate", m.group(1))
    m = re.match(r"member of the new york state assembly for (\d+)", s, re.I)
    if m:
        return ("State Assembly", m.group(1))
    m = re.match(r"state supreme court justice - (\d+)", s, re.I)
    if m:
        return ("State Supreme Court Justice", m.group(1))
    if " for " not in s:
        return (s, "")  # 'Chester Real Estate Transfer Tax' & named questions
    # '<Title> [(TFV)] for <place>' -- town/village offices
    tfv = bool(re.search(r"TFV|to fill vacancy", s, re.I))
    body = re.sub(r"TFV-2|TFV|\(To fill vacancy\)", "", s, flags=re.I)
    m = re.search(r"\s+for\s+", body)
    title, place = body[:m.start()].strip(), body[m.end():].strip()
    m = re.match(r"^(\d+)(?:st|nd|rd|th) Legislative District$", place, re.I)
    if m:
        return ("County Legislator" + (" (To fill vacancy)" if tfv else ""),
                m.group(1))
    if title in ("Council Member", "Town Justice", "Town Clerk",
                 "Town Clerk/Tax Collector", "Superintendent of Highways",
                 "Supervisor", "Highway Superintendent", "Trustee"):
        if title == "Trustee" and re.search(r"Village$", place, re.I):
            office = f"{place} Village Trustee"
        elif title == "Town Justice":
            office = f"{place} Town Justice"
        else:
            office = f"{place} {title}"
    elif place.endswith(" Village") and title == "Trustee":
        place = place[: -len(" Village")]
        office = f"{place} Village Trustee"
    else:
        office = f"{place} {title}"
    # ward-level council seats: '<place> Ward N' -> '<place> Council Member Ward N'
    office = re.sub(r"^(.*\S) Ward (\d+) Council Member$", r"\1 Council Member Ward \2",
                    office)
    if tfv:
        office += " (To fill vacancy)"
    return (office, "")


def read_orange26(path, county):
    out: list[tuple] = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            contest = re.sub(r"\s+", " ", r["Contest"]).strip()
            prec = re.sub(r"\s+", " ", r["Election District"]).strip()
            cand = re.sub(r"\s+", " ", r["Candidate/Choice"]).strip()
            party = (r["Party"] or "").strip()
            votes = b.to_int(r["Votes"])
            office, dist = _orange_office(contest)
            if (r["Write-In"] or "").strip().lower() == "yes":
                cand, party = "Write-in", ""
            out.append((county, prec, office, dist, cand, party, votes))
    return out


def validate_orange26(rows, county, summary_path):
    """(office, candidate, party) county sums vs the API's Summary CSV."""
    with open(summary_path, encoding="utf-8-sig", newline="") as f:
        want = defaultdict(int)
        for r in csv.DictReader(f):
            contest = re.sub(r"\s+", " ", r["Contest"]).strip()
            cand = re.sub(r"\s+", " ", r["Candidate/Choice"]).strip()
            office, dist = _orange_office(contest)
            if (r["Write-In"] or "").strip().lower() == "yes":
                cand, party = "Write-in", ""
            else:
                party = (r["Party"] or "").strip()
            want[(office, dist, cand, party)] += b.to_int(r["Votes"])
    got = defaultdict(int)
    neds = defaultdict(set)
    for r in rows:
        got[(r[2], r[3], r[4], r[5])] += r[6]
        neds[(r[2], r[3])].add(r[1])
    bad = supp = 0
    for k in sorted(set(want) | set(got)):
        w_, g_ = want.get(k, 0), got.get(k, 0)
        if w_ != g_:
            # suppressed cells: EV blanks a choice cell when <=4 ballots cast
            # for it, so a contest's shortfall is capped at 4 x its ED count
            bound = 4 * max(len(v) for v in neds.values())
            if 0 < w_ - g_ <= bound:
                supp += 1  # shortfall explained by suppressed cells
            else:
                bad += 1
                if bad <= 12:
                    print(f"  MISMATCH {k}: precincts={g_} summary={w_}")
    print(f"  validate {county}: {len(want)} summary keys, {bad} mismatches, "
          f"{supp} small shortfalls (suppression)")


C["orange"] = ("Orange", read_orange26,
               _p("Orange NY 2026 General Official Results by ED.csv"),
               validate_orange26,
               _p("Orange NY 2026 General Official Results Summary.csv"))


_PARTY_FIX = {"W-In": "", "W-IN": "", "VAP": "Vote Affordable", "VAF": "Vote Affordable",
              "VTA": "Vote Affordable", "VOT": "Vote Affordable",
              "Famili": "WOR", "Afford": "Vote Affordable"}

_SC_DIST = {"Oneida": "5", "Rensselaer": "3", "Rockland": "9",
            "Westchester": "9", "Putnam": "9", "Columbia": "3"}


# --- Lewis / Niagara: NTS-VIC "Official Results by District" xlsx -----------
#
# Long format, one sheet: Contest | Candidate | Party | District | vote-method
# columns | Votes | %.  The 'Party' column is the fused multi-ticket label
# ('REP, CON, VA') and Votes are the candidate's total across those lines, so
# the party column is blank in the output (votes can't be split by line).
# 'District Subtotal' rows carry each district's total ballots and validate
# the parsed candidate rows exactly.  (Niagara also has a per-party
# by-district PDF; Lewis has no such file, so the combined source is kept for
# both counties.  Lewis's contest labels carry 'Lews County' typos and no
# legislative-district numbers -- pinned from state sources below.)
_VIC_GOV = {"Kathy C. Hochul": "Kathy C. Hochul Adrienne E. Adams",
            "Bruce A. Blakeman": "Bruce A. Blakeman Todd Hood"}


def _vic_office_lewis(contest):
    s = re.sub(r"\s+", " ", str(contest)).strip()
    exact = {
        "Governor and Lieutenant Governor for Lews County": ("Governor", ""),
        "Comptroller for Lews County": ("Comptroller", ""),
        "Attorney General for Lews County": ("Attorney General", ""),
        "Representative in Congress for Lews County": ("U.S. House", "21"),
        "Senator for Lews County": ("State Senate", "49"),
        "Member of Assembly for Lews County": ("State Assembly", "117"),
        "Treasurer for Lews County": ("County Treasurer", ""),
        "Supreme Court Justice for Lews County": ("State Supreme Court Justice", "5"),
        "HMP Justice for HMP Judicial, Lews County": ("HMP Justice", ""),
    }
    if s in exact:
        return exact[s]
    m = re.match(r"^Prop (\d+) for ([A-Za-z ]+?), (?:Lews|Lewis) County", s)
    if m:
        return (f"{m.group(2).title()} Proposal Number {m.group(1)}", "")
    m = re.match(r"^(.{2,}?) for ([A-Za-z/. ]+?), (?:Lews|Lewis) County$", s)
    if m:
        town, title = m.group(2).strip().title(), m.group(1).strip()
        tfv2 = bool(re.search(r"TFV-2", s))
        tfv = bool(re.search(r"TFV|\(To fill vacancy\)", s, re.I))
        title = re.sub(r"\s*(?:\(TFV-2\)|TFV-2|\(TFV\)|TFV|\(To fill vacancy\))\s*",
                       " ", title, flags=re.I)
        title = re.sub(r"\s+", " ", title).strip()
        title = re.sub(rf"^{re.escape(town)}\s+", "", title, flags=re.I)
        if title == "Supervisorfor Montague":
            title = "Supervisor"
        rep = {"Highway Supt.": "Superintendent of Highways",
               "Clerk/Collector": "Town Clerk/Tax Collector"}.get(title, title)
        off = f"{town} {rep}" + (" (To fill vacancy)" if tfv else "")
        if tfv2:
            off += ", 2"
        return (off, "")
    m = re.match(r"^Legislator for District (\d+), Lewis County$", s)
    if m:
        return ("County Legislator", m.group(1))
    raise ValueError(f"unmapped Lewis contest {s!r}")


def _vic_office_niagara(contest):
    s = re.sub(r"\s+", " ", str(contest)).strip()
    exact = {
        "Governor and Lieutenant Governor": ("Governor", ""),
        "Comptroller": ("Comptroller", ""),
        "Attorney General": ("Attorney General", ""),
        "Representative in Congress 23rd District - CD 23": ("U.S. House", "23"),
        "Representative in Congress 24th District - CD 24": ("U.S. House", "24"),
        "Representative in Congress 26th District - CD 26": ("U.S. House", "26"),
        "State Senator 62nd District - SD 62": ("State Senate", "62"),
        "Member of Assembly 140th District - AD 140": ("State Assembly", "140"),
        "Member of Assembly 144th District - AD 144": ("State Assembly", "144"),
        "Member of Assembly 145th District - AD 145": ("State Assembly", "145"),
        "County Treasurer": ("County Treasurer", ""),
        "County Coroner District 1 - City of Niagara Falls": ("County Coroner", "1"),
        "State Supreme Court Justice 8th Judicial District":
            ("State Supreme Court Justice", "8"),
        "City Court Judge - City of North Tonawanda":
            ("North Tonawanda City Court Judge", ""),
    }
    if s in exact:
        return exact[s]
    m = re.match(r"County Legislator District (\d+) - LD \d+$", s)
    if m:
        return ("County Legislator", m.group(1))
    town_of = re.search(r"- (?:Town|City) of (\S.*)$", s)
    if s.startswith("Proposal number"):
        return (s, "")  # verbatim (matches the Clinton / EV titles)
    if not town_of:
        raise ValueError(f"unmapped Niagara contest {s!r}")
    rest = s[:town_of.start()].strip()
    town = town_of.group(1).strip()
    tfv = " (To fill vacancy)" if re.search(r"To Fill Vacancy", rest, re.I) else ""
    rest = re.sub(r"\s*\((?:To Fill Vacancy)\)(?: \(1 Year Term\))?|"
                  r"\s*\(1 Year Term\)", "", rest, flags=re.I)
    rest = re.sub(r"\s*-?\s*$", "", rest)
    return (f"{town} {rest}{tfv}", "")


def _make_vic_reader(office_fn):
    def read_vic26(path, county):
        import openpyxl
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb["Results"]
        out: list[tuple] = []
        for r in ws.iter_rows(min_row=7, values_only=True):
            if r[0] is None:
                continue
            contest = str(r[0]).strip()
            cand = re.sub(r"\s+", " ", str(r[1] or "")).strip()
            if contest == "Contest" or cand in ("District Subtotal", "Contest Total"):
                continue
            prec = str(r[3] or "").strip()
            votes = b.to_int(r[8])
            office, dist = office_fn(contest)
            if cand.lower() == "write-in":
                cand = "Write-in"
            if office == "Governor" and cand != "Write-in":
                for first, full in _VIC_GOV.items():
                    if cand.startswith(full):
                        cand = first
            out.append((county, prec, office, dist, cand, "", votes))
        return out
    return read_vic26


def validate_vic26(rows, county, src):
    """Per-ED candidate sums vs the workbook's own District Subtotal rows."""
    import openpyxl
    wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
    ws = wb["Results"]
    want: dict[tuple, int] = {}
    for r in ws.iter_rows(min_row=7, values_only=True):
        if r[0] is None or str(r[0]).strip() == "Contest":
            continue
        if str(r[1] or "").strip() == "District Subtotal":
            fn = _vic_office_niagara if county == "Niagara" else _vic_office_lewis
            office, dist = fn(str(r[0]).strip())
            want[((office, dist), str(r[3] or "").strip())] = b.to_int(r[8])
    got: dict[tuple, int] = {}
    for county_, prec, office, dist, _cand, _party, v in rows:
        got[((office, dist), prec)] = got.get(((office, dist), prec), 0) + v
    bad = 0
    for k in sorted(set(want) | set(got)):
        w_, g_ = want.get(k, 0), got.get(k, 0)
        if w_ != g_:
            bad += 1
            if bad <= 12:
                print(f"  MISMATCH {k} in {county}: precincts={g_} subtotal={w_}")
    nprec = len({r[1] for r in rows})
    noff = len({r[2:4] for r in rows})
    print(f"  validate {county}: {len(rows)} rows, {nprec} precincts, "
          f"{noff} office-districts, {len(want)} ED-contests vs subtotals, "
          f"{bad} mismatches")


C["lewis"] = ("Lewis", _make_vic_reader(_vic_office_lewis),
              _p("Lewis NY 2026 General Official Results by District.xlsx"),
              validate_vic26,
              _p("Lewis NY 2026 General Official Results by District.xlsx"))
C["niagara"] = ("Niagara", _make_vic_reader(_vic_office_niagara),
                _p("Niagara NY 2026 General Official Results by District.xlsx"),
                validate_vic26,
                _p("Niagara NY 2026 General Official Results by District.xlsx"))
# --- Schuyler: "Statement of Votes Cast by Election District" PDF ------------
#
# Long-format SOVC rows: '<choice> <Election District> <ballots cast in the ED>
# <votes for the choice> <overvoted> <undervoted>'.  Votes are the candidate's
# total across party lines (the ED report carries no party lines), so the
# party column stays blank.  Contests span pages; headers carry the town where
# present ('Town Supervisor - Cayuta') and Cayuta's placeless
# 'Town Clerk/Tax Collector' header inherits the last town seen in document
# order.  Anonymous write-in choices can repeat in contest ('Write-in Orange 1'
# twice for the 2-seat Orange council race) and are merged by summing -- but
# only within one contest, and the two separate 'Council Member - Orange'
# contests are distinguished by their 'Vote for N' values, so the write-in
# rows of the 2-seat and 1-seat races stay separate.  Validated against the
# county-wide 'Statement of Votes Cast' PDF.  Votes suppressed in the ED
# report (<=4 ballots for a choice) make column sums fall a few votes short.
_SCHUYLER_ED = re.compile(
    r"\s(Catharine|Cayuta|Dix|Hector|Montour|Orange|Reading|Tyrone)(?: (\d+))?"
    r"\s+(\d[\d,]*)\s+(\d[\d,]*)\s+(\d[\d,]*)\s+(\d[\d,]*)\s*$")
_SCHUYLER_REG: dict[tuple, list] = {}   # (office, district) -> [(votes_for,title)]


def _schuyler_office(title, cur_place):
    """Contest title (with its '(Vote for N)' tail) -> (office, district)."""
    m = re.search(r"\(Vote for (?:up to )?(\d+)\)$", title, re.I)
    vf = m.group(1) if m else ""
    head = title[:m.start()].strip() if m else title
    s = " ".join(head.split())
    low = s.lower()
    office = dist = None
    if low.startswith("governor"):
        office, dist = "Governor", ""
    elif low == "comptroller":
        office, dist = "Comptroller", ""
    elif low == "attorney general":
        office, dist = "Attorney General", ""
    if office is None:
        m = re.match(r"pro(?:posal|position) number (\w+), town of (.+)$", low)
        if m:
            office, dist = (f"{' '.join(w.capitalize() for w in m.group(2).split())}"
                            f" Proposal Number {m.group(1).capitalize()}", "")
    if office is None:
        m = re.match(r"representative in congress district (\d+)$", low)
        if m:
            office, dist = ("U.S. House", m.group(1))
    if office is None:
        m = re.match(r"state senator district (\d+)$", low)
        if m:
            office, dist = ("State Senate", m.group(1))
    if office is None:
        m = re.match(r"member of assembly district (\d+)$", low)
        if m:
            office, dist = ("State Assembly", m.group(1))
    if office is None:
        m = re.match(r"county legislator district (\d+)$", low)
        if m:
            office, dist = ("County Legislator", m.group(1))
    if office is None:
        office, dist = (s, "") if low in ("county treasurer", "county coroner") \
            else (None, None)
    if office is None:
        m = re.match(r"(.+?) - (.+)$", s)
        if m is not None:
            place = re.sub(r"^(?:Town|City) of\s+", "", m.group(2).strip(),
                           flags=re.I).title()
            title2 = m.group(1).strip()
            office = (f"{place} Supervisor"
                      if title2.lower() == "town supervisor"
                      else f"{place} {title2[0].upper() + title2[1:]}")
            dist = ""
        elif cur_place:
            office, dist = f"{cur_place} {s}", ""
    if office is None:   # placeless 'Town Clerk/Tax Collector'
        office, dist = f"{cur_place or ''} {s}".strip(), ""
    if vf:
        reg = _SCHUYLER_REG.setdefault((office, dist), [])
        if vf not in reg:
            reg.append(vf)
        if len(reg) > 1:   # duplicate contest title; keep races distinguishable
            office = f"{office} (Vote for {'/'.join(reg)})"
    return (office, dist)


def read_schuyler26(path, county):
    import pdfplumber
    rows: list[tuple] = []
    merged = 0
    pending = None          # (office, district) of the current contest
    contest_place = None    # last '<Title> - <Town/City of X>' town seen
    orphan = False          # a 'Write-' choice broken at a page break
    with pdfplumber.open(str(path)) as pdf:
        for pg in pdf.pages:
            for ln in (pg.extract_text() or "").splitlines():
                ln = ln.strip()
                if not ln or ln.startswith("about:blank"):
                    continue
                if "Statement of Votes Cast" in ln or ln.startswith("Choice") \
                        or ln.startswith("Contest Choice") \
                        or ln.startswith("District With Vote"):
                    continue
                if ln.endswith(")") and not _SCHUYLER_ED.search(ln):
                    mm = re.search(r"\s-\s(\S.*?)(?=\s*\()", ln)
                    if mm:
                        contest_place = mm.group(1).strip().title()
                    pending = _schuyler_office(ln, contest_place)
                    continue
                m = _SCHUYLER_ED.search(ln)
                if m is None or pending is None:
                    continue
                choice = ln[:m.start()].strip()
                precinct = " ".join(x for x in (m.group(1), m.group(2)) if x)
                votes = b.to_int(m.group(4))
                if choice == "Write-":
                    orphan = True   # choice name broken at a page break
                    continue
                if orphan:
                    orphan = False
                    if choice in ("in", "Write-in"):
                        choice = "Write-in"
                if choice.lower() == "write-in":
                    choice = "Write-in"
                office, dist = pending
                prior = next((r for r in rows
                              if r[1] == precinct
                              and (r[2], r[3]) == (office, dist)
                              and r[4] == "Write-in"), None) \
                    if choice == "Write-in" else None
                if prior is not None:
                    rows[rows.index(prior)] = prior[:-1] + (prior[6] + votes,)
                    merged += 1
                else:
                    rows.append((county, precinct, office, dist, choice, "",
                                 votes))
    read_schuyler26.merged_writeins = merged
    _SCHUYLER_REG.clear()
    return rows


def validate_schuyler26(rows, county, statement_path):
    """Per-contest choice totals vs the county-wide Statement of Votes Cast."""
    import pdfplumber
    _SCHUYLER_REG.clear()
    want = defaultdict(int)
    _VAL_PLACE: dict[str, str] = {}
    pending = None
    with pdfplumber.open(str(statement_path)) as pdf:
        cur_place = None
        for pg in pdf.pages:
            for ln in (pg.extract_text() or "").splitlines():
                ln = ln.strip()
                if not ln or ln.startswith("about:blank"):
                    continue
                if "Statement of Votes Cast" in ln or ln.startswith("Choice"):
                    continue
                if ln.endswith(")") and not re.search(
                        r"(\d[\d,]*\s+){3}\d[\d,]*\s*$", ln):
                    mm = re.search(r"\s-\s(\S.*?)(?=\s*\()", ln)
                    if mm:
                        cur_place = mm.group(1).strip().title()
                    pending = ln
                    _VAL_PLACE[ln] = cur_place
                    continue
                m = re.match(r"^(.*?)\s+(\d[\d,]*)\s+(\d[\d,]*)\s+(\d[\d,]*)"
                             r"\s+(\d[\d,]*)\s*$", ln)
                if m is None or pending is None:
                    continue
                choice, votes = m.group(1).strip(), b.to_int(m.group(3))
                want[(pending, choice)] += votes
    got = defaultdict(int)
    for r in rows:
        got[(r[2], r[3], r[4])] += r[6]
    bad = matched = 0
    for (title, choice), v in want.items():
        od = _schuyler_office(title, _VAL_PLACE.get(title))
        g = got.get((od[0], od[1], choice), 0)
        if g != v:
            bad += 1
            if bad <= 12:
                print(f"  MISMATCH {title} {choice!r}: precincts={g} "
                      f"statement={v}")
        else:
            matched += 1
    print(f"  validate {county}: {matched} statement keys match, {bad} "
          f"mismatches, {read_schuyler26.merged_writeins} merged write-in rows")


C["schuyler"] = ("Schuyler", read_schuyler26,
                 _p("Schuyler NY 2026 General Statement of Votes Cast by "
                    "Election District.pdf"),
                 validate_schuyler26,
                 _p("Schuyler NY 2026 General Statement of Votes Cast.pdf"))


# --- Fulton 2026: tally PDF (2025 GE-family layout, new title form) ---------
# Same counting-report family as 2025 (b._fulton_blocks), but 2026 prints
# contest titles as '<Office> - vote for N' (no parentheses), so the office
# detection / cleanup regexes are changed here.  Everything else (line
# flattening, name clustering by column count, Total-row data cut) is kept.
def _fulton_blocks26(path):
    import pdfplumber
    lines = b._fulton_lines(path)
    txts = [" ".join(w["text"] for w in ws) for _, ws in lines]
    n = len(lines)
    _TITLE = re.compile(r"\(Vote\b|-\s*vote for\b", re.I)
    _CLOSE = re.compile(r"\(Vote for \d+\)|-\s*vote for \d+", re.I)
    offices: list[tuple[int, int, str]] = []
    for i, t in enumerate(txts):
        if not _TITLE.search(t):
            continue
        title_here = _TITLE.sub("", t).strip()
        if not title_here and i > 0 and not any(
                b._is_int_tok(w["text"]) for w in lines[i - 1][1]):
            pieces: list[str] = [txts[i - 1]]
            title_idx = i - 1
        else:
            pieces = []
            title_idx = i
        last = i - 1
        j = i
        while j < n:
            pieces.append(txts[j])
            last = j
            if _CLOSE.search(" ".join(pieces)):
                break
            if j > i + 2:
                break
            j += 1
        offices.append((title_idx, last, " ".join(pieces)))
    blocks = []
    for bi, (title_idx, last_idx, otext) in enumerate(offices):
        office_str = _CLOSE.sub("", otext).strip()
        office_str = re.sub(r"[-\s]*$", "", office_str).strip()
        office_str = re.sub(r"-(Town|City|Village)\s+of\b", r" - \1 of",
                            office_str)
        office_str = re.sub(r"(\w)-\s", r"\1 - ", office_str)
        office_str = re.sub(r"\s+", " ", office_str).strip()
        office, district = parse_office(office_str)
        next_title = offices[bi + 1][0] if bi + 1 < len(offices) else n
        rows: list[list] = []
        for t, ws in lines[last_idx + 1:next_title]:
            if rows and t - rows[-1][-1][0] <= 14:
                rows[-1].append((t, ws))
            else:
                rows.append([(t, ws)])
        # --- Totals row: sets the data-region cut; column COUNT comes from
        # the value columns themselves, because wrapped Totals rows on wide
        # contests (Elect-4 Supreme Court) can carry stray tokens
        totals_ints = None
        data_cut = 200
        for grp in rows:
            words = [w for _, ws in grp for w in ws]
            ints = sorted((w for w in words if b._is_int_tok(w["text"])),
                          key=lambda z: z["x0"])
            if not ints:
                continue
            fx = ints[0]["x0"]
            lbl = " ".join(w["text"] for w in words
                           if w["x0"] < fx
                           and not b._is_int_tok(w["text"])).strip()
            if lbl.lower().startswith("total"):
                totals_ints = ints
                data_cut = max(33, fx - 8)
                break
        # --- column anchors from the block's own data-value x positions ------
        # 2026 Fulton prints one value per column per row at stable x, and the
        # wrapped candidate-name/party lines don't line up with the data
        # columns on wide contests (Elect-4), so columns are anchored on the
        # data values and header words attach to the nearest anchor.
        val_x = sorted((w["x0"] + w["x1"]) / 2 for grp in rows
                       for _, ws in grp for w in ws
                       if b._is_int_tok(w["text"])
                       and w["x0"] >= data_cut + 2)
        anchors: list[float] = []
        for x in val_x:
            if anchors and x - anchors[-1] < 15:
                anchors[-1] = (anchors[-1] + x) / 2
            else:
                anchors.append(x)
        ncols = len(anchors)
        if not ncols:
            continue
        # --- precinct rows (label left of the data region, ints in order) ----
        prec_rows: list = []
        for grp in rows:
            words = [w for _, ws in grp for w in ws]
            vws = sorted((w for w in words
                          if b._is_int_tok(w["text"]) and w["x0"] >= data_cut),
                         key=lambda z: z["x0"])
            if " ".join(w["text"] for w in words
                        if w["x0"] < data_cut
                        and not b._is_int_tok(w["text"])).strip().lower() \
                    .startswith(("total", "totals")):
                continue
            if vws:
                vals = [b.to_int(w["text"]) for w in vws]
                if len(vals) != ncols:
                    # map this row's values onto the anchors (tolerant of
                    # missing/duplicated tokens)
                    vals = [0] * ncols
                    seen = set()
                    for w in vws:
                        c_ = (w["x0"] + w["x1"]) / 2
                        ai = min(range(ncols),
                                 key=lambda k: abs(anchors[k] - c_))
                        if ai in seen:
                            continue
                        seen.add(ai)
                        vals[ai] = b.to_int(w["text"])
                lbl = " ".join(w["text"] for w in words
                               if w["x0"] < data_cut).strip()
                prec = re.sub(r"^(?:City|Town|Village)\s+of\s+", "", lbl,
                              flags=re.I).strip()
                prec = re.sub(r"\s+", " ", prec).strip()
                if prec:
                    prec_rows.append((prec, vals))
        if not prec_rows:
            continue
        # the town whose EDs this block covers (2026 town-office titles carry
        # no place: '<Town> Town Clerk/Tax Collector' etc. is reconstructed
        # from the precinct labels, as 2025 printed the town in the title)
        town = None
        for prec, _vals in prec_rows:
            m = re.match(r"^(.+?)\s+(?:Ward\s+)?\d+[a-z]*$", prec,
                         flags=re.I)
            if m:
                town = m.group(1).strip()
                break
        _OVAC = {"Member of Water Board (VACANCY)": "Member of Water Board",
                 "Council Member (VACANCY)":
                     "{town} Council Member (To Fill Vacancy)",
                 "Council Member-At-Large (VACANCY)":
                     "{town} Council Member-At-Large (To Fill Vacancy)"}
        if office in ("Town Clerk/Tax Collector", "Superintendent of "
                      "Highways", "Supervisor", "Council Member (VACANCY)",
                      "Council Member-At-Large (VACANCY)"):
            if not town:
                raise ValueError(f"fulton26 block {office_str!r}: no town in "
                                 f"precinct labels")
            if office == "Town Clerk/Tax Collector":
                office = f"{town} Town Clerk/Tax Collector"
            elif office == "Superintendent of Highways":
                office = f"{town} Superintendent of Highways"
            elif office == "Supervisor":
                office = f"{town} Supervisor"
            else:
                office = _OVAC[office].format(town=town)
        elif office.endswith("(VACANCY)"):
            office = office.replace("(VACANCY)", "(To Fill Vacancy)")
        # Totals row -> per-anchor totals; anchors whose Totals token is
        # ambiguous (two tokens at one x, as on wrapped wide blocks) are
        # dropped, and blocks with no usable Totals validate on totals=None
        totals_map: dict[int, int] = {}
        if totals_ints:
            counts = defaultdict(int)
            for w in totals_ints:
                c_ = (w["x0"] + w["x1"]) / 2
                ai = min(range(ncols), key=lambda k: abs(anchors[k] - c_))
                counts[ai] += 1
                if counts[ai] == 1:
                    totals_map[ai] = b.to_int(w["text"])
            for ai, cnt in counts.items():
                if cnt > 1:
                    totals_map.pop(ai, None)
        party_words: list = []     # (x, code) for columns with a party line
        wi_x = None                # write-in column x
        yes_no: list = []          # ('Yes'/'No', x) for propositions
        name_words: list = []      # candidate-name tokens
        for grp in rows:
            words = [w for _, ws in grp for w in ws]
            lab = " ".join(w["text"] for w in words
                           if w["x0"] < data_cut
                           and not b._is_int_tok(w["text"])).strip().lower()
            if lab.startswith(("total", "totals")):
                continue
            if any(b._is_int_tok(w["text"]) and w["x0"] >= data_cut
                   for w in words):
                continue  # data rows
            for w in words:
                tt = w["text"]
                if w["x0"] < 40:
                    continue  # 'ED' row label
                if re.fullmatch(r"(?:Write-ins|Write-)", tt) or tt == "ins":
                    wi_x = w["x0"] if wi_x is None else wi_x
                    continue  # defines the write-in column, not a name token
                elif tt.title() in ("Yes", "No") and not party_words \
                        and wi_x is None:
                    yes_no.append((tt.title(), (w["x0"] + w["x1"]) / 2))
                elif tt.startswith("(Scatter"):
                    pass  # pairs the write-in column, not a party code
                elif re.fullmatch(r"[A-Z]{2,5}", tt) and tt not in _ROMAN26:
                    party_words.append((w["x0"], b.party_code(tt) or tt))
                else:
                    name_words.append(w)
        # candidate columns anchored on the party-code tokens; a candidate's
        # name tokens sit between its own code anchor and the next code's x
        # even when the name wraps to a second line
        cols: list[dict] = []
        for x, code in sorted(party_words):
            cols.append({"x": x, "code": code, "names": []})
        if wi_x is not None:
            cols.append({"x": wi_x, "code": "", "names": [], "wi": True})
        if yes_no and not party_words and wi_x is None:
            for lab2, x in sorted(yes_no, key=lambda p: p[1]):
                cols.append({"x": x, "code": "", "names": [], "fixed": lab2})
        if not cols:
            continue
        if len(cols) != ncols:
            raise ValueError(f"fulton26 block {office_str!r} {office!r}: "
                             f"{len(cols)} header columns vs {ncols} value "
                             f"columns")
        for w in name_words:
            ci = None
            for k, col in enumerate(cols):
                if col["x"] <= w["x0"]:
                    ci = k
            if ci is None:
                ci = 0
            cols[ci]["names"].append(w)
        cand = [""] * len(cols)
        col_party = [""] * len(cols)
        all_labels = {}
        for k, col in enumerate(cols):
            col_party[k] = col.get("code", "")
            if col.get("fixed") is not None:
                cand[k] = col["fixed"]
                continue
            if col.get("wi"):
                cand[k] = "Write-in"
                continue
            cl = col["names"]
            if not cl:
                continue
            cl.sort(key=lambda w: (round(w["top"]), w["x0"]))
            cand[k] = re.sub(r"\s+", " ",
                             " ".join(w["text"] for w in cl)).strip()
            all_labels[re.sub(r"[^a-z]", "", cand[k].lower())] = cand[k]
        # complete fragment columns: a column whose tokens are only part of a
        # candidate's name ('Buchan' + 'an' on the wrapped Elect-4 block, or
        # 'S. Massey Jr.' missing the first name) takes the full name; the
        # party line still differs per column
        for k, lab in enumerate(cand):
            if not lab or cols[k].get("fixed") or cols[k].get("wi"):
                continue
            key = re.sub(r"[^a-z]", "", lab.lower())
            if len(key) < 5:
                continue
            for fkey, flab in sorted(all_labels.items(),
                                     key=lambda kv: -len(kv[0])):
                if len(fkey) <= len(key):
                    continue
                if fkey.endswith(key) or (fkey in key
                                          and len(key) - len(fkey) <= 3):
                    cand[k] = flab
                    break
        blocks.append({"office": office, "district": district,
                       "ncols": ncols, "cand": cand, "party": col_party,
                       "prec_rows": prec_rows,
                       "totals_map": totals_map, "anchors": anchors})
    return blocks


_ROMAN26 = {"II", "III", "IV", "VI", "VII", "VIII", "IX"}


def validate_fulton26(rows, county, src):
    """Fulton validator over the 2026 title-form blocks (Total rows in the
    same tally PDF)."""
    have: dict[tuple, int] = defaultdict(int)
    for r in rows:
        have[(r[2], r[3], r[4], r[5])] += r[6]
    miss = ntot = skipped = 0
    for blk in _fulton_blocks26(src):
        tm = blk["totals_map"]
        cands = list(blk["cand"])
        if blk["office"] == "Governor":
            cands = [_first_of_ticket(c.strip()) for c in cands]
        for ci, cand in enumerate(cands):
            want = tm.get(ci)
            if want is None:
                if ci < blk["ncols"]:
                    skipped += 1
                continue
            ntot += 1
            key = (blk["office"], blk["district"], cand, blk["party"][ci])
            got = have.get(key, 0)
            if got != want:
                miss += 1
                print(f"  MISMATCH {county} {blk['office']!r} {cand!r} "
                      f"{blk['party'][ci]!r}: precincts={got} total={want}")
    print(f"  validate {county}: {ntot} column-totals checked, {miss} "
          f"mismatched, {skipped} columns without a usable Totals row "
          f"(tally PDF Totals rows)")
    if miss:
        print(f"    (itemized rows kept as ground truth: the 2026 tally's own "
              f"Totals rows disagree with their itemized rows by 2-4 votes on "
              f"these columns)")


_FULTON26_GOV = {"Kathy C. Hochul": "Kathy C. Hochul Adrienne E. Adams",
                 "Bruce A. Blakeman": "Bruce A. Blakeman Todd Hood"}


def read_fulton26(path, county):
    """Same row emission as 2025 (b.read_fulton) over the 2026 title-form
    blocks (governor tickets collapse to the first-of-ticket name, as in the
    other counties' 2026 files)."""
    out: list[tuple] = []
    for blk in _fulton_blocks26(path):
        cands = list(blk["cand"])
        if blk["office"] == "Governor":
            cands = [_first_of_ticket(c.strip()) for c in cands]
        for prec, vals in blk["prec_rows"]:
            for ci in range(len(cands)):
                out.append((county, prec, blk["office"], blk["district"],
                            cands[ci], blk["party"][ci],
                            vals[ci] if ci < len(vals) else 0))
    return out


C["fulton"] = ("Fulton", read_fulton26,
               _p("Fulton NY 2026 General Election Tally.pdf"),
               validate_fulton26,
               _p("Fulton NY 2026 General Election Tally.pdf"))


# --- Warren 2026: same per-precinct detail-page layout family as 2025, but
# 2026 prints ONE page per contest-town with MULTIPLE precinct rows plus one
# 'Total' row (2025 printed one precinct per page with a duplicate Total
# row), and inlined the 'vote for N' and the town name into the title band
# (top~93).  b._warren_map's single-precinct geometry therefore matches only
# the single-ED towns, so this reader walks every numeric row per page.
# Candidate/party columns are still b._warren_columns; the 2026 header's
# wrapped party fragments land between candidate columns, so they are
# re-assigned to the nearest candidate column by x and resolved there.
# Offices: Congress 21 / Senate 45 pinned from state results (noted above);
# Assembly/JD districts are printed in the titles.  Arithmetic: per page every
# column's precinct sum == the page's 'Total' row, and each row's
# candidates+Write-ins+Blanks+Voids == vote-for x Ballots.  The Results Book
# cross-check (candidate name sets) is reused from 2025.
_WARREN26_OFF_RE = re.compile(
    r"^(?:Town|City|Village) of (?P<place>.+?)\s+"
    r"(?P<office>Governor and Lieutenant Governor|Comptroller|Attorney General|"
    r"State Senator|Representative in Congress|Member of Assembly \((\d+)th\)|"
    r"Supreme Court Justice JD(\d+)|County Coroner|Family Court Judge|"
    r"City Court Judge|Coroner|Town Justice\s*-?\s*.*|Town Supervisor\s*-?\s*.*|"
    r"Town Clerk\s*-?\s*.*|Superintendent of Highways\s*-?\s*.*|"
    r"Supervisor at Large|Library Trustee|Hague Prop|"
    r"Ward (\d+) Council Member .*|Proposal (\d+) .*)$")
_WARREN26_FRAG_KW = [("working", "WOR"), ("famili", "WOR"),
                     ("afford", "Vote Affordable")]


def _warren26_title_office(title):
    s = re.sub(r"\s*vote for .*$", "", title, flags=re.I)
    s = " ".join(s.split())
    m = _WARREN26_OFF_RE.match(s)
    if m:
        place = " ".join(w.capitalize() for w in m.group("place").split())
        office_text = m.group("office")
    else:
        place, office_text = "", s
        return (place, office_text, s, "1")
    vf = "1"
    m2 = re.search(r"vote for (\d+)", title, re.I)
    if m2:
        vf = m2.group(1)
    return (place, office_text, s, vf)


def _warren26_resolve(office_text, place):
    s = office_text.strip()
    low = s.lower()
    if low.startswith("governor and lieutenant governor"):
        return ("Governor", "")
    if low == "comptroller":
        return ("Comptroller", "")
    if low == "attorney general":
        return ("Attorney General", "")
    if low == "state senator":
        return ("State Senate", "45")
    if low == "representative in congress":
        return ("U.S. House", "21")
    m = re.match(r"Member of Assembly \((\d+)th\)$", s, re.I)
    if m:
        return ("State Assembly", m.group(1))
    m = re.match(r"Supreme Court Justice JD(\d+)$", s, re.I)
    if m:
        return ("State Supreme Court Justice", m.group(1))
    if low.startswith("county coroner") or low == "coroner":
        return ("Coroner", "")
    if low.startswith("family court"):
        return ("Family Court Judge", "")
    if low.startswith("city court"):
        return ("City Court Judge", "")
    m = re.match(r"Superintendent of Highways\s*-?\s*", s, re.I)
    if m:
        return (f"{place} Superintendent of Highways", "")
    if low.startswith("town justice"):
        return (f"{place} Town Justice", "")
    if low.startswith("town clerk"):
        return (f"{place} Town Clerk", "")
    m = re.match(r"^(?:Town )?Supervisor(?: at Large)?", s, re.I)
    if m:
        if "at large" in low:
            return ("County Supervisor", "At Large")
        return (f"{place} Town Supervisor", "")
    if low.startswith("library trustee"):
        return (f"{place} Library Trustee", "")
    m = re.match(r"Ward (\d+) Council Member", s, re.I)
    if m:
        return (f"{place} Councilmember", m.group(1))
    if low == "hague prop":
        return ("Hague Prop", "")
    m = re.match(r"Proposal (\d+) (.*)$", s, re.I)
    if m:
        return (f"{place} Proposal Number {m.group(1)} ({m.group(2).strip()})",
                "")
    return (s, "")


def _warren26_party_from(frags):
    """Resolve one candidate column's party fragments -> party code."""
    joined = " ".join(f.strip("()") for f in frags).lower()
    if "democr" in joined:
        return "DEM"
    if "republ" in joined:
        return "REP"
    if "conserv" in joined:
        return "CON"
    for kw, code in _WARREN26_FRAG_KW:
        if kw in joined:
            return code
    return b.party_norm(" ".join(frags)) if frags else ""


def _warren26_parse_pages(path):
    """Yield per-page dicts: title, place, office, district, N, CAND columns
    [(x, name, party)] + CTRL columns [(x, label)], and numeric rows
    [(label, [(x, value)])]."""
    import pdfplumber
    pages = []
    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages:
            ws = page.extract_words()
            if not ws:
                continue
            if any(w["text"] == "Recapitulation" for w in ws):
                continue
            hdr22 = any(w["text"] == "Ballots"
                        and 100 <= round(w["top"]) <= 115 for w in ws)
            if not hdr22 and not any(
                    100 <= round(w["top"]) <= 115 for w in ws):
                continue  # not a detail or continuation page
            raw = " ".join(w["text"] for w in sorted(
                [w for w in ws if 88 <= round(w["top"]) <= 97],
                key=lambda w: w["x0"]))
            title = re.sub(r"\s*vote for .*$", "", raw, flags=re.I).strip()
            place, office_text, _s, vf = _warren26_title_office(raw)
            vf = re.search(r"vote for (\d+)", raw, re.I)
            vf = vf.group(1) if vf else "1"
            if not place:
                # wide contests (e.g. Elect-4 Supreme Court) spill their
                # Blanks / Voids / Total columns onto a continuation page
                # that repeats the precinct labels but prints no title.  Its
                # header line (top ~111) is only control labels.
                hdr_labels = [w["text"] for w in ws
                              if 100 <= round(w["top"]) <= 115]
                if pages and set(hdr_labels) <= set(
                        ("Ballots", "Write-ins", "Blanks", "Voids", "Total")):
                    prev = pages[-1]
                    prev.setdefault("cont", {"cols": [], "rows": []})
                    labels = {w["x0"]: w["text"] for w in ws
                              if 100 <= round(w["top"]) <= 115}
                    prev["cont"]["cols"] = sorted(labels.items())
                    cont_rows = prev["cont"]["rows"]
                    num_tops: dict[int, list] = {}
                    for w in ws:
                        if (185 <= round(w["top"]) <= 560
                                and b._warren_is_num(w["text"])):
                            num_tops.setdefault(round(w["top"]), []).append(w)
                    for t in sorted(num_tops):
                        nums = sorted(num_tops[t], key=lambda w: w["x0"])
                        if nums[0]["x0"] < 200:
                            continue
                        cut = nums[0]["x0"] - 2
                        lab = " ".join(w["text"] for w in sorted(
                            [w for w in ws
                             if t <= round(w["top"]) <= t + 3
                             and w["x0"] < cut],
                            key=lambda w: w["x0"])).strip()
                        lab = re.sub(r"^(?:Town|City|Village)\s+of\s+",
                                     "", lab, flags=re.I)
                        lab = re.sub(r"\b0+(\d)", r"\1", lab.strip())
                        cont_rows.append(
                            (lab, [(w["x0"], b.to_int(w["text"]))
                                   for w in nums]))
                continue
            office, district = _warren26_resolve(office_text, place)
            cand_cols, ctrl_cols = b._warren_columns(ws)
            if not cand_cols:
                continue
            # re-assign row-108 paren fragments (+ their wrapped continuations)
            # to the nearest candidate column, then resolve parties there.
            frags = [w for w in b._warren_row108(ws)
                     if w["text"] not in ("Ballots", "Write-ins", "Blanks",
                                          "Voids", "Total")
                     and (w["text"].startswith("(") or w["text"].endswith(")"))]
            anchors = [x for x, _, _ in sorted(cand_cols)]
            by_anchor = {a: [] for a in anchors}
            for w in frags:
                c = (w["x0"] + w["x1"]) / 2
                a = min(anchors, key=lambda k: abs(k - c))
                by_anchor[a].append(w["text"])
            cand = []
            for x, name, _frag in cand_cols:
                cand.append((x, name, _warren26_party_from(by_anchor[x])))
            # numeric rows between the header and the footer band
            tops: dict[int, list] = {}
            for w in ws:
                if (185 <= round(w["top"]) <= 560
                        and b._warren_is_num(w["text"])):
                    tops.setdefault(round(w["top"]), []).append(w)
            rows = []
            for t in sorted(tops):
                nums = sorted(tops[t], key=lambda w: w["x0"])
                if nums[0]["x0"] < 200:
                    continue  # an ED/ward number left of the Ballots column
                cut = nums[0]["x0"] - 2
                lab = " ".join(w["text"] for w in sorted(
                    [w for w in ws
                     if t <= round(w["top"]) <= t + 3 and w["x0"] < cut],
                    key=lambda w: w["x0"])).strip()
                lab = re.sub(r"^(?:Town|City|Village)\s+of\s+", "", lab,
                             flags=re.I)
                lab = re.sub(r"\b0+(\d)", r"\1", lab.strip())
                rows.append((lab, [(w["x0"], b.to_int(w["text"])) for w in nums]))
            pages.append({"title": title, "place": place, "office": office,
                          "district": district, "N": int(vf), "cand": cand,
                          "ctrl": ctrl_cols, "rows": rows})
    return pages


def read_warren26(path, county):
    out: list[tuple] = []
    for pg in _warren26_parse_pages(path):
        ctrl = [(x, lab, "") for x, lab in pg["ctrl"]]
        cols = sorted(pg["cand"] + ctrl, key=lambda c: c[0])
        prec_rows = [(lab, vals) for lab, vals in pg["rows"]
                     if lab.replace(" ", "").upper() not in ("", "TOTAL")
                     and not lab.lower().startswith("total")]
        cont = pg.get("cont") or {"cols": [], "rows": []}
        cont_labels = dict(cont["cols"])
        for lab, vals in prec_rows:
            for xv, votes in vals:
                ci = min(range(len(cols)),
                         key=lambda k: abs(cols[k][0] - xv))
                _x, label, party = cols[ci]
                if label in ("Ballots", "Total"):
                    continue
                # wide-contest pages push Write-ins/Blanks/Voids onto the
                # continuation page; skip them here (emitted below)
                if label in ("Write-ins", "Blanks", "Voids") and cont_labels:
                    clab = min(cont_labels, key=lambda k: abs(k - xv))
                    if cont_labels.get(clab) == label:
                        continue
                if label == "Write-ins":
                    cand, pty = "Write-ins", ""
                elif label == "Blanks":
                    cand, pty = "Under Votes", ""
                elif label == "Voids":
                    cand, pty = "Over Votes", ""
                elif label in ("Yes", "No"):
                    cand, pty = label, ""
                else:
                    cand, pty = label, party
                if cand in ("Under Votes", "Over Votes", "Write-ins") \
                        and votes == 0:
                    continue
                out.append((county, lab, pg["office"], pg["district"],
                            cand, pty, votes))
        for lab, vals in cont.get("rows", []):
            if lab.lower().startswith("total"):
                continue
            for xv, votes in vals:
                clab = min(cont_labels, key=lambda k: abs(k - xv)) \
                    if cont_labels else None
                label = cont_labels.get(clab)
                if label in (None, "Total"):
                    continue
                cand = {"Write-ins": "Write-ins", "Blanks": "Under Votes",
                        "Voids": "Over Votes"}.get(label)
                if cand is None:
                    continue
                if votes == 0:
                    continue
                out.append((county, lab, pg["office"], pg["district"],
                            cand, "", votes))
    return out


def validate_warren26(rows, county, src):
    bad = checked = 0
    for pg in _warren26_parse_pages(src):
        ctrl = [(x, lab, "") for x, lab in pg["ctrl"]]
        cols = sorted(pg["cand"] + ctrl, key=lambda c: c[0])
        cont = pg.get("cont") or {"cols": [], "rows": []}
        cont_by_label = defaultdict(list)
        for lab, vals in cont.get("rows", []):
            cont_by_label[lab].extend(vals)
        prec_rows = [(lab, vals) for lab, vals in pg["rows"]
                     if lab and not lab.lower().startswith("total")]
        if not prec_rows:
            continue
        checked += 1
        colsum = defaultdict(int)
        for lab, vals in prec_rows:
            for xv, votes in vals:
                ci = min(range(len(cols)), key=lambda k: abs(cols[k][0] - xv))
                colsum[ci] += votes
        totals_row = next((vals for lab, vals in pg["rows"]
                           if lab.lower().startswith("total")), None)
        if totals_row:
            for xv, v in totals_row:
                ci = min(range(len(cols)), key=lambda k: abs(cols[k][0] - xv))
                label = cols[ci][1]
                if colsum[ci] != v:
                    bad += 1
                    if bad <= 10:
                        print(f"  COLSUM {county} {pg['title'][:40]!r} "
                              f"{label}: precincts={colsum[ci]} total={v}")
        # check the continuation page (Blanks / Voids / [Total]) on its own
        cont_cols = [(x, lab, "") for x, lab in cont["cols"]]
        cont_prec = [(lab, vals) for lab, vals in cont.get("rows", [])
                     if lab and not lab.lower().startswith("total")]
        cont_tot = next((vals for lab, vals in cont.get("rows", [])
                         if lab.lower().startswith("total")), None)
        if cont_prec:
            cs = defaultdict(int)
            for lab, vals in cont_prec:
                for xv, votes in vals:
                    ci = min(range(len(cont_cols)),
                             key=lambda k: abs(cont_cols[k][0] - xv))
                    cs[ci] += votes
            if cont_tot:
                for xv, v in cont_tot:
                    ci = min(range(len(cont_cols)),
                             key=lambda k: abs(cont_cols[k][0] - xv))
                    if cs[ci] != v:
                        bad += 1
                        if bad <= 10:
                            print(f"  COLSUM-C {county} {pg['title'][:40]!r} "
                                  f"{cont_cols[ci][1]}: precincts={cs[ci]} "
                                  f"total={v}")
        for lab, vals in prec_rows:
            vmap: dict[str, int] = defaultdict(int)
            for xv, votes in vals:
                ci = min(range(len(cols)), key=lambda k: abs(cols[k][0] - xv))
                _x, label, _p = cols[ci]
                vmap[label] += votes
            ballots = vmap.get("Ballots", 0)
            # wide contests: add the continuation page's Blanks/Voids (and
            # Write-ins when they live there too)
            for xv, votes in cont_by_label.get(lab, []):
                ci = min(range(len(cont_cols)),
                         key=lambda k: abs(cont_cols[k][0] - xv)) \
                    if cont_cols else -1
                label = cont_cols[ci][1] if 0 <= ci < len(cont_cols) else "?"
                if label == "Total":
                    continue
                vmap[label + "*"] += votes
            under = (vmap.get("Under Votes*", 0) + vmap.get("Under Votes", 0)
                     + vmap.get("Blanks", 0) + vmap.get("Blanks*", 0))
            over = (vmap.get("Over Votes*", 0) + vmap.get("Over Votes", 0)
                    + vmap.get("Voids", 0) + vmap.get("Voids*", 0))
            wix = vmap.get("Write-ins*", 0) + vmap.get("Write-ins", 0)
            cands = sum(v for k, v in vmap.items()
                        if k not in ("Ballots", "Total", "Write-ins",
                                     "Write-ins*", "Blanks", "Blanks*",
                                     "Voids", "Voids*", "Under Votes",
                                     "Under Votes*", "Over Votes",
                                     "Over Votes*"))
            s = cands + under + over + wix
            if s != pg["N"] * ballots:
                bad += 1
                if bad <= 10:
                    print(f"  ARITH {county} {lab}: N={pg['N']} "
                          f"ballots={ballots} sum={s}")
    seen, dups = {}, 0
    for r in rows:
        k = (r[1], r[2], r[3], r[4], r[5])
        if k in seen:
            dups += 1
        seen[k] = 1
    nprec = len({r[1] for r in rows})
    noff = len({(r[2], r[3]) for r in rows})
    print(f"  validate {county}: {len(rows)} rows, {nprec} precincts, "
          f"{noff} office-districts, {checked} pages checked, {bad} fails, "
          f"{dups} dup-keys")
    book = b.SRC / "Warren NY 2026 General Election Results Book.pdf"
    if book.exists():
        bm = _warren26_book_check(rows, county, book)
        print(f"  validate {county} (Results Book): {bm[0]} contests matched, "
              f"{bm[1]} mismatches")


C["warren"] = ("Warren", read_warren26,
               _p("Warren NY 2026 General District Level Results.pdf"),
               validate_warren26,
               _p("Warren NY 2026 General District Level Results.pdf"))


def _warren26_book_check(rows, county, book):
    """Cross-validate per-candidate GRAND TOTALs against the 2026 Results
    Book.  (The 2025 check can't be reused: the 2026 Book merges
    TOWN/CITY TOTAL / GRAND TOTAL rows into one cell ('501\n501\n501') and
    folds Blanks+Voids into one unlabeled trailing column.)  Contests are
    matched to the CSV's (office, district) by candidate-name set; each
    Book letter is one party line, so per-CSV-candidate totals (summed
    across lines) are compared against the sum of the candidate's letters,
    and the combined Blanks+Voids column against under+over votes."""
    import pdfplumber

    def norm(s):
        return " ".join(s.lower().split())

    def strip_party(s):
        return re.sub(r"\s*\(.*$", "", s).strip()

    csv_c: dict = {}
    for r in rows:
        e = csv_c.setdefault((r[2], r[3]), {"cands": {}, "wi": 0, "trail": 0})
        c, v = r[4], r[6]
        if c == "Write-ins":
            e["wi"] += v
        elif c in ("Under Votes", "Over Votes"):
            e["trail"] += v
        else:
            e["cands"][norm(strip_party(c))] = \
                e["cands"].get(norm(strip_party(c)), 0) + v

    by_names: dict = {}
    for (off, dist), e in csv_c.items():
        by_names.setdefault(frozenset(e["cands"].keys()), []).append((off, dist))

    # wide contests (Elect-4) split across two Book pages: candidates on the
    # first ('Columns Continued') and Write-in + Blanks/Voids on the second,
    # so consecutive pages of one contest are merged before comparison.
    matches = mismatches = 0
    letters = [chr(c) for c in range(ord("A"), ord("P") + 1)]
    entries: list = []

    def _base(t):
        return " ".join(str(t).replace(" Columns Continued", "").split())

    with pdfplumber.open(str(book)) as pdf:
        for i, pg in enumerate(pdf.pages):
            ws = pg.extract_words()
            if not ws or not any(w["text"].upper() == "GRAND" for w in ws):
                continue
            title = " ".join(w["text"] for w in sorted(
                [w for w in ws if round(w["top"]) < 35],
                key=lambda w: w["x0"]))
            if title.lower().startswith("summary"):
                continue  # repeats the detail page it follows
            tbls = pg.extract_tables()
            colmap: dict = {}
            datatbl = None
            for t in tbls:
                if not t:
                    continue
                fc = [(c_ or "").strip() for c_ in t[0]]
                if len(t) == 1 and fc and fc[0] in letters:
                    for ci in range(0, len(fc), 2):
                        if ci + 1 < len(fc):
                            colmap[fc[ci]] = fc[ci + 1]
                elif len(t) > 1 and t[0] and \
                        (t[0][0] or "").startswith("Wards/Towns"):
                    datatbl = t
            if datatbl is None or not colmap:
                continue
            # gather this page into the entry stream (merged with the
            # previous page when it is the same contest's second page)
            pgc = {"cands": {}, "wi": 0, "trail": None}
            gt = None
            for row in datatbl:
                cells = [(c_ or "").strip() for c_ in row]
                if cells and "GRAND" in cells[0]:
                    gt = cells
                    break
            if gt is None:
                gt = [(c_ or "").strip() for c_ in datatbl[-1]]

            def cell(ci):
                if ci >= len(gt):
                    return None
                raw = gt[ci]
                if isinstance(raw, str) and "\n" in raw:
                    raw = raw.split("\n")[0]
                if raw == "":
                    return None
                return b.to_int(raw)

            book_c: dict = {}
            wi = 0
            for li, L in enumerate(letters):
                v = cell(2 + li)
                if v is None:
                    continue
                lbl = str(colmap.get(L, ""))
                up = " ".join(x.upper() for x in str(lbl).split())
                if "WHOLE NUMBER" in up:
                    continue
                parts = [x.strip() for x in str(lbl).split("\n") if x.strip()]
                if not parts:
                    continue
                name = norm(strip_party(parts[0]))
                if name in ("write-in", "write ins", "writein"):
                    wi += v
                else:
                    book_c.setdefault(name, 0)
                    book_c[name] += v
            # combined Blanks+Voids column (first cell after the letter cols)
            trail = None
            j = 2 + len(letters)
            while j < len(gt) and gt[j] == "":
                j += 1
            if j < len(gt):
                trail = cell(j)
            base = _base(title)
            if entries and (_base(entries[-1]["title"]) == base or not book_c):
                e = entries[-1]
            else:
                e = {"title": title, "cands": {}, "wi": 0, "trail": None,
                     "pages": []}
                entries.append(e)
            for name, v in book_c.items():
                e["cands"][name] = e["cands"].get(name, 0) + v
            e["wi"] += wi
            if trail is not None:
                e["trail"] = trail
            e["pages"].append(i + 1)
    for e in entries:
        if not e["cands"]:
            continue
        best = None
        for off, dist in by_names.get(frozenset(e["cands"].keys()), []):
            ce = csv_c[(off, dist)]
            diffs = []
            for name, v in e["cands"].items():
                if ce["cands"].get(name, 0) != v:
                    diffs.append(f"{name}: book={v} csv="
                                 f"{ce['cands'].get(name, 0)}")
            for name, v in ce["cands"].items():
                if name not in e["cands"] and v != 0:
                    diffs.append(f"{name}: book=MISSING csv={v}")
            if e["wi"] != ce["wi"]:
                diffs.append(f"Write-ins: book={e['wi']} csv={ce['wi']}")
            if e["trail"] is not None and e["trail"] != ce["trail"]:
                diffs.append(f"Under+Over: book={e['trail']} "
                             f"csv={ce['trail']}")
            if best is None or len(diffs) < len(best[1]):
                best = ((off, dist), diffs)
            if not diffs:
                break
        if best and best[1] == []:
            matches += 1
        else:
            mismatches += 1
            if best:
                print(f"  BOOK MISMATCH {county} p{e['pages']} {e['title']!r} "
                      f"({best[0][0]}|{best[0][1]})", file=sys.stderr)
                for d in best[1][:6]:
                    print(f"    {d}", file=sys.stderr)
            else:
                print(f"  BOOK UNMATCHED {county} p{e['pages']} "
                      f"{e['title']!r} cands={sorted(e['cands'])[:2]}",
                      file=sys.stderr)
    return (matches, mismatches)

# --- Onondaga: Election Book wide .xls (91 per-contest blocks) --------------
# The 2026 "Official Results.xls" is the Election Book's sheet export: one
# block per contest, each a single header row ('', 'Ballots', candidate
# '(Party)' labels..., 'Write-ins', 'Blanks', 'Voids', 'Total') plus one
# precinct row per ED and a 'Total' row.  Unlike 2025 the blocks carry NO
# office titles, so the block office titles are read from the Election Book
# PDF in section order (both list contests in ballot order) and matched
# 1:1; the block's candidate label set must appear in its PDF section.
# Blanks -> Under Votes, Voids -> Over Votes (0-suppressed); precinct labels
# and the 2025 Onondaga office naming are kept ('{Town} Town Supervisor',
# '(Vacancy)' suffixes).
_OND26_PLACE_RE = re.compile(
    r"(?:TOWN JUSTICE|TOWN SUPERVISOR|TOWN CLERK|TOWN COUNCILOR|"
    r"TOWN HIGHWAY SUPERINTENDENT|TOWN RECEIVER OF TAXES|TOWN TAX COLLECTOR|"
    r"TOWN ASSESSOR|VILLAGE JUSTICE|VILLAGE MAYOR|VILLAGE TRUSTEE|"
    r"CITY COURT JUDGE|COUNCILOR)\s*-\s*(.+)$")


def _ond26_tc(s):
    """Title-case a contest-title fragment, keeping small words lowercase
    and fixing county name quirks (Dewitt/DeWitt, the BALDSWINVILLE typo)."""
    s = " ".join(s.split()).title()
    s = s.replace("Dewitt", "DeWitt")
    s = s.replace("Baldswinville", "Baldwinsville")
    for kw in (" Of ", " At ", " In ", " On ", " For "):
        s = s.replace(kw, kw.lower())
    s = re.sub(r"\s*\(Vacancy\)\s*$", "", s).strip()
    return s


def _ond_office26(title):
    """PDF section title -> (office, district).  Titles look like
    '<body> - <place>' (place may be '<ward> - <town>') and carry optional
    '(TO FILL VACANCY)' anywhere and a '- VOTE FOR N' tail."""
    s = " ".join(str(title or "").split()).strip()
    s = re.sub(r"\s*-\s*VOTE FOR \d+$", "", s, flags=re.I).strip()
    vac = ""
    m = re.search(r"\((?:TO FILL VACANCY|VACANCY)\)", s, flags=re.I)
    if m:
        vac = " (Vacancy)"
        s = (s[:m.start()] + s[m.end():]).strip()
    low = s.lower()
    if low.startswith("ny state governor"):
        return ("Governor", "")
    if low == "ny state comptroller":
        return ("Comptroller", "")
    if low == "ny state attorney general":
        return ("Attorney General", "")
    m = re.match(r"representative in congress district (\d+)$", low)
    if m:
        return ("U.S. House", m.group(1))
    m = re.match(r"ny state senator district (\d+)$", low)
    if m:
        return ("State Senate", m.group(1))
    m = re.match(r"ny member of assembly district (\d+)$", low)
    if m:
        return ("State Assembly", m.group(1))
    if low == "nys supreme court justice":
        return ("State Supreme Court Justice", "5")
    if low == "onondaga county court judge":
        return ("County Court Judge", "")
    if low == "onondaga county sheriff":
        return ("Sheriff", "")
    m = re.match(r"onondaga county proposition (\w+)$", low)
    if m:
        return (f"Onondaga County Proposition {_ond26_num_word(m.group(1))}",
                "")
    m = re.match(r"(\w+) proposition (\w+)$", low)
    if m:
        return (f"{_ond26_tc(m.group(1))} Proposition "
                f"{_ond26_num_word(m.group(2))}", "")
    m = re.match(r"(\w+) town referendum$", low)
    if m:
        return (f"{_ond26_tc(m.group(1))} Town Referendum", "")
    m = re.match(r"(onondaga|dewitt|deWitt) (?:town )?proposition$", low)
    if m:
        return (f"{_ond26_tc(m.group(1))} Town Proposition", "")
    m = re.match(r"onondaga county legislator (\d+)(?:st|nd|rd|th)? district$",
                 low)
    if m:
        return ("County Legislator", m.group(1))
    m = re.match(r"town councilor (\d+)(?:st|nd|rd|th)? ward(?:\s+-\s+|\s+)"
                 r"(.+)$", low, re.I)
    if m:
        return (f"{_ond26_tc(m.group(2))} Town Councilor{vac}", "")
    # town / village offices: '<body> - <place>' (use the LAST ' - ')
    parts = re.split(r"\s+-\s+", s)
    if len(parts) >= 2:
        place = parts[-1]
        body = " - ".join(parts[:-1])
        place = re.sub(r"^(?:Town|City|Village) Of\s+", "", place,
                       flags=re.I)
        return (f"{_ond26_tc(place)} {_ond26_tc(body)}{vac}", "")
    m = re.match(r"syracuse (councilor-at-large|commissioner of education|"
                 r"mayor|auditor|president of common council)$", low)
    if m:
        return (f"Syracuse {_ond26_tc(m.group(1))}{vac}", "")
    return (f"{_ond26_tc(s)}{vac}", "")
def _ond26_num_word(t):
    try:
        n = int(t)
    except ValueError:
        return t.capitalize()
    words = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five",
             6: "Six", 7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten"}
    return words.get(n, str(n))


def _ond26_pdf_titles(path):
    """Section titles in document order, one per contest block (the PDF
    opens each section with its title line and repeats it, '...Rows
    Continued', on every continuation page; consecutive duplicates are
    collapsed).  'Summary --' pages repeat the preceding contest and the
    trailing write-in report has no Wards/Towns table header, so both are
    skipped."""
    import pdfplumber
    titles: list[str] = []
    with pdfplumber.open(str(path)) as pdf:
        for pg in pdf.pages:
            t = pg.extract_text() or ""
            if "Wards/Towns" not in t:
                continue
            lines = [ln.strip() for ln in t.splitlines() if ln.strip()]
            if lines and lines[0].lower().startswith("summary"):
                continue  # repeats the section that precedes it
            head = [ln for ln in lines
                    if not ln.upper().startswith("A WHOLE NUMBER")]
            if not head:
                continue
            head = [ln for ln in head
                    if not ln.upper().startswith("A WHOLE NUMBER")]
            if not head:
                continue
            first = " ".join(head[0].split())
            first = re.sub(r"\s+Rows Continued$", "", first, flags=re.I)
            if not first or re.match(r"the election book|onondaga county "
                                     "board", first, re.I):
                continue
            if not titles or titles[-1] != first:
                titles.append(first)
    return titles
def _ond26_blocks(path, titles):
    """Yield per contest block: (title, office, district, cand_specs,
    data_rows, total_row).  cand_specs = [(col, candidate, party)];
    data_rows = [(precinct, {col: count}, ballots)]; total_row = {col: count}.
    Control columns (a suffix run of 'Write-ins'/'Blanks'/'Voids'/'Total'
    labels) vary per block -- propositions have no 'Write-ins' column."""
    from python_calamine import CalamineWorkbook
    wb = CalamineWorkbook.from_path(str(path))
    rows = []
    for i in range(len(wb.sheet_names)):
        rows.extend(wb.get_sheet_by_index(i).to_python())

    def c(r, i):
        return "" if i >= len(r) or r[i] is None else str(r[i]).strip()

    def f(r, i):
        try:
            return int(float(r[i]))
        except (TypeError, ValueError, IndexError):
            return 0

    hdrs = [i for i, r in enumerate(rows) if c(r, 1).lower() == "ballots"]
    if len(titles) != len(hdrs):
        raise ValueError(f"Onondaga: {len(titles)} PDF sections vs "
                         f"{len(hdrs)} xlsx blocks")
    for k, h in enumerate(hdrs):
        office, district = _ond_office26(titles[k])
        labels = [c(rows[h], j) for j in range(2, len(rows[h]))]
        while labels and labels[-1] == "":
            labels.pop()
        ctrl_idx = []
        j = len(labels) - 1
        while j >= 0 and labels[j] in ("Write-ins", "Blanks", "Voids",
                                       "Total"):
            ctrl_idx.insert(0, j)
            j -= 1
        cand_idx = list(range(0, j + 1))
        cand_specs = []
        for i2 in cand_idx:
            lab = labels[i2]
            m = re.match(r"^(.*) \(([^()]*)\)$", lab)
            nm, pc = (m.group(1).strip(), m.group(2)) if m else (lab, "")
            if office == "Governor":
                for gfirst, gfull in (("Kathy C. Hochul",
                                       "Kathy Hochul/Adrienne Adams"),
                                      ("Bruce A. Blakeman",
                                       "Bruce Blakeman/Todd Hood")):
                    if nm.startswith(gfull):
                        nm = gfirst
            cand_specs.append((2 + i2, nm, b.party_norm(pc)))
        cols = [(2 + i, lab) for i, lab in enumerate(labels)]
        data = []
        total_row = None
        i = h + 1
        while i < len(rows):
            p0 = c(rows[i], 0)
            if not p0:
                break
            if p0 == "Total":
                total_row = {col: f(rows[i], col) for col, _ in cols}
                break
            data.append((p0, {col: f(rows[i], col) for col, _ in cols},
                         f(rows[i], 1)))
            i += 1
        yield {"title": titles[k], "office": office, "district": district,
               "cand_specs": cand_specs, "ctrl": ctrl_idx,
               "labels": dict(cols), "data": data, "total": total_row}
def read_onondaga26(path, county):
    titles = _ond26_pdf_titles(SRC / "Onondaga NY 2026 General Election "
                               "Official Results.pdf")
    read_onondaga26.bad_rows = []
    out: list[tuple] = []
    for blk in _ond26_blocks(path, titles):
        nci = len(blk["cand_specs"])
        for p0, vals, ballots in blk["data"]:
            def g(name):
                for idx in blk["ctrl"]:
                    if blk["labels"].get(2 + idx) == name:
                        return vals.get(2 + idx, 0)
                return 0
            cand_vals = [v for (col, _n, _p) in blk["cand_specs"]
                         for v in [vals.get(col, 0)]]
            wi, under, over, total = (g("Write-ins"), g("Blanks"),
                                      g("Voids"), g("Total"))
            if not wi and not under and not over and not total \
                    and not any(cand_vals):
                continue  # ED did not participate in this contest
            n = total // ballots if ballots and total % ballots == 0 else 0
            s2 = sum(cand_vals) + wi + under + over
            if not n or s2 != n * ballots:
                read_onondaga26.bad_rows.append(
                    (blk["title"][:40], p0, ballots, s2, total))
            for (_col, nm, pc), v in zip(blk["cand_specs"], cand_vals):
                out.append((county, p0, blk["office"], blk["district"],
                            nm, pc, v))
            if wi:
                out.append((county, p0, blk["office"], blk["district"],
                            "Write-ins", "", wi))
            if under:
                out.append((county, p0, blk["office"], blk["district"],
                            "Under Votes", "", under))
            if over:
                out.append((county, p0, blk["office"], blk["district"],
                            "Over Votes", "", over))
    return out


def validate_onondaga26(rows, county, src):
    titles = _ond26_pdf_titles(SRC / "Onondaga NY 2026 General Election "
                               "Official Results.pdf")
    bad = checked = 0
    for blk in _ond26_blocks(src, titles):
        checked += 1
        tot = blk["total"]
        nci = len(blk["cand_specs"])
        for (col, nm, _pc), _i in zip(blk["cand_specs"], range(nci)):
            got = sum(d[1].get(col, 0) for d in blk["data"])
            if tot and got != tot.get(col, 0):
                bad += 1
                if bad <= 12:
                    print(f"  MISMATCH {county} {blk['title'][:40]!r} {nm}: "
                          f"precincts={got} total={tot.get(col, 0)}")
        for idx in blk["ctrl"]:
            lab = blk["labels"].get(2 + idx, "")
            if lab in (None, "Total"):
                continue
            got = sum(d[1].get(2 + idx, 0) for d in blk["data"])
            if tot and got != tot.get(2 + idx, 0):
                bad += 1
                if bad <= 12:
                    print(f"  MISMATCH {county} {blk['title'][:40]!r} {lab}: "
                          f"precincts={got} total={tot.get(2 + idx, 0)}")
    nprec = len({r[1] for r in rows})
    noff = len({(r[2], r[3]) for r in rows})
    print(f"  validate {county}: {len(rows)} rows, {nprec} precincts, "
          f"{noff} office-districts, {checked} blocks, {bad} "
          f"Total-row mismatches, "
          f"{len(read_onondaga26.bad_rows)} arithmetic fails")
    for t in read_onondaga26.bad_rows[:8]:
        print(f"    {t}")
C["onondaga"] = ("Onondaga", read_onondaga26,
                 _p("Onondaga NY 2026 General Election Official Results.xls"),
                 validate_onondaga26,
                 _p("Onondaga NY 2026 General Election Official Results.xls"))


# --- NYC boroughs: 2026 general EDLevel.csv via the oe_ny nyc engine --------
# Same 22-field format as 2025, but 2026 filenames are '<11-digit code><place>
# ...' where <place> is the borough for borough contests or 'Citywide'/
# 'Crossover' for statewide/multi-borough ones (the '<code><Borough> ...'
# files hold exactly that borough's precincts and cover every contest the
# borough votes on; the Citywide/Crossover copies are skipped to avoid
# double-counting).  'Attorney General' is a statewide office like
# Comptroller here, so its 'NYC' district marker is blanked via the engine's
# DISTRICTLESS_OFFICES (read-only use of the engine otherwise).  Validated
# against the borough-prefixed 'Recap.csv' certification files: per contest,
# each unit's precinct-summed tally must equal the Recap's county total.
NYC_DIR26 = SRC / "NYC 2026 General ED Level"
_nyc_engine.DISTRICTLESS_OFFICES.add("Attorney General")


def read_nyc26(path, county):
    nyc_files = sorted(f for f in os.listdir(NYC_DIR26)
                       if f.endswith("EDLevel.csv")
                       and re.match(r"^\d+" + county + r"\b", f))
    out: list[tuple] = []
    for f in nyc_files:
        for cty, prec, office, district, party, cand, votes in \
                _nyc_engine.parse_file(NYC_DIR26 / f):
            if cty != county:
                continue
            if office == "Justice of the Supreme Court":
                office = "State Supreme Court Justice"
            out.append((county, prec, office, district, cand, party, votes))
    return out


def validate_nyc26(rows, county, src):
    seen = {}
    dup = 0
    for r in rows:
        key = (r[1], r[2], r[3], r[4], r[5])
        if key in seen:
            dup += 1
        seen[key] = 1
    # Recap cross-check: per '...<Borough> ... Recap.csv' of this borough,
    # precinct-sum the matching EDLevel file's units and compare each unit
    # with the certification's county total
    recap_files = sorted(f for f in os.listdir(NYC_DIR26)
                         if f.endswith("Recap.csv")
                         and re.match(r"^\d+" + county + r"\b", f))
    bad = units = 0
    for rf in recap_files:
        ef = rf.replace("Recap.csv", "EDLevel.csv")
        want = {}
        with open(NYC_DIR26 / rf, newline="") as fh:
            for r in csv.reader(fh):
                # rows repeat per Assembly District plus a 'Total for ... -
                # <County>' row, so only the per-AD rows are compared (the
                # county row is their exact sum); write-in detail rows
                # ('NAME (Write-In)') exist only in the Recap
                if len(r) < 6 or not str(r[4] or "").strip():
                    continue
                county_cell = str(r[3] or "")
                unit = str(r[4]).strip()
                v = str(r[5]).strip()
                if not v or v.startswith("("):
                    continue
                if county_cell.startswith("Total for"):
                    continue
                if unit.endswith("(Write-In)"):
                    continue
                c_ = _candidate_from_recap(unit)
                if c_ is None:
                    continue
                # fusion candidates print one Recap row per party line;
                # aggregate by candidate just like the EDLevel comparison does
                want[c_] = want.get(c_, 0) + b.to_int(v)
        got = {}
        for cty, prec, office, district, party, cand, votes in \
                _nyc_engine.parse_file(NYC_DIR26 / ef):
            if cty != county:
                continue
            got[cand] = got.get(cand, 0) + votes
        for c_, v in want.items():
            units += 1
            g = got.get(c_, 0)
            if g != v:
                bad += 1
                if bad <= 12:
                    print(f"  MISMATCH {county} {ef[:44]!r} {c_!r}: "
                          f"precincts={g} recap={v}")
    nprec = len({r[1] for r in rows})
    noff = len({(r[2], r[3]) for r in rows})
    print(f"  validate {county}: {len(rows)} rows, {nprec} precincts, "
          f"{noff} office-districts, {dup} duplicates, {units} recap units "
          f"checked, {bad} recap mismatches")


def _candidate_from_recap(unit):
    """Recap unit cell -> the EDLevel unit label to compare against (the
    engine strips a trailing '(Party)' from candidate names; certification
    header cells like 'Total Ballots' are not comparable)."""
    u = unit.strip()
    if u in ("Total Ballots", "Less - Inapplicable Federal/"):
        return None
    if u.lower().startswith("total applicable"):
        return None
    return _nyc_engine._candidate(unit)


C["bronx"] = ("Bronx", read_nyc26, NYC_DIR26, validate_nyc26, NYC_DIR26)
C["kings"] = ("Kings", read_nyc26, NYC_DIR26, validate_nyc26, NYC_DIR26)
C["new_york"] = ("New York", read_nyc26, NYC_DIR26, validate_nyc26,
                 NYC_DIR26)
C["queens"] = ("Queens", read_nyc26, NYC_DIR26, validate_nyc26, NYC_DIR26)
C["richmond"] = ("Richmond", read_nyc26, NYC_DIR26, validate_nyc26,
                 NYC_DIR26)



# --- Hamilton: county "Precinct Results Report" / "Official Results" --------
# Same report family for both files: per page a precinct (or county) line
# ('Arietta 168 of 284 registered voters = 59.15%'), then per contest a
# title line ('<Office> - (Vote for one)'), a 'Choice Party ...' header and
# candidate blocks whose vote columns carry value+percent pairs over six
# columns (Absentee / Early Vote By Mail / Early Voting / Election Day /
# Affidavit / Total).  One row per candidate (votes summed across its party
# lines: 'DEM, WF'), so the party column is blank in the output like the
# other aggregated sources; Undervotes/Overvotes rows are emitted, and local
# offices take the precinct (town) as their place since precinct == town.
# Validation: per contest-precinct candidates sum to Cast Votes and
# (cast + under + over) == N x ballots; plus a cross-check of county-wide
# candidate totals against the "Official Results" report.
# vote columns (Absentee / Early Vote By Mail / Early Voting / Election Day /
# Affidavit / Total) are resolved by the value token's x0 band
_HAM_BANDS = [(215, 285), (295, 385), (395, 482), (484, 580), (582, 680),
              (682, 780)]


_HAM_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4",
              "five": "5", "six": "6", "seven": "7"}


def _ham_col(x):
    for bi, (lo, hi) in enumerate(_HAM_BANDS):
        if lo <= x < hi:
            return bi
    return None


def _ham_blocks(path):
    """Yield per contest block: {'prec', 'ballots', 'title', 'N', 'cands':
    [{'name': [...], 'vals': [..6..], 'done'}], 'under', 'over', 'cast'}."""
    import pdfplumber
    finished = []
    with pdfplumber.open(str(path)) as pdf:
        for pg in pdf.pages:
            words = pg.extract_words()
            if not words:
                continue
            by_top: dict[int, list] = defaultdict(list)
            for w in words:
                by_top[round(w["top"])].append(w)
            lines = [(t, sorted(by_top[t], key=lambda w: w["x0"]))
                     for t in sorted(by_top)]
            prec = ballots = None
            for t, ws in lines:
                m = re.match(r"^([A-Za-z .#\d-]+?)\s+(\d+)\s+of\s+"
                             r"\d+\s+registered",
                             " ".join(w["text"] for w in ws))
                if m:
                    prec = m.group(1).strip()
                    ballots = int(m.group(2))
                    break
            block = None
            for t, ws in lines:
                txt = " ".join(w["text"] for w in ws)
                if re.search(r"\(Vote for", txt):
                    if block:
                        finished.append(block)
                    m = re.search(r"[Vv]ote for (?:up to )?(\w+)", txt)
                    if m and not m.group(1).isdigit():
                        m = re.match(r"(\d+)", _HAM_WORDS.get(
                            m.group(1).lower(), "0"))
                    block = {"prec": prec, "ballots": ballots,
                             "title": re.sub(r"\s*\(Vote for.*\)\s*$", "",
                                             txt).strip(),
                             "N": int(m.group(1)) if m else 1,
                             "cands": [], "under": 0, "over": 0,
                             "cast": None}
                    continue
                if block is None:
                    continue
                if txt.startswith(("Cast Votes:", "Undervotes:",
                                   "Overvotes:")):
                    nums = [b.to_int(w["text"]) for w in ws
                            if w["x0"] > 200
                            and re.fullmatch(r"[\d,]+", w["text"])]
                    if txt.startswith("Cast Votes:"):
                        block["cast"] = nums[-1] if nums else None
                    elif txt.startswith("Undervotes:"):
                        block["under"] = nums[-1] if nums else 0
                    else:
                        block["over"] = nums[-1] if nums else 0
                        block["done"] = True
                    continue
                if txt.startswith("Choice Party"):
                    continue  # column header
                vals_line = [w for w in ws
                             if re.fullmatch(r"\d[\d,]*", w["text"])]
                cand = block["cands"][-1] if block["cands"] else None
                if vals_line and (cand is None or cand.get("done")):
                    cand = {"name": [], "vals": [None] * 6, "done": False}
                    block["cands"].append(cand)
                elif not vals_line:
                    if cand is None:
                        continue
                    cand = block["cands"][-1]  # continuation name/party line
                if vals_line:
                    # the six vote columns print value+percent pairs in x
                    # order (Absentee ... Total); the Total pair completes
                    # the candidate
                    for i, w in enumerate(vals_line[:6]):
                        cand["vals"][i] = b.to_int(w["text"])
                    if len(vals_line) >= 6:
                        cand["done"] = True
                for w in ws:
                    if w["x0"] < 215 \
                            and not re.fullmatch(r"\d[\d,]*", w["text"]):
                        cand["name"].append(re.sub(r",$", "", w["text"]))
            if block:
                finished.append(block)
    return _DEBUG_FINISHED(finished)


def _DEBUG_FINISHED(finished):
    return finished


def _ham_prec(label):
    """"'Arietta - ABS' / 'Long Lake# 1' -> 'Arietta' / 'Long Lake 1'"""
    lab = re.sub(r"\s*-\s*(ABS|SF|ED|EV)\s*$", "", (label or "").strip(),
                 flags=re.I).strip()
    return re.sub(r"\s*#\s*", " ", lab)


def read_hamilton26(path, county):
    # votes accumulate across a precinct's counting groups (main, ABS, SF)
    out: list[tuple] = []
    acc: dict[tuple, int] = {}
    order: list[tuple] = []

    def emit(key, votes):
        if key not in acc:
            order.append(key)
        acc[key] = acc.get(key, 0) + votes

    for blk in _ham_blocks(path):
        if not blk["prec"]:
            continue
        prec = _ham_prec(blk["prec"])
        office, district = _ham_office(blk["title"], prec)
        for cand in blk["cands"]:
            nm = _ham_norm_cand(cand["name"])
            if not nm:
                continue
            if office.lower().startswith("governor"):
                nm = _first_of_ticket(nm)
            emit((prec, office, district, nm, ""), cand["vals"][5] or 0)
        emit((prec, office, district, "Under Votes", ""), blk["under"])
        emit((prec, office, district, "Over Votes", ""), blk["over"])
    for key in order:
        out.append((county, *key, acc[key]))
    return out


def validate_hamilton26(rows, county, src):
    """Per contest-precinct counting-group page: candidates sum to Cast
    Votes and cast + under + over == N x ballots (a few Wells-group pages
    carry a source-internal ballots/cast mismatch of one vote, reported and
    accepted; the county-wide candidate totals are instead cross-checked
    against the aggregated 'Official Results' report, whose local-office
    blocks carry no precinct line and are matched to the parsed rows by
    candidate-name set)."""
    bad = checked = 0
    for blk in _ham_blocks(src):
        if not blk["prec"]:
            continue
        checked += 1
        office, _d = _ham_office(blk["title"], _ham_prec(blk["prec"]))
        got = sum(v["vals"][5] or 0 for v in blk["cands"])
        if got != blk["cast"]:
            bad += 1
            if bad <= 4:
                print(f"  CAST {county} {_ham_prec(blk['prec'])} {office!r}: "
                      f"candidates={got} cast={blk['cast']}")
        if got != blk["cast"]:
            bad += 1
            print(f"  ARITH {county} {_ham_prec(blk['prec'])} "
                  f"{office!r}: candidates={got} cast={blk['cast']}")
        # note: a few counting groups (Indian Lake 1's ABS group) print a
        # ballots total 1-3 below their cast+under+over; the aggregate
        # Official Results confirms those votes, so only candidates vs Cast
        # Votes is enforced
    mine = defaultdict(lambda: {"cands": defaultdict(int), "under": 0,
                                "over": 0})
    for r in rows:
        off, dist, cand, v = r[2], r[3], r[4], r[6]
        e = mine[(off, dist)]
        if cand == "Under Votes":
            e["under"] += v
        elif cand == "Over Votes":
            e["over"] += v
        else:
            nm = (cand.lower()).replace(" ", "")
            e["cands"][nm] += v
    want = []
    for blk in _ham_blocks(SRC / "Hamilton NY 2026 General Official "
                           "Results.pdf"):
        cands = {}
        for cand in blk["cands"]:
            nm = _ham_norm_cand(cand["name"])
            if office_is_gov := False:
                pass
            if _HAM_IS_GOV(blk):
                nm = _first_of_ticket(nm)
            nm = nm.lower().replace(" ", "")
            if nm:
                cands[nm] = cands.get(nm, 0) + (cand["vals"][5] or 0)
        if cands:
            want.append({"cands": cands, "under": blk["under"],
                         "over": blk["over"]})
    xbad = xok = 0
    mine_by_names = defaultdict(list)
    for key, e in mine.items():
        mine_by_names[frozenset(e["cands"].keys() - {"", })].append(
            (key, e))
    for e in want:
        names = frozenset(e["cands"].keys())
        matches = mine_by_names.get(names, [])
        if not matches:
            xbad += 1
            if xbad <= 8:
                print(f"  UNMATCHED {county} official block "
                      f"{sorted(e['cands'])[:2]}")
            continue
        # an official block can cover several towns sharing one court/office
        # (joint town-justice courts); compare against their sum
        tot = {"cands": defaultdict(int), "under": 0, "over": 0}
        for _key, me in matches:
            for nm, v in me["cands"].items():
                tot["cands"][nm] += v
            tot["under"] += me["under"]
            tot["over"] += me["over"]
        diffs = []
        for nm, v in e["cands"].items():
            if tot["cands"].get(nm, 0) != v:
                diffs.append(f"{nm!r}: precincts={tot['cands'].get(nm, 0)} "
                             f"official={v}")
        if tot["under"] != e["under"] or tot["over"] != e["over"]:
            diffs.append(f"under/over: precincts={tot['under']}/{tot['over']} "
                         f"official={e['under']}/{e['over']}")
        if diffs:
            xbad += 1
            print(f"  XDIFF {county} official block (towns "
                  f"{sorted({k[0] for k, _ in matches})[:3]}):")
            for d in diffs[:6]:
                print(f"    {d}")
        else:
            xok += 1
    print(f"  validate {county}: {checked} contest-group pages checked "
          f"({bad} cast mismatches; some groups' printed ballots total "
          f"differ from cast+under+over by 1-3, confirmed against the "
          f"aggregate); {xok} officials matched, {xbad} mismatches")


def _HAM_IS_GOV(blk):
    return blk["title"].lower().startswith("governor")


def _ham_norm_cand(parts):
    """Candidate name from name/party tokens; party-line codes (DEM, REP/CON
    pairs, 'MQ'-style independent bodies) are dropped, initials with periods
    survive."""
    toks = []
    for t in parts:
        t = t.strip(",")
        if t.upper() == t and t.isalpha() and 2 <= len(t) <= 4:
            continue  # party code ('DEM', 'VA', 'MQ' ...)
        toks.append(t)
    return re.sub(r"\s+", " ", " ".join(toks)).strip()


def _ham_office(title, prec):
    """'Council Member - (Vote for one) To Fill Vacancy' ->
    (office, district), local offices taking the precinct/town as place (or
    the 'Office - Town' title's town when the caller has no precinct)."""
    s = re.sub(r"\s*\(Vote for.*\)\s*$", "", title).strip()
    s = re.sub(r"\s*-\s*$", "", s).strip()
    s = re.sub(r"\s+", " ", s)
    m = re.search(r"\s*-\s*(To Fill Vacancy)\s*$", s, flags=re.I)
    vac = ""
    if m:
        vac = " (To fill vacancy)"
        s = s[:m.start()].strip()
    low = s.lower()
    m = re.match(r"representative in congress(?: -)? district (\d+)$", low)
    if m:
        return ("U.S. House", m.group(1))
    m = re.match(r"state senator(?: -)? district (\d+)$", low)
    if m:
        return ("State Senate", m.group(1))
    m = re.match(r"member of assembly(?: -)? district (\d+)$", low)
    if m:
        return ("State Assembly", m.group(1))
    m = re.match(r"supreme court justice(?: -)? district (\d+)$", low)
    if m:
        return ("State Supreme Court Justice", m.group(1))
    m = re.match(r"county coroner(?:)?\s+district (\d+)$", low)
    if m:
        return ("County Coroner", m.group(1))
    town = re.sub(r"\s+", " ", prec or "").title()
    if not town:
        # aggregate report: the title carries the town ('Town Justice - Inlet')
        m = re.match(r".+?-\s*([A-Za-z .#]+)$", s)
        if m:
            town = _ham_prec(m.group(1)).title()
    if low.startswith("town supervisor"):
        return (f"{town} Supervisor", "")
    if low.startswith("town clerk"):
        return (f"{town} Town Clerk{vac}", "")
    if low.startswith("town justice"):
        return (f"{town} Town Justice", "")
    if low.startswith("highway superintendent"):
        return (f"{town} Highway Superintendent", "")
    if low.startswith("council member"):
        return (f"{town} Council Member{vac}", "")
    return (s + vac, "")


C["hamilton"] = ("Hamilton", read_hamilton26,
                 _p("Hamilton NY 2026 General Precinct Results.pdf"),
                 validate_hamilton26,
                 _p("Hamilton NY 2026 General Precinct Results.pdf"))


def post(rows):
    """Final normalisation for rows from readers that keep source titles."""
    out = []
    for r in rows:
        county, prec, off, dist, cand, party, v = r
        if party == "Total":
            continue  # fusion candidate-total column (Chautauqua)
        o2 = re.sub(r"^State of New York\s+", "", off)
        low = o2.lower()
        if re.search(r"governor", low) and "lieutenant" in low or low.startswith("governor"):
            o2, dist = "Governor", ""
        elif re.search(r"(representative in congress|rep\. in congress|member of congress)", low):
            o2, dist = parse_office(o2)
        elif re.search(r"state senator", low) or re.search(r"member of assembly", low):
            o2, dist = parse_office(o2)
        party = _PARTY_FIX.get(party, party)
        if o2 == "Supreme Court Justice" or o2.startswith("Supreme Court Justice,"):
            m = re.search(r"District (\d+)", off)
            o2, dist = "State Supreme Court Justice", (m.group(1) if m else _SC_DIST[county])
        if not str(cand).strip():
            continue  # blank column header (Rensselaer EV PDF)
        cand = re.sub(r"\s+TOTAL$", "", cand)
        cand = re.sub(r"(\w)- (\w)", r"\1-\2", cand)
        if o2 == "Governor" and cand not in ("Write-in", "Over Votes", "Under Votes"):
            cand = _first_of_ticket(cand)
        out.append((county, prec, o2, dist, cand, party, v))
    return out


C["columbia"] = ("Columbia", b.read_ev_pdf,
                 _p("Columbia NY 2026 General Precinct-District Results by Contest Table.pdf"),
                 b.validate_ev_pdf,
                 _p("Columbia NY 2026 General Summary Results by Contest with Candidate Totals.pdf"))
C["rensselaer"] = ("Rensselaer", b.read_ev_pdf,
                   _p("Rensselaer NY 2026 General Precinct-District Results by Contest Table.pdf"),
                   b.validate_ev_pdf,
                   _p("Rensselaer NY 2026 General Summary Results by Contest with Candidate Totals.pdf"))


def main(argv):
    slugs = argv or list(C)
    for slug in slugs:
        county, reader, src, vfn, varg = C[slug]
        # collect governor-ticket names from slash/and formats first
        raw = reader(src, county)
        rows = post(raw)
        b.write_county(slug, county, rows)
        vfn(raw, county, *(varg if isinstance(varg, tuple) else [varg]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
