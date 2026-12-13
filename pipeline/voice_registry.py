
"""DubFlow character voice registry.

Provides stable voice selection based on character identity,
age group, gender, and genuine diarized speaker identity.

Automatically assigns distinct catalog voices to unmapped speakers
for each processing job.
"""

import json
import os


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


LEGACY_PLACEHOLDER_SPEAKERS = {"speaker_1"}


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

    return {
        key: value.strip()
        for key, value in mapping.items()
    }


def _get_real_speaker_id(segment):
    """Return a genuine speaker ID, ignoring legacy placeholders."""

    speaker = segment.get("speaker")

    if speaker is None:
        speaker = segment.get("speaker_id")

    if speaker is None:
        return None

    speaker = str(speaker).strip()

    if not speaker or speaker.lower() in LEGACY_PLACEHOLDER_SPEAKERS:
        return None

    return speaker


def select_character_voice(segment, speaker_voice_map=None):
    """Select a voice using explicit identity and available metadata."""

    explicit = segment.get("voice_id")

    if isinstance(explicit, str) and explicit.strip():
        return explicit.strip()

    character_id = segment.get("character_id")

    if character_id is not None:
        character_map = _read_mapping("ELEVENLABS_CHARACTER_VOICES")
        assigned = character_map.get(str(character_id))

        if assigned:
            return assigned

    speaker = _get_real_speaker_id(segment)

    if speaker is not None and speaker_voice_map:
        assigned = speaker_voice_map.get(speaker)

        if assigned:
            return assigned

    estimated_gender = segment.get("speaker_gender_estimate")
    age_value = segment.get(
        "character_age",
        segment.get("age", "young" if estimated_gender in {"male", "female"} else None)
    )

    gender_value = segment.get(
        "character_gender",
        segment.get("gender", estimated_gender)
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

    return None


def assign_speaker_voices(segments, speaker_voice_map=None):
    """Build a stable, distinct voice assignment for one processing job.

    Existing mappings and explicit character assignments are preserved.
    Unmapped speakers receive unused catalog voices.
    """

    voice_map = dict(speaker_voice_map or {})

    used_voice_ids = set(voice_map.values())

    # Process each distinct speaker only once.
    speaker_segments = {}

    for segment in segments:
        speaker = _get_real_speaker_id(segment)

        if speaker is not None:
            speaker_segments.setdefault(speaker, segment)

    # Diarization can leave some speakers' pitch estimate as "unknown".
    # Do not assign those speakers by catalog insertion order (which can
    # alternate male/female voices). Use the majority of confident estimates
    # from this clip as the fallback voice category.
    gender_counts = {"male": 0, "female": 0}
    for first_segment in speaker_segments.values():
        estimate = first_segment.get("speaker_gender_estimate")
        if estimate in gender_counts:
            gender_counts[estimate] += 1

    dominant_gender = (
        max(gender_counts, key=gender_counts.get)
        if max(gender_counts.values()) > 0
        and gender_counts["male"] != gender_counts["female"]
        else None
    )

    for speaker, first_segment in speaker_segments.items():

        if speaker in voice_map:
            continue

        # Preserve explicit segment and character assignments.
        candidate = select_character_voice(
            first_segment,
            voice_map
        )

        has_explicit_assignment = bool(
            first_segment.get("voice_id")
        )

        character_id = first_segment.get("character_id")
        character_mapping = (
            _read_mapping("ELEVENLABS_CHARACTER_VOICES")
            if character_id is not None else {}
        )

        has_character_assignment = bool(
            character_mapping.get(str(character_id))
        )

        if candidate and (
            candidate not in used_voice_ids
            or has_explicit_assignment
            or has_character_assignment
        ):
            voice_map[speaker] = candidate
            used_voice_ids.add(candidate)
            continue

        # Prefer another unused voice matching the speaker's acoustic
        # gender estimate; never let catalog insertion order decide gender.
        estimated_gender = first_segment.get("speaker_gender_estimate")
        preferred_gender = (
            estimated_gender
            if estimated_gender in {"male", "female"}
            else dominant_gender
        )
        available_voice = next(
            (
                voice["id"]
                for voice in VOICE_CATALOG.values()
                if voice["id"] not in used_voice_ids
                and preferred_gender in {"male", "female"}
                and voice["gender"] == preferred_gender
            ),
            None,
        )
        if available_voice is None:
            available_voice = next(
                (
                    voice["id"]
                    for voice in VOICE_CATALOG.values()
                    if voice["id"] not in used_voice_ids
                ),
                None,
            )

        if available_voice is None:
            raise RuntimeError(
                f"Cannot assign a unique voice to {speaker}. "
                f"All {len(VOICE_CATALOG)} catalog voices are already "
                "assigned. Add more verified voices to VOICE_CATALOG."
            )

        voice_map[speaker] = available_voice
        used_voice_ids.add(available_voice)

    return voice_map
