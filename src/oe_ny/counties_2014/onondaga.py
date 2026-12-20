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
not emitted as rows.  The report's LT GOVERNOR-DEMOCRATIC (pages 6-9)
is transcribed the same way and verified the same way: its rows tie
their whole-number column (all 177 rows), and the section's printed
WARD TOTAL row (4135/2221/1422/7/485), TOWN TOTAL row
(4563/2419/1790/15/339) and GRAND TOTAL row (8698/4640/3212/22/824)
equal this table's sums exactly (county write-ins 22).  The report's SHERIFF-CONSERVATIVE (pages 14-18, summary page 19)
is transcribed the same way and verified the same way; its rows tie
their whole-number column, and every one of the summary's ward and
town totals, the WARD TOTAL row (85/43/39/3/0), the TOWN TOTAL row
(603/238/353/10/2) and the GRAND TOTAL row (688/281/392/13/2) equal
this table's sums exactly (Shelley 281, write-in candidate Gene
Conway 392, other write-ins 13).  The Conservative section prints
several rows the Democratic tables omit -- CON-only enrollment EDs
(Clay 1/18/22/23/24/25/28/29/32/33/38/40, Fabius 2) -- and Salina
carries the county's 2 Voids/Blanks.  CITY COURT JUDGE-DEMOCRATIC
(pages 11-13) is a City of Syracuse contest and is dropped.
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


