import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from speech_intelligence.interfaces import empty_result, validate_result
from speech_intelligence.overlap import add_overlap_groups


def test_empty_result_is_valid():
    validate_result(empty_result(5))


def test_invalid_timestamp_is_rejected():
    result = empty_result(5)
    result["segments"] = [{"start": 3, "end": 2, "speaker_id": "A"}]
    with pytest.raises(ValueError):
        validate_result(result)


def test_non_finite_timestamp_is_rejected():
    result = empty_result(5)
    result["segments"] = [{"start": float("nan"), "end": 2, "speaker_id": "A"}]
    with pytest.raises(ValueError):
        validate_result(result)


def test_overlapping_speakers_get_group():
    rows = [
        {"start": 0, "end": 2, "speaker_id": "A"},
        {"start": 1, "end": 3, "speaker_id": "B"},
    ]
    out = add_overlap_groups(rows)
    assert out[0]["overlap_group"] == out[1]["overlap_group"]
    assert out[0]["overlap_group"] is not None


def test_transitive_overlaps_share_one_group():
    rows = [
        {"start": 0, "end": 2, "speaker_id": "A"},
        {"start": 1, "end": 3, "speaker_id": "B"},
        {"start": 2.5, "end": 4, "speaker_id": "C"},
    ]
    out = add_overlap_groups(rows)
    assert len({segment["overlap_group"] for segment in out}) == 1


def test_non_overlapping_turns_have_no_group():
    rows = [
        {"start": 0, "end": 1, "speaker_id": "A"},
        {"start": 1, "end": 2, "speaker_id": "B"},
    ]
    out = add_overlap_groups(rows)
    assert all(segment["overlap_group"] is None for segment in out)
