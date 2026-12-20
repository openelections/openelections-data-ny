"""Ulster County -- 2014 state primary, image-transcribed typeset PDF.

The county's official results are a 25-page typeset report whose text
layer is unreliable (rendered geometry disagrees with the visible tables),
so the contests were transcribed from rendered page images (the
OCR-by-Claude convention) and verified cell-by-cell: every ED row ties its
candidate votes to its total-votes row, and each contest's sums match the
printed COUNTY TOTAL row (Governor 4680/2018/186/105/10/6 = 7005,
Lieutenant Governor 2178/4530/280/11/6) AND the certified statewide
governor.csv line (Teachout 4680, Cuomo 2018, Credico 186).  The machine
row and the Affidavit/Absentee row of each ED are merged into one per-ED
row.  The same transcription was later extended to the two remaining
Ulster contests: Member of Assembly 101st District REP (Farber/Tenney;
Affidavit rows merged, column sums = printed TOTAL 80/316 -> 396) and
the write-in-only State Senate 46th GREEN line (write-in rows; column
sums = printed TOTAL 39 write-ins + 3 blanks + 8 voids = 50; the source
names the write-ins county-level only -- Tkacyk 36, Teachout 2,
Craine 1 -- so per-ED rows carry a generic 'Write-in').  Family Court
Judge on three party lines is county-level and not transcribed.
"""
from ..model import CountyConfig, ParseResult

GOV = [

    ('Kingston Ward 1-1,2,3', (78, 37, 4, 4, 1, 0)),
    ('Kingston Ward 2-1,2', (45, 34, 0, 3, 0, 0)),
    ('Kingston Ward 2-3', (22, 24, 3, 1, 1, 0)),
    ('Kingston Ward 3-1,2,3', (109, 72, 4, 4, 0, 0)),
    ('Kingston Ward 4-1,2', (24, 66, 1, 7, 1, 0)),
    ('Kingston Ward 5-1,2,3', (47, 44, 3, 5, 1, 1)),
    ('Kingston Ward 6-1', (28, 28, 3, 0, 0, 0)),
    ('Kingston Ward 6-2,3', (24, 36, 4, 5, 0, 0)),
    ('Kingston Ward 7-1,2,3', (52, 39, 1, 3, 0, 1)),
    ('Kingston Ward 8-1,2,3', (60, 52, 6, 12, 0, 0)),
    ('Kingston Ward 9-1,2,3', (81, 60, 4, 4, 0, 0)),
    ('Denning 1', (7, 5, 3, 0, 0, 0)),
    ('Denning 2', (6, 4, 1, 0, 0, 0)),
    ('Esopus 1,2,5,6', (86, 57, 5, 1, 0, 0)),
    ('Esopus 3', (36, 15, 1, 1, 0, 0)),
    ('Esopus 4', (48, 8, 1, 1, 0, 0)),
    ('Esopus 7', (35, 7, 1, 0, 0, 0)),
    ('Gardiner 1,3', (136, 20, 5, 0, 0, 0)),
    ('Gardiner 2,4', (79, 20, 5, 1, 0, 0)),
    ('Hardenburgh 1,2', (6, 2, 0, 0, 0, 0)),
    ('Hurley 1,3,5,7', (137, 57, 3, 1, 0, 0)),
    ('Hurley 2,4,6,8', (103, 33, 4, 5, 0, 0)),
    ('Kingston, Town 1', (16, 10, 2, 1, 0, 0)),
    ('Lloyd 1,7', (61, 16, 0, 0, 0, 0)),
    ('Lloyd 2,3,4', (46, 41, 1, 0, 1, 0)),
    ('Lloyd 5,6', (29, 34, 1, 0, 0, 0)),
    ('Marbletown 1,7', (99, 26, 1, 0, 0, 0)),
    ('Marbletown 2', (36, 8, 0, 2, 0, 0)),
    ('Marbletown 3,5', (80, 33, 2, 2, 0, 0)),
    ('Marbletown 4', (41, 7, 2, 0, 0, 0)),
    ('Marbletown 6', (48, 15, 1, 0, 0, 1)),
    ('Marlborough 1,2,3', (24, 27, 3, 0, 0, 0)),
    ('Marlborough 4,5,6', (30, 40, 1, 0, 1, 0)),
    ('New Paltz 1,5', (181, 47, 3, 1, 0, 0)),
    ('New Paltz 2,3,7,10', (165, 40, 4, 2, 0, 0)),
    ('New Paltz 4,6,8', (208, 22, 1, 1, 1, 0)),
    ('New Paltz 9', (3, 1, 0, 0, 0, 0)),
    ('Olive 1', (43, 12, 0, 0, 0, 0)),
    ('Olive 2', (43, 6, 2, 0, 0, 0)),
    ('Olive 3', (40, 13, 2, 0, 0, 0)),
    ('Olive 4', (43, 14, 4, 1, 0, 0)),
    ('Olive 5', (39, 23, 1, 1, 0, 1)),
    ('Plattekill 1,3', (27, 19, 0, 0, 0, 0)),
    ('Plattekill 2,4', (20, 23, 4, 0, 0, 0)),
    ('Plattekill 3,6', (20, 20, 1, 0, 0, 0)),
    ('Rochester 1,5', (73, 17, 3, 1, 0, 0)),
    ('Rochester 2', (25, 14, 2, 0, 0, 0)),
    ('Rochester 3', (27, 12, 3, 0, 0, 0)),
    ('Rochester 4', (50, 10, 5, 0, 0, 0)),
    ('Rosendale 1,2,3,4,5', (321, 59, 7, 1, 0, 0)),
    ('Saugerties 1,2,3,4,14', (118, 50, 3, 3, 0, 0)),
    ('Saugerties 5,9,15,16', (176, 51, 7, 1, 0, 0)),
    ('Saugerties 6', (36, 9, 3, 2, 0, 0)),
    ('Saugerties 7', (12, 4, 1, 0, 0, 0)),
    ('Saugerties 8,11,12,13', (80, 46, 7, 3, 0, 0)),
    ('Saugerties 10', (15, 10, 0, 1, 0, 0)),
    ('Shandaken 1', (60, 20, 3, 2, 0, 0)),
    ('Shandaken 2', (15, 9, 1, 0, 0, 0)),
    ('Shandaken 3', (22, 9, 2, 0, 0, 0)),
    ('Shandaken 4', (35, 4, 1, 0, 0, 0)),
    ('Shawangunk 1,2,6', (33, 23, 3, 1, 0, 0)),
    ('Shawangunk 3,5,7', (45, 13, 2, 0, 0, 0)),
    ('Shawangunk 4', (13, 2, 1, 1, 1, 0)),
    ('Ulster 1,2,11', (53, 40, 5, 3, 1, 0)),
    ('Ulster 3,12', (24, 15, 0, 0, 0, 0)),
    ('Ulster 4', (3, 5, 1, 1, 0, 0)),
    ('Ulster 5,8,9,10', (46, 47, 5, 5, 0, 0)),
    ('Ulster 6,13', (47, 34, 3, 1, 0, 0)),
    ('Ulster 7,14', (27, 15, 3, 1, 0, 0)),
    ('Wawarsing 1,2,3,4,10', (51, 55, 5, 3, 0, 0)),
    ('Wawarsing 5', (11, 6, 0, 0, 0, 0)),
    ('Wawarsing 6', (15, 9, 1, 0, 0, 1)),
    ('Wawarsing 7,8,9', (38, 35, 5, 0, 0, 0)),
    ('Wawarsing 11', (8, 4, 0, 0, 0, 0)),
    ('Wawarsing 12', (11, 7, 2, 0, 0, 0)),
    ('Woodstock 1,4,7,8', (254, 78, 2, 4, 1, 0)),
    ('Woodstock 2', (66, 15, 0, 0, 0, 0)),
    ('Woodstock 3,6', (128, 40, 1, 1, 0, 1)),
    ('Woodstock 5,9', (151, 34, 1, 1, 0, 0)),
]

