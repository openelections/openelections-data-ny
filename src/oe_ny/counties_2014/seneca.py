"""Seneca County -- 2014 state primary (Sept 9), Dem Gov/LtGov per-ED XLSX."""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_ANCHORS = {
    ("Governor", "", "DEM"): 548,      # Teachout 276 + Cuomo 255 + Credico 17
    ("Lieutenant Governor", "", "DEM"): 520,  # Hochul 286 + Wu 234
    ("Governor", "", "_WI"): 1,
    ("Lieutenant Governor", "", "_WI"): 2,
}

_BLOCKS = [
    {
        "sheet": "Contest overview",
        "title": "governor",
        "end": ("Total",),
        "office": "Governor (Dem)",
        "party": "DEM",
        "cands": ["Zephyr R. Teachout", "Andrew M. Cuomo", "Randy A. Credico"],
        "cols": {"precinct": 0, "cands": (1, 4), "wi": 4},
    },
    {
        "sheet": "Contest overview",
        "title": "lieutenant governor",
        "end": ("Total",),
        "office": "Lieutenant Governor (Dem)",
        "party": "DEM",
        "cands": ["Kathy C. Hochul", "Timothy Wu"],
        "cols": {"precinct": 0, "cands": (1, 3), "wi": 3},
    },
]

CONFIG = CountyConfig(
    county="Seneca",
    slug="seneca",
    engine="primary",
    date="20140909",
    election="primary",
    source=_SRC / "Seneca County DEM Gov _ Lt Gov State Primary 2014 Results.xlsx",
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
