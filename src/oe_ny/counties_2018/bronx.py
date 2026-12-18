"""Bronx County 2018 state primary (official NYC BoE EDLevel.csv per contest).

The ``nyc`` engine reads every ``Bronx NY *EDLevel.csv`` under the 2018 source
directory -- the Board of Elections' native ``<contest> EDLevel.csv`` exports
(22-field, preamble-per-row format).  All contests are kept (Governor,
Lieutenant Governor, Attorney General on both the DEM and REFORM lines, State
Senate 34, Assembly 84/87, State Committee, District Leader, County Committee,
Judicial Delegates), matching the repo's NYC convention.  See
``counties_2026/bronx.py``; the nyc engine's ``source_dir`` engine opt points
past the model's default ``<sources>/<year>/<election>/`` layout, which the
2018 sources directory does not use.
"""
from ..model import DEFAULT_SOURCE_DIR, CountyConfig

CONFIG = CountyConfig(
    county="Bronx",
    slug="bronx",
    engine="nyc",
    date="20180913",
    election="primary",
    office_order=[],
    cand={},
    anchors={},
    writeins="named",
    sort_output=False,
    engine_opts={
        "borough_prefix": "Bronx NY",
        "source_dir": str(DEFAULT_SOURCE_DIR / "2018"),
        # the directory also holds the June-26 federal-primary EDLevels
        # (see bronx_fed.py); pin the September set explicitly
        "file_glob": "Bronx NY 2018 State Primary*EDLevel.csv",
    },
)
