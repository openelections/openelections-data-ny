"""Suffolk County -- 2014 state primary (Sept 9): 14PE_cer.txt CER records.

Fixed-width BoE records (Governor D / Lieutenant Governor D / State Senate
3rd D / Assembly 2nd) parsed positionally by the suffolk_cer reader; EDs
carry no names, so precinct labels come from the committed general-election
CSV keyed by each ED's (ED-number, trio) identifier (the general CER file's
governor block is positionally identical to the primary blocks).  Every
candidate's per-ED sums are hard-checked against the C-record county
totals (Governor line 7218+10344+400 = 17962, matching the certified
statewide file).
"""
from ..model import CountyConfig

_SRC = "/Users/dwillis/code/openelections-sources-ny/2014"

_KEEP = {
    "Governor": ("Governor (Dem)", ""),
    "Lieutenant Governor": ("Lieutenant Governor (Dem)", ""),
    "State Senator, 3rd Senatorial District": ("State Senate 3", "3"),
    "Member of Assembly, 2nd Assembly District": ("Assembly 2", "2"),
}

_ANCHORS = {
    ("Governor", "", "DEM"): 17962,   # Teachout 7218 + Cuomo 10344 + Credico 400
}

_TABLES = [
    {"cer": f"{_SRC}/Suffolk NY 14PE_cer.txt", "keep": _KEEP},
]

CONFIG = CountyConfig(
    county="Suffolk", slug="suffolk", engine="primary",
    date="20140909", election="primary",
    source=_TABLES[0]["cer"],
    office_order=[], cand={},
    anchors=_ANCHORS, writeins="named",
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
        "office_map": {"Governor (Dem)": ("Governor", ""),
                       "Lieutenant Governor (Dem)": ("Lieutenant Governor", ""),
                       "State Senate 3": ("State Senate", "3"),
                       "Assembly 2": ("State Assembly", "2")},
    },
)