LT = [
    ('Kingston Ward 1-1,2,3', (29, 88, 5, 0, 2)),
    ('Kingston Ward 2-1,2', (30, 48, 4, 0, 0)),
    ('Kingston Ward 2-3', (24, 21, 5, 1, 0)),
    ('Kingston Ward 3-1,2,3', (61, 114, 14, 0, 0)),
    ('Kingston Ward 4-1,2', (63, 24, 10, 1, 1)),
    ('Kingston Ward 5-1,2,3', (42, 50, 7, 1, 1)),
    ('Kingston Ward 6-1', (30, 29, 0, 0, 0)),
    ('Kingston Ward 6-2,3', (39, 24, 6, 0, 0)),
    ('Kingston Ward 7-1,2,3', (37, 48, 11, 0, 0)),
    ('Kingston Ward 8-1,2,3', (45, 66, 19, 0, 0)),
    ('Kingston Ward 9-1,2,3', (55, 88, 6, 0, 0)),
    ('Denning 1', (6, 8, 1, 0, 0)),
    ('Denning 2', (4, 7, 0, 0, 0)),
    ('Esopus 1,2,5,6', (62, 82, 5, 0, 0)),
    ('Esopus 3', (13, 39, 1, 0, 0)),
    ('Esopus 4', (9, 47, 2, 0, 0)),
    ('Esopus 7', (7, 35, 1, 0, 0)),
    ('Gardiner 1,3', (40, 119, 2, 0, 0)),
    ('Gardiner 2,4', (20, 77, 8, 0, 0)),
    ('Hardenburgh 1,2', (3, 5, 0, 0, 0)),
    ('Hurley 1,3,5,7', (61, 133, 4, 0, 0)),
    ('Hurley 2,4,6,8', (30, 103, 12, 0, 0)),
    ('Kingston, Town 1', (12, 15, 2, 0, 0)),
    ('Lloyd 1,7', (22, 52, 3, 0, 0)),
    ('Lloyd 2,3,4', (41, 43, 4, 1, 0)),
    ('Lloyd 5,6', (35, 25, 4, 0, 0)),
    ('Marbletown 1,7', (29, 97, 0, 0, 0)),
    ('Marbletown 2', (13, 31, 2, 0, 0)),
    ('Marbletown 3,5', (37, 76, 4, 0, 0)),
    ('Marbletown 4', (9, 38, 3, 0, 0)),
    ('Marbletown 6', (24, 40, 1, 0, 0)),
    ('Marlborough 1,2,3', (22, 31, 1, 0, 0)),
    ('Marlborough 4,5,6', (37, 31, 3, 1, 0)),
    ('New Paltz 1,5', (67, 161, 4, 0, 0)),
    ('New Paltz 2,3,7,10', (48, 153, 10, 0, 0)),
    ('New Paltz 4,6,8', (31, 196, 5, 1, 0)),
    ('New Paltz 9', (2, 1, 1, 0, 0)),
    ('Olive 1', (16, 37, 2, 0, 0)),
    ('Olive 2', (7, 44, 0, 0, 0)),
    ('Olive 3', (12, 42, 1, 0, 0)),
    ('Olive 4', (21, 40, 1, 0, 0)),
    ('Olive 5', (22, 41, 1, 1, 0)),
    ('(cut: Plattekill 1,5)', (22, 22, 2, 0, 0)),
    ('Plattekill 2,4', (23, 24, 0, 0, 0)),
    ('Plattekill 3,6', (16, 24, 1, 0, 0)),
    ('Rochester 1,5', (23, 68, 3, 0, 0)),
    ('Rochester 2', (20, 21, 0, 0, 0)),
    ('Rochester 3', (13, 29, 0, 0, 0)),
    ('Rochester 4', (16, 48, 1, 0, 0)),
    ('Rosendale 1,2,3,4,5', (75, 300, 11, 1, 1)),
    ('Saugerties 1,2,3,4,14', (55, 111, 8, 0, 0)),
    ('Saugerties 5,9,15,16', (57, 171, 7, 0, 0)),
    ('Saugerties 6', (14, 34, 2, 0, 0)),
    ('Saugerties 7', (5, 12, 0, 0, 0)),
    ('Saugerties 8,11,12,13', (50, 81, 5, 0, 0)),
    ('Saugerties 10', (9, 17, 0, 0, 0)),
    ('Shandaken 1', (23, 60, 2, 0, 0)),
    ('Shandaken 2', (9, 15, 1, 0, 0)),
    ('Shandaken 3', (10, 22, 1, 0, 0)),
    ('Shandaken 4', (4, 36, 0, 0, 0)),
    ('Shawangunk 1,2,6', (25, 35, 0, 0, 0)),
    ('Shawangunk 3,5,7', (16, 41, 3, 0, 0)),
    ('Shawangunk 4', (6, 11, 0, 1, 0)),
    ('(cut: Ulster 1,2,11)', (35, 64, 2, 1, 0)),
    ('Ulster 3,12', (10, 28, 1, 0, 0)),
    ('Ulster 4', (4, 5, 1, 0, 0)),
    ('Ulster 5,8,9,10', (47, 47, 9, 0, 0)),
    ('Ulster 6,13', (29, 49, 7, 0, 0)),
    ('Ulster 7,14', (24, 19, 3, 0, 0)),
    ('Wawarsing 1,2,3,4,10', (56, 51, 7, 0, 0)),
    ('Wawarsing 5', (7, 9, 1, 0, 0)),
    ('Wawarsing 6', (6, 19, 0, 0, 1)),
    ('Wawarsing 7,8,9', (36, 41, 1, 0, 0)),
    ('Wawarsing 11', (6, 6, 0, 0, 0)),
    ('Wawarsing 12', (5, 13, 2, 0, 0)),
    ('Woodstock 1,4,7,8', (97, 232, 10, 0, 0)),
    ('Woodstock 2', (15, 63, 3, 0, 0)),
    ('Woodstock 3,6', (50, 117, 4, 0, 0)),
    ('Woodstock 5,9', (43, 136, 8, 0, 0)),
]


