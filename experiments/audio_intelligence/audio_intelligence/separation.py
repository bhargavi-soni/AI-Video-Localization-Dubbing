"""Optional vocal/accompaniment separation using Demucs."""
import subprocess
import sys
from pathlib import Path


def separate_vocals(
    audio_path: str,
    output_dir: str = "separated",
    model: str = "htdemucs",
    timeout_seconds: int = 1800,
) -> dict:
    """Run Demucs without a shell and verify that both stems were created."""
    source = Path(audio_path)
    if not source.is_file():
        raise FileNotFoundError(source)
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    command = [
        sys.executable, "-m", "demucs.separate",
        "-n", model, "--two-stems", "vocals",
        "-o", str(out), str(source),
    ]

    try:
        run = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Demucs exceeded the {timeout_seconds}s timeout") from exc
    except OSError as exc:
        raise RuntimeError("Could not start Demucs; install requirements-separation.txt") from exc

    if run.returncode != 0:
        detail = (run.stderr or run.stdout or "No diagnostic output")[-3000:]
        raise RuntimeError(f"Demucs failed (exit {run.returncode}):\n{detail}")

    stem_dir = out / model / source.stem
    vocals = stem_dir / "vocals.wav"
    accompaniment = stem_dir / "no_vocals.wav"
    if not vocals.is_file() or not accompaniment.is_file():
        raise RuntimeError("Demucs completed but one or both expected output stems are missing")

    return {
        "vocals_path": str(vocals),
        "accompaniment_path": str(accompaniment),
        "available": True,
        "limitations": [
            "This separates vocals from accompaniment; it does not isolate dialogue from singing.",
            "Music and sound effects may leak between stems. Listen to both outputs.",
        ],
    }
