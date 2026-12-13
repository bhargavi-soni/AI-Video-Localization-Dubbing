
"""
DubFlow Stage 4: ElevenLabs TTS with automatic character voice casting.

Priority:
1. Explicit segment voice_id
2. Character voice mapping
3. Configured diarized speaker voice mapping
4. Automatic unique voice assignment for unmapped speakers
5. Character age/gender profile
6. Existing default voice fallback for segments without speaker identity

TTS prefers naturally localized dialogue over literal translations.
Keeps the original synthesize_all_segments interface.
"""

import asyncio
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

import edge_tts
import requests
from dotenv import load_dotenv

from config import TTS_VOICES

from pipeline.voice_registry import (
    select_character_voice,
    assign_speaker_voices,
)


# Load project environment variables reliably.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

API_URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"

DEFAULT_VOICE_ID = "hpp4J3VqNfWAUOO0d1Us"
# Keep v4 as the safe default for this synchronous single-voice TTS endpoint.
# v4 Turbo is intended for the Text-to-Dialogue WebSocket API.
DEFAULT_MODEL_ID = "eleven_v4"


LANGUAGE_CODES = {
    "es": "es", "hi": "hi", "fr": "fr", "de": "de", "pt": "pt",
    "it": "it", "ja": "ja", "zh": "zh", "ar": "ar", "ko": "ko",
    "ta": "ta", "te": "te", "bn": "bn", "mr": "mr", "ur": "ur",
    "nl": "nl", "sv": "sv", "tr": "tr", "vi": "vi", "th": "th",
}


DELIVERY_TAGS = {
    "whisper": "[whispers]",
    "whispering": "[whispers]",
    "shout": "[shouts]",
    "shouting": "[shouts]",
    "excited": "[excited]",
    "sad": "[sad]",
    "laughing": "[laughs]",
    "laugh": "[laughs]",
    "sigh": "[sighs]",
    "sighing": "[sighs]",
    "angry": "[angry]",
    "curious": "[curious]",
    "sarcastic": "[sarcastic]",
    "happy": "[excited]",
    "fearful": "[fearful]",
    "surprised": "[surprised]",
    "disgusted": "[disgusted]",
}


def _speaker_voice_map():
    raw = os.getenv("ELEVENLABS_SPEAKER_VOICES", "").strip()

    if not raw:
        return {}

    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "ELEVENLABS_SPEAKER_VOICES must be valid JSON."
        ) from exc

    if not isinstance(value, dict) or not all(
        isinstance(k, str) and isinstance(v, str) and v.strip()
        for k, v in value.items()
    ):
        raise ValueError(
            "ELEVENLABS_SPEAKER_VOICES must map speaker IDs to voice IDs."
        )

    return {
        key: value.strip()
        for key, value in value.items()
    }


def _get_voice_id(segment, voice_map):
    selected = select_character_voice(segment, voice_map)

    if selected:
        return selected

    voice_id = os.getenv(
        "ELEVENLABS_VOICE_ID",
        DEFAULT_VOICE_ID
    ).strip()

    if not voice_id:
        raise RuntimeError("ELEVENLABS_VOICE_ID is empty.")

    return voice_id


def _safe_segment_id(segment, index):
    raw = str(segment.get("id", index))
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", raw)
    return safe or str(index)


