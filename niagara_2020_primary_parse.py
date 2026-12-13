"""Rebuild the June-2020 primary Niagara county precinct files from the
official 'Candidate Results by District and Party' export CSV:

  sources-ny/2020/Niagara NY CandidateResultsbyDistrictandParty_
      2020-08-14T15_14_44_5fde03b7-7413-4ba0-886d-b34fa69e473f.csv

The committed file flattened every (contest, ballot-line-candidate) section
verbatim, so each district label appears in every enumeration round of the
report -- twice/thrice per candidate for the presidential contests (individual
ED passes plus grouped passes that carry the real votes) -- and the same-day
CD-27 special election and party primaries were flattened under the same U.S.
House heading.  This script:

- merges the enumeration rounds per (contest, line, candidate, normalised
  district label); votes only ever land in one round, verified per key;
- merges the CD-26 + CD-27 halves of the presidential primary (labels were
  verified to be nonzero in exactly one half);
- emits the CD-27 special election (contest title without a party suffix) to a
  separate 20200623__ny__special__general__niagara__precinct.csv, per the
  Wyoming county convention for the same election.  The combined contest also
  repeats the REP/Libertarian primary rows (line codes RPP/LBP, dropped here)
  and its blank-party write-in rows mix the special's write-ins with the REP
  primary's write-ins, so those primary write-ins are subtracted and the
  remainder verified against the special's county write-in total (44); and
- keeps every primary contest the report carries (President, delegates,
  U.S. House R/L primaries, County Court Judge and Surrogate, Sheriff, DA,
  Assembly, State and County Committee, JD-8 convention delegates).
"""
import csv
import collections
import re
import sys

SRC = ("/Users/dwillis/code/openelections-sources-ny/2020/"
       "Niagara NY CandidateResultsbyDistrictandParty_2020-08-"
       "14T15_14_44_5fde03b7-7413-4ba0-886d-b34fa69e473f.csv")
PRIMARY_OUT = "2020/counties/20200623__ny__primary__niagara__precinct.csv"
SPECIAL_OUT = "2020/counties/20200623__ny__special__general__niagara__precinct.csv"
HEADERS = ["county", "precinct", "office", "district", "party", "candidate", "votes"]
COUNTY = "Niagara"

NAME_MAP = {
    'STEFAN MYCHAJLIW, JR': 'Stefan Mychajliw, Jr',
    'Stefan I. MYCHAJLIW, JR.': 'Stefan I. Mychajliw, Jr.',
    'BETH PARLATO': 'Beth Parlato',
    'Chris JACOBS': 'Chris Jacobs',
    'Duane J. WHITMER': 'Duane J. Whitmer',
    'Nicholas P. PHELPS': 'Nicholas P. Phelps',
    'D.R.SCHULTZ BUBAR': 'D.R. Schultz Bubar',
}
LINE_TO_PARTY = {'RPP': 'REP', 'CNP': 'CON', 'GRP': 'GRE', 'INP': 'IND',
                 'LBP': 'LBT', 'SAP': 'SAM', 'WFP': 'WOR'}


def line_party(code):
    if not code:
        return ''
    if code.startswith('DM'):          # DM1..DM11 presidential ballot lines
        return 'DEM'
    return LINE_TO_PARTY.get(code, code)


def clean_name(name):
    name = re.sub(r'\s+', ' ', name.strip())
    name = re.sub(r'\s\((M|F)\)$', '', name)     # delegates gender markers
    name = NAME_MAP.get(name, name)
    if name == 'Write-in':
        return name
    toks = []
    for t in name.split():
        if t in ('JR', 'JR.'):
            toks.append('Jr.')
        elif t in ('SR', 'SR.'):
            toks.append('Sr.')
        elif t.rstrip('.').upper() in ('II', 'III', 'IV'):
            toks.append(t.rstrip('.'))
        elif t.isupper() and len(t) > 1:
            toks.append(t.title())
        else:
            toks.append(t)
    return " ".join(toks)


def clean_label(label):
    s = re.sub(r'\s+', ' ', label.strip())
    s = re.sub(r'\s*,\s*', ',', s)
    return s


