"""Registry of 2014 primary per-county configs: slug -> CountyConfig.

Mirrors ``counties_2024``.  Each county lives in its own module exposing a
module-level ``CONFIG``; new counties are added to ``_MODULES`` below.  2014
ran two primaries -- federal (20140624) and state (20140909).  The
state-primary module keeps the bare slug; a county module for the June
federal primary carries ``KEY_SUFFIX = "@20140624"``.  Sources sit directly
under ``<sources>/2014/``, so configs pass explicit ``source`` paths.
"""
from __future__ import annotations

import importlib

from ..model import CountyConfig

_MODULES = [
    # state primary (20140909)
    "chautauqua",  # certified blocks XLSX (cert_blocks reader)
    "cortland",  # certified blocks XLS (cert_blocks reader)
    "seneca",  # certified blocks XLSX (cert_blocks reader)
    "rensselaer",  # certified blocks XLS (cert_blocks reader)
    "cattaraugus",  # by-ED SOVC PDF (pdf_sovc reader)
    "steuben",  # per-ED SOVC PDF (pdf_sovc reader)
    "tompkins",  # per-ED SOVC PDFs, one per contest (pdf_sovc reader)
    "delaware",  # ruled-free per-ED PDFs (pdf_lines reader)
    # NTS recanvass/re-canvas PDF reports
    "tioga_fed",  # one-page CD-22 recanvass (nts reader)
    "broome_fed",  # CD-22 Re-Canvas, 5 pages (nts reader)
    "saratoga_fed",  # PF14 CD-21 Condensed Recanvass (nts reader)
    "tioga",  # PE14 Re-Canvas, wcolon (nts reader)
    "st_lawrence",  # Recanvass Report; named write-in cols (nts reader)
    "warren",  # Recanvass Report, bare ED rows (nts reader)
    "suffolk",  # CER fixed-width txt (suffolk_cer reader)
    "orleans",  # transposed town-columns XLS (orleans reader)
    "montgomery",  # image-transcribed SOVC PDF (literal table config)
    "ulster",  # image-transcribed Gov+LtGov (literal table config)
    "onondaga",  # image-transcribed dot-matrix PDF, Gov-DEM (literal table)
    "chemung",  # Recanvass Report, bare ED rows (nts reader)
    "jefferson",  # Re-Canvas, bare ED rows (nts reader)
    # federal primary (20140624)
    "cortland_fed",  # certified blocks XLS (cert_blocks reader)
    "hamilton_fed",  # certified blocks XLSX (cert_blocks reader)
    "warren_fed",  # CD-21 Re-Canvas, named write-in cols (nts reader)
    "suffolk_fed",  # PF CER fixed-width txt (suffolk_cer reader)
]


def _load() -> dict[str, CountyConfig]:
    out: dict[str, CountyConfig] = {}
    for name in _MODULES:
        try:
            mod = importlib.import_module(f".{name}", __name__)
        except ModuleNotFoundError:
            continue
        cfg = getattr(mod, "CONFIG", None)
        if cfg is not None:
            out[cfg.slug + getattr(mod, "KEY_SUFFIX", "")] = cfg
    return out


def all_configs() -> dict[str, CountyConfig]:
    return _load()


def get(slug: str) -> CountyConfig:
    cfgs = _load()
    if slug not in cfgs:
        raise KeyError(f"no config for county slug {slug!r}")
    return cfgs[slug]
