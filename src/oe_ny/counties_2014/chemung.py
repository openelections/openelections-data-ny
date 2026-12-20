"""Chemung -- 2014 state primary: Chemung NY State Primary 2014 Results.PDF via the nts reader over the NTS recanvass PDF; every town's ED sums are hard-tied against its WARD TOTALS line.  Governor anchors = the certified statewide governor.csv line (Teachout 474 + Cuomo 659 + Credico 68).
"""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_ANCHORS = {
    ("Governor", "", "DEM"): 1201,  # Teachout 474 + Cuomo 659 + Credico 68
}

_TABLES = [
    {
        "office": "Governor (Dem)",
        "party": "DEM",
        "contest_re": r"State Wide - Governor",
        "layout": [('Zephyr R. Teachout', 'cand'), ('Andrew M. Cuomo', 'cand'), ('Randy A. Credico', 'cand')] + [('Blank', 'under')],
        "ed_style": "bare",
    },
    {
        "office": "Lieutenant Governor (Dem)",
        "party": "DEM",
        "contest_re": r"State Wide - Lieutenant Governor",
        "layout": [("Kathy C. Hochul", "cand"), ("Timothy Wu", "cand")] + [("Blank", "under")],
        "ed_style": "bare",
    },
]

CONFIG = CountyConfig(
    county="Chemung",
    slug="chemung",
    engine="primary",
    date="20140909",
    election="primary",
    source=_SRC / "Chemung NY State Primary 2014 Results.PDF",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    writeins="named",
    engine_opts={
        "reader": "nts",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "nts_reports": _TABLES,
        "office_map": {"Governor (Dem)": ("Governor", ""),
                 "Lieutenant Governor (Dem)": ("Lieutenant Governor", "")},
    },
)
