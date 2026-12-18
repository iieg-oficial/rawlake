import logging

import pytest

from rawlake.core import logging as rawlake_logging
from rawlake.core.logging import Logger


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.setattr(Logger, "_instances", {})


def test_level_comes_from_config(monkeypatch):
    monkeypatch.setattr(rawlake_logging.config, "RAWLAKE_LOG_LEVEL", "debug")

    assert Logger.get("t30.config")._logger.level == logging.DEBUG


def test_explicit_level_wins(monkeypatch):
    monkeypatch.setattr(rawlake_logging.config, "RAWLAKE_LOG_LEVEL", "debug")

    assert Logger.get("t30.explicit", logging.WARNING)._logger.level == logging.WARNING


def test_unknown_level_fails_loudly(monkeypatch):
    monkeypatch.setattr(rawlake_logging.config, "RAWLAKE_LOG_LEVEL", "verbose")

    with pytest.raises(ValueError):
        Logger.get("t30.bad")


def test_explicit_notset_wins_over_config(monkeypatch):
    monkeypatch.setattr(rawlake_logging.config, "RAWLAKE_LOG_LEVEL", "debug")

    log = Logger.get("t30.notset", logging.NOTSET)._logger

    assert log.level == logging.NOTSET
    assert log.handlers[0].level == logging.NOTSET


def test_explicit_level_skips_invalid_config(monkeypatch):
    monkeypatch.setattr(rawlake_logging.config, "RAWLAKE_LOG_LEVEL", "verbose")

    assert Logger.get("t30.notset_bad", logging.NOTSET)._logger.level == logging.NOTSET


def test_config_level_reaches_new_handler(monkeypatch):
    monkeypatch.setattr(rawlake_logging.config, "RAWLAKE_LOG_LEVEL", "debug")

    assert Logger.get("t30.handler")._logger.handlers[0].level == logging.DEBUG
