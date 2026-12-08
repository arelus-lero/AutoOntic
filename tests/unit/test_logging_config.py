"""Tests for logging_config."""

from __future__ import annotations

import logging
import subprocess
import sys

import pytest

from src.ontodisco.utils import logging_config as lc


@pytest.fixture(autouse=True)
def reset_logging_state(monkeypatch):
    """Isolate env and allow re-configuration between tests."""
    monkeypatch.delenv(lc.ENV_VAR, raising=False)
    monkeypatch.delenv(lc.LIB_ENV_VAR, raising=False)
    monkeypatch.setattr(lc, "_configured", False)
    loggers = [logging.getLogger(name) for name in (lc.APP_LOGGER_ROOT, *lc._QUIET_LOGGER_NAMES)]
    levels = [(logger, logger.level) for logger in loggers]
    try:
        yield
    finally:
        for logger, level in levels:
            logger.setLevel(level)


def test_app_debug_does_not_enable_pymongo_debug(monkeypatch, caplog):
    monkeypatch.setenv(lc.ENV_VAR, "DEBUG")
    lc.configure_logging(force=True)

    app_logger = logging.getLogger("src.ontodisco.utils.dedup_base")
    pymongo_logger = logging.getLogger("pymongo.topology")

    assert app_logger.getEffectiveLevel() == logging.DEBUG
    assert pymongo_logger.getEffectiveLevel() == logging.WARNING

    with caplog.at_level(logging.DEBUG):
        app_logger.debug("app debug message")
        pymongo_logger.debug("pymongo heartbeat")

    assert "app debug message" in caplog.text
    assert "pymongo heartbeat" not in caplog.text


def test_lib_log_level_override(monkeypatch):
    monkeypatch.setenv(lc.ENV_VAR, "INFO")
    monkeypatch.setenv(lc.LIB_ENV_VAR, "DEBUG")
    lc.configure_logging(force=True)

    assert logging.getLogger("pymongo").getEffectiveLevel() == logging.DEBUG
    assert logging.getLogger("src.ontodisco").getEffectiveLevel() == logging.INFO


def test_get_logger_uses_project_namespace():
    lc.configure_logging(force=True)
    logger = lc.get_logger("OpenAIUtils")
    assert logger.name == "src.ontodisco.OpenAIUtils"


def test_force_keeps_host_handlers_and_reapplies_levels(caplog):
    root = logging.getLogger()
    before = list(root.handlers)
    lc.configure_logging("ERROR")
    lc.configure_logging("DEBUG")  # no force: keep the previous configuration
    assert logging.getLogger(lc.APP_LOGGER_ROOT).level == logging.ERROR
    lc.configure_logging("DEBUG", force=True)
    assert root.handlers == before and caplog.handler in root.handlers
    lc.get_logger("client").debug("single event")
    assert caplog.messages.count("single event") == 1


def test_fresh_cli_writes_once_to_stderr():
    program = ("from src.ontodisco.utils.logging_config import configure_logging, get_logger; "
               "configure_logging('INFO'); configure_logging('INFO', force=True); "
               "get_logger('cli').info('cli sentinel')")
    result = subprocess.run([sys.executable, "-c", program], capture_output=True, check=True, text=True)
    assert result.stderr.count("cli sentinel") == 1
