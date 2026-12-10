"""Canonical locations of the repository's inputs and outputs.

Scripts resolve their default paths from here instead of hardcoding ``data/...`` or
``output/...`` relative to the current directory, so commands work from any cwd. Each root
can be moved with an environment variable (e.g. large datasets on another disk):

====================  =========================  ==========================================
Constant              Env override               Contents
====================  =========================  ==========================================
``DATA_DIR``          ``AUTOONTIC_DATA_DIR``     raw and intermediate data (git-ignored)
``RAW_DIR``           ``AUTOONTIC_RAW_DIR``      source documents, e.g. ANEEL PDFs (ignored)
``INTERIM_DIR``       --                         per-corpus chunks, docs_struct, raw triplets
``PROCESSED_DIR``     --                         per-corpus filtered triplets (pipeline input)
``ANNOTATION_DIR``    --                         samples handed out for annotation
``OUTPUT_DIR``        ``AUTOONTIC_OUTPUT_DIR``   pipeline runs, evals, exports (ignored)
``RUNS_DIR``          --                         one folder per config family (``output_dir``)
``EVAL_DIR``          --                         evaluation reports
``AUDIT_DIR``         --                         chunking/extraction audit reports
``LOG_DIR``           ``AUTOONTIC_LOG_DIR``      run logs (ignored)
``CACHE_DIR``         ``AUTOONTIC_CACHE_DIR``    model/embedding caches (ignored)
``RESOURCES_DIR``     --                         curated gold data and baselines (versioned)
``CONFIGS_DIR``       --                         YAML configs (versioned)
====================  =========================  ==========================================

Sidecar files (``<x>.raw.jsonl.state.sqlite3``, ``<x>.jsonl.groundedness-cache.jsonl``,
``<x>.rejected.jsonl``) are resume state and stay next to the JSONL they belong to.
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
INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed"
ANNOTATION_DIR = DATA_DIR / "annotation"
RUNS_DIR = OUTPUT_DIR / "runs"
EVAL_DIR = OUTPUT_DIR / "eval"
AUDIT_DIR = OUTPUT_DIR / "audit"


def interim(corpus: str, name: str = "") -> Path:
    """``data/interim/<corpus>/<name>``: chunks, docs_struct, raw triplets of one corpus."""
    return INTERIM_DIR / corpus / name


def processed(corpus: str, name: str = "triplets.jsonl") -> Path:
    """``data/processed/<corpus>/<name>``: filtered triplets of one corpus."""
    return PROCESSED_DIR / corpus / name


def run_dir(name: str) -> Path:
    """``output/runs/<name>``: a pipeline ``output_dir`` (holds ``checkpoints/run_N``)."""
    return RUNS_DIR / name
