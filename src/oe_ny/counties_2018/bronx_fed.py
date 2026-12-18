"""Bronx County -- 2018 federal primary (June 26), DEM CD-14/CD-16 EDLevel.csv.

Two Board of Elections ``Representative in Congress <CD> EDLevel.csv`` exports
(the Bronx side of both districts contested that day).  The nyc engine's
``file_glob`` narrows to the federal files -- the same source directory holds
the 30 state-primary EDLevel exports, and the borough prefix alone would pick
those up too.  The ``*Recap*`` files are excluded by the glob (cumulative
canvass, would double-count).

Anchors are the certified line totals (New York State 2018 Federal Primary
Certified Results county-level June 26.csv / the files' own tallies): CD-14
DEM Ocasio-Cortez 4503 + Crowley 4072 = 8575; CD-16 DEM 1560+443+936+9324 =
12263; write-ins via the scattered rows (18 / 46).
"""
from ..model import DEFAULT_SOURCE_DIR, CountyConfig

KEY_SUFFIX = "@20180626"

CONFIG = CountyConfig(
    county="Bronx",
    slug="bronx",
    engine="nyc",
    date="20180626",
    election="primary",
    office_order=[],
    cand={},
    anchors={
        ("U.S. House", "14", "DEM"): 8575,
        ("U.S. House", "16", "DEM"): 12263,
        ("U.S. House", "14", "_WI"): 18,
        ("U.S. House", "16", "_WI"): 46,
    },
    writeins="named",
    sort_output=False,
    engine_opts={
        "borough_prefix": "Bronx NY",
        "source_dir": str(DEFAULT_SOURCE_DIR / "2018"),
        "file_glob": "Bronx NY 2018 Federal Primary*EDLevel.csv",
    },
)
