"""Montgomery County 2018 state primary -- "Results per ED" HTML (html_wide reader).

One ``<h2><contest></h2><table>`` block per contest with candidate ``<th>``
headers ("Name - Party", 2018 dash style) and ``<tbody>`` precinct rows.
Three of the page's six tables are dropped: ``ALDERMAN`` is a city race,
ATTORNEY GENERAL REF is a county-total-only table (11/6/8/5 votes, no ED
breakdown), and the 111th Assembly (GRE) table is a three-line write-in list
(Sliwa 1, McGarry 1, Scattering 1) with no per-precinct data -- consistent
with the repo's drop-aggregate-only-contests precedent.  The html_wide reader
also learns the 2018 dash header and ``<th>` precinct-cell shapes.
"""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2018")

DROP = {
    "Alderman",
    "Attorney General REF",
    "Member of Assembly  111th Assembly (GRE)",
}

CONFIG = CountyConfig(
    county="Montgomery",
    slug="montgomery",
    engine="primary",
    date="20180913",
    election="primary",
    source=_SRC / "Montgomery NY 2018 State Primary ED Level.htm",
    office_order=[],
    cand={},
    anchors={},
    writeins="named",
    sort_output=True,
    engine_opts={
        "reader": "html_wide",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "total_label": "ballots cast",
        "drop_contests": DROP,
        "office_map": {"Lt. Governor": ("Lieutenant Governor", "")},
    },
)
