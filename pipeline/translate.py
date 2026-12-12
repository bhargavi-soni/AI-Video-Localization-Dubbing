"""Context-aware, batch-safe translation for DubFlow."""

import json
import os
import time
from copy import deepcopy
from typing import Any

from dotenv import load_dotenv
from groq import Groq

from config import (
    SUPPORTED_LANGUAGES,
    TRANSLATION_BATCH,
    TRANSLATION_FALLBACK,
    TRANSLATION_MODEL,
)

load_dotenv()

LANGUAGE_NAMES = SUPPORTED_LANGUAGES
MODELS = list(dict.fromkeys([TRANSLATION_MODEL, TRANSLATION_FALLBACK]))
MAX_ATTEMPTS_PER_MODEL = 3
CONTEXT_SEGMENTS = 2


def translate_segments(
    segments: list[dict],
    target_language: str,
) -> list[dict]:
    """Translate subtitle segments while preserving their original metadata.

    Nearby dialogue is included as context, but only the current batch may be
    translated. If translation cannot be completed, fail loudly rather than
    silently returning source-language text as a successful dub.
    """
    if not isinstance(segments, list):
        raise TypeError("segments must be a list of dictionaries")

    if not segments:
        return []

    if target_language not in LANGUAGE_NAMES:
        raise ValueError(
            f"Unsupported language: {target_language!r}. "
            f"Supported: {list(LANGUAGE_NAMES)}"
        )

    batch_size = int(TRANSLATION_BATCH)
    if batch_size < 1:
        raise ValueError("TRANSLATION_BATCH must be at least 1")

    for index, segment in enumerate(segments):
        if not isinstance(segment, dict):
            raise TypeError(f"Segment at index {index} must be a dictionary")
        if "id" not in segment or "text" not in segment:
            raise ValueError(
                f"Segment at index {index} must contain 'id' and 'text'"
            )
        if not isinstance(segment["text"], str) or not segment["text"].strip():
            raise ValueError(f"Segment {segment['id']} has empty or invalid text")

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not found in .env file")

    client = Groq(api_key=api_key)
    language_name = LANGUAGE_NAMES[target_language]
    result_segments = deepcopy(segments)
    result_by_id = {segment["id"]: result for segment, result in zip(segments, result_segments)}

    print(f"Translating {len(segments)} segments to {language_name}...")

    total_batches = (len(segments) + batch_size - 1) // batch_size

    for batch_start in range(0, len(segments), batch_size):
        batch_end = min(batch_start + batch_size, len(segments))
        batch = segments[batch_start:batch_end]
        batch_number = batch_start // batch_size + 1

        context_start = max(0, batch_start - CONTEXT_SEGMENTS)
        context_end = min(len(segments), batch_end + CONTEXT_SEGMENTS)
        context = segments[context_start:context_end]

        print(f"  Batch {batch_number}/{total_batches}...")
        translations = _translate_batch(
            client=client,
            batch=batch,
            context=context,
            language_name=language_name,
        )

        for segment in batch:
            segment_id = segment["id"]
            translated_text = translations.get(segment_id)
            if not translated_text:
                raise RuntimeError(
                    f"Translation failed for segment {segment_id!r} "
                    f"({language_name}); refusing to use the original text."
                )
            result_by_id[segment_id]["translated_text"] = translated_text

    print("Translation complete.")
    return result_segments


def _translate_batch(
    client: Groq,
    batch: list[dict],
    context: list[dict],
    language_name: str,
) -> dict[Any, str]:
    """Translate one batch, using adjacent lines only as dialogue context."""
    requested_ids = [segment["id"] for segment in batch]
    requested_id_strings = {str(segment_id): segment_id for segment_id in requested_ids}

    requested_segments = [
        {"id": segment["id"], "text": segment["text"]}
        for segment in batch
    ]
    context_segments = [
        {"id": segment["id"], "text": segment["text"]}
        for segment in context
    ]

    prompt = f"""You are an expert audiovisual translator and dubbing adapter.

Translate the REQUESTED dialogue segments into {language_name}.

The CONTEXT is the surrounding conversation. Use it to understand who or what
each line refers to, the speaker's intent, tone, idioms, humour, and continuity.
Context lines are reference material only: DO NOT translate them unless they
also appear in REQUESTED SEGMENTS.

Translation requirements:
- Preserve the full meaning, intent, emotional tone, and conversational register.
- Use natural, fluent spoken {language_name}, suitable for voice dubbing.
- Translate idioms and jokes by meaning, not word-for-word.
- Resolve pronouns and references using the surrounding context when clear.
- Keep names, brands, and established proper nouns consistent.
- Do not invent facts, explanations, or dialogue that is not present.
- Keep each line concise and speakable; avoid unnecessarily formal wording.
- Preserve the original segmentation: one output string per requested segment.
- Do not merge, split, omit, reorder, or add segments.
- Return ONLY a valid JSON object. Keys must be the requested segment IDs
  converted to strings; values must be translated strings.

CONTEXT:
{json.dumps(context_segments, ensure_ascii=False)}

REQUESTED SEGMENTS:
{json.dumps(requested_segments, ensure_ascii=False)}

Return exactly this structure:
{{"segment_id": "translated dialogue"}}"""

    last_error = None

    for model in MODELS:
        for attempt in range(MAX_ATTEMPTS_PER_MODEL):
            try:
                response = client.chat.completions.create(
                    model=model,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are a precise professional dialogue translator. "
                                "Follow the requested JSON schema exactly."
                            ),
                        },
                        {"role": "user", "content": prompt},
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.2,
                )

                raw = response.choices[0].message.content
                if not raw:
                    raise ValueError("The translation model returned an empty response")

                parsed = json.loads(raw)
                if not isinstance(parsed, dict):
                    raise ValueError("The translation response must be a JSON object")

                normalized = {}
                for key, value in parsed.items():
                    key_string = str(key)
                    if key_string not in requested_id_strings:
                        continue
                    if not isinstance(value, str) or not value.strip():
                        continue
                    normalized[requested_id_strings[key_string]] = value.strip()

                missing = set(requested_ids) - set(normalized)
                if missing:
                    raise ValueError(
                        f"Translation response omitted segment IDs: {sorted(map(str, missing))}"
                    )

                return normalized

            except Exception as exc:
                last_error = exc
                if attempt + 1 < MAX_ATTEMPTS_PER_MODEL:
                    wait_seconds = 2 ** attempt
                    print(
                        f"  {model} attempt {attempt + 1} failed: {exc}. "
                        f"Retrying in {wait_seconds}s..."
                    )
                    time.sleep(wait_seconds)
                else:
                    print(f"  Model {model} failed: {exc}")

    raise RuntimeError(
        f"All translation models failed for batch IDs "
        f"{requested_ids}. Last error: {last_error}"
    ) from last_error
