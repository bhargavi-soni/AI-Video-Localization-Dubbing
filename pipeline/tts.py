"""
tts.py — Stage 4 of the DubFlow pipeline.
Converts translated text segments to speech audio using edge-tts.
"""

import asyncio
import os
import subprocess
import edge_tts


# Voice table: language code -> edge-tts voice name
VOICES = {
    "es": "es-ES-AlvaroNeural",
    "hi": "hi-IN-MadhurNeural",
    "fr": "fr-FR-HenriNeural",
    "de": "de-DE-ConradNeural",
    "pt": "pt-BR-AntonioNeural",
    "it": "it-IT-DiegoNeural",
    "ja": "ja-JP-KeitaNeural",
    "zh": "zh-CN-YunxiNeural",
    "ar": "ar-SA-HamedNeural",
    "ko": "ko-KR-InJoonNeural",
    "en": "en-US-ChristopherNeural",
}


def synthesize_segment(segment: dict, language: str, output_dir: str = "tts_segments") -> dict:
    """Convert one segment's translated text to a speech audio file."""
    os.makedirs(output_dir, exist_ok=True)

    text = segment.get("translated_text") or segment.get("text", "")
    seg_id = segment["id"]
    output_path = os.path.join(output_dir, f"seg_{seg_id}.mp3")

    voice = VOICES.get(language, VOICES["en"])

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