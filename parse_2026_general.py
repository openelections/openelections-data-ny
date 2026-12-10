"""Parse NY 2026 general election (Nov 3, 2026) precinct results into
``2026/counties/20261103__ny__general__{slug}__precinct.csv``.

Sources: ``~/code/openelections-sources-ny/2026/general/``.  Reuses the format
readers in ``parse_2025_general`` (same vendors / layouts) by rebinding its
module globals (SRC/OUTDIR/DATE) and patching office/candidate normalisation
for even-year offices (Governor, Attorney General, Comptroller, ...).

Run:  PYTHONPATH=src uv run python parse_2026_general.py [slug ...]
"""
from __future__ import annotations

import os
import re
import sys
from collections import defaultdict
from pathlib import Path

import parse_2025_general as b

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


_PARTY_FIX = {"W-In": "", "W-IN": "", "VAP": "Vote Affordable", "VAF": "Vote Affordable",
              "VTA": "Vote Affordable", "VOT": "Vote Affordable",
              "Famili": "WOR", "Afford": "Vote Affordable"}
_SC_DIST = {"Oneida": "5", "Rensselaer": "3", "Rockland": "9",
            "Westchester": "9", "Putnam": "9", "Columbia": "3"}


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
