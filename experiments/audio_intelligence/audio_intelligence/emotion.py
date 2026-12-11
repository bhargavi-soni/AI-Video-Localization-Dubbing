
import os
import soundfile as sf


def classify_emotion(audio_path: str) -> dict:
    model_id = os.getenv("AUDIO_EMOTION_MODEL")

    if not model_id:
        return {
            "available": False,
            "label": "unknown",
            "scores": [],
            "warning": "Set AUDIO_EMOTION_MODEL to a reviewed audio-classification checkpoint."
        }

    try:
        from transformers import pipeline
    except ImportError as exc:
        raise RuntimeError("Install requirements-emotion.txt first.") from exc

    classifier = pipeline(
        task="audio-classification",
        model=model_id
    )

    audio, sample_rate = sf.read(audio_path, dtype="float32")

    if getattr(audio, "ndim", 1) > 1:
        audio = audio.mean(axis=1)

    predictions = classifier({
        "array": audio,
        "sampling_rate": sample_rate
    })

    return {
        "available": True,
        "label": predictions[0]["label"] if predictions else "unknown",
        "scores": predictions,
        "warning": "Predictions describe vocal/audio cues; validate with human listening."
    }
