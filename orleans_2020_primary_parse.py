"""Rebuild 2020/counties/20200623__ny__primary__orleans__precinct.csv from the
three Orleans 2020 primary result PDFs (text-layer, one PDF per party-book).

The committed file's REP race rows were mangled and the LIB race rows were
column-misaligned (each block emitted one row per town cycling through the
choice columns), and several contests (County Clerk, four Republican County
Committee races, the Libertarian State Committee race, the Democratic
Delegates race) were missing entirely.  This script reparses every page.

Each contest table: candidate name headers over aligned party-code columns
('REP'/'LBT'/'DEM'), then 'Town of X ...' rows and a TOTAL row.  Wrapped
candidate names are assembled to columns by x-centre via the party-code row.
Some contests run to a continuation page: page 1 carries the first chunk of
candidate columns, page 2 the rest plus Undervotes/Overvotes/Write-ins/Total
(all as bare number rows, towns in page-1 order).  The two pagesets are
concatenated per row.  Every row and TOTAL is arithmetically checked.
"""
import csv
import re
import sys

import pdfplumber

SRC = "/Users/dwillis/code/openelections-sources-ny/2020"
OUT = "2020/counties/20200623__ny__primary__orleans__precinct.csv"

HEADERS = ["county", "precinct", "office", "district", "party", "candidate", "votes"]
NON_NAME = {"ED", "Undervotes", "Overvotes", "Write-ins", "Total", "Votes"}
LABELS = ("REP", "LBT", "DEM", "ED", "Undervotes", "Overvotes", "Write-ins",
          "Total", "Votes")


def word_rows(page):
    words = page.extract_words(keep_blank_chars=False)
    rows = {}
    for w in words:
        rows.setdefault(round(w["top"] / 3), []).append(w)
    return [(y, sorted(vs, key=lambda w: w["x0"])) for y, vs in sorted(rows.items())]


def xcenter(w):
    return w["x0"] + (w["x1"] - w["x0"]) / 2


def prec_to_label(prec):
    p = re.sub(r"\s+", " ", " ".join(prec)).strip()
    p = p.replace("1, 2 ,4", "1,2,4")
    p = p.replace("1, 3-7", "1,3-7")
    return p


def parse_pageset(page_rows, i):
    """Parse one contest tablesat starting at title row index i on one page.

    Returns (names, rows, next_index); rows are (precinct|'TOTAL', [numbers])
    in page order; continuation rows have precinct None.
    """
    code_idx = next(k for k in range(i + 1, len(page_rows))
                    if page_rows[k][1]
                    and any(w["text"] in ("REP", "LBT", "DEM")
                            for w in page_rows[k][1])
                    and all(w["text"] in LABELS for w in page_rows[k][1]))
    centers = [xcenter(w) for w in page_rows[code_idx][1]
               if w["text"] in ("REP", "LBT", "DEM")]

    cols = [[] for _ in centers]
    for k in range(i + 1, code_idx):
        for w in page_rows[k][1]:
            if w["text"] in NON_NAME:
                continue
            j = min(range(len(centers)), key=lambda c: abs(centers[c] - xcenter(w)))
            cols[j].append(w["text"])
    names = [" ".join(c).strip() for c in cols]

    data, k = [], code_idx + 1
    while k < len(page_rows):
        t = page_rows[k][1]
        toks = [w["text"] for w in t]
        if not toks:
            k += 1
            continue
        if toks[0] == "TOTAL":
            data.append(("TOTAL", [w["text"] for w in t
                                   if w["x0"] >= 150 and w["text"].isdigit()]))
            k += 1
            continue
        if toks[0] == "Page":
            break
        if toks[0] == "Orleans":
            k += 1
            continue
        if all(t.isdigit() for t in toks):
            # continuation-page bare number row (no town label here; the
            # label order matches page 1)
            data.append(("", toks))
            k += 1
            continue
        if toks[0] != "Town":
            break  # next contest title or bare-number continuation rows
        prec = prec_to_label([w["text"] for w in t if w["x0"] < 150])
        nums = [w["text"] for w in t if w["x0"] >= 150 and w["text"].isdigit()]
        data.append((prec, nums))
        k += 1
    return names, data, k


