"""Small, opt-in TTS smoke benchmark; timings are not quality scores."""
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
    coroutine = _edge(text, voice, output)
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        asyncio.run(coroutine)
    else:
        coroutine.close()
        raise RuntimeError(
            "benchmark_tts() cannot run inside an active event loop; "
            "call the async _edge() helper from async applications."
        )


def benchmark_tts(text: str, language: str, output_dir: str = "tts_samples") -> list[dict]:
    """Benchmark available providers; records provider errors instead of hiding them."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must be a non-empty string")
    if not isinstance(language, str) or not language.strip():
        raise ValueError("language must be a non-empty language code")

    language = language.strip().lower()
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
            })
        except Exception as exc:
            results.append({"engine": "edge-tts", "language": language, "error": str(exc)})
    else:
        results.append({
            "engine": "edge-tts",
            "language": language,
            "skipped": True,
            "reason": "No Edge TTS voice is configured for this language in this benchmark.",
        })

    try:
        from gtts import gTTS
        gtts_path = out / f"gtts_{language}.mp3"
        start = time.perf_counter()
        gTTS(text=text, lang=language).save(str(gtts_path))
        results.append({
            "engine": "gTTS",
            "language": language,
            "voice": None,
            "seconds": round(time.perf_counter() - start, 3),
            "file": str(gtts_path),
        })
    except Exception as exc:
        results.append({"engine": "gTTS", "language": language, "error": str(exc)})

    if not any("file" in result for result in results):
        results.append({
            "warning": "No provider produced an audio file. Check optional dependencies, language support, and network access."
        })
    return results
