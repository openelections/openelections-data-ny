"""Delaware County -- 2014 state primary (Sept 9), three ruled-free PDFs (pdf_lines reader).

Row shape 'TOWN DIST. WHOLE # cands... BLANKS' with ED-continuation rows
without the town and TOWN TOTAL subtotals; BLANKS include write-ins (the
source says so), so the trailing column is emitted as Under Votes.  Anchors
= the grand TOTAL rows (600+324+31 = 955, 59+355, 155+38)."""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_ANCHORS = {
    ("Governor", "", "DEM"): 955,          # Teachout 600 + Cuomo 324 + Credico 31
    ("State Assembly", "101", "REP"): 414,  # Farber 59 + Tenney 355
    ("State Senate", "52", "REP"): 193,     # Libous 155 + Jones 38
}

_SOURCES = [
    _SRC / "Delaware County DEM Gov State Primary 2014.pdf",
    _SRC / "Delaware County GOP State Assembly Primary 2014.pdf",
    _SRC / "Delaware County GOP State Senate Primary 2014.pdf",
]

_TABLES = [
    {
        "source": 0, "pages": [0, 1],
        "office": "Governor (Dem)", "party": "DEM",
        "cands": ["Zephyr R. Teachout", "Andrew M. Cuomo", "Randy A. Credico"],
        "skip_prefix": ("town total", "total", "write-ins", "write-in"),
    },
    {
        "source": 1, "pages": [0],
        "office": "Assembly 101", "party": "REP",
        "cands": ["Christopher P. Farber", "Claudia Tenney"],
        "skip_prefix": ("town total", "total", "write-in"),
    },
    {
        "source": 2, "pages": [0],
        "office": "Senate 52", "party": "REP",
        "cands": ["Thomas W. Libous", "Denver L. Jones"],
        "skip_prefix": ("town total", "total", "write-in"),
    },
]

CONFIG = CountyConfig(
    county="Delaware",
    slug="delaware",
    engine="primary",
    date="20140909",
    election="primary",
    source=_SOURCES[0],
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    writeins="named",
    engine_opts={
        "reader": "pdf_lines",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "sovc_pdf_sources": _SOURCES,
        "pdf_line_tables": _TABLES,
        "office_map": {"Governor (Dem)": ("Governor", ""),
                       "Assembly 101": ("State Assembly", "101"),
                       "Senate 52": ("State Senate", "52")},
    },
)
