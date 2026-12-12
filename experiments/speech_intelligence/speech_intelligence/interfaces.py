from typing import Any

def empty_result(duration: float) -> dict[str, Any]:
    return {
        "media_duration": float(duration),
        "speakers": [],
        "segments": [],
        "warnings": [],
        "model": None,
    }

def validate_result(result: dict[str, Any]) -> None:
    required = {"media_duration", "speakers", "segments", "warnings", "model"}
    missing = required - set(result)
    if missing:
        raise ValueError(f"Missing result keys: {sorted(missing)}")
    duration = float(result["media_duration"])
    if duration < 0:
        raise ValueError("media_duration cannot be negative")
    for seg in result["segments"]:
        start, end = float(seg["start"]), float(seg["end"])
        if start < 0 or end <= start or end > duration + 0.05:
            raise ValueError(f"Invalid segment time range: {start} - {end}")
        if not seg.get("speaker_id"):
            raise ValueError("Every speech segment needs speaker_id")