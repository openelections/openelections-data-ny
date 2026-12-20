"""Cattaraugus County -- 2014 state primary (Sept 9), Dem Gov/LtGov by-ED PDF.

``official-results-2014-primary.pdf`` (the county's portrait-rotation SOVC
style, but ruled and text-layer): [ED, TOTAL PERSONS VOTING, ballot-style
columns under rotated candidate headers, WRITE-INS, BLANKS] — the same
layout as the 2018 federal PDF.  The delegates / Salamanca Mayor / County
Committee pages are county/local and dropped (pages 2-5).  Anchors = the
TOTAL rows, matching the certified statewide governor.csv (381/1040/203,
1127/470; write-ins 0)."""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_ANCHORS = {
    ("Governor", "", "DEM"): 1624,     # Teachout 381 + Cuomo 1040 + Credico 203
    ("Lieutenant Governor", "", "DEM"): 1597,  # Hochul 1127 + Wu 470
}

_TABLES = [
    {
        "page": 0,
        "office": "Governor (Dem)",
        "party": "DEM",
        "cands": ["Zephyr R. Teachout", "Andrew M. Cuomo", "Randy A. Credico"],
        "cols": {"precinct": 0, "total": 1, "cands": (3, 6), "wi": 6,
                 "under": 7},
    },
    {
        "page": 1,
        "office": "Lieutenant Governor (Dem)",
        "party": "DEM",
        "cands": ["Kathy C. Hochul", "Timothy Wu"],
        "cols": {"precinct": 0, "total": 1, "cands": (3, 5), "wi": 5,
                 "under": 6},
    },
]

CONFIG = CountyConfig(
    county="Cattaraugus",
    slug="cattaraugus",
    engine="primary",
    date="20140909",
    election="primary",
    source=_SRC / "Cattaraugus NY official-results-2014-primary.pdf",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    writeins="named",
    engine_opts={
        "reader": "pdf_sovc",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "sovc_pdf_tables": _TABLES,
        "office_map": {"Governor (Dem)": ("Governor", ""),
                       "Lieutenant Governor (Dem)": ("Lieutenant Governor", "")},
    },
)
