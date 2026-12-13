
"""Context-aware translation and natural spoken localization for DubFlow."""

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
    """Translate dialogue, then adapt it into natural spoken target language.

    Pass 1: Faithful, context-aware translation.
    Pass 2: Natural spoken localization for audiovisual dubbing.

    Original segment metadata, IDs, timestamps and ordering are preserved.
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

    seen_ids = set()

    for index, segment in enumerate(segments):
        if not isinstance(segment, dict):
            raise TypeError(
                f"Segment at index {index} must be a dictionary"
            )

        if "id" not in segment or "text" not in segment:
            raise ValueError(
                f"Segment at index {index} must contain 'id' and 'text'"
            )

        if not isinstance(segment["text"], str) or not segment["text"].strip():
            raise ValueError(
                f"Segment {segment.get('id')} has empty or invalid text"
            )

        segment_id = segment["id"]

        if segment_id in seen_ids:
            raise ValueError(f"Duplicate segment ID: {segment_id!r}")

        seen_ids.add(segment_id)

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError("GROQ_API_KEY not found in .env file")

    client = Groq(api_key=api_key)
    language_name = LANGUAGE_NAMES[target_language]

    result_segments = deepcopy(segments)

    result_by_id = {
        segment["id"]: result
        for segment, result in zip(segments, result_segments)
    }

    total_batches = (len(segments) + batch_size - 1) // batch_size

    print(
        f"Translating and localizing {len(segments)} segments "
        f"to {language_name}..."
    )

    for batch_start in range(0, len(segments), batch_size):
        batch_end = min(batch_start + batch_size, len(segments))

        batch = segments[batch_start:batch_end]
        batch_number = batch_start // batch_size + 1

        context_start = max(0, batch_start - CONTEXT_SEGMENTS)
        context_end = min(
            len(segments),
            batch_end + CONTEXT_SEGMENTS,
        )

        context = segments[context_start:context_end]

        print(
            f"  Batch {batch_number}/{total_batches}: "
            f"faithful translation..."
        )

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
                    f"Translation failed for segment {segment_id!r}. "
                    "Refusing to use original text."
                )

            result_by_id[segment_id]["translated_text"] = translated_text

        print(
            f"  Batch {batch_number}/{total_batches}: "
            f"natural localization..."
        )

        localized = _localize_batch(
            client=client,
            batch=batch,
            context=context,
            translations=translations,
            language_name=language_name,
        )

        for segment in batch:
            segment_id = segment["id"]
            localized_text = localized.get(segment_id)

            if not localized_text:
                raise RuntimeError(
                    f"Localization failed for segment {segment_id!r}. "
                    "Refusing to use unlocalized text."
                )

            # Keep the faithful translation for debugging and comparison.
            result_by_id[segment_id]["translated_text"] = (
                translations[segment_id]
            )

            # TTS should use this natural spoken version.
            result_by_id[segment_id]["localized_text"] = localized_text

    print("Translation and natural localization complete.")

    return result_segments


def _translate_batch(
    client: Groq,
    batch: list[dict],
    context: list[dict],
    language_name: str,
) -> dict[Any, str]:
    """Produce an accurate first-pass translation."""

    requested_segments = [
        {"id": segment["id"], "text": segment["text"]}
        for segment in batch
    ]

    context_segments = [
        {"id": segment["id"], "text": segment["text"]}
        for segment in context
    ]

    prompt = f"""You are a professional audiovisual translator.

Translate the requested dialogue into {language_name}.

Your priority is accurate meaning, not word-for-word translation.

Use the surrounding context to understand:
- The conversation and its subject.
- Speaker intent and emotional tone.
- Pronouns, references and implied meaning.
- Idioms, humour and expressions.

Requirements:
- Preserve the complete meaning and intent.
- Use grammatically correct, natural {language_name}.
- Preserve the original emotional tone.
- Keep names, brands and established terminology consistent.
- Do not invent information or add dialogue.
- Do not omit meaningful information.
- Do not translate context-only segments.
- Preserve one output string per requested segment.
- Do not merge, split, reorder or add segments.

CONTEXT:
{json.dumps(context_segments, ensure_ascii=False)}

REQUESTED SEGMENTS:
{json.dumps(requested_segments, ensure_ascii=False)}

Return ONLY a JSON object.
Use the requested segment IDs as string keys and translations as values."""

    return _request_json(
        client=client,
        prompt=prompt,
        requested_ids=[segment["id"] for segment in batch],
        operation="translation",
    )


def _localize_batch(
    client: Groq,
    batch: list[dict],
    context: list[dict],
    translations: dict[Any, str],
    language_name: str,
) -> dict[Any, str]:
    """Adapt faithful translations into natural spoken dialogue."""

    requested_segments = []

    for segment in batch:
        segment_id = segment["id"]

        item = {
            "id": segment_id,
            "original_text": segment["text"],
            "faithful_translation": translations[segment_id],
        }

        # Give the model timing information when available.
        if (
            isinstance(segment.get("start"), (int, float))
            and isinstance(segment.get("end"), (int, float))
        ):
            duration = max(
                0.0,
                float(segment["end"]) - float(segment["start"]),
            )
            item["available_duration_seconds"] = round(duration, 2)

        # Preserve useful speaker context without changing the output schema.
        for key in ("speaker", "speaker_id", "emotion", "emotion_label"):
            if key in segment:
                item[key] = segment[key]

        requested_segments.append(item)

    context_segments = [
        {
            "id": segment["id"],
            "text": segment["text"],
        }
        for segment in context
    ]

    prompt = f"""You are an expert native-language dialogue adapter
