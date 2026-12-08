"""Central logging configuration.

``ONTODISCO_LOG_LEVEL`` controls verbosity for project code under
``src.ontodisco`` only. Third-party libraries are capped at WARNING by default
so DEBUG on your code does not flood the console with pymongo/urllib3 noise.

To debug a library, set ``ONTODISCO_LIB_LOG_LEVEL=DEBUG`` (applies to the
known noisy loggers listed in ``_QUIET_LOGGER_NAMES``).
"""

from __future__ import annotations

import logging
import os
import sys
from typing import Iterable, Iterator, Optional, TypeVar

ENV_VAR = "ONTODISCO_LOG_LEVEL"
LIB_ENV_VAR = "ONTODISCO_LIB_LOG_LEVEL"
DEFAULT_LEVEL_NAME = "INFO"
_VALID_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}

APP_LOGGER_ROOT = "src.ontodisco"

# Loggers that become very noisy when the root level is DEBUG.
_QUIET_LOGGER_NAMES = (
    "pymongo",
    "urllib3",
    "httpcore",
    "httpx",
    "huggingface_hub",
    "transformers",
    "filelock",
    "matplotlib",
    "fsspec",
    "asyncio",
    "openai",
    "charset_normalizer",
)

_configured = False


def resolve_log_level_name(level_name: Optional[str] = None) -> str:
    name = (level_name or os.getenv(ENV_VAR) or DEFAULT_LEVEL_NAME).upper()
    if name not in _VALID_LEVELS:
        return DEFAULT_LEVEL_NAME
    return name


def get_log_level(level_name: Optional[str] = None) -> int:
    return getattr(logging, resolve_log_level_name(level_name))


def _resolve_lib_log_level() -> int:
    lib_name = os.getenv(LIB_ENV_VAR)
    if lib_name and lib_name.upper() in _VALID_LEVELS:
        return getattr(logging, lib_name.upper())
    return logging.WARNING


def configure_logging(level_name: Optional[str] = None, *, force: bool = False) -> None:
    """Provide CLI defaults if needed; force reapplies logger levels, not handlers."""
    global _configured
    if _configured and not force:
        return

    app_level = get_log_level(level_name)
    lib_level = _resolve_lib_log_level()

    logging.basicConfig(
        level=app_level,
        format="%(asctime)s %(levelname)-8s %(name)s — %(message)s",
        datefmt="%H:%M:%S",
    )

    logging.getLogger(APP_LOGGER_ROOT).setLevel(app_level)

    for name in _QUIET_LOGGER_NAMES:
        logging.getLogger(name).setLevel(lib_level)

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a logger under the ``src.ontodisco`` namespace."""
    configure_logging()
    if name.startswith(f"{APP_LOGGER_ROOT}.") or name == APP_LOGGER_ROOT:
        return logging.getLogger(name)
    return logging.getLogger(f"{APP_LOGGER_ROOT}.{name}")


T = TypeVar("T")


def progress_enabled() -> bool:
    """Whether a tqdm bar should be drawn: on a terminal, unless
    ONTODISCO_PROGRESS=0; ONTODISCO_PROGRESS=1 forces it."""
    flag = os.getenv("ONTODISCO_PROGRESS", "").strip()
    if flag in ("0", "1"):
        return flag == "1"
    return hasattr(sys.stderr, "isatty") and sys.stderr.isatty()


def progress(iterable: Iterable[T], *, desc: str = "", total: Optional[int] = None,
             disable: bool = False, logger: Optional[logging.Logger] = None) -> Iterator[T]:
    """tqdm on a terminal; elsewhere an INFO line every 10% instead.

    A tqdm bar redirected to a file is one line of carriage returns: the
    pt_aneel_rag pipeline log had lines of 112.979 characters (laudo,
    crítica 12). ``ONTODISCO_PROGRESS=0`` turns both forms off, ``=1``
    forces the bar."""
    if disable or os.getenv("ONTODISCO_PROGRESS", "").strip() == "0":
        yield from iterable
        return
    if progress_enabled():
        from tqdm import tqdm

        yield from tqdm(iterable, desc=desc, total=total)
        return
    if total is None:
        try:
            total = len(iterable)  # type: ignore[arg-type]
        except TypeError:
            total = None
    log = logger or get_logger("progress")
    step = max(1, (total or 0) // 10) if total else 0
    done = 0
    for item in iterable:
        yield item
        done += 1
        if step and (done % step == 0 or done == total):
            log.info("%s: %d/%d (%.0f%%)", desc or "progress", done, total, 100 * done / total)
