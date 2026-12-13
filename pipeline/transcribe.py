
import math
import os
import re
import tempfile
import time
from difflib import SequenceMatcher

from dotenv import load_dotenv
from groq import Groq

from config import AUDIO_CHUNK_SEC, WHISPER_MODEL
from utils.ffmpeg_utils import get_duration, split_audio

load_dotenv()

CHUNK_DURATION_SEC = AUDIO_CHUNK_SEC
CHUNK_OVERLAP_SEC = 2
MAX_RETRIES = 3
DUPLICATE_TEXT_SIMILARITY = 0.92


def transcribe_audio(audio_path: str, language: str = None) -> list[dict]:
    """Transcribe audio and return validated, globally timestamped segments.

    Speaker identity is deliberately left unset here.
    Genuine speaker identification belongs to diarization.
    """

    if not os.path.isfile(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not found in .env file")

    duration = get_duration(audio_path)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Audio has an invalid or zero duration")

    client = Groq(api_key=api_key)

    if duration <= CHUNK_DURATION_SEC:
        print("Transcribing audio...")
        segments = _transcribe_chunk(client, audio_path, 0, language)

    else:
        if CHUNK_OVERLAP_SEC < 0 or CHUNK_OVERLAP_SEC >= CHUNK_DURATION_SEC:
            raise ValueError(
                "Chunk overlap must be >= 0 and smaller than chunk duration"
            )

        stride = CHUNK_DURATION_SEC - CHUNK_OVERLAP_SEC
        total_chunks = int(math.ceil(duration / stride))

        print(
            f"Audio is {duration:.1f}s long. "
            f"Transcribing in {total_chunks} overlapping chunks..."
        )

        segments = []

        with tempfile.TemporaryDirectory(
            prefix="dubflow_chunks_"
        ) as temp_dir:

            start_sec = 0.0
            chunk_index = 0

            while start_sec < duration:
                chunk_index += 1

                chunk_duration = min(
                    CHUNK_DURATION_SEC,
                    duration - start_sec
                )

                chunk_path = os.path.join(
                    temp_dir,
                    f"chunk_{chunk_index}.wav"
                )

                print(
                    f"Transcribing chunk {chunk_index}/{total_chunks}..."
                )

                split_audio(
                    audio_path,
                    start_sec,
                    chunk_duration,
                    chunk_path
                )

                chunk_segments = _transcribe_chunk(
                    client,
                    chunk_path,
                    start_sec,
                    language
                )

                segments.extend(chunk_segments)
                start_sec += stride

    segments = _deduplicate_segments(segments)
    segments.sort(key=lambda item: (item["start"], item["end"]))

    for index, segment in enumerate(segments):
        segment["id"] = index
        segment.pop("speaker", None)
        segment.pop("speaker_id", None)

    if not segments:
        raise RuntimeError(
            "Transcription produced no usable speech segments"
        )

    print(f"Transcription complete: {len(segments)} segments.")

    return segments


def _normalize_text(value: str) -> str:
    """Normalize text conservatively for overlap duplicate comparison."""
    return re.sub(
        r"[^\w]+",
        " ",
        value.casefold()
    ).strip()


def _deduplicate_segments(segments: list[dict]) -> list[dict]:
    """Remove highly similar segments only when their timestamps overlap."""

    ordered = sorted(
        segments,
        key=lambda item: (item["start"], item["end"])
    )

    kept = []

    for candidate in ordered:
        candidate_text = _normalize_text(
            candidate.get("text", "")
        )

        duplicate_index = None

        if candidate_text:
            for index in range(max(0, len(kept) - 8), len(kept)):
                previous = kept[index]

                previous_text = _normalize_text(
                    previous.get("text", "")
                )

                if not previous_text:
                    continue

                overlap = min(
                    previous["end"],
                    candidate["end"]
                ) - max(
                    previous["start"],
                    candidate["start"]
                )

                shorter_duration = min(
                    previous["end"] - previous["start"],
                    candidate["end"] - candidate["start"]
                )

                if shorter_duration <= 0 or overlap <= 0:
                    continue

                similarity = SequenceMatcher(
                    None,
                    previous_text,
                    candidate_text
                ).ratio()

                if (
                    similarity >= DUPLICATE_TEXT_SIMILARITY
                    and overlap / shorter_duration >= 0.5
                ):
                    duplicate_index = index
                    break

        if duplicate_index is None:
            kept.append(candidate)

    return kept


def _transcribe_chunk(
    client,
    chunk_path: str,
    offset_sec: float,
    language: str = None,
) -> list[dict]:
    """Transcribe one audio chunk and validate adjusted timestamps."""

    for attempt in range(MAX_RETRIES):
        try:
            with open(chunk_path, "rb") as audio_file:

                request_args = {
                    "file": audio_file,
                    "model": WHISPER_MODEL,
                    "response_format": "verbose_json",
                    "timestamp_granularities": ["segment"],
                }

                if language:
                    request_args["language"] = language

                response = client.audio.transcriptions.create(
                    **request_args
                )

            raw_segments = response.segments

            if not raw_segments:
                raise RuntimeError(
                    "Groq returned no timestamped segments"
                )

            segments = []

            for raw in raw_segments:

                if isinstance(raw, dict):
                    start = raw.get("start")
                    end = raw.get("end")
                    text = raw.get("text", "")

                else:
                    start = raw.start
                    end = raw.end
                    text = raw.text

                try:
                    local_start = float(start)
                    local_end = float(end)

                except (TypeError, ValueError) as exc:
                    raise RuntimeError(
                        "Groq returned non-numeric segment timestamps"
                    ) from exc

                segment_text = str(text).strip()

                if (
                    not math.isfinite(local_start)
                    or not math.isfinite(local_end)
                    or local_start < 0
                    or local_end <= local_start
                    or not segment_text
                ):
                    raise RuntimeError(
                        "Groq returned an invalid or empty speech segment"
                    )

                segments.append({
                    "id": len(segments),
                    "start": local_start + offset_sec,
                    "end": local_end + offset_sec,
                    "text": segment_text,
                })

            return segments

        except Exception as exc:

            if attempt == MAX_RETRIES - 1:
                raise RuntimeError(
                    f"Transcription failed after {MAX_RETRIES} "
                    f"attempts: {exc}"
                ) from exc

            wait = 2 ** attempt

            print(
                f"  Attempt {attempt + 1} failed: {exc}. "
                f"Retrying in {wait}s..."
            )

            time.sleep(wait)

    return []
