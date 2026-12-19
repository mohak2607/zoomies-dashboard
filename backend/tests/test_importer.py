from app.importer import timestamp
from datetime import datetime
import pytest

def test_timestamp_preserves_ist_offset():
    value = timestamp("11/17/2026 9:37")
    assert value == datetime.fromisoformat("2026-11-17T09:37:00+05:30")

def test_optional_timestamp_is_none():
    assert timestamp("") is None

def test_bad_timestamp_is_rejected():
    with pytest.raises(ValueError):
        timestamp("not a timestamp")
