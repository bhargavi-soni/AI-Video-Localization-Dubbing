
import subprocess
import sys
from pathlib import Path


def separate_vocals(audio_path: str, output_dir: str = "separated") -> dict:
    source = Path(audio_path)
    if not source.is_file():
        raise FileNotFoundError(source)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    command = [
        sys.executable, "-m", "demucs.separate",
        "-n", "htdemucs", "--two-stems", "vocals",
        "-o", str(out), str(source)
    ]

    run = subprocess.run(command, capture_output=True, text=True)

    if run.returncode != 0:
        raise RuntimeError(
            "Demucs failed. Install requirements-separation.txt.\n"
            + run.stderr[-3000:]
        )

    stem_dir = out / "htdemucs" / source.stem
    vocals = stem_dir / "vocals.wav"
    accompaniment = stem_dir / "no_vocals.wav"

    return {
        "vocals_path": str(vocals),
        "accompaniment_path": str(accompaniment),
        "available": vocals.exists() and accompaniment.exists(),
        "limitations": [
            "Vocal separation is not perfect dialogue/music/SFX isolation.",
            "Listen for effects or music leaking into either stem."
        ]
    }
