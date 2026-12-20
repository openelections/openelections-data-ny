"""Broome County -- 2014 federal primary (June 24), GOP CD-22 Re-Canvas PDF.

``2014 FEDERAL PRIMARY ELECTION RESULTS.pdf`` (5 pages): NTS Re-Canvas -
Districts/Candidates, one contest (CD-22, REPUBLICAN) over town/ward
sections ('<Town> - Section 1'); columns whole | Claudia Tenney | Richard L
Hanna | Scatter | Void | Blank (+ a trailing prints-only-zeros 'Votes'
column).  Anchors cross-check the ward rows, which the reader also uses as
the column x anchors; no county-totals row is printed by the report.
"""
from pathlib import Path

from ..model import CountyConfig

KEY_SUFFIX = "@20140624"

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_TABLES = [
    {
        "office": "U.S. House 22",
        "party": "REP",
        "layout": [("Claudia Tenney", "cand"),
                   ("Richard L. Hanna", "cand"),
                   ("Scattering", "wi"),
                   ("Void", "over"),
                   ("Blank", "under")],
    },
]

CONFIG = CountyConfig(
    county="Broome",
    slug="broome",
    engine="primary",
    date="20140624",
    election="primary",
    source=_SRC / "Broome NY 2014 FEDERAL PRIMARY ELECTION RESULTS.pdf",
    office_order=[],
    cand={},
    anchors={},
    writeins="named",
    engine_opts={
        "reader": "nts",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "nts_reports": _TABLES,
        "office_map": {"U.S. House 22": ("U.S. House", "22")},
    },
)
