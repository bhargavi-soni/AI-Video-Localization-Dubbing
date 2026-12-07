"""
Tests for srt.py and translate.py.
Run with: python -m pytest tests/test_srt.py -v
"""

import os

import pytest
from dotenv import load_dotenv

from utils.srt import build_srt, seconds_to_srt_time

load_dotenv()


def test_time_zero():
    assert seconds_to_srt_time(0.0) == "00:00:00,000"


def test_time_minutes():
    assert seconds_to_srt_time(65.5) == "00:01:05,500"


def test_time_hours():
    assert seconds_to_srt_time(3661.25) == "01:01:01,250"


def test_time_millisecond_rounding_carries():
    assert seconds_to_srt_time(59.9996) == "00:01:00,000"


def test_build_srt_creates_file(tmp_path):
    segments = [
        {"id": 0, "start": 0.0, "end": 4.2, "translated_text": "Hola"},
        {"id": 1, "start": 4.2, "end": 7.5, "translated_text": "Bienvenidos"},
    ]
    path = build_srt(segments, "es_test", str(tmp_path))
    assert os.path.exists(path)


def test_build_srt_content(tmp_path):
    segments = [
        {"id": 0, "start": 0.0, "end": 2.0, "translated_text": "Hola mundo"},
    ]
    path = build_srt(segments, "es_content_test", str(tmp_path))
    with open(path, encoding="utf-8") as srt_file:
        content = srt_file.read()
    assert "00:00:00,000 --> 00:00:02,000" in content
    assert "Hola mundo" in content


def test_translate_segments_preserves_input_and_sparse_ids(monkeypatch):
    import pipeline.translate as translate_module

    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr(translate_module, "Groq", lambda api_key: object())
    monkeypatch.setattr(
        translate_module,
        "_translate_batch",
        lambda client, batch, language_name: {
            batch[0]["id"]: "Hola",
        },
    )

    segments = [
        {"id": 10, "start": 0.0, "end": 2.0, "text": "Hello"},
        {"id": 42, "start": 2.0, "end": 4.0, "text": "World"},
    ]
    result = translate_module.translate_segments(segments, "es")

    assert result[0]["translated_text"] == "Hola"
    assert result[1]["translated_text"] == "World"
    assert "translated_text" not in segments[0]
    assert "translated_text" not in segments[1]


@pytest.mark.live
@pytest.mark.skipif(
    not os.getenv("GROQ_API_KEY"),
    reason="GROQ_API_KEY is not configured",
)
def test_translate_segments_live():
    """Live test - requires GROQ_API_KEY in .env."""
    from pipeline.translate import translate_segments

    test_segments = [
        {
            "id": 0,
            "start": 0.0,
            "end": 3.0,
            "text": "Good morning.",
            "speaker": "SPEAKER_1",
        }
    ]
    result = translate_segments(test_segments, "es")
    assert "translated_text" in result[0]
    assert len(result[0]["translated_text"]) > 0