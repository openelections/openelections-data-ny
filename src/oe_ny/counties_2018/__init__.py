"""Registry of 2018 primary per-county configs: slug -> CountyConfig.

Mirrors ``counties_2024``.  Each county lives in its own module exposing a
module-level ``CONFIG``; new counties are added to ``_MODULES`` below.  All
configs here set ``date="20180913"`` and ``election="primary"``; the 2018
sources live directly under ``<sources>/2018/`` (no election subdirectory), so
each config passes an explicit ``source`` path instead of ``source_name``.
"""
from __future__ import annotations

import importlib

from ..model import CountyConfig

# slug -> submodule name (module must define CONFIG: CountyConfig)
_MODULES = [
    "bronx",  # NYC borough (nyc engine: EDLevel.csv per contest)
    "erie",  # NTS "ballot" workbooks, candidates-as-columns (canvass reader)
    "montgomery",  # one-table-per-contest HTML (html_wide reader)
    "jefferson",  # NTS canvass-book-style XLSX (jefferson reader)
    # June 26, 2018 federal primary
    "bronx_fed",  # NYC borough (nyc engine: 14th/16th CD EDLevel.csv)
    "jefferson_fed",  # NTS canvass-book-style XLSX (jefferson reader)
    "dutchess_fed",  # ruled SOVC PDF, two pages (pdf_sovc reader)
    "cattaraugus_fed",  # rotated-header SOVC PDF (pdf_sovc reader)
]


def _load() -> dict[str, CountyConfig]:
    """Slug -> config.  A county that has configs for both 2018 primaries
    keeps the bare slug on its state-primary module and adds a June-primary
    module with the same ``CONFIG`` shape plus a ``KEY_SUFFIX`` (e.g.
    ``"@20180626"``) so both resolve under --year 2018: ``bronx`` and
    ``bronx@20180626``.
    """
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
