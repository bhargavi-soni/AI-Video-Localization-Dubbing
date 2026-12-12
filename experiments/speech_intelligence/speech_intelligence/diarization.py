import os
import numpy as np
import soundfile as sf
import torch


def diarize_audio(audio_path: str, model_id: str | None = None) -> dict:
    if not os.path.isfile(audio_path):
        raise FileNotFoundError(audio_path)
    token = os.getenv("HF_TOKEN")
    if not token:
        raise RuntimeError("Set HF_TOKEN in your environment before model inference.")
    try:
        from pyannote.audio import Pipeline
    except ImportError as exc:
        raise RuntimeError(
            "Install optional model packages with requirements-models.txt"
        ) from exc
    selected_model = model_id or os.getenv(
        "PYANNOTE_MODEL", "pyannote/speaker-diarization-3.1"
    )
    pipeline = Pipeline.from_pretrained(selected_model, token=token)
    if pipeline is None:
        raise RuntimeError("Could not load the selected diarization model.")

    waveform, sample_rate = sf.read(audio_path, dtype="float32")
    if waveform.ndim == 1:
        waveform = waveform[np.newaxis, :]
    else:
        waveform = waveform.T
    audio_input = {
        "waveform": torch.tensor(waveform),
        "sample_rate": sample_rate,
    }

    annotation = pipeline(audio_input)
    diarization = annotation.speaker_diarization
    turns = []
    speakers = set()

    for turn, _, speaker in diarization.itertracks(yield_label=True):
        speakers.add(str(speaker))
        turns.append({
            "segment_id": f"turn_{len(turns):05d}",
            "start": round(float(turn.start), 3),
            "end": round(float(turn.end), 3),
            "speaker_id": str(speaker),
            "speaker_confidence": None,
            "speech_probability": None,
            "overlap_group": None,
            "source_chunk": 0,
            "warnings": ["Confidence not exposed by this adapter."],
        })
    turns.sort(key=lambda x: (x["start"], x["end"]))
    return {"segments": turns, "speakers": sorted(speakers), "model": selected_model}