"""
translate.py - Stage 3 of the DubFlow pipeline.
Translates text segments using Groq LLaMA.
"""

import json
import os
import time
from copy import deepcopy

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

LANGUAGE_NAMES = {
    "es": "Spanish",
    "hi": "Hindi",
    "fr": "French",
    "de": "German",
    "pt": "Portuguese",
    "it": "Italian",
    "ja": "Japanese",
    "zh": "Chinese (Simplified)",
    "ar": "Arabic",
    "ko": "Korean",
}

MODELS = [
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
]


def translate_segments(
    segments: list[dict],
    target_language: str,
) -> list[dict]:
    """Translate all segments into the target language."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not found in .env file")

    if target_language not in LANGUAGE_NAMES:
        raise ValueError(
            f"Unsupported language: '{target_language}'. "
            f"Supported: {list(LANGUAGE_NAMES.keys())}"
        )

    client = Groq(api_key=api_key)
    lang_name = LANGUAGE_NAMES[target_language]
    print(f"Translating {len(segments)} segments to {lang_name}...")

    batch_size = 10
    result_segments = deepcopy(segments)

    for batch_start in range(0, len(segments), batch_size):
        batch = segments[batch_start:batch_start + batch_size]
        batch_num = batch_start // batch_size + 1
        total_batches = (len(segments) + batch_size - 1) // batch_size
        print(f"  Batch {batch_num}/{total_batches}...")

        translations = _translate_batch(client, batch, lang_name)
        result_by_id = {seg["id"]: result_seg for seg, result_seg in zip(segments, result_segments)}

        for seg in batch:
            seg_id = seg["id"]
            if seg_id in translations:
                result_by_id[seg_id]["translated_text"] = translations[seg_id]
            else:
                result_by_id[seg_id]["translated_text"] = seg["text"]
                print(f"  Warning: no translation for segment {seg_id}, using original")

    print("Translation complete.")
    return result_segments


def _translate_batch(
    client: Groq,
    batch: list[dict],
    language_name: str,
) -> dict[int, str]:
    """Translate one batch and return {segment id: translated text}."""
    segments_for_prompt = [{"id": seg["id"], "text": seg["text"]} for seg in batch]

    prompt = f"""You are a professional translator and dubbing expert.
Translate the following video subtitle segments into {language_name}.

Rules:
- Keep the same meaning and tone as the original
- Use natural spoken language (not formal written language)
- Keep proper nouns, brand names, and technical terms unchanged
- Keep each translation close in length to the original (important for lip sync)
- Return ONLY valid JSON, no explanation

Input segments:
{json.dumps(segments_for_prompt, ensure_ascii=False, indent=2)}

Return a JSON object where keys are segment IDs (as strings) and values are translated texts.
Example format: {{"0": "translated text here", "1": "another translation"}}"""

    for model in MODELS:
        for attempt in range(3):
            try:
                response = client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": prompt}],
                    response_format={"type": "json_object"},
                    temperature=0.3,
                )
                raw = response.choices[0].message.content
                parsed = json.loads(raw)
                return {int(k): v for k, v in parsed.items()}
            except Exception as exc:
                if attempt == 2:
                    print(f"  Model {model} failed: {exc}")
                    break
                wait = 2 ** attempt
                print(
                    f"  Attempt {attempt + 1} failed: {exc}. "
                    f"Retrying in {wait}s..."
                )
                time.sleep(wait)

    print("  All models failed for this batch. Using original text.")
    return {}