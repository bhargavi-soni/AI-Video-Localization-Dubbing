
import asyncio
import time
from pathlib import Path


async def _edge(text: str, voice: str, output: str):
    import edge_tts
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output)


def benchmark_tts(text: str, language: str, output_dir: str = "tts_samples") -> list[dict]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    results = []

    edge_voice = {
        "en": "en-US-AriaNeural",
        "es": "es-ES-ElviraNeural",
        "hi": "hi-IN-SwaraNeural",
        "fr": "fr-FR-DeniseNeural",
        "de": "de-DE-KatjaNeural",
    }.get(language)

    if edge_voice:
        edge_path = out / f"edge_{language}.mp3"
        start = time.perf_counter()
        asyncio.run(_edge(text, edge_voice, str(edge_path)))
        results.append({
            "engine": "edge-tts",
            "language": language,
            "voice": edge_voice,
            "seconds": round(time.perf_counter() - start, 3),
            "file": str(edge_path)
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
            "file": str(gtts_path)
        })
    except Exception as exc:
        results.append({
            "engine": "gTTS",
            "language": language,
            "error": str(exc)
        })

    return results
