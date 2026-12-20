"""Onondaga County -- 2014 state primary, image-transcribed dot-matrix PDF.

The county's official primary report is a 21-page dot-matrix scan ('PE
ONON 2014.pdf', byte-identical to 'PE 2014.pdf') transcribed from
rendered page images per the OCR-by-Claude convention and verified
four ways: (1) every row ties its WHOLE NUMBER column to
B+C+D+E+VOIDS/BLANKS (A == sum of its parts on all 177 rows);
(2) the printed WARD TOTAL row (4135/1492/2469/101/5/68) equals the
city-ward sums exactly, and the printed TOWN TOTAL row
(4563/2188/2181/133/9/52) equals the town sums exactly;
(3) the page-5 SUMMARY table re-prints per-ward/per-town totals and
every one of them matches this transcription row for row;
(4) the printed grand total (8698/3680/4650/234/14/120) matches the
certified statewide governor.csv line (Teachout 3680, Cuomo 4650,
Credico 234) with county write-ins 14 and voids/blanks 120.

The report's rows are coarser than the general-election EDs (the
primary predates no redistricting -- the county simply reports
consolidated tabulation rows), so precinct labels are the report's own
WARDS/TOWNS column label plus DST number, emitted as '1ST WARD 1',
'CLAY 19', etc., matching the general CSV's naming style.  The 14
Governor write-ins (13 rows, no candidate names printed) are carried
in wisum with a _WI anchor, following the Ulster convention; they are
not emitted as rows.  The report's other contests are transcribed
elsewhere/TODO: LT GOVERNOR-DEMOCRATIC (pages 6-10), SHERIFF-
CONSERVATIVE (pages 14-19); CITY COURT JUDGE-DEMOCRATIC (pages 11-13)
is a City of Syracuse contest and is dropped.
"""
from ..model import CountyConfig, ParseResult
from collections import defaultdict

