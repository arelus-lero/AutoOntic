"""Canonical locations of the repository's inputs and outputs.

Scripts resolve their default paths from here instead of hardcoding ``data/...`` or
``output/...`` relative to the current directory, so commands work from any cwd. Each root
can be moved with an environment variable (e.g. large datasets on another disk):

====================  =========================  ==========================================
Constant              Env override               Contents
====================  =========================  ==========================================
``DATA_DIR``          ``AUTOONTIC_DATA_DIR``     raw and intermediate data (git-ignored)
``RAW_DIR``           ``AUTOONTIC_RAW_DIR``      source documents, e.g. ANEEL PDFs (ignored)
``OUTPUT_DIR``        ``AUTOONTIC_OUTPUT_DIR``   pipeline runs, evals, exports (ignored)
``LOG_DIR``           ``AUTOONTIC_LOG_DIR``      run logs (ignored)
``CACHE_DIR``         ``AUTOONTIC_CACHE_DIR``    model/embedding caches (ignored)
``RESOURCES_DIR``     --                         curated gold data and baselines (versioned)
``CONFIGS_DIR``       --                         YAML configs (versioned)
====================  =========================  ==========================================
"""
from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def _root(env: str, default: Path) -> Path:
    value = os.environ.get(env)
    return Path(value).expanduser().resolve() if value else default


DATA_DIR = _root("AUTOONTIC_DATA_DIR", REPO_ROOT / "data")
RAW_DIR = _root("AUTOONTIC_RAW_DIR", DATA_DIR / "raw")
OUTPUT_DIR = _root("AUTOONTIC_OUTPUT_DIR", REPO_ROOT / "output")
LOG_DIR = _root("AUTOONTIC_LOG_DIR", REPO_ROOT / "logs")
CACHE_DIR = _root("AUTOONTIC_CACHE_DIR", REPO_ROOT / ".cache")
RESOURCES_DIR = REPO_ROOT / "resources"
CONFIGS_DIR = REPO_ROOT / "configs"
