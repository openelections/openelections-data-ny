"""Tompkins County -- 2014 state primary (Sept 9), Dem Gov/LtGov per-ED PDFs.

One-page ruled table per contest ('Combined Votes - ED'): Governor [ED,
3 candidates, Undervotes, Overvotes, Write-ins, Votes], Lieutenant Governor
[ED, 2 candidates, Undervotes, Overvotes, Write-ins, Votes]; Total = cands
+ under + over + wi.  Anchors = the certified governor.csv values for the
Governor line (3464+1415+75 = 4954, wi 7) and the source's own Total row
for the Lt. Governor line (1467+3228 — Tompkins went strongly for Wu — wi 7)."""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2014")

_ANCHORS = {
    ("Governor", "", "DEM"): 4954,        # Teachout 3464 + Cuomo 1415 + Credico 75
    ("Lieutenant Governor", "", "DEM"): 4695,  # Hochul 1467 + Wu 3228
    ("Governor", "", "_WI"): 7,
    ("Lieutenant Governor", "", "_WI"): 7,
}

_SOURCES = [
    _SRC / "Tompkins NY Primary Governor.pdf",
    _SRC / "Tompkins NY Primary Lt Governor.pdf",
]

_TABLES = [
    {
        "source": 0,
        "page": 0,
        "office": "Governor (Dem)",
        "party": "DEM",
        "cands": ["Zephyr R. Teachout", "Andrew M. Cuomo", "Randy A. Credico"],
        "cols": {"precinct": 0, "cands": (1, 4), "under": 4, "over": 5,
                 "wi": 6, "total": 7},
    },
    {
        "source": 1,
        "page": 0,
        "office": "Lieutenant Governor (Dem)",
        "party": "DEM",
        "cands": ["Kathy C. Hochul", "Timothy Wu"],
        "cols": {"precinct": 0, "cands": (1, 3), "under": 3, "over": 4,
                 "wi": 5, "total": 6},
    },
]

_CONFIG = {
    "reader": "pdf_sovc",
    "columns": {"precinct": 0, "office": 1, "ballot": 3,
                "party": 5, "total": 6},
    "sovc_pdf_sources": _SOURCES,
    "sovc_pdf_tables": _TABLES,
    "office_map": {"Governor (Dem)": ("Governor", ""),
                   "Lieutenant Governor (Dem)": ("Lieutenant Governor", "")},
}

CONFIG = CountyConfig(
    county="Tompkins",
    slug="tompkins",
    engine="primary",
    date="20140909",
    election="primary",
    source=_SOURCES[0],
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    writeins="named",
    engine_opts=_CONFIG,
)