VOTES = [
    ('1ST WARD 1', (16, 46, 5, 0)), ('1ST WARD 3', (3, 32, 1, 0)),
    ('1ST WARD 4', (7, 14, 0, 0)),
    ('2ND WARD 1', (9, 13, 0, 0)), ('2ND WARD 2', (15, 19, 2, 0)),
    ('3RD WARD 1', (5, 23, 0, 0)), ('3RD WARD 3', (22, 53, 2, 0)),
    ('4TH WARD 1', (27, 31, 1, 0)), ('4TH WARD 4', (28, 51, 2, 0)),
    ('4TH WARD 5', (51, 45, 1, 0)), ('4TH WARD 8', (40, 51, 5, 0)),
    ('4TH WARD 9', (48, 70, 4, 0)),
    ('5TH WARD 1', (25, 26, 1, 0)), ('5TH WARD 2', (12, 34, 3, 0)),
    ('6TH WARD 1', (19, 56, 1, 0)), ('6TH WARD 2', (7, 17, 0, 0)),
    ('6TH WARD 3', (8, 48, 2, 0)),
    ('7TH WARD 1', (28, 46, 3, 0)),
    ('8TH WARD 1', (8, 29, 0, 0)), ('8TH WARD 2', (34, 41, 4, 0)),
    ('9TH WARD 1', (8, 12, 1, 0)), ('9TH WARD 5', (1, 22, 1, 0)),
    ('10TH WARD 2', (6, 17, 0, 0)),
    ('11TH WARD 1', (4, 12, 0, 0)), ('11TH WARD 2', (8, 33, 1, 0)),
    ('11TH WARD 4', (85, 89, 5, 1)), ('11TH WARD 7', (24, 59, 2, 0)),
    ('12TH WARD 1', (4, 53, 1, 0)), ('12TH WARD 4', (15, 56, 3, 0)),
    ('13TH WARD 3', (52, 36, 3, 2)), ('13TH WARD 5', (18, 32, 0, 0)),
    ('13TH WARD 6', (9, 55, 3, 0)), ('13TH WARD 7', (35, 80, 0, 0)),
    ('13TH WARD 9', (16, 51, 3, 0)),
    ('14TH WARD 2', (10, 29, 1, 0)), ('14TH WARD 3', (8, 47, 1, 0)),
    ('14TH WARD 4', (60, 52, 3, 0)), ('14TH WARD 9', (22, 81, 2, 0)),
    ('15TH WARD 2', (0, 37, 1, 0)),
    ('16TH WARD 1', (6, 3, 0, 0)), ('16TH WARD 2', (112, 59, 1, 0)),
    ('16TH WARD 4', (3, 49, 0, 1)),
    ('17TH WARD 1', (103, 82, 3, 1)), ('17TH WARD 3', (50, 32, 1, 0)),
    ('17TH WARD 4', (29, 41, 2, 0)), ('17TH WARD 5', (12, 33, 3, 0)),
    ('17TH WARD 7', (132, 132, 3, 0)), ('17TH WARD 10', (24, 90, 3, 0)),
    ('17TH WARD 11', (1, 20, 0, 0)), ('17TH WARD 13', (136, 114, 3, 0)),
    ('17TH WARD 17', (16, 29, 2, 0)),
    ('18TH WARD 1', (4, 33, 5, 0)), ('18TH WARD 2', (2, 38, 1, 0)),
    ('19TH WARD 1', (5, 54, 3, 0)), ('19TH WARD 5', (1, 19, 1, 0)),
    ('19TH WARD 6', (59, 43, 2, 0)),
    ('CAMILLUS 1', (8, 12, 0, 0)), ('CAMILLUS 2', (19, 6, 0, 1)),
    ('CAMILLUS 3', (13, 18, 1, 0)), ('CAMILLUS 4', (14, 26, 0, 0)),
    ('CAMILLUS 5', (10, 25, 1, 0)), ('CAMILLUS 8', (35, 33, 3, 0)),
    ('CAMILLUS 13', (15, 8, 0, 0)), ('CAMILLUS 14', (5, 11, 0, 0)),
    ('CAMILLUS 15', (15, 17, 0, 0)),
    ('CICERO 1', (5, 3, 0, 0)), ('CICERO 2', (18, 21, 0, 0)),
    ('CICERO 3', (7, 11, 0, 0)), ('CICERO 4', (7, 5, 2, 0)),
    ('CICERO 5', (8, 17, 0, 0)), ('CICERO 9', (14, 8, 1, 0)),
    ('CICERO 12', (21, 21, 5, 0)), ('CICERO 13', (14, 12, 1, 0)),
    ('CICERO 15', (19, 41, 2, 0)), ('CICERO 18', (8, 14, 1, 0)),
    ('CICERO 19', (18, 14, 1, 1)),
    ('CLAY 2', (13, 22, 1, 0)), ('CLAY 3', (15, 18, 1, 0)),
    ('CLAY 4', (14, 15, 2, 0)), ('CLAY 5', (19, 30, 0, 0)),
    ('CLAY 6', (33, 39, 2, 1)), ('CLAY 8', (10, 18, 1, 0)),
    ('CLAY 9', (15, 23, 0, 0)), ('CLAY 10', (25, 29, 3, 0)),
    ('CLAY 12', (20, 30, 2, 0)), ('CLAY 14', (14, 16, 1, 0)),
    ('CLAY 15', (21, 21, 2, 0)), ('CLAY 16', (11, 12, 0, 0)),
    ('CLAY 19', (4, 6, 0, 0)), ('CLAY 23', (12, 13, 0, 0)),
    ('CLAY 28', (17, 20, 2, 0)), ('CLAY 40', (8, 15, 0, 0)),
    ('DEWITT 1', (31, 16, 1, 0)), ('DEWITT 2', (69, 46, 3, 0)),
    ('DEWITT 3', (49, 33, 2, 0)), ('DEWITT 4', (38, 39, 0, 1)),
    ('DEWITT 7', (6, 11, 1, 0)), ('DEWITT 9', (10, 24, 1, 0)),
    ('DEWITT 10', (42, 34, 2, 0)), ('DEWITT 12', (22, 28, 3, 0)),
    ('DEWITT 13', (11, 18, 0, 0)), ('DEWITT 14', (35, 35, 4, 0)),
    ('DEWITT 15', (19, 15, 0, 0)), ('DEWITT 19', (21, 16, 1, 0)),
    ('ELBRIDGE 1', (11, 16, 1, 0)), ('ELBRIDGE 2', (11, 8, 1, 0)),
    ('FABIUS 1', (15, 12, 1, 0)),
    ('GEDDES 1', (28, 30, 3, 0)), ('GEDDES 2', (19, 13, 1, 0)),
    ('GEDDES 5', (15, 18, 4, 0)), ('GEDDES 6', (24, 33, 2, 0)),
    ('GEDDES 9', (10, 7, 2, 0)), ('GEDDES 16', (22, 15, 2, 0)),
    ('LAFAYETTE 1', (16, 10, 0, 0)), ('LAFAYETTE 3', (15, 7, 1, 0)),
    ('LYSANDER 1', (10, 12, 0, 0)), ('LYSANDER 2', (16, 8, 0, 0)),
    ('LYSANDER 4', (23, 10, 0, 0)), ('LYSANDER 5', (18, 14, 0, 0)),
    ('LYSANDER 6', (24, 21, 0, 0)), ('LYSANDER 8', (22, 12, 2, 0)),
    ('LYSANDER 12', (12, 15, 0, 0)), ('LYSANDER 16', (19, 13, 0, 0)),
    ('MANLIUS 1', (8, 5, 1, 2)), ('MANLIUS 2', (8, 14, 0, 0)),
    ('MANLIUS 3', (4, 12, 0, 0)), ('MANLIUS 4', (21, 28, 1, 0)),
    ('MANLIUS 5', (25, 13, 0, 0)), ('MANLIUS 6', (27, 27, 2, 0)),
    ('MANLIUS 8', (53, 32, 2, 1)), ('MANLIUS 9', (14, 33, 4, 0)),
    ('MANLIUS 13', (20, 15, 1, 0)), ('MANLIUS 14', (18, 19, 0, 0)),
    ('MANLIUS 18', (29, 21, 1, 0)), ('MANLIUS 26', (46, 26, 4, 1)),
    ('MANLIUS 27', (17, 14, 0, 0)), ('MANLIUS 31', (14, 14, 2, 0)),
    ('MARCELLUS 1', (39, 21, 2, 0)), ('MARCELLUS 3', (14, 23, 0, 0)),
    ('ONONDAGA 1', (8, 17, 0, 0)), ('ONONDAGA 2', (18, 11, 0, 0)),
    ('ONONDAGA 3', (27, 24, 2, 0)), ('ONONDAGA 4', (17, 21, 1, 0)),
    ('ONONDAGA 5', (15, 17, 1, 0)), ('ONONDAGA 6', (8, 3, 0, 0)),
    ('ONONDAGA 9', (12, 12, 1, 0)), ('ONONDAGA 13', (21, 27, 0, 0)),
    ('ONONDAGA 15', (19, 19, 2, 0)), ('ONONDAGA 18', (9, 16, 1, 0)),
    ('OTISCO 1', (19, 15, 1, 0)),
    ('POMPEY 1', (26, 11, 0, 0)), ('POMPEY 3', (19, 10, 1, 0)),
    ('POMPEY 5', (4, 8, 2, 0)),
    ('SALINA 1', (22, 24, 2, 0)), ('SALINA 2', (15, 20, 2, 0)),
    ('SALINA 3', (23, 18, 1, 0)), ('SALINA 5', (8, 15, 1, 0)),
    ('SALINA 6', (7, 18, 0, 0)), ('SALINA 7', (15, 24, 1, 0)),
    ('SALINA 8', (11, 10, 0, 0)), ('SALINA 10', (13, 22, 2, 0)),
    ('SALINA 14', (7, 6, 1, 0)), ('SALINA 15', (14, 24, 1, 0)),
    ('SALINA 16', (13, 16, 1, 0)), ('SALINA 18', (10, 8, 0, 0)),
    ('SALINA 23', (20, 30, 3, 0)),
    ('SKANEATELES 1', (43, 33, 1, 0)), ('SKANEATELES 4', (47, 22, 0, 0)),
    ('SKANEATELES 5', (11, 12, 0, 0)),
    ('SPAFFORD 1', (17, 15, 2, 0)),
    ('TULLY 1', (39, 16, 6, 1)),
    ('VAN BUREN 1', (8, 2, 2, 0)), ('VAN BUREN 2', (5, 11, 0, 0)),
    ('VAN BUREN 4', (15, 27, 0, 0)), ('VAN BUREN 5', (11, 10, 0, 1)),
    ('VAN BUREN 6', (17, 23, 1, 0)), ('VAN BUREN 9', (11, 8, 1, 0)),
]


