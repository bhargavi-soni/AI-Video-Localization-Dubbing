"""Lightweight, dependency-minimal audio signal quality metrics."""
from pathlib import Path

import numpy as np
import soundfile as sf


def analyze_quality(audio_path: str) -> dict:
    """Measure basic signal properties; this is not a speech-intelligibility score."""
    path = Path(audio_path)
    if not path.is_file():
        raise FileNotFoundError(f"Audio file not found: {path}")

    audio, sample_rate = sf.read(path, always_2d=True, dtype="float32")
    if audio.size == 0 or audio.shape[0] == 0:
        raise ValueError("Audio file is empty")
    if sample_rate <= 0:
        raise ValueError("Audio has an invalid sample rate")
    if not np.isfinite(audio).all():
        raise ValueError("Audio contains NaN or infinite samples")

    peak = float(np.max(np.abs(audio)))
    rms = float(np.sqrt(np.mean(np.square(audio))))
    frame_size = max(1, int(sample_rate * 0.05))
    mono = np.mean(audio, axis=1)

    frame_rms = [
        float(np.sqrt(np.mean(np.square(mono[start:start + frame_size]))))
        for start in range(0, len(mono), frame_size)
    ]
    silence_ratio = sum(level < 0.003 for level in frame_rms) / len(frame_rms)

    warnings = []
    if peak >= 0.999:
        warnings.append("Peak level is at or near full scale; clipping may be present.")
    if silence_ratio >= 0.5:
        warnings.append("At least half of the measured frames are near-silent.")
    if rms < 0.005:
        warnings.append("Overall signal level is very low.")

    return {
        "duration_seconds": round(len(audio) / sample_rate, 3),
        "sample_rate": int(sample_rate),
        "channels": int(audio.shape[1]),
        "peak_amplitude": round(peak, 6),
        "rms_amplitude": round(rms, 6),
        "clipping_detected": bool(peak >= 0.999),
        "silence_ratio_estimate": round(float(silence_ratio), 4),
        "warnings": warnings,
        "limitations": [
            "These are signal-level indicators, not a speech intelligibility or perceptual quality score.",
            "The silence estimate uses a fixed amplitude threshold and may classify quiet speech as silence."
        ],
    }
