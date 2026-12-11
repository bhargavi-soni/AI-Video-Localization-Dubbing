import numpy as np
import soundfile as sf


def analyze_quality(audio_path: str) -> dict:
    audio, sample_rate = sf.read(
        audio_path,
        always_2d=True,
        dtype="float32"
    )

    if audio.size == 0:
        raise ValueError("Audio file is empty")

    peak = float(np.max(np.abs(audio)))
    rms = float(np.sqrt(np.mean(np.square(audio))))

    frame = max(1, int(sample_rate * 0.05))
    mono = np.mean(audio, axis=1)

    frame_rms = [
        float(np.sqrt(np.mean(np.square(mono[i:i+frame]))))
        for i in range(0, len(mono), frame)
        if len(mono[i:i+frame])
    ]

    silence_ratio = (
        sum(x < 0.003 for x in frame_rms) / max(1, len(frame_rms))
    )

    return {
        "duration_seconds": round(len(audio) / sample_rate, 3),
        "sample_rate": int(sample_rate),
        "channels": int(audio.shape[1]),
        "peak_amplitude": round(peak, 6),
        "rms_amplitude": round(rms, 6),
        "clipping_detected": bool(peak >= 0.999),
        "silence_ratio_estimate": round(float(silence_ratio), 4),
        "warnings": []
    }