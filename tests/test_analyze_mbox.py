"""analyze_mbox の純粋関数テスト"""

from datetime import datetime

import pytest

from analyze_mbox import parse_date


class TestParseDate:
    def test_valid_date(self):
        assert parse_date("2026-04-08") == datetime(2026, 4, 8)

    def test_none_returns_none(self):
        assert parse_date(None) is None

    def test_empty_string_returns_none(self):
        assert parse_date("") is None

    def test_invalid_format_raises(self):
        with pytest.raises(ValueError):
            parse_date("2026/04/08")

    def test_invalid_date_raises(self):
        with pytest.raises(ValueError):
            parse_date("2026-13-01")
