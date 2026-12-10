import os
import subprocess


def get_duration(file_path: str) -> float:
    """Return media duration in seconds using ffprobe."""
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"Media file not found: {file_path}")

    command = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        file_path,
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
        )
        return float(result.stdout.strip())
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            f"Could not read media duration: {exc.stderr.strip()}"
        ) from exc
    except ValueError as exc:
        raise RuntimeError(
            f"ffprobe returned an invalid duration for: {file_path}"
        ) from exc


def split_audio(
    audio_path: str,
    start_sec: float,
    duration_sec: float,
    output_path: str,
) -> str:
    """Extract a section of audio into a 16 kHz mono WAV file."""
    if not os.path.isfile(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    if start_sec < 0:
        raise ValueError("start_sec cannot be negative")

    if duration_sec <= 0:
        raise ValueError("duration_sec must be greater than zero")

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-y",
        "-ss", str(start_sec),
        "-i", audio_path,
        "-t", str(duration_sec),
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        output_path,
    ]

    try:
        subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
        )
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            f"Audio splitting failed: {exc.stderr.strip()}"
        ) from exc

    if not os.path.isfile(output_path) or os.path.getsize(output_path) == 0:
        raise RuntimeError("FFmpeg did not produce a valid audio chunk")

    return output_path
