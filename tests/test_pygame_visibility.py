import logging

import pytest

pytest.importorskip("pygame")

from rapn.pygame.renderer import _warn_visibility_expression, truth


def test_invalid_visibility_warns_once_and_preserves_fallback(caplog):
    _warn_visibility_expression.cache_clear()
    with caplog.at_level(logging.WARNING, logger="rapn.pygame.renderer"):
        for _ in range(10):
            assert truth({"phase": 1}, "phas == 1") is True
    assert len(caplog.records) == 1
    assert "phas == 1" in caplog.text
    assert "NameError" in caplog.text
    assert "fallback True" in caplog.text
    assert truth({"phase": 1}, "phas == 1", default=False) is False


def test_visibility_recovers_when_missing_state_appears(caplog):
    _warn_visibility_expression.cache_clear()
    assert truth({}, "phase == 1", default=False) is False
    caplog.clear()
    assert truth({"phase": 1}, "phase == 1", default=False) is True
    assert truth({"phase": 2}, "phase == 1", default=False) is False
    assert truth({"available": 0}, "available") is False
    assert truth({}, None) is True
    assert not caplog.records
