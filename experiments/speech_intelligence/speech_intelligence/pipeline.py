import soundfile as sf
from .interfaces import validate_result
from .diarization import diarize_audio
from .overlap import add_overlap_groups

def analyze_audio(audio_path: str, model_id: str | None = None) -> dict:
    info = sf.info(audio_path)
    raw = diarize_audio(audio_path, model_id=model_id)
    segments = add_overlap_groups(raw["segments"])
    result = {
        "media_duration": float(info.duration),
        "speakers": [{"speaker_id": s, "confidence": None} for s in raw["speakers"]],
        "segments": segments,
        "warnings": [],
        "model": raw["model"],
    }
    validate_result(result)
    return result