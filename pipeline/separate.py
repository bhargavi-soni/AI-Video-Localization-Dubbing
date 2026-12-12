
"""Separate original dialogue, music and sound effects using pretrained DBS-TIGER."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

MODEL_ID = "JusperLee/DBS-TIGER-DnR"
SAMPLE_RATE = 44100
CHUNK_SECONDS = 6.0
HOP_SECONDS = 3.0

_model = None
_device = None


def _load_model():
    """Load the pretrained separator once and reuse it."""
    global _model, _device

    if _model is not None:
        return _model, _device

    from dbs.models import DBSTIGER

    _device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # Avoid excessive CPU thread contention on machines without CUDA.
    if _device.type == "cpu":
        torch.set_num_threads(
            max(1, min(8, os.cpu_count() or 4))
        )

    print(f"Loading source-separation model: {MODEL_ID}")
    print(f"Processing device: {_device}")

    _model = DBSTIGER.from_pretrained(MODEL_ID)
    _model = _model.to(_device).eval()

    print("DBS-TIGER loaded successfully.")
    return _model, _device


def _prepare_audio(input_path: str, output_path: Path) -> None:
    """Convert input audio to mono 44.1 kHz float WAV using FFmpeg."""
    command = [
        "ffmpeg",
        "-y",
        "-i", str(input_path),
        "-vn",
        "-ac", "1",
        "-ar", str(SAMPLE_RATE),
        "-c:a", "pcm_f32le",
        str(output_path),
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    if result.returncode != 0:
        raise RuntimeError(
            "Could not prepare audio for separation:\n"
            + result.stderr[-3000:]
        )

    if not output_path.is_file() or output_path.stat().st_size == 0:
        raise RuntimeError("FFmpeg produced an empty separation input.")


def separate_audio(
    audio_path: str,
    output_dir: str,
) -> dict[str, str]:
    """
    Separate mixed audio into dialogue, effects and music.

    Returns:
        {
            "dialogue": ".../dialogue.wav",
            "effects": ".../effects.wav",
            "music": ".../music.wav",
        }

    DBS-TIGER output order is music, effects, dialogue.
    """

    source = Path(audio_path)
    destination = Path(output_dir)

    if not source.is_file():
        raise FileNotFoundError(f"Audio file not found: {source}")

    destination.mkdir(parents=True, exist_ok=True)

    prepared_path = destination / "_separation_input.wav"

    output_paths = {
        "dialogue": destination / "dialogue.wav",
        "effects": destination / "effects.wav",
        "music": destination / "music.wav",
    }

    try:
        print("Preparing original audio...")
        _prepare_audio(str(source), prepared_path)

        audio, sample_rate = sf.read(
            str(prepared_path),
            dtype="float32",
            always_2d=True,
        )

        if sample_rate != SAMPLE_RATE:
            raise RuntimeError(
                f"Expected {SAMPLE_RATE} Hz audio, got {sample_rate} Hz."
            )

        if len(audio) == 0:
            raise ValueError("Input audio is empty.")

        mixture = torch.from_numpy(
            audio.mean(axis=1).copy()
        ).view(1, 1, -1)

        model, device = _load_model()
        mixture = mixture.to(device)

        print(
            f"Separating {len(audio) / SAMPLE_RATE:.2f} seconds "
            "of audio. CPU processing may take a while."
        )

        from dbs.engine import separate

        with torch.inference_mode():
            separated = separate(
                model,
                mixture,
                {
                    "mode": "chunked",
                    "chunk_seconds": CHUNK_SECONDS,
                    "hop_seconds": HOP_SECONDS,
                },
                sample_rate=SAMPLE_RATE,
            )

        separated = separated.detach().float().cpu().numpy()[0]

        if separated.shape[0] != 3:
            raise RuntimeError(
                f"Expected 3 separated tracks, got {separated.shape[0]}."
            )

        if not np.isfinite(separated).all():
            raise RuntimeError(
                "The separation model returned invalid audio values."
            )

        # DBS-TIGER returns: music, sound effects, speech/dialogue.
        tracks = {
            "music": separated[0],
            "effects": separated[1],
            "dialogue": separated[2],
        }

        for name, track in tracks.items():
            track = np.asarray(track, dtype=np.float32)

            if len(track) != len(audio):
                raise RuntimeError(
                    f"{name} track length does not match original audio."
                )

            sf.write(
                str(output_paths[name]),
                np.clip(track, -1.0, 1.0),
                SAMPLE_RATE,
                subtype="PCM_16",
            )

            print(f"Saved {name}: {output_paths[name]}")

        print("Source separation completed.")

        return {
            name: str(path)
            for name, path in output_paths.items()
        }

    finally:
        if prepared_path.exists():
            prepared_path.unlink()

        if torch.cuda.is_available():
            torch.cuda.empty_cache()


def separate_dialogue_music_effects(
    audio_path: str,
    output_dir: str,
) -> dict[str, str]:
    """Compatibility-friendly descriptive function name."""
    return separate_audio(audio_path, output_dir)
