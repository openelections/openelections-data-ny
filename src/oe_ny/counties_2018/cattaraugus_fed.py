"""Cattaraugus County -- 2018 federal primary (June 26), CD-23 by-ED SOVC PDF.

``official results by ED.pdf`` (the county's portrait-rotation web style,
but text-layer): page 1 = the DEM CD-23 primary with a leading
'TOTAL PERSONS VOTING' column (= candidates + write-ins + voids + blanks),
five candidates (rotated two-line headers 'Tracy MITRANO 1A' etc. -- ballot
styles 1A..5A are the source's column codes, not EDs), then WRITE-INS /
VOIDS / BLANKS; the trailing 'deeR/moT' (180-rotated 'Vote for') column is
junk.  Page 2 is the WEP line, all zeros county-wide (certified CSV agrees:
0), and is dropped.  Anchors: TOTAL row candidates Mitrano 263 + Golden 150
+ Della Pia 268 + Sundquist 274 + Andrei 355 = 1310, write-ins 1.
"""
from pathlib import Path

from ..model import CountyConfig

KEY_SUFFIX = "@20180626"

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2018")

_CANDS = ["Tracy Mitrano", "Ian Golden", "Max Della Pia",
          "Edward A. Sundquist", "Linda Andrei"]

_ANCHORS = {
    ("U.S. House", "23", "DEM"): 1310,
    ("U.S. House", "23", "_WI"): 1,
}

_TABLES = [
    {
        "page": 0,
        "office": "U.S. House 23",
        "party": "DEM",
        "cands": _CANDS,
        "cols": {"precinct": 0, "total": 1, "cands": (3, 8), "wi": 8,
                 "over": 9, "under": 10},
    },
]

CONFIG = CountyConfig(
    county="Cattaraugus",
    slug="cattaraugus",
    engine="primary",
    date="20180626",
    election="primary",
    source=_SRC / "Cattaraugus NY 2018 Federal Primary official results by ED.pdf",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    writeins="named",
    engine_opts={
        "reader": "pdf_sovc",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "sovc_pdf_tables": _TABLES,
        "office_map": {"U.S. House 23": ("U.S. House", "23")},
        "total_label": "total votes cast",
        "total_includes_under": True,
        "total_includes_over": True,
    },
)