# precinct: (Farber, Tenney) -- AD-101 REP, Affidavit rows merged in
AD101 = [
    ('Denning 1', (1, 14)),
    ('Denning 2', (0, 6)),
    ('Hardenburgh 1,2', (3, 8)),      # machine (0,6) + Aff (3,2)
    ('Shawangunk 1,2,6', (32, 72)),   # (29,65) + Aff (3,7)
    ('Shawangunk 3,5,7', (14, 86)),   # (9,84) + Aff (5,2)
    ('Shawangunk 4', (5, 23)),        # (3,22) + Aff (2,1)
    ('Wawarsing 1,2,3,4,10', (9, 35)),  # (9,34) + Aff (0,1)
    ('Wawarsing 5', (4, 18)),         # (4,14) + Aff (0,4)
    ('Wawarsing 6', (1, 14)),         # (1,12) + Aff (0,2)
    ('Wawarsing 7,8,9', (9, 28)),     # (8,22) + Aff (1,6)
    ('Wawarsing 11', (0, 4)),         # (0,1) + Aff (0,3)
    ('Wawarsing 12', (2, 8)),         # (2,7) + Aff (0,1)
]

# precinct: write-in votes -- State Senate 46 GRE (write-in-only line;
# rows printing only Blanks/Voids carry none and are omitted)
SEN46_GRE_WI = [
    ('Kingston Ward 1-1,2,3', 1),
    ('Kingston Ward 2-1,2', 4),
    ('Kingston Ward 5-1,2,3', 1),
    ('Kingston Ward 6-1', 1),
    ('Kingston Ward 8-1,2,3', 3),
    ('Esopus 1,2,5,6', 1),
    ('Esopus 7', 3),
    ('Hurley 1,3,5,7', 1),            # Affidavit/Absentee row (machine 0)
    ('Hurley 2,4,6,8', 5),
    ('Lloyd 1,7', 1),
    ('Marbletown 1,7', 1),
    ('Marbletown 4', 3),
    ('Marbletown 6', 1),
    ('Saugerties 1,2,3,4,14', 1),
    ('Saugerties 5,9,15,16', 3),
    ('Saugerties 6', 1),
    ('Ulster 5,8,9,10', 2),
    ('Woodstock 1,4,7,8', 2),
    ('Woodstock 3,6', 1),
    ('Woodstock 5,9', 3),
]


