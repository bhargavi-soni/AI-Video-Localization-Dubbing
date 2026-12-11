import sys
from pathlib import Path
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from audio_intelligence.quality import analyze_quality
from audio_intelligence.emotion import classify_emotion

def test_quality_report(tmp_path):
    path = tmp_path / "tone.wav"
    sample_rate = 16000
    t = np.arange(sample_rate) / sample_rate
    audio = 0.2 * np.sin(2 * np.pi * 440 * t)
    sf.write(path, audio, sample_rate)
    result = analyze_quality(str(path))
    assert result["duration_seconds"] == 1.0
    assert result["sample_rate"] == sample_rate
    assert result["clipping_detected"] is False

def test_emotion_without_model_is_unknown(monkeypatch, tmp_path):
    path = tmp_path / "tone.wav"
    sf.write(path, np.zeros(16000), 16000)
    monkeypatch.delenv("AUDIO_EMOTION_MODEL", raising=False)
    result = classify_emotion(str(path))
    assert result["label"] == "unknown"
    assert result["available"] is False