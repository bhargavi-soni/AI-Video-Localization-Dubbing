"""
tts.py — Stage 4 of the DubFlow pipeline.
Converts translated text segments to speech audio using edge-tts.
"""

import asyncio
import os
import subprocess
import edge_tts


from config import TTS_VOICES as VOICES  # language code -> edge-tts voice (all 20 languages)


def synthesize_segment(segment: dict, language: str, output_dir: str = "tts_segments") -> dict:
    """Convert one segment's translated text to a speech audio file."""
    os.makedirs(output_dir, exist_ok=True)

    text = segment.get("translated_text") or segment.get("text", "")
    seg_id = segment["id"]
    output_path = os.path.join(output_dir, f"seg_{seg_id}.mp3")

    if language not in VOICES:
        raise ValueError(f"No TTS voice configured for language '{language}'")
    voice = VOICES[language]

    asyncio.run(_synthesize(text, voice, output_path))

    duration = _get_duration(output_path)

    result = dict(segment)
    result["audio_path"] = output_path
    result["tts_duration"] = duration
    return result


async def _synthesize(text: str, voice: str, output_path: str) -> None:
    """Async function that calls edge-tts to generate speech."""
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_path)


def synthesize_all_segments(segments: list[dict], language: str, output_dir: str = "tts_segments") -> list[dict]:
    """Convert all segments to speech. Shows progress as it goes."""
    print(f"Synthesizing {len(segments)} segments in {language}...")
    result = []

    for i, seg in enumerate(segments):
        print(f"  Segment {i+1}/{len(segments)}: {seg.get('translated_text', '')[:40]}...")
        updated_seg = synthesize_segment(seg, language, output_dir)
        result.append(updated_seg)

    print("TTS synthesis complete.")
    return result


def _get_duration(file_path: str) -> float:
    """Get duration of an audio file in seconds using ffprobe."""
    result = subprocess.run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        file_path
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        return float(result.stdout.decode("utf-8").strip())
    except ValueError:
        return 0.0