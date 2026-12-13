"""Top-level speech intelligence analysis pipeline."""

import soundfile as sf

from .diarization import diarize_audio
from .interfaces import validate_result
from .overlap import add_overlap_groups


def analyze_audio(audio_path: str, model_id: str | None = None) -> dict:
    info = sf.info(audio_path)
    raw = diarize_audio(audio_path, model_id=model_id)
    segments = add_overlap_groups(raw["segments"])

    warnings = []
    if not segments:
        warnings.append(
            "No speech turns were detected. Check that the audio contains audible "
            "speech and that the selected model can process it."
        )

    result = {
        "media_duration": float(info.duration),
        "speakers": [
            {"speaker_id": speaker_id, "confidence": None}
            for speaker_id in raw["speakers"]
        ],
        "segments": segments,
        "warnings": warnings,
        "model": raw["model"],
    }
    validate_result(result)
    return result