LT = [

# precinct: (Kathy C. Hochul, Timothy Wu, write-in)
# -- Lt Governor-DEM, pages 6-9; every row ties its whole-number
# column (B+C+D+Voids/Blanks = A), and the printed city WARD TOTAL
# row (4135/2221/1422/7/485), TOWN TOTAL row (4563/2419/1790/15/339)
# and GRAND TOTAL row (8698/4640/3212/22/824) equal the sums of this
# table exactly.
    ('1ST WARD 1', (42, 18, 0)),
    ('1ST WARD 3', (24, 8, 0)),
    ('1ST WARD 4', (12, 9, 0)),
    ('2ND WARD 1', (12, 8, 0)),
    ('2ND WARD 2', (15, 19, 0)),
    ('3RD WARD 1', (18, 6, 0)),
    ('3RD WARD 3', (43, 25, 0)),
    ('4TH WARD 1', (34, 20, 0)),
    ('4TH WARD 4', (41, 31, 0)),
    ('4TH WARD 5', (44, 41, 0)),
    ('4TH WARD 8', (55, 33, 0)),
    ('4TH WARD 9', (64, 45, 0)),
    ('5TH WARD 1', (26, 22, 0)),
    ('5TH WARD 2', (25, 15, 0)),
    ('6TH WARD 1', (41, 28, 0)),
    ('6TH WARD 2', (11, 8, 0)),
    ('6TH WARD 3', (38, 16, 0)),
    ('7TH WARD 1', (50, 24, 0)),
    ('8TH WARD 1', (26, 9, 0)),
    ('8TH WARD 2', (40, 29, 0)),
    ('9TH WARD 1', (13, 8, 0)),
    ('9TH WARD 5', (20, 4, 0)),
    ('10TH WARD 2', (15, 6, 0)),
    ('11TH WARD 1', (7, 7, 0)),
    ('11TH WARD 2', (26, 11, 1)),
    ('11TH WARD 4', (82, 74, 0)),
    ('11TH WARD 7', (59, 20, 2)),
    ('12TH WARD 1', (43, 7, 0)),
    ('12TH WARD 4', (51, 17, 0)),
    ('13TH WARD 3', (37, 43, 1)),
    ('13TH WARD 5', (33, 9, 0)),
    ('13TH WARD 6', (47, 13, 0)),
    ('13TH WARD 7', (73, 38, 0)),
    ('13TH WARD 9', (43, 23, 0)),
    ('14TH WARD 2', (19, 15, 0)),
    ('14TH WARD 3', (40, 9, 0)),
    ('14TH WARD 4', (55, 45, 0)),
    ('14TH WARD 9', (69, 21, 0)),
    ('15TH WARD 2', (28, 7, 0)),
    ('16TH WARD 1', (4, 4, 0)),
    ('16TH WARD 2', (62, 92, 0)),
    ('16TH WARD 4', (30, 10, 1)),
    ('17TH WARD 1', (83, 86, 1)),
    ('17TH WARD 3', (30, 42, 0)),
    ('17TH WARD 4', (30, 32, 0)),
    ('17TH WARD 5', (31, 13, 0)),
    ('17TH WARD 7', (148, 102, 1)),
    ('17TH WARD 10', (70, 33, 0)),
    ('17TH WARD 11', (17, 0, 0)),
    ('17TH WARD 13', (121, 113, 0)),
    ('17TH WARD 17', (28, 17, 0)),
    ('18TH WARD 1', (28, 6, 0)),
    ('18TH WARD 2', (26, 8, 0)),
    ('19TH WARD 1', (37, 17, 0)),
    ('19TH WARD 5', (13, 5, 0)),
    ('19TH WARD 6', (42, 51, 0)),
    ('CAMILLUS 1', (12, 8, 0)),
    ('CAMILLUS 2', (14, 12, 0)),
    ('CAMILLUS 3', (20, 11, 0)),
    ('CAMILLUS 4', (25, 10, 0)),
    ('CAMILLUS 5', (23, 12, 0)),
    ('CAMILLUS 8', (37, 29, 0)),
    ('CAMILLUS 13', (10, 10, 0)),
    ('CAMILLUS 14', (12, 4, 0)),
    ('CAMILLUS 15', (17, 14, 0)),
    ('CICERO 1', (3, 5, 0)),
    ('CICERO 2', (26, 14, 1)),
    ('CICERO 3', (16, 1, 0)),
    ('CICERO 4', (7, 5, 0)),
    ('CICERO 5', (16, 6, 1)),
    ('CICERO 9', (13, 7, 0)),
    ('CICERO 12', (28, 13, 0)),
    ('CICERO 13', (14, 9, 0)),
    ('CICERO 15', (39, 21, 0)),
    ('CICERO 18', (13, 10, 0)),
    ('CICERO 19', (17, 14, 1)),
    ('CLAY 2', (25, 8, 0)),
    ('CLAY 3', (17, 13, 0)),
    ('CLAY 4', (15, 14, 0)),
    ('CLAY 5', (23, 20, 1)),
    ('CLAY 6', (46, 25, 0)),
    ('CLAY 8', (14, 11, 1)),
    ('CLAY 9', (22, 14, 0)),
    ('CLAY 10', (34, 22, 0)),
    ('CLAY 12', (32, 17, 0)),
    ('CLAY 14', (18, 11, 0)),
    ('CLAY 15', (23, 17, 0)),
    ('CLAY 16', (14, 8, 0)),
    ('CLAY 19', (8, 2, 0)),
    ('CLAY 23', (18, 7, 0)),
    ('CLAY 28', (22, 13, 1)),
    ('CLAY 40', (16, 3, 0)),
    ('DEWITT 1', (22, 24, 0)),
    ('DEWITT 2', (53, 58, 0)),
    ('DEWITT 3', (43, 39, 0)),
    ('DEWITT 4', (39, 35, 0)),
    ('DEWITT 7', (12, 5, 0)),
    ('DEWITT 9', (20, 11, 1)),
    ('DEWITT 10', (38, 35, 1)),
    ('DEWITT 12', (35, 16, 0)),
    ('DEWITT 13', (16, 7, 0)),
    ('DEWITT 14', (42, 22, 0)),
    ('DEWITT 15', (15, 19, 0)),
    ('DEWITT 19', (15, 16, 1)),
    ('ELBRIDGE 1', (19, 8, 0)),
    ('ELBRIDGE 2', (10, 11, 0)),
    ('FABIUS 1', (14, 10, 0)),
    ('GEDDES 1', (41, 18, 0)),
    ('GEDDES 2', (13, 16, 0)),
    ('GEDDES 5', (21, 13, 0)),
    ('GEDDES 6', (29, 24, 0)),
    ('GEDDES 9', (15, 2, 0)),
    ('GEDDES 16', (23, 15, 0)),
    ('LAFAYETTE 1', (9, 17, 0)),
    ('LAFAYETTE 3', (10, 12, 0)),
    ('LYSANDER 1', (11, 11, 0)),
    ('LYSANDER 2', (10, 14, 0)),
    ('LYSANDER 4', (19, 14, 0)),
    ('LYSANDER 5', (11, 15, 0)),
    ('LYSANDER 6', (19, 24, 0)),
    ('LYSANDER 8', (16, 18, 0)),
    ('LYSANDER 12', (16, 8, 0)),
    ('LYSANDER 16', (13, 16, 0)),
    ('MANLIUS 1', (11, 3, 1)),
    ('MANLIUS 2', (12, 8, 0)),
    ('MANLIUS 3', (10, 6, 0)),
    ('MANLIUS 4', (27, 22, 0)),
    ('MANLIUS 5', (16, 18, 1)),
    ('MANLIUS 6', (28, 24, 2)),
    ('MANLIUS 8', (41, 45, 0)),
    ('MANLIUS 9', (37, 14, 0)),
    ('MANLIUS 13', (13, 22, 0)),
    ('MANLIUS 14', (18, 17, 0)),
    ('MANLIUS 18', (27, 23, 0)),
    ('MANLIUS 26', (41, 31, 0)),
    ('MANLIUS 27', (11, 17, 0)),
    ('MANLIUS 31', (16, 14, 0)),
    ('MARCELLUS 1', (33, 27, 0)),
    ('MARCELLUS 3', (21, 13, 0)),
    ('ONONDAGA 1', (19, 6, 0)),
    ('ONONDAGA 2', (11, 17, 0)),
    ('ONONDAGA 3', (29, 20, 0)),
    ('ONONDAGA 4', (25, 13, 0)),
    ('ONONDAGA 5', (16, 16, 0)),
    ('ONONDAGA 6', (5, 6, 0)),
    ('ONONDAGA 9', (13, 11, 0)),
    ('ONONDAGA 13', (23, 19, 0)),
    ('ONONDAGA 15', (19, 17, 1)),
    ('ONONDAGA 18', (15, 9, 0)),
    ('OTISCO 1', (18, 13, 0)),
    ('POMPEY 1', (10, 18, 1)),
    ('POMPEY 3', (9, 21, 0)),
    ('POMPEY 5', (9, 5, 0)),
    ('SALINA 1', (22, 20, 0)),
    ('SALINA 2', (23, 13, 0)),
    ('SALINA 3', (17, 21, 0)),
    ('SALINA 5', (17, 6, 0)),
    ('SALINA 6', (16, 6, 0)),
    ('SALINA 7', (30, 10, 0)),
    ('SALINA 8', (13, 7, 0)),
    ('SALINA 10', (19, 17, 0)),
    ('SALINA 14', (7, 6, 0)),
    ('SALINA 15', (20, 16, 0)),
    ('SALINA 16', (19, 10, 0)),
    ('SALINA 18', (11, 7, 0)),
    ('SALINA 23', (30, 19, 0)),
    ('SKANEATELES 1', (35, 38, 0)),
    ('SKANEATELES 4', (29, 35, 0)),
    ('SKANEATELES 5', (13, 10, 0)),
    ('SPAFFORD 1', (15, 13, 0)),
    ('TULLY 1', (24, 28, 0)),
    ('VAN BUREN 1', (7, 3, 0)),
    ('VAN BUREN 2', (11, 2, 0)),
    ('VAN BUREN 4', (27, 9, 0)),
    ('VAN BUREN 5', (12, 9, 0)),
    ('VAN BUREN 6', (29, 10, 0)),
    ('VAN BUREN 9', (12, 7, 0)),]


