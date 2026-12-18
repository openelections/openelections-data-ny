"""Dutchess County -- 2018 federal primary (June 26), CD-19 ED-level SOVC PDF.

``PF18 ED-Level Results.pdf``: page 1 = the DEM CD-19 primary (7 candidates +
Undervotes / Overvotes / Unqualified-Write-ins / Total Special Votes / Total
Votes, where Total = candidates + unqualified write-ins), page 2 = the WEP
line (write-in only: one unqualified write-in in Pawling 3).  The readers
extracts the ruled tables with pdfplumber.find_tables; headers span cells,
so the candidate names come from the spec.  'Total Special Votes'
(= undervotes+overvotes+unqualified) is not emitted; Total Votes is treated
as votes cast, with under/over added back for Ballots Cast.

Anchors: certified county totals (New York State 2018 Federal Primary
Certified Results county-level June 26.csv): candidates Flynn 760 + Collier
296 + Rhodes 1261 + Ryan 1449 + Delgado 1850 + Beals 701 + Clegg 281 = 6598,
DEM write-ins 2, WEP write-in 1.
"""
from pathlib import Path

from ..model import CountyConfig

KEY_SUFFIX = "@20180626"

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2018")

_DEM_CANDS = ["Brian Flynn", "Erin Collier", "Gareth Rhodes", "Pat Ryan",
              "Antonio Delgado", "Jeff Beals", "Dave Clegg"]

_ANCHORS = {
    ("U.S. House", "19", "DEM"): 6598,
    ("U.S. House", "19", "DEM" + "_WI"): 2,
    ("U.S. House", "19", "WEP" + "_WI"): 1,
}

_TABLES = [
    {
        "page": 0,
        "office": "U.S. House 19",
        "party": "DEM",
        "cands": _DEM_CANDS,
        "cols": {"precinct": 0, "cands": (1, 8), "under": 8, "over": 9,
                 "wi": 10, "total": 12},
    },
    {
        "page": 1,
        "office": "U.S. House 19",
        "party": "WEP",
        "cands": [],
        "cols": {"precinct": 0, "cands": (1, 1), "under": 1, "over": 2,
                 "wi": 4, "total": 6},
    },
]

CONFIG = CountyConfig(
    county="Dutchess",
    slug="dutchess",
    engine="primary",
    date="20180626",
    election="primary",
    source=_SRC / "Dutchess NY 2018 Federal Primary PF18 ED-Level Results.pdf",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    writeins="named",
    engine_opts={
        "reader": "pdf_sovc",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "sovc_pdf_tables": _TABLES,
        "office_map": {"U.S. House 19": ("U.S. House", "19")},
        "total_label": "total votes cast",
        "total_includes_under": False,
        "total_includes_over": False,
    },
)
