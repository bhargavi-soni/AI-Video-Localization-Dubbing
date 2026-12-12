
"""DubFlow character voice registry.

Provides stable voice selection based on character identity,
age group, and gender.

Voice defaults are provisional casting assignments.
Child, teen, and senior voices require explicitly configured,
verified voice IDs.
"""

import json
import os


# Voices available in the user's ElevenLabs account.
VOICE_CATALOG = {
    "roger":     {"id": "CwhRBWXzGAHq8TQ4Fs17", "gender": "male", "age": "middle_aged"},
    "sarah":     {"id": "EXAVITQu4vr4xnSDxMaL", "gender": "female", "age": "young"},
    "laura":     {"id": "FGY2WhTYpPnrIDTdsKH5", "gender": "female", "age": "young"},
    "charlie":   {"id": "IKne3meq5aSn9XLyUdCD", "gender": "male", "age": "young"},
    "george":    {"id": "JBFqnCBsd6RMkjVDRZzb", "gender": "male", "age": "middle_aged"},
    "callum":    {"id": "N2lVS1w4EtoT3dr4eOWO", "gender": "male", "age": "middle_aged"},
    "river":     {"id": "SAz9YHcvj6GT2YYXdXww", "gender": "neutral", "age": "middle_aged"},
    "harry":     {"id": "SOYHLrjzK2X1ezoPC6cr", "gender": "male", "age": "young"},
    "liam":      {"id": "TX3LPaxmHKxFdv7VOQHJ", "gender": "male", "age": "young"},
    "alice":     {"id": "Xb7hH8MSUJpSbSDYk0k2", "gender": "female", "age": "middle_aged"},
    "matilda":   {"id": "XrExE9yKIg1WjnnlVkGX", "gender": "female", "age": "middle_aged"},
    "will":      {"id": "bIHbv24MWmeRgasZH58o", "gender": "male", "age": "young"},
    "jessica":   {"id": "cgSgspJ2msm6clMCkdW9", "gender": "female", "age": "young"},
    "eric":      {"id": "cjVigY5qzO86Huf0OWal", "gender": "male", "age": "middle_aged"},
    "bella":     {"id": "hpp4J3VqNfWAUOO0d1Us", "gender": "female", "age": "middle_aged"},
    "chris":     {"id": "iP95p4xoKVk53GoZ742B", "gender": "male", "age": "middle_aged"},
    "brian":     {"id": "nPczCjzI2devNBz1zQrb", "gender": "male", "age": "middle_aged"},
    "daniel":    {"id": "onwK4e9ZLuTAKqWW03F9", "gender": "male", "age": "middle_aged"},
    "lily":      {"id": "pFZP5JQG7iQjIQuC4Bku", "gender": "female", "age": "middle_aged"},
    "adam":      {"id": "pNInz6obpgDQGcFmaJgZ", "gender": "male", "age": "middle_aged"},
    "bill":      {"id": "pqHfZKP75CvOlQylNhV4", "gender": "male", "age": "middle_aged"},
}


# Provisional voice assignments.
# These are casting starting points, not guaranteed age portrayals.
PROFILE_DEFAULTS = {
    ("child", "male"): None,
    ("child", "female"): None,
    ("child", "neutral"): None,

    ("teen", "male"): None,
    ("teen", "female"): None,
    ("teen", "neutral"): None,

    ("young", "male"): "will",
    ("young", "female"): "sarah",
    ("young", "neutral"): "river",

    ("adult", "male"): "chris",
    ("adult", "female"): "alice",
    ("adult", "neutral"): "river",

    ("middle_aged", "male"): "bill",
    ("middle_aged", "female"): "matilda",
    ("middle_aged", "neutral"): "river",

    ("senior", "male"): None,
    ("senior", "female"): None,
    ("senior", "neutral"): None,
}


AGE_ALIASES = {
    "child": "child",
    "kid": "child",
    "children": "child",
    "little child": "child",

    "teen": "teen",
    "teenager": "teen",
    "teenage": "teen",
    "adolescent": "teen",

    "young": "young",
    "young adult": "young",
    "young_adult": "young",

    "adult": "adult",
    "adult_": "adult",

    "middle-aged": "middle_aged",
    "middle aged": "middle_aged",
    "middle_aged": "middle_aged",

    "old": "senior",
    "elderly": "senior",
    "senior": "senior",
    "older adult": "senior",
    "older_adult": "senior",
}


GENDER_ALIASES = {
    "male": "male",
    "man": "male",
    "boy": "male",
    "masculine": "male",

    "female": "female",
    "woman": "female",
    "girl": "female",
    "feminine": "female",

    "neutral": "neutral",
    "androgynous": "neutral",
    "nonbinary": "neutral",
    "non-binary": "neutral",
}


def _read_mapping(variable):
    raw = os.getenv(variable, "").strip()

    if not raw:
        return {}

    try:
        mapping = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"{variable} must contain a valid JSON object."
        ) from exc

    if not isinstance(mapping, dict):
        raise ValueError(f"{variable} must be a JSON object.")

    for key, value in mapping.items():
        if (
            not isinstance(key, str)
            or not isinstance(value, str)
            or not value.strip()
        ):
            raise ValueError(
                f"{variable} must map string identifiers to non-empty voice IDs."
            )

    return {key: value.strip() for key, value in mapping.items()}


def select_character_voice(segment, speaker_voice_map=None):
    """Select the voice for one character segment."""

    # 1. Explicit segment voice assignment.
    explicit = segment.get("voice_id")

    if isinstance(explicit, str) and explicit.strip():
        return explicit.strip()

    # 2. Permanent character voice assignment.
    character_id = segment.get("character_id")

    if character_id is not None:
        character_map = _read_mapping("ELEVENLABS_CHARACTER_VOICES")
        assigned = character_map.get(str(character_id))

        if assigned:
            return assigned

    # 3. Diarized speaker assignment.
    speaker = segment.get("speaker") or segment.get("speaker_id")

    if speaker is not None and speaker_voice_map:
        assigned = speaker_voice_map.get(str(speaker))

        if assigned:
            return assigned

    # 4. Character age and gender selection.
    age_value = segment.get(
        "character_age",
        segment.get("age")
    )

    gender_value = segment.get(
        "character_gender",
        segment.get("gender")
    )

    age = (
        AGE_ALIASES.get(str(age_value).strip().lower())
        if age_value is not None else None
    )

    gender = (
        GENDER_ALIASES.get(str(gender_value).strip().lower())
        if gender_value is not None else None
    )

    character_name = (
        character_id
        or segment.get("character_name")
        or segment.get("id", "?")
    )

    if age and gender:
        profile = PROFILE_DEFAULTS.get((age, gender))

        if profile is None:
            raise ValueError(
                f"No verified default voice for character "
                f"{character_name}: age={age}, gender={gender}. "
                "Configure an explicit voice assignment using "
                "ELEVENLABS_CHARACTER_VOICES."
            )

        return VOICE_CATALOG[profile]["id"]

    # 5. Preserve legacy TTS fallback when metadata is absent.
    return None
