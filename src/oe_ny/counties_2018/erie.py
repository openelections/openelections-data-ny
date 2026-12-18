"""Erie County 2018 state primary -- NTS "ballot" workbooks (canvass reader).

Eight per-party workbooks (``Erie NY 2018 State Primary <Party> ballot.xlsx``),
one sheet per contest, candidates as columns.  The canvass reader (shared with
2026) reads them; the 2018 shape has one combined ``Blank, Void, & Scattering``
column (blanks/undervotes dominate it, so it is dropped -- the gap shows in the
advisory arithmetic notes) and a trailing ``Total`` = ballots cast.  Only the
state-level contest sheets are kept; the county/local tail (County Judge,
County Clerk, town/city justices, City of Tonawanda offices) carries no
statewide or legislative contest and is dropped.

Anchors are the per-candidate ``Office Total`` rows inside each kept workbook.
"""
from pathlib import Path

from ..model import CountyConfig

_SRC = Path("/Users/dwillis/code/openelections-sources-ny/2018")

# The REFORM book spells "Assembly-142nd" without spaces; the others with.
_STATE_SHEETS = {
    "Governor",
    "Lieutenant Governor",
    "Attorney General",
    "State Senator - 63rd District",
    "Member of Assembly-142nd Dist",
    "Member of Assembly - 142nd Dist",
    "Member of Assembly - 144th Dist",
}

_CANON = {
    "State Senator - 63rd District": ("State Senate", "63"),
    "Member of Assembly-142nd Dist": ("State Assembly", "142"),
    "Member of Assembly - 142nd Dist": ("State Assembly", "142"),
    "Member of Assembly - 144th Dist": ("State Assembly", "144"),
    "Lieutenant Governor": ("Lieutenant Governor", ""),
}

# County-total anchors: the sum of the per-candidate ``Office Total`` row in
# each kept workbook (= the office's total votes on that party line; the
# combined Blank/Void/Scattering column is outside the candidate columns).
_ANCHORS = {
    ("Governor", "", "DEM"): 77368,           # Nixon 26773 + Cuomo 50595
    ("Lieutenant Governor", "", "DEM"): 76599,  # Hochul 59608 + Williams 16991
    ("Attorney General", "", "DEM"): 75409,   # Maloney 32879 + James 10228
                                              # + Eve 12540 + Teachout 19762
    ("State Senate", "63", "DEM"): 30838,     # Kennedy 23640 + Zachery 7198
    ("Attorney General", "", "REF"): 1230,    # Sliwa 616 + Diederich 296
                                              # + Garvey 318
    ("State Assembly", "142", "CON"): 331,    # Bohen 250 + Mescall 81
    ("State Assembly", "142", "IND"): 408,    # M. Kennedy 213 + Bohen 195
    ("State Assembly", "142", "REP"): 2546,   # Nolan 1092 + Bohen 1454
    ("State Assembly", "144", "REF"): 48,     # Norris 48
}

CONFIG = CountyConfig(
    county="Erie",
    slug="erie",
    engine="primary",
    date="20180913",
    election="primary",
    source=_SRC / "Erie NY 2018 State Primary Democratic ballot.xlsx",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    writeins="named",
    engine_opts={
        "reader": "canvass",
        "columns": {"precinct": 0, "office": 1, "ballot": 3,
                    "party": 5, "total": 6},
        "total_label": "ballots cast",
        "canvass_glob": "Erie NY 2018 State Primary *ballot.xlsx",
        "contest_sheets": _STATE_SHEETS,
        "office_map": _CANON,
    },
)
