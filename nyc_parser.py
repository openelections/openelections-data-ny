#!/usr/bin/env python3
"""Parse NYC Board of Elections ``EDLevel.csv`` precinct results into per-borough
OpenElections precinct CSVs.

Thin shim over the ``oe_ny`` NYC engine (``src/oe_ny/engines/nyc.py``), which is
the single source of truth for the EDLevel.csv format.  This module keeps the
standalone ``python nyc_parser.py [SOURCE_DIR] [OUT_DIR]`` entry point working
without duplicating the parsing logic.

The NYC BoE publishes one ``EDLevel.csv`` per contest (one party + office +
district).  The 2026 file format prepends the 11 column-header names to every
row, so each line is 22 fields = 11 headers + 11 values; older files had a
single 11-field header row then 11-field data rows.  Both are handled.

Only ``IN-PLAY`` rows are emitted.  Rows whose EDAD Status is e.g. ``"COMBINED
INTO 027/85"`` are precincts merged into another ED -- their votes roll into the
receiving precinct -- so they are skipped to avoid double-counting.

Only the **borough-prefixed** files are read (``Bronx NY ...``, ``Kings NY ...``,
``New York NY ...``, ``Queens NY ...``, ``Richmond NY ...``).  The
``NYC NY ... Crossover ...`` and ``NYC NY ... Citywide ...`` EDLevel.csv files
duplicate the borough files precinct-for-precinct (verified), so reading them
would double-count; they are excluded.

Usage::

    python nyc_parser.py [SOURCE_DIR] [OUT_DIR]

``SOURCE_DIR`` defaults to the openelections-sources-ny 2026/primary directory.
``OUT_DIR`` defaults to ``./2026/counties``.  One CSV is written per borough::

    20260623__ny__primary__<slug>__precinct.csv   # slug = new_york, kings,
                                                  #        queens, bronx, richmond

with header ``county,precinct,office,district,party,candidate,votes`` -- the
same schema the ``oe_ny`` engine writes for the upstate counties.
"""
import csv
import os
import sys

# Make ``src`` importable when run from the repo root (no install required).
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from oe_ny.engines import nyc as _engine  # noqa: E402

SOURCE_DIR_DEFAULT = os.path.expanduser(
    "~/code/openelections-sources-ny/2026/primary")
OUT_DIR_DEFAULT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "2026", "counties")
DATE = "20260623"

# Re-export the per-file generator and the shared constants so existing callers
# and notebooks that imported them from here keep working.
parse_file = _engine.parse_file
OFFICE_MAP = _engine.OFFICE_MAP
DISTRICTLESS_OFFICES = _engine.DISTRICTLESS_OFFICES
PARTY_MAP = _engine.PARTY_MAP

# Borough name (the row's County field) -> OpenElections county slug.
SLUG = {
    "New York": "new_york", "Kings": "kings", "Queens": "queens",
    "Bronx": "bronx", "Richmond": "richmond",
}

# File-name prefixes for the authoritative per-borough EDLevel.csv files.  The
# "NYC NY ... Crossover/Citywide ..." files are deliberately NOT matched.
BOROUGH_PREFIXES = ("Bronx NY", "Kings NY", "New York NY",
                    "Queens NY", "Richmond NY")


def main(source_dir=None, out_dir=None):
    """Read every borough-prefixed ``EDLevel.csv`` under ``source_dir`` and write
    one CSV per borough to ``out_dir``.  Delegates parsing to the oe_ny engine
    so the row format here cannot drift from the framework."""
    source_dir = source_dir or SOURCE_DIR_DEFAULT
    out_dir = out_dir or OUT_DIR_DEFAULT
    os.makedirs(out_dir, exist_ok=True)

    header = ["county", "precinct", "office", "district",
              "party", "candidate", "votes"]
    n_files = 0
    for prefix in BOROUGH_PREFIXES:
        import glob
        n_files += len(glob.glob(os.path.join(source_dir, prefix + "*EDLevel.csv")))

    for county, slug in SLUG.items():
        # Build a one-off CountyConfig pinned to this source dir and run the
        # engine directly (skipping the shared writer so we keep this script's
        # own out_dir/errno semantics).
        cfg = _engine.CountyConfig(
            county=county, slug=slug, engine="nyc", date=DATE,
            election="primary", office_order=[], cand={}, anchors={},
            writeins="named", sort_output=False,
            engine_opts={"borough_prefix": "%s NY" % county,
                         "source_dir": source_dir},
        )
        res = _engine.parse(cfg)
        out_path = os.path.join(
            out_dir, "%s__ny__primary__%s__precinct.csv" % (DATE, slug))
        with open(out_path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            w.writerows([county, *r] for r in res.rows)
        print("%-12s %6d rows  -> %s" % (county, len(res.rows),
                                         os.path.basename(out_path)))
    print("processed %d EDLevel.csv files" % n_files)


if __name__ == "__main__":
    args = sys.argv[1:]
    main(args[0] if len(args) > 0 else None,
         args[1] if len(args) > 1 else None)