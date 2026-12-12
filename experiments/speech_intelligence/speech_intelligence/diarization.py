"""pyannote.audio adapter for speaker diarization."""

import os
from pathlib import Path

import numpy as np
import soundfile as sf
import torch


DEFAULT_MODEL = "pyannote/speaker-diarization-community-1"


def diarize_audio(audio_path: str, model_id: str | None = None) -> dict:
    """Run pyannote diarization and normalize legacy/current outputs."""
    path = Path(audio_path)
    if not path.is_file():
        raise FileNotFoundError(str(path))

    token = os.getenv("HF_TOKEN")
    if not token:
        raise RuntimeError("Set HF_TOKEN in your environment before model inference.")

    try:
        from pyannote.audio import Pipeline
    except ImportError as exc:
        raise RuntimeError(
            "Install optional model packages with requirements-models.txt"
        ) from exc

    selected_model = model_id or os.getenv("PYANNOTE_MODEL", DEFAULT_MODEL)
    pipeline = Pipeline.from_pretrained(selected_model, token=token)
    if pipeline is None:
        raise RuntimeError(f"Could not load diarization model: {selected_model}")

    waveform, sample_rate = sf.read(str(path), dtype="float32", always_2d=True)
    if waveform.size == 0:
        raise ValueError(f"Audio file is empty: {path}")
    if not np.isfinite(waveform).all():
        raise ValueError(f"Audio contains NaN or infinite samples: {path}")

    # soundfile returns (frames, channels); pyannote expects (channels, frames).
    audio_tensor = torch.from_numpy(np.ascontiguousarray(waveform.T))
    output = pipeline({"waveform": audio_tensor, "sample_rate": int(sample_rate)})

    # Current pyannote pipelines return DiarizeOutput. Legacy pipelines may
    # return an Annotation directly, so support both without assuming a version.
    diarization = getattr(output, "speaker_diarization", output)
    if not hasattr(diarization, "itertracks"):
        raise TypeError(
            "The selected pyannote model returned an unsupported output type: "
            f"{type(output).__name__}"
        )

    turns = []
    speakers = set()
    for turn, _, speaker in diarization.itertracks(yield_label=True):
        start, end = float(turn.start), float(turn.end)
        if not np.isfinite([start, end]).all() or start < 0 or end <= start:
            continue
        speaker_id = str(speaker)
        speakers.add(speaker_id)
        turns.append({
            "segment_id": f"turn_{len(turns):05d}",
            "start": round(start, 3),
            "end": round(end, 3),
            "speaker_id": speaker_id,
            "speaker_confidence": None,
            "speech_probability": None,
            "overlap_group": None,
            "source_chunk": 0,
            "warnings": ["Confidence not exposed by this adapter."],
        })

    turns.sort(key=lambda item: (item["start"], item["end"], item["speaker_id"]))
    return {
        "segments": turns,
        "speakers": sorted(speakers),
        "model": selected_model,
    }
