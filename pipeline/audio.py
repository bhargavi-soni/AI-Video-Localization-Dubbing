"""Production audio-stage coordinator for DubFlow.

Keeps optional separation, speaker diarization, and emotion analysis in one
place. A failure in an optional model/API must not prevent a dubbing job from
continuing with the original extracted audio and neutral/default metadata.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any


def _usable_audio(path: str | None) -> bool:
    """Return True only when a stem exists and is non-empty."""
    return bool(path and os.path.isfile(path) and os.path.getsize(path) > 44)


def process_audio(
    audio_path: str,
    segments: list[dict[str, Any]],
    work_dir: str,
) -> dict[str, Any]:
    """Prepare dialogue/background stems and enrich transcript segments.

    The original extracted audio is retained as the safe fallback. Speaker
    diarization runs against that original mix; emotion analysis uses the
    dialogue stem when available, otherwise the original mix.
    """
    source = Path(audio_path)
    if not source.is_file() or source.stat().st_size == 0:
        raise FileNotFoundError(f"Original audio file is missing or empty: {audio_path}")

    os.makedirs(work_dir, exist_ok=True)
    dialogue_path = str(source)
    music_path: str | None = None
    effects_path: str | None = None
    warnings: list[str] = []

    # Optional source separation. Never replace the source with a missing or
    # empty dialogue stem.
    try:
        from pipeline.separate import separate_audio

        separated = separate_audio(
            str(source),
            os.path.join(work_dir, "separated"),
        )
        candidate_dialogue = separated.get("dialogue")
        if _usable_audio(candidate_dialogue):
            dialogue_path = str(candidate_dialogue)
            music_candidate = separated.get("music")
            effects_candidate = separated.get("effects")
            music_path = str(music_candidate) if _usable_audio(music_candidate) else None
            effects_path = str(effects_candidate) if _usable_audio(effects_candidate) else None
            print("[Audio] Source separation completed; valid dialogue stem selected.")
        else:
            warnings.append("Separation produced no usable dialogue stem; original audio retained.")
            print("[Audio] No usable dialogue stem; retaining original audio.")
    except Exception as exc:
        warnings.append(f"Source separation unavailable: {exc}")
        print(f"[Audio] WARNING: separation unavailable; retaining original audio. {exc}")

    # Speaker diarization is optional. Run it on the original source to avoid
    # losing speaker turns if separation suppresses quieter voices.
    try:
        from experiments.speech_intelligence.diarization import (
            diarize_audio,
            assign_speakers_to_segments,
        )

        diarization = diarize_audio(str(source))
        print(
            f"[Audio] Diarization model={diarization.get('model')}; "
            f"speakers={len(diarization.get('speakers', []))}; "
            f"turns={len(diarization.get('segments', []))}"
        )
        for warning in diarization.get("warnings", []):
            warnings.append(f"Diarization: {warning}")
            print(f"[Audio] DIARIZATION WARNING: {warning}")

        diarized_turns = diarization.get("segments", [])
        # Scribe provides word-level text and speaker timestamps. Use these
        # turn-sized segments when the transcript is complete so one Whisper
        # segment cannot contain dialogue from two different speakers.
        scribe_segments = [
            {
                "id": turn.get("segment_id") or f"scribe_{index:05d}",
                "start": float(turn["start"]),
                "end": float(turn["end"]),
                "text": str(turn.get("text", "")).strip(),
                "speaker": turn.get("speaker_id"),
                "speaker_id": turn.get("speaker_id"),
                "speaker_gender_estimate": turn.get("speaker_gender_estimate", "unknown"),
            }
            for index, turn in enumerate(diarized_turns)
            if str(turn.get("text", "")).strip()
        ]
        if diarized_turns and scribe_segments and len(scribe_segments) == len(diarized_turns):
            segments = scribe_segments
            print(f"[Audio] Using {len(segments)} Scribe word-aligned speaker turns as transcript.")
        elif diarized_turns:
            segments = assign_speakers_to_segments(
                segments,
                diarization,
                min_overlap_ratio=0.2,
            )
        else:
            warnings.append("No usable speaker turns detected; default voice selection will be used.")
            segments = _clear_speaker_assignments(segments)

        counts: dict[str, int] = {}
        for segment in segments:
            speaker = segment.get("speaker_id") or "UNKNOWN"
            counts[speaker] = counts.get(speaker, 0) + 1
        print(f"[Audio] Transcript speaker distribution: {counts}")

    except Exception as exc:
        warnings.append(f"Speaker diarization unavailable: {exc}")
        print(f"[Audio] WARNING: diarization unavailable; continuing without speaker IDs. {exc}")
        segments = _clear_speaker_assignments(segments)

    # Emotion analysis is also optional. If the model fails unexpectedly,
    # attach neutral metadata and keep the dubbing pipeline alive.
    try:
        from pipeline.emotion import analyze_emotions

        segments = analyze_emotions(dialogue_path, segments)
    except Exception as exc:
        warnings.append(f"Emotion analysis unavailable: {exc}")
        print(f"[Audio] WARNING: emotion analysis unavailable; using neutral cues. {exc}")
        segments = _add_neutral_emotions(segments)

    return {
        "dialogue_path": dialogue_path,
        "music_path": music_path,
        "effects_path": effects_path,
        "segments": segments,
        "warnings": warnings,
    }


def _clear_speaker_assignments(
    segments: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    cleaned = []
    for segment in segments:
        item = dict(segment)
        item["speaker"] = None
        item["speaker_id"] = None
        cleaned.append(item)
    return cleaned


def _add_neutral_emotions(
    segments: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    enriched = []
    for segment in segments:
        item = dict(segment)
        item.setdefault("emotion", "neutral")
        item.setdefault("emotion_confidence", 0.0)
        item.setdefault("emotion_scores", {})
        item.setdefault("emotion_source", "unavailable")
        enriched.append(item)
    return enriched
