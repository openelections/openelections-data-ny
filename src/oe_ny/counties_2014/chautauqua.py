"""Chautauqua County -- 2014 state primary (Sept 9), certification XLSX.

``Chautauqua NY 2014 Primary Certification.xlsx`` ('PE14 RESULTS' sheet):
blocks stacked vertically -- a title row (office + candidates), a 'DEMOCRATIC'
party row, a 'Vote for ONE' code row, precinct rows (cols: precinct | Total
Votes | candidates | Scatterings | Blank/Void) and a 'TOTAL VOTES' county
row.  Only the state offices are kept (Governor/Lieutenant Governor DEM);
Family Court Judge and County Legislator blocks are local and excluded by not
listing specs for them.

The combined Blank/Void column is emitted as Under Votes (primary voids are
negligible; the column cannot be split).  Anchors = the TOTAL VOTES rows,
cross-checked against 20140909__ny__primary__governor.csv (663/1757/208 and
1943/651).
"""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_ANCHORS = {
    ("Governor", "", "DEM"): 2628,      # Teachout 663 + Cuomo 1757 + Credico 208
    ("Lieutenant Governor", "", "DEM"): 2594,  # Hochul 1943 + Wu 651
    ("Governor", "", "_WI"): 6,
    ("Lieutenant Governor", "", "_WI"): 5,
}

_BLOCKS = [
    {
        "sheet": "PE14 RESULTS",
        "title": "GOVERNOR",
        "end": ("TOTAL VOTES",),
        "office": "Governor (Dem)",
        "party": "DEM",
        "cands": ["Zephyr R. Teachout", "Andrew M. Cuomo", "Randy A. Credico"],
        "cols": {"precinct": 0, "cands": (2, 5), "total": 1, "wi": 5,
                 "lump": 6},
    },
    {
        "sheet": "PE14 RESULTS",
        "title": "LIEUTENANT GOVERNOR",
        "end": ("TOTAL VOTES",),
        "office": "Lieutenant Governor (Dem)",
        "party": "DEM",
        "cands": ["Kathy C. Hochul", "Timothy Wu"],
        "cols": {"precinct": 0, "cands": (2, 4), "total": 1, "wi": 4,
                 "lump": 5},
    },
]

CONFIG = CountyConfig(
    county="Chautauqua",
    slug="chautauqua",
    engine="primary",
    date="20140909",
    election="primary",
    source=_SRC / "Chautauqua NY 2014 Primary Certification.xlsx",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    sort_output=True,
    writeins="named",
    engine_opts={
        "reader": "cert_blocks",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "cert_blocks": _BLOCKS,
        "office_map": {"Governor (Dem)": ("Governor", ""),
                       "Lieutenant Governor (Dem)": ("Lieutenant Governor", "")},
    },
)
