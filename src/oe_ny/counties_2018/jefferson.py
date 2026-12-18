"""Jefferson County 2018 state primary -- NTS canvass-book XLSX (jefferson reader).

``Results by ED.xlsx`` pastes the certified canvass report as one sheet per
contest; the ``jefferson`` reader pulls the ED-level table ('Governor - Dem',
'Lieutenant Governor - Dem', both Attorney General lines).  The '5th Judicial
Delegate' / town-council-vacancy sheets are county/local and dropped.  ED
labels arrive partly date-corrupted (numeric 'M/D' ED codes became 2015 dates)
and the reader restores them; contest totals with no choice breakdown (40 of
54 EDs on the REFORM line -- tiny REFORM enrollment) become Suppressed rows.

Anchors are the source's COUNTY TOTALS row (candidate line totals and the
write-in totals), so every contest's precinct sums are hard-checked against
the source's own county summary.
"""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2018")

_SHEETS = [
    "Governor - Dem",
    "Lt Governor - Dem",
    "Attorney General - Dem",
    "Attorney General - Ref",
]

_OFFICE_MAP = {"Lt Governor - Dem": ("Lieutenant Governor", "")}

# COUNTY TOTALS row: candidate line totals, plus the 'Write-ins' group total.
# The REFORM line's ED table reports no candidate/write-in breakdown (its 87
# contest votes survive only as Suppressed rows; per-ED TotalVotesCast sums to
# the county's 87), so it has no candidate or write-in anchors.
_ANCHORS = {
    ("Governor", "", "DEM"): 2425,            # Cuomo 1251 + Nixon 1174
    ("Lieutenant Governor", "", "DEM"): 2247,  # Hochul 1419 + Williams 828
    ("Attorney General", "", "DEM"): 2270,    # Maloney 844 + James 576
                                              # + Eve 120 + Teachout 730
    ("Governor", "", "_WI"): 11,
    ("Lieutenant Governor", "", "_WI"): 3,
    ("Attorney General", "", "_WI"): 4,
}

CONFIG = CountyConfig(
    county="Jefferson",
    slug="jefferson",
    engine="primary",
    date="20180913",
    election="primary",
    source=_SRC / "Jefferson NY 2018 State Primary Results by ED.xlsx",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    writeins="named",
    engine_opts={
        "reader": "jefferson",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "total_includes_under": True,
        "total_includes_over": True,
        "jefferson_sheets": _SHEETS,
        "office_map": _OFFICE_MAP,
    },
)
