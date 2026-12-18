"""Jefferson County -- 2018 federal primary (June 26), CD-21 canvass XLSX.

``Federal Primary Results by ED.xlsx`` (same NTS canvass-book shape as the
September workbook): one kept sheet for the Democratic CD-21 primary.  The
second sheet (``21st CONGRESSIONAL -  WE``) carries the Women's Equality
line, whose single vote -- one write-in, county-level only per its COUNTY
TOTALS row (per-ED cells are all zero) -- has no precinct breakdown and is
dropped (the repo's drop-aggregate-only-contest precedent).  Unlike the
September workbook, this workbook's 'Total Votes Cast' counts blanks and
voids, so they are emitted as blank/void rows (mapped to under/over).

The 34 EDs whose choice cells are NTS ``'*'`` (breakdown not stated: the
machine+absentee split is there but the Total column is starved) become
Suppressed marker rows keyed to their contest totals; 'Total Votes Cast'
still sums to the county total (1900).  Anchors: COUNTY TOTALS = candidates
1137+133+238+194+172+11 = 1885, write-ins 5 (independently confirmed by the
certified state CSV).
"""
from pathlib import Path

from ..model import CountyConfig

KEY_SUFFIX = "@20180626"

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2018")

_SHEETS = ["21st CONGRESSIONAL Dem"]

# Write-in anchor from the COUNTY TOTALS row.  No candidate anchor: 34 of the
# 69 EDs carry NTS '*' cells where the per-ED Total column is not stated, so
# the precinct-summed candidate votes (1129) fall short of the county total
# (1885, certified) -- those EDs' votes survive as Suppressed rows keyed to
# their 'Total Votes Cast', and the gap is the EDs' suppressed breakdowns.
_ANCHORS = {
    ("U.S. House", "21", "_WI"): 5,
}

CONFIG = CountyConfig(
    county="Jefferson",
    slug="jefferson",
    engine="primary",
    date="20180626",
    election="primary",
    source=_SRC / "Jefferson NY 2018 Federal Primary Results by ED.xlsx",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    writeins="named",
    engine_opts={
        "reader": "jefferson",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "jefferson_sheets": _SHEETS,
        "jefferson_parties": {"21st CONGRESSIONAL Dem": "DEM"},
        "jefferson_tvc_includes_nonvotes": True,
        "special_rows": {"blank": "under", "void": "over"},
        "total_includes_under": True,
        "total_includes_over": True,
        "office_map": {"21st CONGRESSIONAL Dem": ("U.S. House", "21")},
    },
)
