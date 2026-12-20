"""Jefferson -- 2014 state primary: Jefferson County State Primary 2014 Results.pdf via the nts reader over the NTS recanvass PDF; every town's ED sums are hard-tied against its WARD TOTALS line.  Governor anchors = the certified statewide governor.csv line (Teachout 883 + Cuomo 1476 + Credico 217).
"""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_ANCHORS = {
    ("Governor", "", "DEM"): 2576,  # Teachout 883 + Cuomo 1476 + Credico 217
}

_TABLES = [
    {
        "office": "Governor (Dem)",
        "party": "DEM",
        "contest_re": r"State Wide - Governor DEM",
        "layout": [('Zephyr R. Teachout', 'cand'), ('Andrew M. Cuomo', 'cand'), ('Randy A. Credico', 'cand')] + [('Blank', 'under')],
        "ed_style": "bare",
    },
    {
        "office": "Lieutenant Governor (Dem)",
        "party": "DEM",
        "contest_re": r"State Wide - Lieutenant Governor DEM",
        "layout": [("Kathy C. Hochul", "cand"), ("Timothy Wu", "cand")] + [("Blank", "under")],
        "ed_style": "bare",
    },
]

CONFIG = CountyConfig(
    county="Jefferson",
    slug="jefferson",
    engine="primary",
    date="20140909",
    election="primary",
    source=_SRC / "Jefferson County State Primary 2014 Results.pdf",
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
