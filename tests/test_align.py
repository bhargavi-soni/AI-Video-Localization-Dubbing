"""
Tests for tts.py, align.py, and assemble.py.
Run with: python -m pytest tests/test_align.py -v
"""

import os
import pytest


def test_tts_creates_audio_file():
    """edge-tts should create an MP3 file (needs internet)."""
    from pipeline.tts import synthesize_segment
    seg = {
        "id": 99,
        "start": 0.0, "end": 3.0,
        "text": "Test",
        "translated_text": "Prueba",
        "speaker": "SPEAKER_1"
    }
    result = synthesize_segment(seg, "es", output_dir="tts_test_output")
    assert os.path.exists(result["audio_path"])
    assert result["tts_duration"] > 0
    # Clean up
    os.remove(result["audio_path"])
    try:
        os.rmdir("tts_test_output")
    except Exception:
        pass


def test_align_silent_track_when_no_segments(tmp_path):
    """With no segments, align_and_mix should still produce a WAV file."""
    from pipeline.align import align_and_mix
    out = str(tmp_path / "silent.wav")
    result = align_and_mix([], video_duration=2.0, output_path=out)
    assert os.path.exists(result)


def test_assemble_missing_video(tmp_path):
    """Should raise FileNotFoundError for missing video."""
    from pipeline.assemble import assemble_video
    with pytest.raises(FileNotFoundError):
        assemble_video(
            "no_video.mp4",
            "no_audio.wav",
            "es",
            str(tmp_path)
        )