def contest_key(raw_contest):
    """(office, district, contest_party_or_None, dest) for a contest title."""
    c = re.sub(r'\s+', ' ', raw_contest.strip())
    cu = c.upper()

    m = re.match(r'PRESIDENT OF THE UNITED STATES - (\d+)TH CONGRESSIONAL DISTRICT - DEMOCRATIC$', cu)
    if m:
        return 'President', '', 'DEM', 'primary'   # the 26th/27th halves merge
    m = re.match(r'DELEGATES TO NATIONAL CONVENTION (\d+)TH CONGRESSIONAL DISTRICT - DEMOCRATIC$', cu)
    if m:
        return 'Delegates to the DNC', m.group(1), 'DEM', 'primary'
    if re.match(r'REPRESENTATIVE IN CONGRESS 27TH DISTRICT$', cu):
        return 'U.S. House', '27', None, 'special'
    m = re.match(r'REPRESENTATIVE IN CONGRESS 27TH DISTRICT - (REPUBLICAN|LIBERTARIAN)$', cu)
    if m:
        return ('U.S. House', '27',
                {'REPUBLICAN': 'REP', 'LIBERTARIAN': 'LBT'}[m.group(1)], 'primary')
    m = re.match(r'COUNTY COURT JUDGE AND SURROGATE\s*- (DEMOCRATIC|REPUBLICAN|CONSERVATIVE|GREEN|INDEPENDENCE|LIBERTARIAN|SAM|WORKING FAMILIES)$', cu)
    if m:
        p = {'DEMOCRATIC': 'DEM', 'REPUBLICAN': 'REP', 'CONSERVATIVE': 'CON',
             'GREEN': 'GRE', 'INDEPENDENCE': 'IND', 'LIBERTARIAN': 'LBT',
             'SAM': 'SAM', 'WORKING FAMILIES': 'WOR'}[m.group(1)]
        return 'County Court Judge and Surrogate', '', p, 'primary'
    if re.match(r'DISTRICT ATTORNEY\s*- INDEPENDENCE$', cu):
        return 'District Attorney', '', 'IND', 'primary'
    if re.match(r'SHERIFF\s*- DEMOCRATIC$', cu):
        return 'Sheriff', '', 'DEM', 'primary'
    m = re.match(r'MEMBER OF ASSEMBLY (\d+)TH DISTRICT - (DEMOCRATIC|INDEPENDENCE)$', cu)
    if m:
        return ('State Assembly', m.group(1),
                {'DEMOCRATIC': 'DEM', 'INDEPENDENCE': 'IND'}[m.group(2)], 'primary')
    if re.match(r'MEMBER OF STATE COMMITTEE 8TH JUDICIAL DISTRICT - LIBERTARIAN', cu):
        return 'State Committee', '8', 'LBT', 'primary'
    m = re.match(r'((?:ALTERNATE )?DELEGATES) TO THE 8TH JUDICIAL DISTRICT CONVENTION (\d+)TH ASSEMBLY DISTRICT - INDEPENDENCE$', cu)
    if m:
        office = ('Alternate Delegates to the Judicial Convention'
                  if m.group(1).startswith('ALTERNATE')
                  else 'Delegates to the Judicial Convention')
        return office, m.group(2), 'IND', 'primary'
    m = re.match(r'MEMBER OF COUNTY COMMITTEE\s*\(?\s*(.+?)\s*\)?\s*-\s*(INDEPENDENCE|DEMOCRATIC)$', cu)
    if m:
        return ('County Committee', clean_label(m.group(1)),
                {'INDEPENDENCE': 'IND', 'DEMOCRATIC': 'DEM'}[m.group(2)], 'primary')
    raise ValueError(f"unmapped contest {raw_contest!r}")


