
"""ElevenLabs Scribe adapter for speaker diarization and transcript alignment."""

import os
import mimetypes
from pathlib import Path

import numpy as np
import requests
import soundfile as sf

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

DEFAULT_MODEL = "scribe_v3"
API_URL = "https://api.elevenlabs.io/v1/speech-to-text"
API_TIMEOUT = 180

# Maximum silence allowed when combining consecutive words
# into one speaker turn.
TURN_MERGE_GAP = 1.0


def empty_result(duration: float, model_id: str | None = None) -> dict:
    """Return a consistent empty result."""

    return {
        "media_duration": float(duration),
        "segments": [],
        "speakers": [],
        "warnings": [],
        "model": model_id,
    }


def _normalize_speaker_ids(raw_speakers: list[str]) -> dict:
    """Normalize Scribe speaker IDs into the project's voice-map format."""

    mapping = {}

    for raw_id in raw_speakers:
        if raw_id not in mapping:
            mapping[raw_id] = f"SPEAKER_{len(mapping):02d}"

    return mapping


def _load_api_key() -> str:
    """Load the ElevenLabs API key."""

    load_dotenv(PROJECT_ROOT / ".env", override=False)

    api_key = os.getenv("ELEVENLABS_API_KEY")

    if not api_key:
        raise RuntimeError(
            "ELEVENLABS_API_KEY is missing. "
            "Set it in your project .env file."
        )

    return api_key


def _transcribe_and_diarize(path: Path) -> dict:
    """Run Scribe transcription with speaker diarization."""

    api_key = _load_api_key()

    mime_type = (
        mimetypes.guess_type(path.name)[0]
        or "application/octet-stream"
    )

    try:
        with path.open("rb") as audio_file:
            response = requests.post(
                API_URL,
                headers={"xi-api-key": api_key},
                data={
                    "model_id": DEFAULT_MODEL,
                    "diarize": "true",
                    "timestamps_granularity": "word",
                    "tag_audio_events": "false",
                },
                files={
                    "file": (
                        path.name,
                        audio_file,
                        mime_type,
                    )
                },
                timeout=API_TIMEOUT,
            )

    except requests.RequestException as exc:
        raise RuntimeError(
            f"ElevenLabs Scribe request failed: {exc}"
        ) from exc

    if not response.ok:
        try:
            error_detail = response.json()
        except ValueError:
            error_detail = response.text[:1000]

        raise RuntimeError(
            "ElevenLabs Scribe returned "
            f"HTTP {response.status_code}: {error_detail}"
        )

    try:
        result = response.json()
    except ValueError as exc:
        raise RuntimeError(
            "ElevenLabs Scribe returned invalid JSON."
        ) from exc

    if not isinstance(result, dict):
        raise RuntimeError(
            "Unexpected Scribe response format."
        )

    return result


def _extract_turns(words: list[dict]) -> tuple[list[dict], list[str]]:
    """Convert word-level diarization into continuous speaker turns."""

    valid_words = []
    warnings = []

    for word in words:
        if not isinstance(word, dict):
            continue

        # Ignore spacing and non-word entries.
        if word.get("type") not in (None, "word"):
            continue

        speaker = word.get("speaker_id")

        if speaker is None:
            continue

        try:
            start = float(word["start"])
            end = float(word["end"])
        except (KeyError, TypeError, ValueError):
            continue

        if not np.isfinite([start, end]).all():
            continue

        if start < 0 or end <= start:
            continue

        valid_words.append({
            "start": start,
            "end": end,
            "raw_speaker": str(speaker),
        })

    valid_words.sort(
        key=lambda item: (item["start"], item["end"])
    )

    if not valid_words:
        warnings.append(
            "Scribe did not return usable word-level speaker assignments."
        )
        return [], warnings

    raw_speakers = [
        word["raw_speaker"] for word in valid_words
    ]

    speaker_mapping = _normalize_speaker_ids(raw_speakers)

    turns = []

    for word in valid_words:
        speaker_id = speaker_mapping[word["raw_speaker"]]

        if (
            turns
            and turns[-1]["speaker_id"] == speaker_id
            and word["start"] - turns[-1]["end"] <= TURN_MERGE_GAP
        ):
            turns[-1]["end"] = max(
                turns[-1]["end"],
                word["end"],
            )
        else:
            turns.append({
                "start": word["start"],
                "end": word["end"],
                "speaker_id": speaker_id,
            })

    for index, turn in enumerate(turns):
        turn["segment_id"] = f"turn_{index:05d}"
        turn["start"] = round(turn["start"], 3)
        turn["end"] = round(turn["end"], 3)
        turn["speaker"] = turn["speaker_id"]
        turn["speaker_confidence"] = None
        turn["speech_probability"] = None
        turn["overlap_group"] = None
        turn["source_chunk"] = 0
        turn["warnings"] = []

    speakers = list(dict.fromkeys(
        turn["speaker_id"] for turn in turns
    ))

    return turns, speakers


