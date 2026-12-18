"""Cortland County -- 2014 federal primary (June 24), GOP CD-22 XLS."""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

KEY_SUFFIX = "@20140624"

_ANCHORS = {
    ("U.S. House", "22", "REP"): 1613,   # Tenney 644 + Hanna 969
    ("U.S. House", "22", "_WI"): 5,
}

_BLOCKS = [
    {
        "sheet": 0,
        "title": "representative in congress",
        "title_col": 2,
        "end": ("COUNTY TOTALS",),
        "office": "U.S. House 22",
        "party": "REP",
        "cands": ["Claudia Tenney", "Richard L. Hanna"],
        # [L.D. band, ED, cands..., Write-ins, Voids, Blanks, WVB, Totals]
        "cols": {"precinct": 1, "cands": (2, 4), "total": 8, "wi": 4,
                 "under": 6, "over": 5},
    },
]

CONFIG = CountyConfig(
    county="Cortland",
    slug="cortland",
    engine="primary",
    date="20140624",
    election="primary",
    source=_SRC / "Cortland County PRIMARY FEDERAL 2014.xls",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    writeins="named",
    engine_opts={
        "reader": "cert_blocks",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "cert_blocks": _BLOCKS,
        "office_map": {"U.S. House 22": ("U.S. House", "22")},
    },
)
