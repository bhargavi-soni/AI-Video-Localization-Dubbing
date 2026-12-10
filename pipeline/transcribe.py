import os
import tempfile
import time

from dotenv import load_dotenv
from groq import Groq

from config import WHISPER_MODEL
from utils.ffmpeg_utils import get_duration, split_audio

load_dotenv()

CHUNK_DURATION_SEC = 300
MAX_RETRIES = 3


def transcribe_audio(audio_path: str, language: str = None) -> list[dict]:
    """Transcribe audio with Groq Whisper and return timestamped segments."""
    if not os.path.isfile(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not found in .env file")

    duration = get_duration(audio_path)
    if duration <= 0:
        raise ValueError("Audio has an invalid or zero duration")

    client = Groq(api_key=api_key)
    all_segments = []

    if duration <= CHUNK_DURATION_SEC:
        print("Transcribing audio...")
        all_segments.extend(
            _transcribe_chunk(client, audio_path, 0, language)
        )
    else:
        total_chunks = int(
            (duration + CHUNK_DURATION_SEC - 1) // CHUNK_DURATION_SEC
        )
        print(
            f"Audio is {duration:.1f}s long. "
            f"Splitting into {total_chunks} chunks..."
        )

        with tempfile.TemporaryDirectory(prefix="dubflow_chunks_") as temp_dir:
            for chunk_index, start_sec in enumerate(
                range(0, int(duration), CHUNK_DURATION_SEC)
            ):
                chunk_duration = min(
                    CHUNK_DURATION_SEC,
                    duration - start_sec,
                )
                chunk_path = os.path.join(
                    temp_dir,
                    f"chunk_{chunk_index + 1}.wav",
                )

                print(
                    f"Transcribing chunk {chunk_index + 1}/"
                    f"{total_chunks}..."
                )

                split_audio(
                    audio_path,
                    start_sec,
                    chunk_duration,
                    chunk_path,
                )

                chunk_segments = _transcribe_chunk(
                    client,
                    chunk_path,
                    start_sec,
                    language,
                )
                all_segments.extend(chunk_segments)

    # Assign sequential IDs across all chunks.
    for index, segment in enumerate(all_segments):
        segment["id"] = index

    print(f"Transcription complete: {len(all_segments)} segments.")
    return all_segments


def _transcribe_chunk(
    client: Groq,
    chunk_path: str,
    offset_sec: float,
    language: str = None,
) -> list[dict]:
    """Transcribe one audio file and adjust timestamps by its offset."""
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
                    start = raw["start"]
                    end = raw["end"]
                    text = raw["text"]
                else:
                    start = raw.start
                    end = raw.end
                    text = raw.text

                segments.append({
                    "id": len(segments),
                    "start": float(start) + offset_sec,
                    "end": float(end) + offset_sec,
                    "text": str(text).strip(),
                    "speaker": "SPEAKER_1",
                })

            return segments

        except Exception as exc:
            if attempt == MAX_RETRIES - 1:
                raise RuntimeError(
                    f"Transcription failed after {MAX_RETRIES} attempts: "
                    f"{exc}"
                ) from exc

            wait = 2 ** attempt
            print(
                f"  Attempt {attempt + 1} failed: {exc}. "
                f"Retrying in {wait}s..."
            )
            time.sleep(wait)

    return []