def _estimate_speaker_genders(audio_path, turns):
    """Estimate perceived voice pitch class; ambiguous voices remain unknown."""
    audio, sr = sf.read(audio_path, dtype="float32")
    if audio.ndim > 1:
        audio = np.mean(audio, axis=1)
    spans = {}
    for turn in turns:
        spans.setdefault(turn["speaker_id"], []).append((turn["start"], turn["end"]))
    profiles = {}
    for speaker, ranges in spans.items():
        pitches = []
        for start, end in ranges[:12]:
            x = audio[max(0, int(start * sr)):min(len(audio), int(end * sr))]
            if len(x) < int(sr * 0.25):
                continue
            frame, hop = int(sr * 0.04), int(sr * 0.02)
            for offset in range(0, len(x) - frame + 1, hop):
                y = x[offset:offset + frame].astype(np.float64)
                y -= np.mean(y)
                y *= np.hanning(len(y))
                ac = np.correlate(y, y, mode="full")[len(y) - 1:]
                if ac[0] <= 1e-9:
                    continue
                lo, hi = max(1, int(sr / 300)), min(frame - 2, int(sr / 70))
                lag = int(np.argmax(ac[lo:hi + 1])) + lo
                if ac[lag] / ac[0] >= 0.35:
                    pitches.append(sr / lag)
        median = float(np.median(pitches)) if pitches else None
        gender = "male" if median is not None and median < 155 else "female" if median is not None and median > 185 else None
        profiles[speaker] = {"gender": gender, "pitch_hz": round(median, 1) if median is not None else None}
    return profiles

def _assign_overlap_groups(turns: list[dict]) -> None:
    """Mark groups of turns that overlap in time."""

    next_group = 0

    for index, current in enumerate(turns):
        if current["overlap_group"] is not None:
            continue

        overlapping_indices = []

        for other_index in range(index + 1, len(turns)):
            other = turns[other_index]

            if other["start"] >= current["end"]:
                break

            if (
                current["start"] < other["end"]
                and other["start"] < current["end"]
            ):
                overlapping_indices.append(other_index)

        if overlapping_indices:
            group_id = f"OVERLAP_{next_group:03d}"
            next_group += 1

            current["overlap_group"] = group_id

            for other_index in overlapping_indices:
                turns[other_index]["overlap_group"] = group_id


def diarize_audio(
    audio_path: str,
    model_id: str | None = None,
) -> dict:
    """Identify speakers using ElevenLabs Scribe."""

    path = Path(audio_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Audio file not found: {path}"
        )

    try:
        audio_info = sf.info(str(path))
    except Exception as exc:
        raise RuntimeError(
            f"Could not inspect audio file '{path}': {exc}"
        ) from exc

    if audio_info.frames <= 0 or audio_info.samplerate <= 0:
        raise ValueError(
            f"Audio file is empty or invalid: {path}"
        )

    duration = audio_info.frames / audio_info.samplerate
    selected_model = model_id or DEFAULT_MODEL

    if selected_model != DEFAULT_MODEL:
        raise ValueError(
            f"Unsupported diarization model: {selected_model}. "
            f"This adapter uses {DEFAULT_MODEL}."
        )

    result = _transcribe_and_diarize(path)

    words = result.get("words")

    if not isinstance(words, list):
        raise RuntimeError(
            "Scribe response did not contain a valid word-level "
            "timestamps array."
        )

    turns, speakers = _extract_turns(words)

    if not turns:
        empty = empty_result(duration, selected_model)
        empty["warnings"].append(
            "Scribe did not detect any usable speaker turns."
        )
        return empty

    _assign_overlap_groups(turns)
    try:
        profiles = _estimate_speaker_genders(str(path), turns)
        for turn in turns:
            profile = profiles.get(turn["speaker_id"], {})
            turn["speaker_gender"] = profile.get("gender")
            turn["speaker_pitch_hz"] = profile.get("pitch_hz")
        warnings = []
    except Exception as exc:
        profiles = {}
        warnings = [f"Speaker pitch analysis unavailable: {exc}"]

    if any(
        word.get("speaker_id") is None
        for word in words
        if isinstance(word, dict)
        and word.get("type") in (None, "word")
    ):
        warnings.append(
            "Some words did not receive speaker assignments."
        )

    return {
        "media_duration": float(duration),
        "segments": turns,
        "speaker_profiles": profiles,
        "speakers": speakers,
        "warnings": warnings,
        "model": selected_model,
    }


def assign_speakers_to_segments(
    transcript_segments: list[dict],
    diarization_result: dict,
    min_overlap_ratio: float = 0.2,
) -> list[dict]:
    """Match transcript segments to diarized speaker turns."""

    if not 0 <= min_overlap_ratio <= 1:
        raise ValueError(
            "min_overlap_ratio must be between 0 and 1."
        )

    diarized_turns = diarization_result.get("segments", [])

    assigned = []

    for transcript in transcript_segments:
        segment = dict(transcript)

        try:
            start = float(segment["start"])
            end = float(segment["end"])
        except (KeyError, TypeError, ValueError):
            raise ValueError(
                f"Transcript segment has invalid timestamps: {segment}"
            )

        duration = end - start

        if not np.isfinite([start, end]).all() or duration <= 0:
            raise ValueError(
                f"Transcript segment has invalid time range: {segment}"
            )

        overlap_by_speaker = {}

        for turn in diarized_turns:
            overlap_start = max(start, float(turn["start"]))
            overlap_end = min(end, float(turn["end"]))
            overlap = max(0.0, overlap_end - overlap_start)

            if overlap > 0:
                speaker_id = turn["speaker_id"]
                overlap_by_speaker[speaker_id] = (
                    overlap_by_speaker.get(speaker_id, 0.0)
                    + overlap
                )

        if overlap_by_speaker:
            best_speaker = max(
                overlap_by_speaker,
                key=overlap_by_speaker.get,
            )
            best_ratio = (
                overlap_by_speaker[best_speaker] / duration
            )
        else:
            best_speaker = None
            best_ratio = 0.0

        if best_ratio >= min_overlap_ratio:
            segment["speaker"] = best_speaker
            segment["speaker_id"] = best_speaker
        else:
            segment["speaker"] = None
            segment["speaker_id"] = None

        assigned.append(segment)

    return assigned
