"""Suffolk County -- 2014 federal primary (June 24): 14PF_cer.txt records.

Two GOP House primaries (CD-1 Demos/Zeldin, CD-3 Labate/Lally) parsed by
the suffolk_cer reader with the same (ED-number, trio)-keyed precinct
labels; per-candidate ED sums hard-checked against the C-record county
totals (CD-1: 6482+10283; CD-3: 1066+1294).
"""
from ..model import CountyConfig

KEY_SUFFIX = "@20140624"

_SRC = "/Users/dwillis/code/openelections-sources-ny/2014"

_KEEP = {
    # title = the R record's cols 5..44 (truncated)
    "Representative in Congress, 1st Congres": ("U.S. House 1", "1"),
    "Representative in Congress, 3rd Congres": ("U.S. House 3", "3"),
}

_TABLES = [
    {"cer": f"{_SRC}/Suffolk NY 14PF_cer.txt", "keep": _KEEP},
]

CONFIG = CountyConfig(
    county="Suffolk", slug="suffolk", engine="primary",
    date="20140624", election="primary",
    source=_TABLES[0]["cer"],
    office_order=[], cand={},
    anchors={}, writeins="named",
    engine_opts={
        "reader": "suffolk_cer",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "suffolk_sources": _TABLES,
        "suffolk_name_index": {
            "cer": f"{_SRC}/Suffolk NY 14GE_cer.txt",
            "csv": "/Users/dwillis/code/openelections-data-ny"
                   "/2014/counties/20141104__ny__general__suffolk__precinct.csv",
        },
        "office_map": {"U.S. House 1": ("U.S. House", "1"),
                       "U.S. House 3": ("U.S. House", "3")},
    },
)
