
import json
import os
import time
from copy import deepcopy

from dotenv import load_dotenv
from groq import Groq

from config import (
    SUPPORTED_LANGUAGES,
    TRANSLATION_BATCH,
    TRANSLATION_FALLBACK,
    TRANSLATION_MODEL,
)

load_dotenv()

LANGUAGE_NAMES = SUPPORTED_LANGUAGES  # all 20 languages live in config.py

MODELS = [TRANSLATION_MODEL, TRANSLATION_FALLBACK]


# Rough speaking speed (characters per second) used to tell the model how much
# text fits in each segment. Languages written without spaces pack more meaning
# into each character, so they get a lower number.
CHARS_PER_SECOND = {"ja": 8, "zh": 6, "ko": 9}
DEFAULT_CHARS_PER_SECOND = 14


def translate_segments(
    segments: list[dict],
    target_language: str,
) -> list[dict]:
    """Translate all segments into the target language.

    Raises RuntimeError if any segment cannot be translated, so we never dub
    or subtitle untranslated text by accident.
    """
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

    batch_size = TRANSLATION_BATCH
    result_segments = deepcopy(segments)
    result_by_id = {seg["id"]: seg for seg in result_segments}

    for batch_start in range(0, len(segments), batch_size):
        batch = segments[batch_start:batch_start + batch_size]
        batch_num = batch_start // batch_size + 1
        total_batches = (len(segments) + batch_size - 1) // batch_size
        print(f"  Batch {batch_num}/{total_batches}...")

        translations = _translate_batch(client, batch, lang_name, target_language)

        # Ask once more for anything the model skipped.
        missing = [seg for seg in batch if seg["id"] not in translations]
        if missing:
            print(f"  {len(missing)} segment(s) missing, retrying them...")
            translations.update(
                _translate_batch(client, missing, lang_name, target_language)
            )

        still_missing = [seg["id"] for seg in batch if seg["id"] not in translations]
        if still_missing:
            raise RuntimeError(
                f"Translation to {lang_name} failed for segment(s) {still_missing}. "
                "Nothing was dubbed, to avoid mixing languages. Please try again."
            )

        for seg in batch:
            result_by_id[seg["id"]]["translated_text"] = translations[seg["id"]]

    print("Translation complete.")
    return result_segments


def _translate_batch(
    client: Groq,
    batch: list[dict],
    language_name: str,
    language_code: str = "",
) -> dict[int, str]:
    """Translate one batch and return {segment id: translated text}."""
    cps = CHARS_PER_SECOND.get(language_code, DEFAULT_CHARS_PER_SECOND)
    segments_for_prompt = [
        {
            "id": seg["id"],
            "text": seg["text"],
            "seconds": round(max(seg["end"] - seg["start"], 0.5), 1),
            "max_chars": max(12, int(max(seg["end"] - seg["start"], 0.5) * cps)),
        }
        for seg in batch
    ]
    expected_ids = [seg["id"] for seg in batch]

    prompt = f"""You are a professional dubbing adapter, not a literal translator.
The lines below are consecutive speech from ONE video. Rewrite them in {language_name} so an actor could say them naturally while the original plays.

Rules:
- Translate the meaning and the feeling, not word by word. Rephrase idioms and jokes the way a native speaker would say them.
- Use everyday spoken {language_name}: contractions, simple sentences, natural word order. Never sound like a written or machine translation.
- Read all lines together so pronouns, names and tone stay consistent from line to line.
- Each line has a time slot. Keep every translation at or below its max_chars so the voice can finish in time. Shorten by dropping filler words, not by dropping meaning.
- Keep proper nouns, brand names and technical terms unchanged.
- Return exactly one translation per id. Do not merge, split, skip or add lines. No explanations.

Input lines:
{json.dumps(segments_for_prompt, ensure_ascii=False, indent=2)}

Return ONLY a JSON object whose keys are the ids as strings and whose values are the {language_name} lines.
Example: {{"0": "translated line", "1": "next translated line"}}"""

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
                parsed = _parse_translations(raw, expected_ids)
                if not parsed:
                    raise ValueError("model returned no usable translations")
                return parsed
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

    print("  All models failed for this batch.")
    return {}


def _line_text(value) -> str:
    """Turn whatever the model returned for one line into plain text."""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict):
        for key in ("text", "translation", "translated_text"):
            if isinstance(value.get(key), str):
                return value[key].strip()
        return ""
    return "" if value is None else str(value).strip()


def _parse_translations(raw: str, expected_ids: list[int]) -> dict[int, str]:
    """Read the model's JSON into {id: text}, tolerating common shapes.

    Accepts {"0": "..."}, {"translations": {"0": "..."}} and
    [{"id": 0, "text": "..."}]. Ignores ids we did not ask for and empty lines.
    """
    data = json.loads(raw)

    # Unwrap {"translations": ...} style wrappers.
    while isinstance(data, dict) and len(data) == 1:
        only_key, only_value = next(iter(data.items()))
        if str(only_key).strip().lstrip("-").isdigit():
            break
        if isinstance(only_value, (dict, list)):
            data = only_value
        else:
            break

    found: dict[int, str] = {}
    if isinstance(data, dict):
        for key, value in data.items():
            try:
                found[int(str(key).strip())] = _line_text(value)
            except ValueError:
                continue
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, dict) and "id" in item:
                try:
                    found[int(item["id"])] = _line_text(item)
                except (TypeError, ValueError):
                    continue

    wanted = set(expected_ids)
    return {i: text for i, text in found.items() if i in wanted and text}
