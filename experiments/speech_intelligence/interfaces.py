"""Stable result contract for speech intelligence experiments."""

import math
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

    try:
        duration = float(result["media_duration"])
    except (TypeError, ValueError) as exc:
        raise ValueError("media_duration must be a finite number") from exc
    if not math.isfinite(duration) or duration < 0:
        raise ValueError("media_duration must be finite and non-negative")

    if not isinstance(result["speakers"], list):
        raise ValueError("speakers must be a list")
    if not isinstance(result["segments"], list):
        raise ValueError("segments must be a list")
    if not isinstance(result["warnings"], list):
        raise ValueError("warnings must be a list")

    for index, segment in enumerate(result["segments"]):
        try:
            start, end = float(segment["start"]), float(segment["end"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Segment {index} must contain numeric start/end values") from exc
        if not math.isfinite(start) or not math.isfinite(end):
            raise ValueError(f"Segment {index} timestamps must be finite")
        if start < 0 or end <= start or end > duration + 0.05:
            raise ValueError(f"Invalid segment time range: {start} - {end}")
        if not segment.get("speaker_id"):
            raise ValueError(f"Segment {index} needs a speaker_id")
