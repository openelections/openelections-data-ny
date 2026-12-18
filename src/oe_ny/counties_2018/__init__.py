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
            out[cfg.slug] = cfg
    return out


def all_configs() -> dict[str, CountyConfig]:
    return _load()


def get(slug: str) -> CountyConfig:
    cfgs = _load()
    if slug not in cfgs:
        raise KeyError(f"no config for county slug {slug!r}")
    return cfgs[slug]
