"""Orleans County -- 2014 state primary (Sept 9): transposed town-column XLS.

Towns run as columns (with each town's ED span on the header's second row;
Orleans's source aggregates to town level, matching the committed 2018
town-and-span precinct convention, minus its LD splits).  Blocks: Governor
and Lieutenant Governor (DEM), State Senate 62nd on the GOP and WOR/Opportunity-to-Ballot
lines.  The Judicial Delegate blocks are county-level and excluded; every
kept row is checked against the source's own county TOTAL column, and the
Governor anchors are the certified statewide governor.csv line.
"""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_ANCHORS = {
    ("Governor", "", "DEM"): 441,     # Teachout 123 + Cuomo 281 + Credico 37
}

_TABLES = [
    {"title": "Governor (DEM)", "office": "Governor (Dem)"},
    {"title": "Lieut. Governor (DEM)", "office": "Lieutenant Governor (Dem)"},
    {"title": "State Senator, 62nd Dist, (REP)",
     "office": "State Senate 62 (REP)"},
    {"title": "State Senator, 62nd Dist, (WOR) Opportunity to Ballot\n",
     "office": "State Senate 62 (WOR)"},
]

CONFIG = CountyConfig(
    county="Orleans",
    slug="orleans",
    engine="primary",
    date="20140909",
    election="primary",
    source=_SRC / "Orleans County State Primary 2014 Results.xls",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    writeins="named",
    engine_opts={
        "reader": "orleans",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "orleans_blocks": _TABLES,
        "office_map": {"Governor (Dem)": ("Governor", ""),
                       "Lieutenant Governor (Dem)": ("Lieutenant Governor", ""),
                       "State Senate 62 (REP)": ("State Senate", "62"),
                       "State Senate 62 (WOR)": ("State Senate", "62")},
    },
)
