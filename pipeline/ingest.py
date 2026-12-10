import os
import subprocess

from utils.ffmpeg_utils import get_duration


def extract_audio(video_path: str, output_path: str = "audio.wav") -> dict:
    """Extract 16 kHz mono WAV audio from a video."""
    if not os.path.isfile(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")

    duration_sec = get_duration(video_path)

    if duration_sec <= 0:
        raise ValueError("Video has an invalid or zero duration")

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-y",
        "-i", video_path,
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
            f"Audio extraction failed: {exc.stderr.strip()}"
        ) from exc

    if not os.path.isfile(output_path) or os.path.getsize(output_path) == 0:
        raise RuntimeError("FFmpeg did not produce a valid audio file")

    return {
        "audio_path": output_path,
        "duration_sec": duration_sec,
    }
