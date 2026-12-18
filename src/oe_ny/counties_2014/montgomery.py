"""Montgomery County -- 2014 state primary (Sept 9), 2014OfficialPrimary.pdf.

The PDF's text layer is unusable for geometry (adjacent single-digit cells
merge into one word and its reported coordinates disagree with the rendered
layout), so this config carries a page-image transcription (the OCR-by-
Claude convention), verified by its own column sums AND the certified
statewide line: Governor 401+364+47 = 812 (governor.csv: 401/364/47); Lt.
Governor 394+367; State Senate 46th DEM 3/2/1 (a write-in-only contest:
the source's 'Write - In Total' column is emitted as Write-in rows).  The
4th Governor column ('Write-In Total') is the write-in votes; the last
column holds the individual named write-in candidate (Louis A. Dybas, Sr.
/ Jed Conboy).  Party suffixes come from the source's column headers.
"""
import re
from pathlib import Path

from ..model import CountyConfig, ParseResult, Row
from ..common import norm  # noqa: F401  (keep import style consistent)

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

# precinct: (Teachout, Cuomo, Credico, Write-in, Dybas)
_GOV_ROWS = [
    ("City of Amsterdam Ward 1 1", (9, 20, 1, None, None)),
    ("City of Amsterdam Ward 1 2", (5, 5, 1, None, None)),
    ("City of Amsterdam Ward 1 3", (13, 5, 1, 1, 1)),
    ("City of Amsterdam Ward 1 4", (9, 12, 0, None, None)),
    ("City of Amsterdam Ward 2 1", (0, 1, 0, None, None)),
    ("City of Amsterdam Ward 2 2", (1, 7, 1, None, None)),
    ("City of Amsterdam Ward 2 3", (2, 2, 0, None, None)),
    ("City of Amsterdam Ward 2 4", (23, 25, 1, None, None)),
    ("City of Amsterdam Ward 3 1", (16, 19, 2, None, None)),
    ("City of Amsterdam Ward 3 2", (4, 3, 1, None, None)),
    ("City of Amsterdam Ward 3 3", (16, 11, 0, None, None)),
    ("City of Amsterdam Ward 4 1", (7, 11, 1, None, None)),
    ("City of Amsterdam Ward 4 2", (12, 33, 1, None, None)),
    ("City of Amsterdam Ward 5 1", (0, 6, 0, None, None)),
    ("City of Amsterdam Ward 5 2", (3, 3, 0, None, None)),
    ("City of Amsterdam Ward 5 3", (2, 8, 0, None, None)),
    ("City of Amsterdam Ward 5 4", (10, 14, 2, None, None)),
    ("Amsterdam 1", (15, 7, 1, None, None)),
    ("Amsterdam 2", (21, 13, 2, None, None)),
    ("Amsterdam 3", (10, 5, 2, None, None)),
    ("Amsterdam 4", (16, 22, 2, None, None)),
    ("Canajoharie 1", (16, 12, 4, None, None)),
    ("Canajoharie 2", (3, 5, 0, None, None)),
    ("Canajoharie 3", (6, 3, 0, None, None)),
    ("Charleston 1", (21, 6, 2, None, None)),
    ("Florida 1", (18, 7, 0, None, None)),
    ("Florida 2", (8, 4, 2, None, None)),
    ("Florida 3", (6, 4, 0, None, None)),
    ("Glen 1", (9, 3, 2, None, None)),
    ("Glen 2", (13, 7, 2, None, None)),
    ("Minden 1", (4, 8, 1, None, None)),
    ("Minden 2", (10, 16, 3, None, None)),
    ("Mohawk 1", (11, 12, 0, None, None)),
    ("Mohawk 2", (13, 6, 1, None, None)),
    ("Mohawk 3", (6, 6, 1, None, None)),
    ("Palatine 1", (13, 4, 1, None, None)),
    ("Palatine 2", (7, 6, 0, None, None)),
    ("Palatine 3", (3, 3, 1, None, None)),
    ("Palatine 4", (0, 0, 0, None, None)),
    ("Root 1", (17, 3, 3, None, None)),
    ("St Johnsville 1", (11, 5, 1, None, None)),
    ("St Johnsville 2", (12, 12, 4, None, None)),
]

