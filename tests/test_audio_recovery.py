from pipeline.audio import (
    _merge_transcript_candidates,
    _restore_uncovered_whisper_segments,
)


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

    assert len(result) == 1
    recovered = result[0]
    assert recovered.get("source") == "groq_whisper_recovery"
    assert recovered["text"] == whisper[0]["text"]
    assert recovered["speaker_id"] == "SPEAKER_00"



def test_merges_distinct_dialogue_found_only_in_dialogue_stem():
    primary = [
        {"id": 0, "start": 0.0, "end": 1.0, "text": "Hello there"}
    ]
    secondary = [
        {"id": 0, "start": 2.0, "end": 3.0, "text": "Please wait for me"}
    ]

    result = _merge_transcript_candidates(primary, secondary)

    assert len(result) == 2
    assert result[1]["text"] == "Please wait for me"
    assert result[1]["source"] == "dialogue_stem_asr"


def test_prefers_longer_transcript_for_same_overlapping_utterance():
    primary = [
        {"id": 0, "start": 0.0, "end": 2.0, "text": "I told you"}
    ]
    secondary = [
        {
            "id": 0,
            "start": 0.1,
            "end": 2.1,
            "text": "I told you to wait outside",
        }
    ]

    result = _merge_transcript_candidates(primary, secondary)

    assert len(result) == 1
    assert result[0]["text"] == "I told you to wait outside"
    assert result[0]["source"] == "dialogue_stem_asr"
