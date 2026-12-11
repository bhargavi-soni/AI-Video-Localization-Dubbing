from pathlib import Path

import numpy as np
import soundfile as sf


def analyze_quality(audio_path: str) -> dict:
    """Return basic signal-level quality indicators for an audio file."""
    path = Path(audio_path)
    if not path.is_file():
        raise FileNotFoundError(path)

    audio, sample_rate = sf.read(path, always_2d=True, dtype="float32")
    if audio.size == 0:
        raise ValueError("Audio file is empty")
    if sample_rate <= 0 or not np.isfinite(audio).all():
        raise ValueError("Audio contains an invalid sample rate or non-finite samples")

    peak = float(np.max(np.abs(audio)))
    rms = float(np.sqrt(np.mean(np.square(audio))))

    frame_size = max(1, int(sample_rate * 0.05))
    mono = np.mean(audio, axis=1)
    frame_rms = [
        float(np.sqrt(np.mean(np.square(mono[i:i + frame_size]))))
        for i in range(0, len(mono), frame_size)
    ]
    silence_ratio = sum(level < 0.003 for level in frame_rms) / len(frame_rms)

    warnings = []
    if rms < 0.003:
        warnings.append("Audio level is very low; verify audibility.")
    if silence_ratio > 0.8:
        warnings.append("Most 50 ms frames are below the silence threshold.")
    if peak >= 0.999:
        warnings.append("Peak amplitude indicates possible clipping.")

    return {
        "duration_seconds": round(len(audio) / sample_rate, 3),
        "sample_rate": int(sample_rate),
        "channels": int(audio.shape[1]),
        "peak_amplitude": round(peak, 6),
        "rms_amplitude": round(rms, 6),
        "clipping_detected": bool(peak >= 0.999),
        "silence_ratio_estimate": round(float(silence_ratio), 4),
        "silence_threshold": 0.003,
        "frame_duration_ms": 50,
        "warnings": warnings,
    }
