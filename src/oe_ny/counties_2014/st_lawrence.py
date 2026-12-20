"""St. Lawrence -- 2014 state primary: St. Lawrence NY 2014 Primary.pdf via the nts reader over the NTS recanvass PDF; every town's ED sums are hard-tied against its WARD TOTALS line.  Governor anchors = the certified statewide governor.csv line (Teachout 865 + Cuomo 751 + Credico 75).
"""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_ANCHORS = {
    # Teachout 865 + Cuomo 751 + Credico 75 = 1691 certified, plus the two
    # named write-in candidate columns (Hawkins 1, Clinton 1) the reader
    # emits as candidate rows
    ("Governor", "", "DEM"): 1693,
}

_TABLES = [
    {
        "office": "Governor (Dem)",
        "party": "DEM",
        "contest_re": r"State Wide - Governor DEM",
        "layout": [('Zephyr R. Teachout', 'cand'), ('Andrew M. Cuomo', 'cand'), ('Randy A. Credico', 'cand')] + [('Howie Hawkins', 'win'), ('Hillary Clinton', 'win'), ('Void', 'over'), ('Blank', 'under'), ('Votes', 'skip')],
        "ed_style": "bare",
    },
    {
        "office": "Lieutenant Governor (Dem)",
        "party": "DEM",
        "contest_re": r"State Wide - Lieutenant Governor DEM",
        "layout": [("Kathy C. Hochul", "cand"), ("Timothy Wu", "cand")] + [("Howie Hawkins", "win"), ("Hillary Clinton", "win"), ("Void", "over"), ("Blank", "under"), ("Votes", "skip")],
        "ed_style": "bare",
    },
]

CONFIG = CountyConfig(
    county="St. Lawrence",
    slug="st_lawrence",
    engine="primary",
    date="20140909",
    election="primary",
    source=_SRC / "St. Lawrence NY 2014 Primary.pdf",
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
