import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from audio_intelligence.quality import analyze_quality
from audio_intelligence.emotion import classify_emotion
from audio_intelligence.pipeline import analyze_audio
from audio_intelligence.separation import separate_vocals
from audio_intelligence.tts_benchmark import benchmark_tts


def write_audio(path, audio, sample_rate=16000):
    sf.write(path, audio, sample_rate)
    return path


def test_quality_report_and_stereo(tmp_path):
    path = tmp_path / "tone.wav"
    sample_rate = 16000
    t = np.arange(sample_rate) / sample_rate
    stereo = np.column_stack((0.2 * np.sin(2 * np.pi * 440 * t),) * 2)
    result = analyze_quality(write_audio(path, stereo, sample_rate))
    assert result["duration_seconds"] == 1.0
    assert result["sample_rate"] == sample_rate
    assert result["channels"] == 2
    assert result["clipping_detected"] is False


def test_quality_detects_clipping_and_silence(tmp_path):
    path = tmp_path / "clipped.wav"
    audio = np.concatenate((np.zeros(8000), np.ones(8000)))
    result = analyze_quality(write_audio(path, audio))
    assert result["clipping_detected"] is True
    assert result["silence_ratio_estimate"] > 0


def test_quality_rejects_missing_and_empty_files(tmp_path):
    with pytest.raises(FileNotFoundError):
        analyze_quality(tmp_path / "missing.wav")
    path = tmp_path / "empty.wav"
    path.write_bytes(b"")
    with pytest.raises((RuntimeError, ValueError)):
        analyze_quality(path)


def test_emotion_without_model_is_unknown(monkeypatch, tmp_path):
    path = write_audio(tmp_path / "tone.wav", np.zeros(16000))
    monkeypatch.delenv("AUDIO_EMOTION_MODEL", raising=False)
    result = classify_emotion(str(path))
    assert result["label"] == "unknown"
    assert result["available"] is False


def test_emotion_rejects_missing_file(monkeypatch, tmp_path):
    monkeypatch.delenv("AUDIO_EMOTION_MODEL", raising=False)
    with pytest.raises(FileNotFoundError):
        classify_emotion(tmp_path / "missing.wav")


def test_pipeline_reports_optional_separation(tmp_path, monkeypatch):
    monkeypatch.delenv("AUDIO_EMOTION_MODEL", raising=False)
    path = write_audio(tmp_path / "tone.wav", np.zeros(16000))
    result = analyze_audio(str(path))
    assert result["audio_quality"]["duration_seconds"] == 1.0
    assert result["emotion_analysis"]["available"] is False
    assert result["separation"]["available"] is False


def test_separation_rejects_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        separate_vocals(tmp_path / "missing.wav")


def test_tts_rejects_empty_text(tmp_path):
    with pytest.raises(ValueError):
        benchmark_tts("  ", "es", str(tmp_path))
