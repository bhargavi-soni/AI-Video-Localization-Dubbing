import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from speech_intelligence.interfaces import empty_result, validate_result
from speech_intelligence.overlap import add_overlap_groups

def test_empty_result_is_valid():
    validate_result(empty_result(5))

def test_invalid_timestamp_is_rejected():
    result = empty_result(5)
    result["segments"] = [{"start": 3, "end": 2, "speaker_id": "A"}]
    try:
        validate_result(result)
        assert False, "Expected ValueError"
    except ValueError:
        pass

def test_overlapping_speakers_get_group():
    rows = [
        {"start": 0, "end": 2, "speaker_id": "A"},
        {"start": 1, "end": 3, "speaker_id": "B"},
    ]
    out = add_overlap_groups(rows)
    assert out[0]["overlap_group"] == out[1]["overlap_group"]
    assert out[0]["overlap_group"] is not None