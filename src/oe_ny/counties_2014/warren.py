"""Warren -- 2014 state primary: Warren NY 2014 State Primary.pdf via the nts reader over the NTS recanvass PDF; every town's ED sums are hard-tied against its WARD TOTALS line.  Governor anchors = the certified statewide governor.csv line (Teachout 532 + Cuomo 441 + Credico 25).
"""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_ANCHORS = {
    ("Governor", "", "DEM"): 998,  # Teachout 532 + Cuomo 441 + Credico 25
}

_TABLES = [
    {
        "office": "Governor (Dem)",
        "party": "DEM",
        "contest_re": r"State Wide - GOVERNOR",
        "layout": [('Zephyr R. Teachout', 'cand'), ('Andrew M. Cuomo', 'cand'), ('Randy A. Credico', 'cand')] + [('Void', 'over'), ('Blank', 'under'), ('Votes', 'skip')],
        "ed_style": "bare",
    },
    {
        "office": "Lieutenant Governor (Dem)",
        "party": "DEM",
        "contest_re": r"State Wide - LT GOVERNOR",
        "layout": [("Kathy C. Hochul", "cand"), ("Timothy Wu", "cand")] + [("Void", "over"), ("Blank", "under"), ("Votes", "skip")],
        "ed_style": "bare",
    },
]

CONFIG = CountyConfig(
    county="Warren",
    slug="warren",
    engine="primary",
    date="20140909",
    election="primary",
    source=_SRC / "Warren NY 2014 State Primary.pdf",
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