def contest_meta(title_row):
    t = " ".join(w["text"] for w in title_row).upper()
    party = ("REP" if ("REPUBLICAN" in t or "REPBULICAN" in t)
             else "LBT" if "LIBERTARIAN" in t else "DEM")
    if "REPRESENTATIVE IN CONGRESS" in t:
        return "U.S. House", "27", party
    if "COUNTY CLERK" in t:
        return "County Clerk", "", party
    if "COUNTY COMMITTEE" in t:  # 'MEMEBER OF COUNTY COMMITTEE' typo in source
        m = re.search(r"TOWN OF ([A-Z]+), DISTRICT (\d+)", t)
        dist = f"{m.group(1).title()} {m.group(2)}" if m else ""
        return "County Committee", dist, party
    if "STATE COMMITTEE" in t:
        return "State Committee", "8", party
    if "PRESIDENT OF THE UNITED STATES" in t:
        return "President", "", party
    if "DELEGATES TO NATIONAL CONVENTION" in t:
        return "Delegates to the DNC", "27", party
    return None, None, party


CONTEST_FRAGMENTS = ("REPRESENTATIVE IN CONGRESS", "COUNTY CLERK",
                     "COUNTY COMMITTEE", "STATE COMMITTEE",
                     "PRESIDENT OF THE UNITED STATES",
                     "DELEGATES TO NATIONAL CONVENTION")

# The PDF typesets wrapped candidate names with sub-token collisions that
# defeat nearest-centre assembly (e.g. 'Wood' sits nearer the next column's
# marker than its own).  Names below are hand-verified against each page's
# column x-positions and cross-checked against the official rosters: the June
# 2020 presidential-primary candidate lists (NYSBOE / Erie BOE) for the
# delegates, and LPedia's "Libertarian Party of New York State Committee
# Elections 2020" for the JD-8 Libertarian race.  Order = ballot column order
# per pageset (a two-pageset contest lists page-1 names first, then page 2).
NAME_OVERRIDES = {
    ("U.S. House", "27", "REP"): [["Stefan I. Mychajliw Jr.", "Beth Parlato",
                                   "Chris Jacobs"]],
    ("U.S. House", "27", "LBT"): [["Nicholas P. Phelps", "Duane J. Whitmer"]],
    ("County Clerk", "", "REP"): [["Diane L. Shampine", "Nadine P. Hanlon"]],
    ("County Committee", "Murray 3", "REP"): [
        ["Kathleen M. Case", "Anthony J. Peone", "Kerri J. Neale"]],
    ("County Committee", "Murray 5", "REP"): [
        ["Lynn J. Wood", "Cynthia L. Oliver", "Ronald A. Vendetti"]],
    ("County Committee", "Murray 6", "REP"): [
        ["Kellie L. Gregoire", "Robert Miller", "Adam R. Moore"]],
    ("County Committee", "Ridgeway 2", "REP"): [
        ["Virginia Nicholson", "David M. Stalker", "Ayesha Kreutz"]],
    ("State Committee", "8", "LBT"): [
        ["Peyton D. Kunselman", "Francis Law", "Nicholas P. Phelps Jr.",
         "Charles J. Flynn", "Leonard E. Morlock", "Andrew M. Kolstee",
         "Mark E. Potwora", "F. Patrick Mahoney Jr.", "Kathleen M. Ligammari",
         "Scott P. Flynn", "Gerrit R. Cain", "Tara L. Scrivano",
         "Adam R. Allen", "Bryan D. Owczarzak", "Duane J. Whitmer"],
        ["Erin M. Becker"]],
    ("President", "", "DEM"): [
        ["Pete Buttigieg", "Amy Klobuchar", "Joseph R. Biden", "Tulsi Gabbard",
         "Bernie Sanders", "Michael R. Bloomberg", "Tom Steyer",
         "Michael Bennet", "Elizabeth Warren", "Andrew Yang", "Deval Patrick"]],
    ("Delegates to the DNC", "27", "DEM"): [
        ["Margaret A. Murphy", "Terrence L. Melvin", "Jacalyn F. Whiting",
         "Bradley T. Felton", "Jeanne M. Crane", "Craig R. Bucki",
         "Anne Elizabeth Carr", "Ryder Littlejohn", "Wendy Mitchell",
         "Jerome T. Janik", "Deborah Yeomans", "Zachary Van Den Bosch",
         "Cynthia M. Appleton", "Patrick B. Burke", "Kara M. Kane"],
        ["Luke E. Wochensky", "Jessica A. Schuster", "Matthew J. Kibler",
         "Matthew Chapman", "Courtenay Sharpe", "Kailen Bittner",
         "Jean Marie Gunner", "Michael Menard", "Yvona Nestorowicz"]],
}


