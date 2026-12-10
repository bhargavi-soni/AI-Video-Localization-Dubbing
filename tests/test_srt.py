import os
import pytest
from utils.srt import seconds_to_srt_time, build_srt


def test_time_zero():
    assert seconds_to_srt_time(0.0) == "00:00:00,000"


def test_time_minutes():
    assert seconds_to_srt_time(65.5) == "00:01:05,500"


def test_time_hours():
    assert seconds_to_srt_time(3661.25) == "01:01:01,250"


def test_build_srt_creates_file():
    segments = [
        {"id": 0, "start": 0.0, "end": 4.2, "translated_text": "Hola"},
        {"id": 1, "start": 4.2, "end": 7.5, "translated_text": "Bienvenidos"},
    ]
    path = build_srt(segments, "es_test")
    assert os.path.exists(path)
    # Clean up
    os.remove(path)


def test_build_srt_content():
    segments = [
        {"id": 0, "start": 0.0, "end": 2.0, "translated_text": "Hola mundo"},
    ]
    path = build_srt(segments, "es_content_test")
    with open(path, encoding="utf-8") as f:
        content = f.read()
    assert "00:00:00,000 --> 00:00:02,000" in content
    assert "Hola mundo" in content
    os.remove(path)


@pytest.mark.live
def test_translate_segments_live():
    """Live test — requires a real GROQ_API_KEY in .env"""
    from pipeline.translate import translate_segments
    test_segs = [
        {"id": 0, "start": 0.0, "end": 3.0, "text": "Good morning.", "speaker": "SPEAKER_1"},
    ]
    result = translate_segments(test_segs, "es")
    assert "translated_text" in result[0]
    assert len(result[0]["translated_text"]) > 0