def _tts_cache_fingerprint(payload, voice_id, output_format):
    """Stable cache key so rerunning a job does not spend credits twice."""
    cache_input = {
        "payload": payload,
        "voice_id": voice_id,
        "output_format": output_format,
    }
    encoded = json.dumps(
        cache_input,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _text_for_segment(segment):
    """Prefer natural localized dialogue, with backward compatibility."""

    text = segment.get("localized_text")

    if text is None or not str(text).strip():
        text = segment.get("translated_text")

    if text is None or not str(text).strip():
        raise ValueError(
            f"Segment {segment.get('id', '?')} has no usable "
            "localized_text or translated_text."
        )

    return str(text).strip()


def _delivery_prefix(segment):
    cue = (
        segment.get("delivery")
        or segment.get("emotion")
        or segment.get("emotion_label")
    )

    if not isinstance(cue, str):
        return ""

    if segment.get("emotion_source") == "iic/emotion2vec_plus_large":
        try:
            confidence = float(
                segment.get("emotion_confidence", 0.0)
            )
        except (TypeError, ValueError):
            confidence = 0.0

        if confidence < 0.55 or cue.strip().lower() == "neutral":
            return ""

    tag = DELIVERY_TAGS.get(cue.strip().lower())

    return f"{tag} " if tag else ""



def _synthesize_with_edge_tts(segment, language, output_path):
    """Use the configured free Edge neural voice when ElevenLabs quota is exhausted."""
    lang = (
        str(language)
        .strip()
        .lower()
        .replace("_", "-")
        .split("-")[0]
    )
    voice = TTS_VOICES.get(lang)

    if not voice:
        raise RuntimeError(
            f"ElevenLabs quota is exhausted and no Edge TTS voice is configured for '{lang}'."
        )

    async def _save_audio():
        communicate = edge_tts.Communicate(_text_for_segment(segment), voice)
        await communicate.save(str(output_path))

    try:
        asyncio.run(_save_audio())
    except Exception as exc:
        raise RuntimeError(f"Free Edge TTS fallback failed: {exc}") from exc

    duration = _get_duration(str(output_path))
    if duration <= 0:
        output_path.unlink(missing_ok=True)
        raise RuntimeError("Edge TTS returned invalid audio.")

    result = dict(segment)
    result["audio_path"] = str(output_path)
    result["tts_duration"] = duration
    result["tts_provider"] = "edge-tts"
    result["tts_model"] = "Neural"
    result["tts_voice_id"] = voice
    return result

def synthesize_segment(
    segment,
    language,
    output_dir="tts_segments",
    *,
    previous_text=None,
    next_text=None,
    voice_map=None,
    index=0,
):
    """Generate one naturally localized speech segment."""

    api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()

    if not api_key:
        raise RuntimeError(
            "ELEVENLABS_API_KEY is missing. Check your .env file."
        )

    text = _delivery_prefix(segment) + _text_for_segment(segment)

    voice_id = _get_voice_id(segment, voice_map or {})

    model_id = os.getenv(
        "ELEVENLABS_MODEL_ID",
        DEFAULT_MODEL_ID
    ).strip()

    output_format = os.getenv(
        "ELEVENLABS_OUTPUT_FORMAT",
        "mp3_44100_128"
    ).strip()

    try:
        stability = float(
            os.getenv("ELEVENLABS_STABILITY", "0.45")
        )

        similarity = float(
            os.getenv("ELEVENLABS_SIMILARITY_BOOST", "0.75")
        )

    except ValueError as exc:
        raise ValueError(
            "ElevenLabs stability and similarity must be numbers."
        ) from exc

    if not 0 <= stability <= 1 or not 0 <= similarity <= 1:
        raise ValueError(
            "ElevenLabs stability and similarity must be between 0 and 1."
        )

    lang = (
        str(language)
        .strip()
        .lower()
        .replace("_", "-")
        .split("-")[0]
    )

    payload: dict[str, Any] = {
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": stability,
            "similarity_boost": similarity,
        },
    }

    if lang in LANGUAGE_CODES:
        payload["language_code"] = LANGUAGE_CODES[lang]

    if previous_text:
        payload["previous_text"] = previous_text[-2500:]

    if next_text:
        payload["next_text"] = next_text[:2500]

    os.makedirs(output_dir, exist_ok=True)

    output_path = (
        Path(output_dir)
        / f"seg_{_safe_segment_id(segment, index)}.mp3"
    )
    metadata_path = output_path.with_suffix(".json")
    cache_fingerprint = _tts_cache_fingerprint(
        payload,
        voice_id,
        output_format,
    )

    # Reuse only audio whose sidecar proves it was generated from the exact
    # same text, voice, model, settings, and surrounding context.
    if output_path.exists() and metadata_path.exists():
        try:
            cached_metadata = json.loads(
                metadata_path.read_text(encoding="utf-8")
            )
            if cached_metadata.get("fingerprint") == cache_fingerprint:
                cached_duration = _get_duration(str(output_path))
                if cached_duration > 0:
                    cached_result = dict(segment)
                    cached_result["audio_path"] = str(output_path)
                    cached_result["tts_duration"] = cached_duration
                    cached_result["tts_provider"] = "elevenlabs"
                    cached_result["tts_model"] = model_id
                    cached_result["tts_voice_id"] = voice_id
                    cached_result["tts_cache_hit"] = True
                    print(
                        f"Reusing cached ElevenLabs audio for segment "
                        f"{segment.get('id', index)}."
                    )
                    return cached_result
        except (OSError, ValueError, RuntimeError):
            # A missing, malformed, or unreadable cache is a cache miss.
            pass

    try:
        response = requests.post(
            API_URL.format(voice_id=voice_id),
            params={"output_format": output_format},
            headers={
                "xi-api-key": api_key,
                "Content-Type": "application/json",
                "Accept": "audio/mpeg",
            },
            json=payload,
            timeout=(15, 180),
        )

    except requests.RequestException as exc:
        raise RuntimeError(
            f"ElevenLabs request failed for segment "
            f"{segment.get('id', index)}: {exc}"
        ) from exc

    if not response.ok:
        try:
            detail = response.json()
        except ValueError:
            detail = response.text[:1000]

        error_detail = detail.get("detail", {}) if isinstance(detail, dict) else {}
        if (
            isinstance(error_detail, dict)
            and error_detail.get("code") == "quota_exceeded"
        ):
            allow_edge_fallback = (
                os.getenv("ELEVENLABS_ALLOW_EDGE_FALLBACK", "false")
                .strip()
                .lower()
                in {"1", "true", "yes", "on"}
            )
            if allow_edge_fallback:
                print(
                    "ElevenLabs quota exhausted; using Edge TTS "
                    "because fallback is enabled."
                )
                # Do not leave an old ElevenLabs cache marker beside Edge audio.
                metadata_path.unlink(missing_ok=True)
                return _synthesize_with_edge_tts(
                    segment,
                    lang,
                    output_path,
                )

            raise RuntimeError(
                "ElevenLabs quota is exhausted. Edge TTS fallback is disabled "
                "so the demo cannot silently use a different provider. "
                "Restore ElevenLabs credits or explicitly enable "
                "ELEVENLABS_ALLOW_EDGE_FALLBACK=true."
            )

        raise RuntimeError(
            f"ElevenLabs returned HTTP {response.status_code}: {detail}"
        )

    if not response.content:
        raise RuntimeError("ElevenLabs returned empty audio.")

    output_path.write_bytes(response.content)

    try:
        metadata_path.write_text(
            json.dumps(
                {"fingerprint": cache_fingerprint},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    except OSError as exc:
        # Audio generation succeeded; cache persistence is optional.
        print(f"Warning: could not save TTS cache metadata: {exc}")

    duration = _get_duration(str(output_path))

    if duration <= 0:
        output_path.unlink(missing_ok=True)
        raise RuntimeError("Generated audio is invalid.")

    result = dict(segment)

    result["audio_path"] = str(output_path)
    result["tts_duration"] = duration
    result["tts_provider"] = "elevenlabs"
    result["tts_model"] = model_id
    result["tts_voice_id"] = voice_id
    result["tts_cache_hit"] = False

    return result


def synthesize_all_segments(
    segments,
    language,
    output_dir="tts_segments",
):
    """Generate segments with stable automatic speaker voice casting."""

    if not segments:
        return []

    configured_voice_map = _speaker_voice_map()

    # Allocate voices once for the entire processing job.
    voice_map = assign_speaker_voices(
        segments,
        configured_voice_map,
    )

    print("Speaker voice assignments:")

    for speaker, voice_id in voice_map.items():
        print(f"  {speaker} -> {voice_id}")

    results = []

    for index, segment in enumerate(segments):

        previous = (
            _text_for_segment(segments[index - 1])
            if index > 0 else None
        )

        following = (
            _text_for_segment(segments[index + 1])
            if index + 1 < len(segments) else None
        )

        result = synthesize_segment(
            segment,
            language,
            output_dir,
            previous_text=previous,
            next_text=following,
            voice_map=voice_map,
            index=index,
        )

        results.append(result)

    return results


def _get_duration(file_path):
    """Read generated audio duration using ffprobe."""

    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                file_path,
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=20,
        )

        return float(result.stdout.strip())

    except (
        subprocess.SubprocessError,
        ValueError,
        FileNotFoundError,
    ) as exc:

        raise RuntimeError(
            "Could not read generated audio duration. "
            "Ensure FFmpeg and ffprobe are installed."
        ) from exc
