import json
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from audio_intelligence.emotion import classify_emotion
from audio_intelligence.quality import analyze_quality
from audio_intelligence.separation import separate_vocals
from audio_intelligence.tts_benchmark import benchmark_tts


def test_quality_report_for_mono_audio(tmp_path):
    path = tmp_path / "tone.wav"
    sample_rate = 16000
    t = np.arange(sample_rate) / sample_rate
    sf.write(path, 0.2 * np.sin(2 * np.pi * 440 * t), sample_rate)
    result = analyze_quality(str(path))
    assert result["duration_seconds"] == 1.0
    assert result["sample_rate"] == sample_rate
    assert result["channels"] == 1
    assert result["clipping_detected"] is False
    assert result["silence_ratio_estimate"] == 0.0


def test_quality_handles_stereo_and_silence(tmp_path):
    path = tmp_path / "stereo.wav"
    sf.write(path, np.zeros((8000, 2), dtype=np.float32), 16000)
    result = analyze_quality(str(path))
    assert result["channels"] == 2
    assert result["silence_ratio_estimate"] == 1.0
    assert result["rms_amplitude"] == 0.0
    assert result["warnings"]


def test_quality_detects_clipping(tmp_path):
    path = tmp_path / "clipped.wav"
    sf.write(path, np.ones(8000, dtype=np.float32), 16000)
    assert analyze_quality(str(path))["clipping_detected"] is True


def test_quality_rejects_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        analyze_quality(str(tmp_path / "missing.wav"))


def test_quality_rejects_empty_file(tmp_path):
    path = tmp_path / "empty.wav"
    sf.write(path, np.array([], dtype=np.float32), 16000)
    with pytest.raises(ValueError, match="empty"):
        analyze_quality(str(path))


def test_emotion_without_model_is_unknown(monkeypatch, tmp_path):
    path = tmp_path / "tone.wav"
    sf.write(path, np.zeros(16000), 16000)
    monkeypatch.delenv("AUDIO_EMOTION_MODEL", raising=False)
    monkeypatch.delenv("AUDIO_EMOTION_LABEL_MAP", raising=False)
    result = classify_emotion(str(path))
    assert result["label"] == "unknown"
    assert result["available"] is False


def test_emotion_rejects_invalid_label_map(monkeypatch):
    monkeypatch.setenv("AUDIO_EMOTION_MODEL", "example/model")
    monkeypatch.setenv("AUDIO_EMOTION_LABEL_MAP", json.dumps({"class_0": "not-an-emotion"}))
    with pytest.raises(ValueError, match="Unsupported canonical emotion"):
        classify_emotion("unused.wav")


def test_separation_rejects_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        separate_vocals(str(tmp_path / "missing.wav"))


def test_tts_rejects_empty_text(tmp_path):
    with pytest.raises(ValueError, match="must not be empty"):
        benchmark_tts("  ", "es", str(tmp_path))


def test_tts_marks_unconfigured_edge_language(monkeypatch, tmp_path):
    def fail_gtts_import():
        raise ImportError("not installed")

    # The benchmark should still return an explicit Edge-unsupported result.
    with patch.dict("sys.modules", {"gtts": None}):
        result = benchmark_tts("Hola", "ta", str(tmp_path))
    assert result[0]["skipped"] is True
    assert result[0]["success"] is False
