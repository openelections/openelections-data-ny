"""Rensselaer County -- 2014 state primary (Sept 9), Dem Governor per-town blocks XLS."""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_ANCHORS = {
    ("Governor", "", "DEM"): 4392,     # Teachout 2752 + Cuomo 1474 + Credico 166
}

_BLOCKS = [
    {
        "sheet": 0,
        "title": "governor",
        "title_col": 1,
        "end": ("GRAND TOTAL",),
        "office": "Governor (Dem)",
        "party": "DEM",
        "cands": ["Zephyr R. Teachout", "Andrew M. Cuomo", "Randy A. Credico"],
        # [precinct, 1A, 2A, 3A, Blank/Void, TOTAL]
        "cols": {"precinct": 0, "cands": (1, 4), "total": 5, "lump": 4},
    },
]

CONFIG = CountyConfig(
    county="Rensselaer",
    slug="rensselaer",
    engine="primary",
    date="20140909",
    election="primary",
    source=_SRC / "Rensselaer County 2014 State Primary Results.xls",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    writeins="named",
    engine_opts={
        "reader": "cert_blocks",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "cert_blocks": _BLOCKS,
        "office_map": {"Governor (Dem)": ("Governor", "")},
    },
)
