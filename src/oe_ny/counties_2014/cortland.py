"""Cortland County -- 2014 state primary (Sept 9), Dem Gov + LtGov blocks XLS."""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_ANCHORS = {
    ("Governor", "", "DEM"): 791,      # Teachout 444 + Cuomo 304 + Credico 43
    ("Lieutenant Governor", "", "DEM"): 750,  # Hochul 342 + Wu 408
}

_BLOCKS = [
    {
        "sheet": 0,
        "title": "governor",
        "title_col": 2,
        "end": ("COUNTY TOTALS",),
        "office": "Governor (Dem)",
        "party": "DEM",
        "cands": ["Zephyr R. Teachout", "Andrew M. Cuomo", "Randy A. Credico"],
        # [L.D. band, ED, cands..., Write-ins, Voids, Blanks, WVB, Totals]
        "cols": {"precinct": 1, "cands": (2, 5), "total": 8, "wi": 5,
                 "under": 7, "over": 6},
    },
    {
        "sheet": 0,
        "title": "lieutenant governor",
        "title_col": 10,
        "end": ("COUNTY TOTALS",),
        "office": "Lieutenant Governor (Dem)",
        "party": "DEM",
        # [.., 10 LG1, 11 LG2, 12 Write-ins, 13 Voids, 14 Blanks, 15 WVB, 16 Totals]
        "cands": ["Kathy C. Hochul", "Timothy Wu"],
        "cols": {"precinct": 1, "cands": (10, 12), "total": 16, "wi": 12,
                 "under": 14, "over": 13},
    },
]

CONFIG = CountyConfig(
    county="Cortland",
    slug="cortland",
    engine="primary",
    date="20140909",
    election="primary",
    source=_SRC / "Cortland County PRIMARY STATE 2014.xls",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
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
