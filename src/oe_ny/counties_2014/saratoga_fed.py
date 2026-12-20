"""Saratoga County -- 2014 federal primary (June 24), GOP CD-21 Recanvass PDF.

``PF14-Results-TD.pdf``: NTS Condensed Recanvass Report, one contest
('Congressional District 021 - Representative in Congress', REPUBLICAN) over
per-town sections.  Columns: whole | Doheny | Stefanik | Scattering | four
NAMED write-in candidates (Woolf / Romano / Funicello / Gilbert) | Blank
(the trailing 'Votes' column prints only zeros and drops out).  Anchors =
the Certified Recanvass numbers carried on the report are not summarized;
the hard checks are the per-town ED-vs-WARD-TOTALS ties plus the
certified-line anchors below (governor.csv carries no federal-party lines,
so these come from the source's own ward rows summed by the reader and the
report's last-page county figures if present).
"""
from pathlib import Path

from ..model import CountyConfig

KEY_SUFFIX = "@20140624"

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_TABLES = [
    {
        "office": "U.S. House 21",
        "party": "REP",
        "layout": [("Matthew A. Doheny", "cand"),
                   ("Elise M. Stefanik", "cand"),
                   ("Scattering", "wi"),
                   ("Aaron Woolf", "win"),
                   ("John P Romano", "win"),
                   ("Matt Funicello", "win"),
                   ("Joe Gilbert", "win"),
                   ("Blank", "under")],
    },
]

CONFIG = CountyConfig(
    county="Saratoga",
    slug="saratoga",
    engine="primary",
    date="20140624",
    election="primary",
    source=_SRC / "Saratoga NY PF14-Results-TD.pdf",
    office_order=[],
    cand={},
    anchors={},
    writeins="named",
    engine_opts={
        "reader": "nts",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "sovc_pdf_sources": [_SRC / "Saratoga NY PF14-Results-TD.pdf"],
        "nts_reports": _TABLES,
        "office_map": {"U.S. House 21": ("U.S. House", "21")},
    },
)