def main():
    with open(SRC, newline='', encoding='utf-8-sig') as fh:
        rows = list(csv.DictReader(fh))

    # (dest, contest_party) -> {(office, district) -> {(line) -> {label ->
    #                                  {candidate: votes}}}}
    sections = collections.defaultdict(lambda: collections.defaultdict(
        lambda: collections.defaultdict(lambda: collections.defaultdict(int))))
    conflicts = []
    for r in rows:
        office, district, cparty, dest = contest_key(r['Contest'])
        line = r['Party'].strip()
        cand = r['Candidate Issue'].strip()
        label = clean_label(r['District Name'])
        votes = int(r['Total Votes'])
        if dest == 'special' and line in ('RPP', 'LBP'):
            continue  # the REP/Libertarian primaries are repeated inside the
                      # combined contest; their own contests carry these rows
        sec = sections[(dest, cparty)][(office, district)][line]
        if label not in sec:
            sec[label] = collections.defaultdict(int)
        cur = sec[label].get(cand, 0)
        if votes and cur:
            conflicts.append((office, district, line, cand, label, cur, votes))
            continue
        sec[label][cand] = cur + votes
    if conflicts:
        print(*conflicts[:10], sep='\n  ', file=sys.stderr)
        raise SystemExit(f"{len(conflicts)} double-nonzero conflicts -- aborting")

    problems = []

    # -- special election: blank-party rows are write-ins mixed between the
    # special and the REP primary (the RPP rows repeat inside the combined
    # contest); subtract the REP primary's write-ins and verify the total.
    rep_wi = {}   # label -> REP primary write-in votes
    for (office, district), byline in sections[('primary', 'REP')].items():
        if office == 'U.S. House' and district == '27':
            for line, labels in byline.items():
                if line == 'RPP':
                    for lbl, cands in labels.items():
                        rep_wi[lbl] = cands.get('Write-in', 0)
    blank = sections[('special', None)][('U.S. House', '27')]['']
    special_rows = []
    special_main = sections[('special', None)][('U.S. House', '27')]
    for lbl in sorted(blank):
        cands = blank[lbl]
        for c in cands:
            if c != 'Write-in':
                problems.append(f"special blank-line non-writein {c!r} {lbl!r}")
        wi_total = cands.get('Write-in', 0)
        net = wi_total - rep_wi.get(lbl, 0)
        if net < 0:
            problems.append(f"special write-in negative at {lbl!r}: "
                            f"{wi_total} - {rep_wi.get(lbl, 0)}")
            net = 0
        if net:
            special_rows.append([COUNTY, lbl, 'U.S. House', '27', '',
                                 'Write-in', net])
    del special_main['']

    primary_rows = []
    special_cand_rows = []
    rank = {o: i for i, o in enumerate([
        'President', 'Delegates to the DNC', 'U.S. House',
        'County Court Judge and Surrogate', 'Sheriff', 'District Attorney',
        'State Assembly', 'State Committee',
        'Delegates to the Judicial Convention',
        'Alternate Delegates to the Judicial Convention', 'County Committee'])}
    for (dest, cparty), contests in sections.items():
        for (office, district), byline in contests.items():
            for line, labels in byline.items():
                for lbl, cands in labels.items():
                    for cand, votes in cands.items():
                        name = clean_name(cand)
                        if dest == 'special':
                            party = (line if line in ('DEM', 'REP', 'WOR',
                                                      'GRE', 'LBT', 'IND')
                                     else '')
                            special_cand_rows.append(
                                [COUNTY, lbl, office, district, party, name,
                                 votes])
                            continue
                        party = cparty or line_party(line)
                        if name == 'Write-in':
                            # residual rows carry the contest party (the
                            # convention in the other 2020 primary files;
                            # it keeps the two single-party U.S. House
                            # primaries' write-in rows distinguishable)
                            party = cparty or line_party(line)
                        primary_rows.append([COUNTY, lbl, office, district,
                                             party, name, votes])

    if problems:
        print(*problems[:10], sep='\n  ', file=sys.stderr)
        raise SystemExit(f"{len(problems)} data problems -- CSVs not written")

    wi_total = sum(r[6] for r in special_rows)
    if wi_total != 44:
        print(f"special write-in total {wi_total} != 44", file=sys.stderr)
        raise SystemExit(1)

    primary_rows.sort(key=lambda r: (rank.get(r[2], 99), r[2], r[4], r[1], r[5]))
    special_rows = special_cand_rows + special_rows
    special_rows.sort(key=lambda r: (r[4], r[1], r[5]))
    for dest, rows_out, out in [('primary', primary_rows, PRIMARY_OUT),
                                ('special', special_rows, SPECIAL_OUT)]:
        with open(out, 'w', newline='') as fh:
            w = csv.writer(fh)
            w.writerow(HEADERS)
            w.writerows(rows_out)
        print(f"wrote {len(rows_out)} rows to {out}")


if __name__ == "__main__":
    main()
