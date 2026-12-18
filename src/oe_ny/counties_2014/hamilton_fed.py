"""Hamilton County -- 2014 federal primary (June 24), GOP CD-21 XLSX."""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

KEY_SUFFIX = "@20140624"

_ANCHORS = {
    ("U.S. House", "21", "REP"): 582,   # Doheny 258 + Stefanik 324
    ("U.S. House", "21", "_WI"): 4,
}

_BLOCKS = [
    {
        "sheet": "COUNTY",
        "title": "representative in cong",
        "end": (),
        "office": "U.S. House 21",
        "party": "REP",
        "cands": ["Matthew A. Doheny", "Elise M. Stefanik"],
        # ['', cand1, cand2, WRITE-INS, BLANKS]; county-total row has an
        # empty precinct label and is skipped
        "cols": {"precinct": 0, "cands": (1, 3), "wi": 3, "under": 4},
    },
]

CONFIG = CountyConfig(
    county="Hamilton",
    slug="hamilton",
    engine="primary",
    date="20140624",
    election="primary",
    source=_SRC / "Hamilton NY June 2014 Primary  OFFICIAL RESULTS for Ham Co website.xlsx",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    writeins="named",
    engine_opts={
        "reader": "cert_blocks",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "cert_blocks": _BLOCKS,
        "office_map": {"U.S. House 21": ("U.S. House", "21")},
    },
)
