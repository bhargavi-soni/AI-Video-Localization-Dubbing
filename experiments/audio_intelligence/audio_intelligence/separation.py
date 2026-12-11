"""Optional Demucs vocal/accompaniment separation adapter."""
import subprocess
import sys
from pathlib import Path


def separate_vocals(audio_path: str, output_dir: str = "separated") -> dict:
    source = Path(audio_path)
    if not source.is_file():
        raise FileNotFoundError(f"Audio file not found: {source}")

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    command = [
        sys.executable, "-m", "demucs.separate",
        "-n", "htdemucs", "--two-stems", "vocals",
        "-o", str(out), str(source),
    ]

    try:
        run = subprocess.run(
            command, capture_output=True, text=True, check=False
        )
    except OSError as exc:
        raise RuntimeError(
            "Could not start Demucs. Install the optional dependencies from "
            "requirements-separation.txt."
        ) from exc

    if run.returncode != 0:
        details = (run.stderr or run.stdout or "No diagnostic output")[-3000:]
        raise RuntimeError(f"Demucs failed with exit code {run.returncode}:\n{details}")

    stem_dir = out / "htdemucs" / source.stem
    vocals = stem_dir / "vocals.wav"
    accompaniment = stem_dir / "no_vocals.wav"
    missing = [str(path) for path in (vocals, accompaniment) if not path.is_file()]
    if missing:
        raise RuntimeError(
            "Demucs completed but expected output files are missing: "
            + ", ".join(missing)
        )

    return {
        "vocals_path": str(vocals),
        "accompaniment_path": str(accompaniment),
        "available": True,
        "limitations": [
            "Two-stem separation does not isolate dialogue from music and sound effects perfectly.",
            "Listen for music or effects leaking into either stem before using it in production."
        ],
    }
