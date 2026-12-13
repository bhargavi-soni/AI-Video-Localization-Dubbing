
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

        try:
            start = float(word["start"])
            end = float(word["end"])
        except (KeyError, TypeError, ValueError):
            continue

        if not np.isfinite([start, end]).all():
            continue

        if start < 0 or end <= start:
            continue

        word_text = str(word.get("text") or word.get("word") or "").strip()
        if not word_text:
            continue

        valid_words.append({
            "start": start,
            "end": end,
            "raw_speaker": str(speaker) if speaker is not None else "UNKNOWN",
            "text": word_text,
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
            turns[-1]["words"].append(word["text"])
        else:
            turns.append({
                "start": word["start"],
                "end": word["end"],
                "speaker_id": speaker_id,
                "words": [word["text"]],
            })

    for index, turn in enumerate(turns):
        turn["segment_id"] = f"turn_{index:05d}"
        turn["id"] = turn["segment_id"]
        turn["start"] = round(turn["start"], 3)
        turn["end"] = round(turn["end"], 3)
        turn["text"] = " ".join(turn.pop("words")).strip()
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


def _estimate_speaker_gender(audio_path: str, turns: list[dict]) -> dict:
    """Estimate only clearly low/high-pitched voices; leave ambiguous voices unknown.

    This is a lightweight acoustic hint, not a claim about a person's gender.
    """
    try:
        audio, sample_rate = sf.read(audio_path, dtype="float32")
    except Exception:
        return {}

    if audio.ndim > 1:
        audio = np.mean(audio, axis=1)

    profiles = {}
    for speaker in dict.fromkeys(t["speaker_id"] for t in turns):
        samples = []
        for turn in turns:
            if turn["speaker_id"] != speaker:
                continue
            start = max(0, int(float(turn["start"]) * sample_rate))
            end = min(len(audio), int(float(turn["end"]) * sample_rate))
            if end > start:
                samples.append(audio[start:end])

        if not samples:
            continue

        signal = np.concatenate(samples)
        stride = max(1, sample_rate // 8000)
        signal = signal[::stride]
        sr = sample_rate / stride
        frame_size = max(240, int(sr * 0.032))
        hop = max(120, int(sr * 0.016))
        pitches = []

        for offset in range(0, max(0, len(signal) - frame_size), hop):
            frame = signal[offset:offset + frame_size]
            frame = frame - np.mean(frame)
            energy = float(np.dot(frame, frame))
            if energy < 1e-5:
                continue
            corr = np.correlate(frame, frame, mode="full")[frame_size - 1:]
            low_lag = max(1, int(sr / 300))
            high_lag = min(len(corr) - 1, int(sr / 70))
            if high_lag <= low_lag:
                continue
            lag = low_lag + int(np.argmax(corr[low_lag:high_lag + 1]))
            periodicity = float(corr[lag] / corr[0]) if corr[0] else 0.0
            pitch = sr / lag
            if periodicity >= 0.35 and 70 <= pitch <= 300:
                pitches.append(pitch)
            if len(pitches) >= 80:
                break

        if len(pitches) < 5:
            continue

        median_pitch = float(np.median(pitches))
        # Pitch is only a rough acoustic cue. Use conservative bands so
        # higher-pitched male voices and lower-pitched female voices are not
        # confidently misclassified. Ambiguous voices remain unknown.
        if median_pitch <= 150:
            estimate = "male"
        elif median_pitch >= 200:
            estimate = "female"
        else:
            estimate = "unknown"

        profiles[speaker] = {
            "estimated_gender": estimate,
            "median_pitch_hz": round(median_pitch, 1),
        }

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
    speaker_profiles = _estimate_speaker_gender(str(path), turns)
    for turn in turns:
        profile = speaker_profiles.get(turn["speaker_id"], {})
        turn["speaker_gender_estimate"] = profile.get("estimated_gender", "unknown")

    warnings = []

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
        "speakers": speakers,
        "speaker_profiles": speaker_profiles,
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
