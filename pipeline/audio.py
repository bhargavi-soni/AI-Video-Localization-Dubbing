"""Production audio-stage coordinator for DubFlow.

Keeps optional separation, speaker diarization, and emotion analysis in one
place. A failure in an optional model/API must not prevent a dubbing job from
continuing with the original extracted audio and neutral/default metadata.
"""

from __future__ import annotations

import os
import re
from difflib import SequenceMatcher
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

    # Run an independent ASR pass on the isolated dialogue stem when source
    # separation succeeded. This gives quiet speech a second chance without
    # relying on clip-specific timestamps or changing background stems.
    if dialogue_path != str(source):
        try:
            from pipeline.transcribe import transcribe_audio

            dialogue_segments = transcribe_audio(dialogue_path)
            segments = _merge_transcript_candidates(segments, dialogue_segments)
            print(
                f"[Audio] Dialogue-stem ASR second pass: "
                f"{len(dialogue_segments)} segments; merged total={len(segments)}."
            )
        except Exception as exc:
            warnings.append(f"Dialogue-stem transcription unavailable: {exc}")
            print(f"[Audio] WARNING: second ASR pass unavailable; using original transcript. {exc}")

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
        if diarized_turns and scribe_segments:
            # Scribe supplies fine-grained speaker turns, but can miss quiet
            # or overlapping dialogue that Groq Whisper captured.
            segments = _restore_uncovered_whisper_segments(
                whisper_segments=segments,
                scribe_segments=scribe_segments,
                diarization=diarization,
                coverage_threshold=0.10,
            )
            print(
                f"[Audio] Using {len(scribe_segments)} Scribe turns "
                f"plus Whisper recovery; total={len(segments)}."
            )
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



def _merge_transcript_candidates(
    primary: list[dict[str, Any]],
    secondary: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Merge two ASR passes while suppressing near-identical overlapping text."""
    combined = [dict(item) for item in primary]
    for candidate in secondary:
        try:
            start = float(candidate["start"])
            end = float(candidate["end"])
        except (KeyError, TypeError, ValueError):
            continue
        if end <= start or not str(candidate.get("text", "")).strip():
            continue

        candidate_words = re.findall(r"\w+", str(candidate["text"]).casefold())
        duplicate_index = None
        for index, existing in enumerate(combined):
            try:
                overlap = min(end, float(existing["end"])) - max(
                    start, float(existing["start"])
                )
            except (KeyError, TypeError, ValueError):
                continue
            if overlap <= 0:
                continue
            existing_words = re.findall(
                r"\w+", str(existing.get("text", "")).casefold()
            )
            if not existing_words or not candidate_words:
                continue
            similarity = SequenceMatcher(
                None, existing_words, candidate_words
            ).ratio()
            shorter_coverage = (
                len(set(existing_words) & set(candidate_words))
                / min(len(existing_words), len(candidate_words))
            )
            if similarity >= 0.80 or shorter_coverage >= 0.80:
                duplicate_index = index
                break

        if duplicate_index is None:
            item = dict(candidate)
            item["source"] = "dialogue_stem_asr"
            combined.append(item)
        else:
            existing = combined[duplicate_index]
            existing_words = re.findall(
                r"\w+", str(existing.get("text", "")).casefold()
            )
            if len(candidate_words) > len(existing_words):
                item = dict(candidate)
                item["source"] = "dialogue_stem_asr"
                combined[duplicate_index] = item

    combined.sort(key=lambda item: (float(item["start"]), float(item["end"])))
    for index, item in enumerate(combined):
        item["id"] = index
    return combined

def _restore_uncovered_whisper_segments(
    whisper_segments: list[dict[str, Any]],
    scribe_segments: list[dict[str, Any]],
    diarization: dict[str, Any],
    coverage_threshold: float = 0.10,
) -> list[dict[str, Any]]:
    """Restore Whisper dialogue omitted by Scribe in time or transcript.

    Scribe turns retain speaker-level timing. Whisper is also restored when
    Scribe overlaps the time range but captures substantially fewer words.
    """
    if not 0 <= coverage_threshold < 1:
        raise ValueError("coverage_threshold must be between 0 and 1")

    from experiments.speech_intelligence.diarization import (
        assign_speakers_to_segments,
    )

    restored = []
    replaced_ranges = []
    for index, whisper in enumerate(whisper_segments):
        try:
            start = float(whisper["start"])
            end = float(whisper["end"])
        except (KeyError, TypeError, ValueError):
            continue

        duration = end - start
        if duration <= 0:
            continue

        overlaps = []
        for turn in scribe_segments:
            overlap_start = max(start, float(turn["start"]))
            overlap_end = min(end, float(turn["end"]))
            if overlap_end > overlap_start:
                overlaps.append((overlap_start, overlap_end))

        # Use union coverage so simultaneous speakers are not double-counted.
        covered = 0.0
        if overlaps:
            overlaps.sort()
            union_start, union_end = overlaps[0]
            for next_start, next_end in overlaps[1:]:
                if next_start <= union_end:
                    union_end = max(union_end, next_end)
                else:
                    covered += union_end - union_start
                    union_start, union_end = next_start, next_end
            covered += union_end - union_start

        coverage = min(1.0, covered / duration)

        # Timestamp coverage alone misses partial transcription failures.
        whisper_words = re.findall(r"\w+", str(whisper.get("text", "")).casefold())
        scribe_text = " ".join(
            str(turn.get("text", ""))
            for turn in scribe_segments
            if min(end, float(turn["end"])) > max(start, float(turn["start"]))
        )
        scribe_words = re.findall(r"\w+", scribe_text.casefold())
        text_coverage = (
            SequenceMatcher(None, whisper_words, scribe_words).ratio()
            if whisper_words else 1.0
        )

        if coverage >= coverage_threshold and text_coverage >= 0.65:
            continue

        fallback = dict(whisper)
        fallback["id"] = f"whisper_recovery_{whisper.get('id', index)}"
        fallback["source"] = "groq_whisper_recovery"
        assigned = assign_speakers_to_segments(
            [fallback], diarization, min_overlap_ratio=0.05
        )[0]
        speaker_id = assigned.get("speaker_id")
        if speaker_id:
            profile = diarization.get("speaker_profiles", {}).get(speaker_id, {})
            assigned["speaker_gender_estimate"] = profile.get(
                "estimated_gender", "unknown"
            )
        restored.append(assigned)
        replaced_ranges.append((start, end))

    # A recovered Whisper segment replaces the Scribe turns in its interval;
    # keeping both would dub the already-recognized words twice.
    retained_scribe = [
        turn for turn in scribe_segments
        if not any(
            min(float(turn["end"]), recovered_end)
            > max(float(turn["start"]), recovered_start)
            for recovered_start, recovered_end in replaced_ranges
        )
    ]
    combined = retained_scribe + restored
    combined.sort(key=lambda item: (float(item["start"]), float(item["end"])))
    if restored:
        print(
            f"[Audio] Recovered {len(restored)} Whisper segment(s) "
            "because Scribe missed dialogue by timestamp or transcript text."
        )
    return combined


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
