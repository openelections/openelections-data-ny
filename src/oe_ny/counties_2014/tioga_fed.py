"""Tioga County -- 2014 federal primary (June 24), GOP CD-22 Recanvass PDF.

``062414 REP FED RECANVASS CONDENSED.PDF`` (one page): NTS Condensed
Recanvass; columns whole | Claudia Tenney | Richard L Hanna | wrt ('Joe
Scordino', a named write-in) | Void | Blank (the 'Votes' column prints only
zeros).  Per-town sections + a county-total recap; anchors = the county
TOTALS row (630 = Tenney 389 + Hanna 239, wrt 1, void 1).
"""
from pathlib import Path

from ..model import CountyConfig

KEY_SUFFIX = "@20140624"

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_ANCHORS = {
    # Tenney 389 + Hanna 239 (the certified line's 628) + the named
    # write-in 'Joe Scordino' 1, which the reader emits as a candidate row
    ("U.S. House", "22", "REP"): 629,
}

_TABLES = [
    {
        "office": "U.S. House 22",
        "party": "REP",
        "layout": [("Claudia Tenney", "cand"),
                   ("Richard L. Hanna", "cand"),
                   ("Joe Scordino", "win"),
                   ("Void", "over"),
                   ("Blank", "under"), ("Votes", "skip")],
    },
]

CONFIG = CountyConfig(
    county="Tioga",
    slug="tioga",
    engine="primary",
    date="20140624",
    election="primary",
    source=_SRC / "Tioga NY 062414 REP FED RECANVASS CONDENSED.PDF",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    writeins="named",
    engine_opts={
        "reader": "nts",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "nts_reports": _TABLES,
        "office_map": {"U.S. House 22": ("U.S. House", "22")},
    },
)
