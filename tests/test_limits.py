"""
Tests for utils/limits.py.
Run with: python -m pytest tests/test_limits.py -v
"""

import pytest
from utils.limits import check_duration


def test_short_video_is_allowed():
    check_duration(60, 2700)  # 1 minute, 45 minute limit: no error


def test_video_exactly_at_limit_is_allowed():
    check_duration(2700, 2700)


def test_long_video_is_rejected_with_friendly_message():
    with pytest.raises(ValueError) as err:
        check_duration(3600, 2700)  # 60 minutes vs 45 minute limit
    assert "60 minutes" in str(err.value)
    assert "45 minutes" in str(err.value)