GOV_TOTALS = (4680, 2018, 186, 105, 10, 6)   # source & certified
LT_TOTALS = (2178, 4530, 280, 11, 6)         # source


def parse(cfg):
    """Rows from the transcription; the certified governor line is the anchor."""
    from collections import defaultdict
    rows = []
    psum = defaultdict(int)
    wisum = defaultdict(int)
    for precinct, (t, c, cr, b, v, w) in GOV:
        for name, party, votes in (("Zephyr R. Teachout", "DEM", t),
                                   ("Andrew M. Cuomo", "DEM", c),
                                   ("Randy A. Credico", "DEM", cr)):
            if votes:
                rows.append((precinct, "Governor", "", party, name, votes))
                psum[("Governor", "", party)] += votes
    for precinct, (h, wu, b, v, w) in LT:
        for name, party, votes in (("Kathy C. Hochul", "DEM", h),
                                   ("Timothy Wu", "DEM", wu)):
            if votes:
                rows.append((precinct, "Lieutenant Governor", "", party, name,
                             votes))
                psum[("Lieutenant Governor", "", party)] += votes
    for precinct, (far, ten) in AD101:
        for name, votes in (("Christopher P. Farber", far),
                            ("Claudia Tenney", ten)):
            if votes:
                rows.append((precinct, "Member of Assembly", "101", "REP",
                             name, votes))
                psum[("Member of Assembly", "101", "REP")] += votes
    for precinct, wi in SEN46_GRE_WI:
        wisum[("State Senate", "46")] += wi
        rows.append((precinct, "State Senate", "46", "GRE", "Write-in", wi))
    prec_order = list(dict.fromkeys(r[0] for r in rows))
    res = ParseResult(rows=rows, prec_order=prec_order)
    res.psum = psum
    res.wisum = wisum
    return res


_ANCHORS = {
    ("Governor", "", "DEM"): 4680 + 2018 + 186,       # 6884 -- certified line
    ("Lieutenant Governor", "", "DEM"): 2178 + 4530,  # 6708
    ("Member of Assembly", "101", "REP"): 80 + 316,   # 396 -- source TOTAL
    ("State Senate", "46", "_WI"): 39,                # source TOTAL write-ins
}

CONFIG = CountyConfig(
    county="Ulster",
    slug="ulster",
    engine="primary",
    date="20140909",
    election="primary",
    source="/Users/dwillis/code/openelections-sources-ny/2014/"
           "Ulster NY 2014-Official-Primary-Results.pdf",
    office_order=[],
    cand={},
    anchors=_ANCHORS,
    parse=parse,
    writeins="named",
    engine_opts={},
)
