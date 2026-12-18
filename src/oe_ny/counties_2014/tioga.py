"""Tioga -- 2014 state primary: Tioga NY PE14RECANVASSREPORTCONDENSED.PDF via the nts reader over the NTS recanvass PDF; every town's ED sums are hard-tied against its WARD TOTALS line.  Governor anchors = the certified statewide governor.csv line (Teachout 345 + Cuomo 346 + Credico 66).
"""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_ANCHORS = {
    ("Governor", "", "DEM"): 757,  # Teachout 345 + Cuomo 346 + Credico 66
}

_TABLES = [
    {
        "office": "Governor (Dem)",
        "party": "DEM",
        "contest_re": r"State Wide - GOVERNOR \(DEM\)",
        "layout": [('Zephyr R. Teachout', 'cand'), ('Andrew M. Cuomo', 'cand'), ('Randy A. Credico', 'cand')] + [('Void', 'over'), ('Blank', 'under'), ('Votes', 'skip')],
        "ed_style": "wcolon",
    },
    {
        "office": "Lieutenant Governor (Dem)",
        "party": "DEM",
        "contest_re": r"State Wide - LIEUTENANT GOVERNOR \(DEM\)",
        "layout": [("Kathy C. Hochul", "cand"), ("Timothy Wu", "cand")] + [("Void", "over"), ("Blank", "under"), ("Votes", "skip")],
        "ed_style": "wcolon",
    },
]

CONFIG = CountyConfig(
    county="Tioga",
    slug="tioga",
    engine="primary",
    date="20140909",
    election="primary",
    source=_SRC / "Tioga NY PE14RECANVASSREPORTCONDENSED.PDF",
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