# precinct: (Toby Shelley, Gene Conway (write-in), other write-in)
# -- SHERIFF-CONSERVATIVE, pages 14-18; every row ties its whole-
# number column, and the page-19 summary matches this table exactly:
# all 19 ward totals, the printed WARD TOTAL row (85/43/39/3/0),
# all 19 town totals, the TOWN TOTAL row (603/238/353/10/2) and the
# GRAND TOTAL row (688/281/392/13/2).  The Conservative table also
# prints whole rows the Democratic tables omit (CLAY 1/18/22/23/24/
# 25/28/29/32/33/38/40, FABIUS 2 -- CON-only enrollment), all-zero
# rows included; the two all-zero ones contribute nothing.  Salina
# carries the county's 2 Voids/Blanks.
SHERIFF = [
    ('11TH WARD 2', (2, 0, 0)),
    ('11TH WARD 4', (0, 5, 0)),
    ('11TH WARD 7', (1, 3, 0)),
    ('13TH WARD 3', (0, 1, 0)),
    ('13TH WARD 5', (2, 1, 0)),
    ('13TH WARD 7', (5, 2, 0)),
    ('13TH WARD 9', (0, 1, 3)),
    ('14TH WARD 2', (0, 1, 0)),
    ('14TH WARD 9', (1, 0, 0)),
    ('16TH WARD 4', (1, 0, 0)),
    ('17TH WARD 1', (3, 0, 0)),
    ('17TH WARD 13', (0, 1, 0)),
    ('17TH WARD 4', (1, 0, 0)),
    ('17TH WARD 7', (2, 0, 0)),
    ('19TH WARD 6', (1, 0, 0)),
    ('1ST WARD 1', (4, 3, 0)),
    ('2ND WARD 1', (1, 0, 0)),
    ('3RD WARD 3', (1, 1, 0)),
    ('4TH WARD 1', (5, 6, 0)),
    ('4TH WARD 4', (2, 3, 0)),
    ('4TH WARD 5', (2, 3, 0)),
    ('4TH WARD 8', (2, 2, 0)),
    ('4TH WARD 9', (1, 2, 0)),
    ('5TH WARD 1', (0, 1, 0)),
    ('5TH WARD 2', (1, 1, 0)),
    ('6TH WARD 2', (1, 0, 0)),
    ('6TH WARD 3', (0, 1, 0)),
    ('7TH WARD 1', (2, 1, 0)),
    ('8TH WARD 1', (2, 0, 0)),
    ('CAMILLUS 1', (1, 4, 0)),
    ('CAMILLUS 13', (1, 1, 0)),
    ('CAMILLUS 14', (0, 1, 0)),
    ('CAMILLUS 15', (2, 4, 0)),
    ('CAMILLUS 2', (3, 6, 0)),
    ('CAMILLUS 3', (2, 2, 0)),
    ('CAMILLUS 4', (8, 7, 0)),
    ('CAMILLUS 5', (7, 4, 0)),
    ('CAMILLUS 8', (2, 5, 0)),
    ('CICERO 1', (1, 2, 0)),
    ('CICERO 13', (2, 4, 0)),
    ('CICERO 15', (0, 10, 0)),
    ('CICERO 18', (0, 3, 0)),
    ('CICERO 19', (1, 3, 0)),
    ('CICERO 2', (1, 2, 0)),
    ('CICERO 3', (3, 2, 0)),
    ('CICERO 4', (3, 6, 0)),
    ('CICERO 5', (4, 1, 1)),
    ('CICERO 9', (2, 2, 0)),
    ('CLAY 10', (5, 2, 0)),
    ('CLAY 12', (1, 0, 0)),
    ('CLAY 14', (1, 2, 0)),
    ('CLAY 15', (1, 1, 0)),
    ('CLAY 18', (1, 0, 0)),
    ('CLAY 19', (3, 3, 0)),
    ('CLAY 2', (2, 0, 0)),
    ('CLAY 22', (0, 3, 0)),
    ('CLAY 23', (0, 2, 0)),
    ('CLAY 24', (1, 1, 0)),
    ('CLAY 25', (1, 0, 0)),
    ('CLAY 28', (1, 1, 0)),
    ('CLAY 29', (2, 2, 0)),
    ('CLAY 3', (0, 1, 0)),
    ('CLAY 32', (1, 3, 0)),
    ('CLAY 38', (3, 1, 0)),
    ('CLAY 4', (2, 1, 0)),
    ('CLAY 40', (2, 2, 0)),
    ('CLAY 5', (5, 5, 0)),
    ('CLAY 6', (2, 4, 0)),
    ('CLAY 8', (1, 2, 0)),
    ('CLAY 9', (4, 2, 2)),
    ('DEWITT 1', (1, 9, 0)),
    ('DEWITT 10', (2, 1, 0)),
    ('DEWITT 12', (0, 12, 0)),
    ('DEWITT 13', (3, 7, 0)),
    ('DEWITT 14', (4, 1, 0)),
    ('DEWITT 15', (0, 5, 0)),
    ('DEWITT 19', (0, 5, 1)),
    ('DEWITT 2', (1, 6, 0)),
    ('DEWITT 3', (4, 10, 0)),
    ('DEWITT 4', (0, 5, 0)),
    ('DEWITT 7', (0, 2, 0)),
    ('DEWITT 9', (1, 7, 0)),
    ('ELBRIDGE 1', (2, 3, 0)),
    ('ELBRIDGE 2', (3, 4, 1)),
    ('FABIUS 1', (1, 0, 0)),
    ('FABIUS 2', (0, 2, 0)),
    ('GEDDES 1', (8, 6, 0)),
    ('GEDDES 16', (1, 5, 1)),
    ('GEDDES 2', (0, 2, 1)),
    ('GEDDES 5', (5, 3, 0)),
    ('GEDDES 6', (1, 3, 0)),
    ('GEDDES 9', (2, 0, 0)),
    ('LAFAYETTE 1', (2, 0, 0)),
    ('LAFAYETTE 3', (1, 0, 0)),
    ('LYSANDER 1', (8, 3, 1)),
    ('LYSANDER 16', (4, 1, 0)),
    ('LYSANDER 2', (3, 0, 0)),
    ('LYSANDER 4', (1, 0, 0)),
    ('LYSANDER 5', (1, 0, 0)),
    ('LYSANDER 6', (6, 0, 0)),
    ('LYSANDER 8', (4, 1, 0)),
    ('MANLIUS 1', (2, 4, 0)),
    ('MANLIUS 13', (1, 2, 1)),
    ('MANLIUS 14', (0, 1, 0)),
    ('MANLIUS 18', (2, 5, 0)),
    ('MANLIUS 2', (2, 4, 1)),
    ('MANLIUS 26', (3, 2, 0)),
    ('MANLIUS 3', (0, 2, 0)),
    ('MANLIUS 31', (0, 1, 0)),
    ('MANLIUS 4', (1, 0, 0)),
    ('MANLIUS 5', (1, 0, 0)),
    ('MANLIUS 6', (0, 4, 0)),
    ('MANLIUS 8', (1, 3, 0)),
    ('MANLIUS 9', (3, 3, 0)),
    ('MARCELLUS 1', (7, 7, 0)),
    ('MARCELLUS 3', (1, 1, 0)),
    ('ONONDAGA 1', (1, 15, 0)),
    ('ONONDAGA 13', (0, 5, 0)),
    ('ONONDAGA 15', (0, 5, 0)),
    ('ONONDAGA 2', (3, 4, 0)),
    ('ONONDAGA 3', (2, 7, 0)),
    ('ONONDAGA 4', (1, 1, 0)),
    ('ONONDAGA 6', (2, 6, 0)),
    ('ONONDAGA 9', (0, 1, 0)),
    ('OTISCO 1', (5, 5, 0)),
    ('POMPEY 1', (2, 1, 0)),
    ('POMPEY 5', (3, 3, 0)),
    ('SALINA 1', (2, 4, 0)),
    ('SALINA 10', (1, 1, 0)),
    ('SALINA 14', (2, 5, 0)),
    ('SALINA 15', (3, 1, 0)),
    ('SALINA 16', (2, 0, 0)),
    ('SALINA 18', (2, 3, 0)),
    ('SALINA 2', (7, 1, 0)),
    ('SALINA 23', (1, 7, 0)),
    ('SALINA 3', (0, 1, 0)),
    ('SALINA 5', (1, 2, 0)),
    ('SALINA 6', (0, 2, 0)),
    ('SALINA 7', (0, 1, 0)),
    ('SKANEATELES 1', (1, 4, 0)),
    ('SKANEATELES 4', (1, 0, 0)),
    ('SPAFFORD 1', (1, 1, 0)),
    ('TULLY 1', (4, 1, 0)),
    ('VAN BUREN 1', (1, 3, 0)),
    ('VAN BUREN 2', (2, 7, 0)),
    ('VAN BUREN 4', (3, 2, 0)),
    ('VAN BUREN 5', (2, 2, 0)),
    ('VAN BUREN 6', (6, 3, 0)),
    ('VAN BUREN 9', (2, 0, 0)),
]




