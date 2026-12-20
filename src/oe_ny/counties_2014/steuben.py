"""Steuben County -- 2014 state primary (Sept 9), Dem Gov/LtGov per-ED PDF.

``2014_primary_election_official_results.pdf``: ruled tables — Governor
spans pages 1-2 ([ED, 3 candidates, Write-in, Void, Blank, Total]; Total =
cands + wi + void + blank), Lieutenant Governor spans pages 3-4.  The City
Judge / Town Justice blocks (page 5) are local and dropped.  Anchors = the
Total rows (419+565+74 = 1058, 605+396 = 1001; write-ins 3/4); the Governor
section's ED table omits 'Erwin 2, 6, 7 & 8' though its Total includes it,
so that row is reconstructed in the spec (see the spec comment)."""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_ANCHORS = {
    ("Governor", "", "DEM"): 1058,        # Teachout 419 + Cuomo 565 + Credico 74
    ("Lieutenant Governor", "", "DEM"): 1001,  # Hochul 605 + Wu 396
    ("Governor", "", "_WI"): 3,
    ("Lieutenant Governor", "", "_WI"): 4,
}

_TABLES = [
    {
        "pages": [0, 1],
        "office": "Governor (Dem)",
        "party": "DEM",
        "cands": ["Zephyr R. Teachout", "Andrew M. Cuomo", "Randy A. Credico"],
        "cols": {"precinct": 0, "cands": (1, 4), "wi": 4, "over": 5,
                 "under": 6, "total": 7},
        # The printed Governor rows sum to 1019 but the source's own Total
        # row is 419+565+74+3+5+8 = 1074: the 'Erwin 2, 6, 7 & 8 39' ED is
        # omitted from both Governor pages while included in the Total.
        # Reconstructed by column arithmetic (each value forced by
        # Total-minus-printed-rows) and corroborated by the Lt. Governor
        # section, whose same-ED row is present with an identical 39 ballot
        # total.  (Also fixes the certified anchors: Teachout 419 includes
        # the missing ED's 17.)
        "fill": [{"prec": "Erwin 2, 6, 7 & 8", "cands": [17, 21, 1],
                  "total": 39}],
    },
    {
        "pages": [2, 3],
        "office": "Lieutenant Governor (Dem)",
        "party": "DEM",
        "cands": ["Kathy C. Hochul", "Timothy Wu"],
        "cols": {"precinct": 0, "cands": (1, 3), "wi": 3, "over": 4,
                 "under": 5, "total": 6},
    },
]

CONFIG = CountyConfig(
    county="Steuben",
    slug="steuben",
    engine="primary",
    date="20140909",
    election="primary",
    source=_SRC / "Steuben NY 2014_primary_election_official_results.pdf",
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