# precinct: (Hochul, Wu, Write-in, Conboy)
_LT_ROWS = [
    ("City of Amsterdam Ward 1 1", (13, 13, None, None)),
    ("City of Amsterdam Ward 1 2", (7, 5, None, None)),
    ("City of Amsterdam Ward 1 3", (10, 8, None, None)),
    ("City of Amsterdam Ward 1 4", (12, 7, None, None)),
    ("City of Amsterdam Ward 2 1", (0, 1, None, None)),
    ("City of Amsterdam Ward 2 2", (5, 3, None, None)),
    ("City of Amsterdam Ward 2 3", (1, 2, None, None)),
    ("City of Amsterdam Ward 2 4", (23, 22, None, None)),
    ("City of Amsterdam Ward 3 1", (19, 16, None, None)),
    ("City of Amsterdam Ward 3 2", (5, 3, None, None)),
    ("City of Amsterdam Ward 3 3", (16, 9, None, None)),
    ("City of Amsterdam Ward 4 1", (9, 8, None, None)),
    ("City of Amsterdam Ward 4 2", (31, 15, None, None)),
    ("City of Amsterdam Ward 5 1", (3, 1, None, None)),
    ("City of Amsterdam Ward 5 2", (4, 2, None, None)),
    ("City of Amsterdam Ward 5 3", (8, 0, None, None)),
    ("City of Amsterdam Ward 5 4", (9, 10, None, None)),
    ("Amsterdam 1", (10, 12, None, None)),
    ("Amsterdam 2", (14, 19, None, None)),
    ("Amsterdam 3", (9, 8, None, None)),
    ("Amsterdam 4", (19, 16, None, None)),
    ("Canajoharie 1", (15, 17, None, None)),
    ("Canajoharie 2", (4, 4, None, None)),
    ("Canajoharie 3", (4, 5, None, None)),
    ("Charleston 1", (10, 18, None, None)),
    ("Florida 1", (9, 14, None, None)),
    ("Florida 2", (7, 7, None, None)),
    ("Florida 3", (8, 2, None, None)),
    ("Glen 1", (4, 8, None, None)),
    ("Glen 2", (5, 16, None, None)),
    ("Minden 1", (9, 3, None, None)),
    ("Minden 2", (16, 10, None, None)),
    ("Mohawk 1", (13, 9, None, None)),
    ("Mohawk 2", (10, 10, None, None)),
    ("Mohawk 3", (7, 7, None, None)),
    ("Palatine 1", (6, 12, None, None)),
    ("Palatine 2", (6, 7, None, None)),
    ("Palatine 3", (6, 1, None, None)),
    ("Palatine 4", (0, 0, None, None)),
    ("Root 1", (8, 14, None, None)),
    ("St Johnsville 1", (6, 11, None, None)),
    ("St Johnsville 2", (14, 12, 1, 1)),
]

# precinct: (Write-In Total, Tkaczyk, Teachout) -- write-in-only contest;
# rows with all-zero cells omitted from the table
_SEN_ROWS = [
    ("City of Amsterdam Ward 3 3", (1, 1, 0)),
    ("Glen 2", (1, 1, 0)),
    ("Palatine 2", (1, 0, 1)),
]


def parse(cfg):
    """Rows straight from the transcription; column sums are the report's
    own TOTAL row and are cross-checked in the anchors."""
    from collections import defaultdict
    rows: list[Row] = []
    wisum = defaultdict(int)
    psum = defaultdict(int)
    name_seen = defaultdict(set)
    for precinct, (t, c, cr, wi, dy) in _GOV_ROWS:
        for name, party, v in (("Zephyr R. Teachout", "DEM", t),
                               ("Andrew M. Cuomo", "DEM", c),
                               ("Randy A. Credico", "DEM", cr)):
            if v:
                rows.append((precinct, "Governor", "", party, name, v))
                psum[("Governor", "", party)] += v
                name_seen[("Governor", "", party)].add(name)
        if dy:
            rows.append((precinct, "Governor", "", "DEM",
                         "Louis A. Dybas Sr.", dy))
            psum[("Governor", "", "DEM")] += dy
            name_seen[("Governor", "", "DEM")].add("Louis A. Dybas Sr.")
    for precinct, (h, wu, wi, con) in _LT_ROWS:
        for name, party, v in (("Kathy C. Hochul", "DEM", h),
                               ("Timothy Wu", "DEM", wu)):
            if v:
                rows.append((precinct, "Lieutenant Governor", "", party,
                             name, v))
                psum[("Lieutenant Governor", "", party)] += v
                name_seen[("Lieutenant Governor", "", party)].add(name)
        if con:
            rows.append((precinct, "Lieutenant Governor", "", "DEM",
                         "Jed Conboy", con))
            psum[("Lieutenant Governor", "", "DEM")] += con
            name_seen[("Lieutenant Governor", "", "DEM")].add("Jed Conboy")
    for precinct, (wi, tka, tea) in _SEN_ROWS:
        for name, party, v in (("Cecilia Tkaczyk", "DEM", tka),
                               ("Zephyr R. Teachout", "DEM", tea)):
            if v:
                rows.append((precinct, "State Senate", "46", party, name, v))
                psum[("State Senate", "46", party)] += v
                name_seen[("State Senate", "46", party)].add(name)
        wisum[("State Senate", "46")] += wi
        rows.append((precinct, "State Senate", "46", "DEM", "Write-in", wi))
    prec_order = list(dict.fromkeys(r[0] for r in rows))
    res = ParseResult(rows=rows, prec_order=prec_order)
    res.psum = psum
    res.wisum = wisum
    res.name_seen = name_seen
    return res


_ANCHORS = {
    # certified (governor.csv) + the report's own TOTAL row
    ("Governor", "", "DEM"): 813,      # 401 + 364 + 47 + Dybas 1
    ("Lieutenant Governor", "", "DEM"): 762,  # 394 + 367 + Conboy 1
    ("State Senate", "46", "_WI"): 3,
    ("State Senate", "46", "DEM"): 3,  # Tkaczyk 2 + Teachout 1
}

CONFIG = CountyConfig(
    county="Montgomery",
    slug="montgomery",
    engine="primary",
    date="20140909",
    election="primary",
    source=_SRC / "Montgomery NY 2014OfficialPrimary.pdf",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    parse=parse,
    writeins="named",
    engine_opts={},
)