working on professional audiovisual dubbing.

Your task is NOT to translate again.

The dialogue has already been translated into {language_name}.
Your job is to make that translation sound like something a real,
fluent native speaker would naturally say aloud.

Treat this as spoken dialogue, not written prose.

LOCALIZATION PRINCIPLES:

1. NATURAL SPEECH
- Use everyday, idiomatic {language_name}.
- Prefer expressions native speakers actually use in conversation.
- Avoid textbook language, stiff constructions and unnecessarily
  formal vocabulary.
- Use natural sentence order and conversational rhythm.
- Prefer simple, familiar words when they communicate the same meaning.

2. LANGUAGE-SPECIFIC EXPRESSION
- Follow the grammar, idioms and conversational conventions of
  {language_name}.
- Respect its natural levels of politeness and formality.
- Use contractions, colloquial forms or code-switching only when
  natural for the language and context.
- Never force slang, regional dialect or English loanwords.
- Do not apply English sentence structure to other languages.

3. MEANING AND CONTEXT
- Preserve the original meaning, intent and important details.
- Preserve humour, emphasis, emotional meaning and implied references.
- Adapt idioms and expressions when a literal rendering sounds unnatural.
- Do not invent facts, jokes, explanations or additional dialogue.
- Do not remove meaningful information just to make a line shorter.

4. DUBBING SUITABILITY
- Make the line comfortable to speak aloud.
- Avoid unnecessarily long or complicated constructions.
- When a segment has a duration limit, prefer a concise natural
  expression that preserves its meaning.
- Never produce an empty segment.
- Do not merge, split, reorder or omit segments.

5. SPEAKER CONSISTENCY
- Respect the provided speaker and emotion context.
- Do not change the intended speaker's personality or attitude.
- Do not infer information that is not provided.

IMPORTANT:
A casual video should sound casual.
A professional interview should sound professional but human.
A documentary should sound appropriate to its narration.
Do not make every type of content sound identical.

CONVERSATION CONTEXT:
{json.dumps(context_segments, ensure_ascii=False)}

REQUESTED SEGMENTS:
{json.dumps(requested_segments, ensure_ascii=False)}

Return ONLY a JSON object.
Use exactly the requested segment IDs as string keys.
Values must contain only the final spoken dialogue in {language_name}.
"""


    return _request_json(
        client=client,
        prompt=prompt,
        requested_ids=[segment["id"] for segment in batch],
        operation="natural localization",
        temperature=0.35,
    )


def _request_json(
    client: Groq,
    prompt: str,
    requested_ids: list[Any],
    operation: str,
    temperature: float = 0.2,
) -> dict[Any, str]:
    """Call the configured translation models and validate their responses."""

    requested_id_strings = {
        str(segment_id): segment_id
        for segment_id in requested_ids
    }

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
                                "You are a precise professional audiovisual "
                                "language specialist. Follow the user's "
                                "instructions and return valid JSON only."
                            ),
                        },
                        {
                            "role": "user",
                            "content": prompt,
                        },
                    ],
                    response_format={"type": "json_object"},
                    temperature=temperature,
                )

                raw = response.choices[0].message.content

                if not raw:
                    raise ValueError(
                        f"The model returned an empty {operation} response"
                    )

                parsed = json.loads(raw)

                if not isinstance(parsed, dict):
                    raise ValueError(
                        f"The {operation} response must be a JSON object"
                    )

                normalized = {}

                for key, value in parsed.items():
                    key_string = str(key)

                    if key_string not in requested_id_strings:
                        continue

                    if not isinstance(value, str) or not value.strip():
                        continue

                    segment_id = requested_id_strings[key_string]
                    normalized[segment_id] = value.strip()

                missing = set(requested_ids) - set(normalized)

                if missing:
                    raise ValueError(
                        f"{operation} response omitted segment IDs: "
                        f"{sorted(map(str, missing))}"
                    )

                return normalized

            except Exception as exc:
                last_error = exc

                if attempt + 1 < MAX_ATTEMPTS_PER_MODEL:
                    wait_seconds = 2 ** attempt

                    print(
                        f"  {operation}: {model} attempt "
                        f"{attempt + 1} failed: {exc}. "
                        f"Retrying in {wait_seconds}s..."
                    )

                    time.sleep(wait_seconds)
                else:
                    print(
                        f"  {operation}: model {model} failed: {exc}"
                    )

    raise RuntimeError(
        f"All models failed during {operation} for IDs "
        f"{requested_ids}. Last error: {last_error}"
    ) from last_error