def parse(cfg):
    """Emit the Governor and Lt Governor DEM rows; write-ins stay in wisum."""
    rows = []
    psum = defaultdict(int)
    wisum = defaultdict(int)
    lt_by_p = dict(LT)
    for precinct, (t, c, cr, wi) in VOTES:
        for name, votes in (("Zephyr R. Teachout", t),
                            ("Andrew M. Cuomo", c),
                            ("Randy A. Credico", cr)):
            if votes:
                rows.append((precinct, "Governor", "", "DEM", name, votes))
                psum[("Governor", "", "DEM")] += votes
        wisum[("Governor", "")] += wi
        h, wu, lwi = lt_by_p[precinct]
        for name, votes in (("Kathy C. Hochul", h),
                            ("Timothy Wu", wu)):
            if votes:
                rows.append((precinct, "Lieutenant Governor", "", "DEM",
                             name, votes))
                psum[("Lieutenant Governor", "", "DEM")] += votes
        wisum[("Lieutenant Governor", "")] += lwi
    for precinct, (sh, con, wi) in SHERIFF:
        for name, votes in (("Toby Shelley", sh),
                            ("Gene Conway", con)):
            if votes:
                rows.append((precinct, "Sheriff", "", "CON", name, votes))
                psum[("Sheriff", "", "CON")] += votes
        wisum[("Sheriff", "")] += wi
    prec_order = list(dict.fromkeys(r[0] for r in rows))
    res = ParseResult(rows=rows, prec_order=prec_order)
    res.psum = psum
    res.wisum = wisum
    return res


_ANCHORS = {
    ("Governor", "", "DEM"): 3680 + 4650 + 234,   # 8564 -- certified line
    ("Governor", "", "_WI"): 14,                  # printed county write-ins
    ("Lieutenant Governor", "", "DEM"): 4640 + 3212,  # 7852 -- printed total
    ("Lieutenant Governor", "", "_WI"): 22,       # printed county write-ins
    ("Sheriff", "", "CON"): 281 + 392,            # 673 -- printed grand total
    ("Sheriff", "", "_WI"): 13,                   # printed county write-ins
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