def parse(cfg):
    """Emit the Governor-DEM rows; write-ins stay in wisum."""
    rows = []
    psum = defaultdict(int)
    wisum = defaultdict(int)
    for precinct, (t, c, cr, wi) in VOTES:
        for name, votes in (("Zephyr R. Teachout", t),
                            ("Andrew M. Cuomo", c),
                            ("Randy A. Credico", cr)):
            if votes:
                rows.append((precinct, "Governor", "", "DEM", name, votes))
                psum[("Governor", "", "DEM")] += votes
        wisum[("Governor", "")] += wi
    prec_order = list(dict.fromkeys(r[0] for r in rows))
    res = ParseResult(rows=rows, prec_order=prec_order)
    res.psum = psum
    res.wisum = wisum
    return res


_ANCHORS = {
    ("Governor", "", "DEM"): 3680 + 4650 + 234,   # 8564 -- certified line
    ("Governor", "", "_WI"): 14,                  # printed county write-ins
}

CONFIG = CountyConfig(
    county="Onondaga",
    slug="onondaga",
    engine="primary",
    date="20140909",
    election="primary",
    source="/Users/dwillis/code/openelections-sources-ny/2014/"
           "Onondaga NY PE 2014.pdf",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    parse=parse,
    writeins="named",
    engine_opts={},
)
