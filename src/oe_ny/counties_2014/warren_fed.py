"""Warren County -- 2014 federal primary (June 24): GOP CD-21 Re-Canvas PDF

(Warren NY 2014 Primary.pdf) via the nts reader.  Columns: whole | Doheny |
Stefanik | named write-ins Robert Regan / Fred Monrow | Scatter | Void |
named write-in Dan Stec | Blank (+ a trailing prints-zeros 'Votes' column).
Anchors: none printed (the Re-Canvas report carries no county totals rows);
the per-town ED-vs-WARD-TOTALS tie-outs are the check.
"""
from pathlib import Path

from ..model import CountyConfig

KEY_SUFFIX = "@20140624"

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_TABLES = [
    {
        "office": "U.S. House 21",
        "party": "REP",
        "contest_re": r"Congressional District 021",
        "layout": [("Matthew A. Doheny", "cand"),
                   ("Elise M. Stefanik", "cand"),
                   ("Robert Regan", "win"),
                   ("Fred Monrow", "win"),
                   ("Scattering", "wi"),
                   ("Void", "over"),
                   ("Dan Stec", "win"),
                   ("Blank", "under"), ("Votes", "skip")],
    },
]

CONFIG = CountyConfig(
    county="Warren",
    slug="warren",
    engine="primary",
    date="20140624",
    election="primary",
    source=_SRC / "Warren NY 2014 Primary.pdf",
    office_order=[],
    cand={},
    anchors={},
    writeins="named",
    engine_opts={
        "reader": "nts",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "nts_reports": _TABLES,
        "office_map": {"U.S. House 21": ("U.S. House", "21")},
    },
)