def main():
    # contest pagesets; a contest may appear again on a continuation page
    pagesets = []   # (office, district, party, names, rows)
    books = [
        "Orleans NY Republican-Primary-Results-2020.pdf",
        "Orleans NY Libertarian-Primary-Results-2020.pdf",
        "Orleans NY Presidential-Primary-Results-2020.pdf",
    ]
    for fname in books:
        with pdfplumber.open(f"{SRC}/{fname}") as pdf:
            for pg in pdf.pages:
                prow = word_rows(pg)
                i = 0
                while i < len(prow):
                    toks = [w["text"] for w in prow[i][1]]
                    joined = " ".join(toks).upper()
                    if any(f in joined for f in CONTEST_FRAGMENTS):
                        office, district, party = contest_meta(prow[i][1])
                        names, data, i = parse_pageset(prow, i)
                        pagesets.append((office, district, party, names, data))
                        continue
                    i += 1

    # group pagesets by contest; merge the (at most) two sets per contest --
    # the continuation set repeats the title and carries extra candidate
    # columns followed by UV/OV/WI/Total as bare-number rows
    grouped = {}
    order = []
    for office, district, party, names, data in pagesets:
        key = (office, district, party)
        grouped.setdefault(key, []).append((names, data))
        if key not in order:
            order.append(key)

    problems = []
    out_rows = []
    for key in order:
        office, district, party = key
        sets = grouped[key]
        names_lists = list(NAME_OVERRIDES.get(key, [])) or None
        if len(sets) == 1:
            names, data = sets[0]
            if names_lists is not None:
                names = names_lists[0]
            emit_rows(office, district, party,
                      [re.sub(r"\s+", " ", n).strip() for n in names], data,
                      out_rows, problems)
            continue
        (n1, d1), (n2, d2) = sets[0], sets[1]
        if len(d2) != len(d1) or any(p == "TOTAL" for p, _ in d2[:-1]) \
                or d1[-1][0] != "TOTAL" or d2[-1][0] != "":
            problems.append(f"{key}: unexpected continuation structure")
            continue
        if names_lists is not None:
            n1_names, n2_names = names_lists
        else:
            n1_names, n2_names = n1, n2
        flat = lambda ns: [re.sub(r"\s+", " ", n).strip() for n in ns]
        names = flat(n1_names) + flat(n2_names)
        merged_data = []
        for (p1, v1), (p2, v2) in zip(d1, d2):
            merged_data.append(("TOTAL" if p1 == "TOTAL" else p1, v1 + v2))
        emit_rows(office, district, party, names, merged_data, out_rows, problems)

    if problems:
        for p in problems[:10]:
            print("CHECK " + p, file=sys.stderr)
        raise SystemExit(f"{len(problems)} data problems -- CSV not written")
    with open(OUT, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(HEADERS)
        w.writerows(out_rows)
    print(f"wrote {len(out_rows)} rows to {OUT}")


def emit_rows(office, district, party, names, data, out_rows, problems,
              page1_cands=None):
    """page1_cands: non-None merges a 2-pageset table: merged numbers carry
    page-1 candidate votes followed by page-2 candidate votes + UV/OV/WI/Total."""
    ncand = len(names)
    want = ncand + 4
    rows = [d for d in data if d[0] != "TOTAL"]
    totals = [d for d in data if d[0] == "TOTAL"]
    for prec, nums in rows:
        if len(nums) != want:
            problems.append(f"{office} {district} {prec}: {len(nums)} numbers, "
                            f"expected {want} ({names}): {nums}")
            continue
        votes = [int(x) for x in nums[:ncand]]
        uv, ov, wi, total = (int(x) for x in nums[ncand:ncand + 4])
        if sum(votes) + uv + ov + wi != total:
            problems.append(f"{office} {district} {prec}: sum {sum(votes)+uv+ov+wi} "
                            f"!= total {total}")
        for name, v in zip(names, votes):
            out_rows.append(["Orleans", prec, office, district, party, name, v])
        # residual rows carry the contest party, the convention in the other
        # 2020 primary county files (and it keeps the two single-party U.S.
        # House books' residual rows distinguishable)
        out_rows.append(["Orleans", prec, office, district, party, "Under Votes", uv])
        out_rows.append(["Orleans", prec, office, district, party, "Over Votes", ov])
        out_rows.append(["Orleans", prec, office, district, party, "Write-in", wi])
    if totals:
        t = [int(x) for x in totals[0][1]]
        if len(t) == want:
            colsums = [sum(int(d[1][c]) for d in rows if len(d[1]) == want)
                       for c in range(want)]
            if colsums != t:
                problems.append(f"{office} {district}: TOTAL colsums {colsums} "
                                f"!= {t}")


if __name__ == "__main__":
    main()
