"""Small, opt-in TTS smoke benchmark; timing is not a quality score."""
import asyncio
import time
from pathlib import Path


EDGE_VOICES = {
    "en": "en-US-AriaNeural",
    "es": "es-ES-ElviraNeural",
    "hi": "hi-IN-SwaraNeural",
    "fr": "fr-FR-DeniseNeural",
    "de": "de-DE-KatjaNeural",
}


async def _edge(text: str, voice: str, output: str) -> None:
    import edge_tts
    await edge_tts.Communicate(text, voice).save(output)


def _run_edge(text: str, voice: str, output: str) -> None:
    asyncio.run(_edge(text, voice, output))


def benchmark_tts(
    text: str, language: str, output_dir: str = "tts_samples"
) -> list[dict]:
    if not text or not text.strip():
        raise ValueError("TTS benchmark text must not be empty")
    language = language.strip().lower()
    if not language:
        raise ValueError("Language code must not be empty")

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    results = []

    edge_voice = EDGE_VOICES.get(language)
    if edge_voice:
        edge_path = out / f"edge_{language}.mp3"
        start = time.perf_counter()
        try:
            _run_edge(text, edge_voice, str(edge_path))
            results.append({
                "engine": "edge-tts",
                "language": language,
                "voice": edge_voice,
                "seconds": round(time.perf_counter() - start, 3),
                "file": str(edge_path),
                "success": edge_path.is_file() and edge_path.stat().st_size > 0,
            })
        except Exception as exc:
            results.append({
                "engine": "edge-tts",
                "language": language,
                "voice": edge_voice,
                "error": str(exc),
                "success": False,
            })
    else:
        results.append({
            "engine": "edge-tts",
            "language": language,
            "success": False,
            "skipped": True,
            "reason": "No Edge TTS voice is configured for this language in this benchmark.",
        })

    gtts_path = out / f"gtts_{language}.mp3"
    start = time.perf_counter()
    try:
        from gtts import gTTS
        gTTS(text=text, lang=language).save(str(gtts_path))
        results.append({
            "engine": "gTTS",
            "language": language,
            "voice": None,
            "seconds": round(time.perf_counter() - start, 3),
            "file": str(gtts_path),
            "success": gtts_path.is_file() and gtts_path.stat().st_size > 0,
        })
    except Exception as exc:
        results.append({
            "engine": "gTTS",
            "language": language,
            "error": str(exc),
            "success": False,
        })

    return results
