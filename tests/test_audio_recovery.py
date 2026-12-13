from pipeline.audio import _restore_uncovered_whisper_segments


def test_restores_whisper_segment_missing_from_scribe():
    whisper = [
        {"id": 0, "start": 0.0, "end": 2.0, "text": "Hello there"},
        {"id": 1, "start": 4.0, "end": 6.0, "text": "Can you hear me?"},
    ]
    scribe = [
        {
            "id": "turn_00000",
            "start": 0.1,
            "end": 1.9,
            "text": "Hello there",
            "speaker_id": "SPEAKER_00",
        }
    ]
    diarization = {
        "segments": scribe,
        "speaker_profiles": {
            "SPEAKER_00": {"estimated_gender": "female"}
        },
    }

    result = _restore_uncovered_whisper_segments(
        whisper, scribe, diarization
    )

    assert len(result) == 2
    recovered = result[1]
    assert recovered["text"] == "Can you hear me?"
    assert recovered["source"] == "groq_whisper_recovery"
    assert recovered["id"] == "whisper_recovery_1"


def test_does_not_duplicate_whisper_segment_covered_by_scribe():
    whisper = [
        {"id": 0, "start": 0.0, "end": 2.0, "text": "Hello there"},
    ]
    scribe = [
        {
            "id": "turn_00000",
            "start": 0.1,
            "end": 1.9,
            "text": "Hello there",
            "speaker_id": "SPEAKER_00",
        }
    ]

    result = _restore_uncovered_whisper_segments(
        whisper, scribe, {"segments": scribe, "speaker_profiles": {}}
    )

    assert len(result) == 1
    assert result[0]["id"] == "turn_00000"


def test_restores_whisper_segment_when_scribe_covers_time_but_misses_words():
    whisper = [{
        "id": 0,
        "start": 0.0,
        "end": 4.0,
        "text": "I told you to wait outside the station",
    }]
    scribe = [{
        "id": "turn_00000",
        "start": 0.1,
        "end": 3.8,
        "text": "I told you",
        "speaker_id": "SPEAKER_00",
    }]
    diarization = {
        "segments": scribe,
        "speaker_profiles": {
            "SPEAKER_00": {"estimated_gender": "female"}
        },
    }

    result = _restore_uncovered_whisper_segments(
        whisper, scribe, diarization
    )

    assert len(result) == 2
    recovered = next(
        item for item in result
        if item.get("source") == "groq_whisper_recovery"
    )
    assert recovered["text"] == whisper[0]["text"]
    assert recovered["speaker_id"] == "SPEAKER_00"
