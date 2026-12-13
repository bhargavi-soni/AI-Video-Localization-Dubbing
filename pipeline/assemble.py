"""Assemble dubbed video with separated original music and sound effects."""

import re
import subprocess
from pathlib import Path


def _run(command: list[str]) -> subprocess.CompletedProcess:
    result = subprocess.run(
        command, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg command failed.\nError:\n{result.stderr[-5000:]}")
    return result


def _probe_duration(media_path: str) -> float:
    result = _run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(media_path),
    ])
    try:
        return float(result.stdout.strip())
    except (ValueError, TypeError):
        raise RuntimeError(f"Could not read media duration: {media_path}")


def _has_audio_stream(video_path: str) -> bool:
    result = _run([
        "ffprobe", "-v", "error", "-select_streams", "a:0",
        "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(video_path),
    ])
    return bool(result.stdout.strip())


def assemble_video(
    video_path: str,
    dubbed_audio_path: str,
    target_language: str,
    output_dir: str,
    keep_original_audio: bool = False,
    original_audio_volume: float = 0.22,
    ducking_threshold: float = 0.025,
    ducking_ratio: float = 8.0,
    ducking_attack: float = 20.0,
    ducking_release: float = 500.0,
    background_audio_paths: dict[str, str] | None = None,
    music_volume: float = 0.85,
    effects_volume: float = 0.85,
) -> str:
    """Mux dubbed speech over separated music/effects, never reusing source dialogue.

    If ``background_audio_paths`` is supplied, only those separated stems are
    used as the background. The video's original audio stream is deliberately
    ignored. The legacy original-audio ducking path remains available only when
    no separated stems are supplied and ``keep_original_audio=True``.
    """
    video_path = str(video_path)
    dubbed_audio_path = str(dubbed_audio_path)
    output_dir = Path(output_dir)

    if not Path(video_path).is_file():
        raise FileNotFoundError(f"Video not found: {video_path}")
    if not Path(dubbed_audio_path).is_file():
        raise FileNotFoundError(f"Dubbed audio not found: {dubbed_audio_path}")
    if not 0 <= original_audio_volume <= 1:
        raise ValueError("original_audio_volume must be between 0 and 1.")
    if not 0 <= music_volume <= 2 or not 0 <= effects_volume <= 2:
        raise ValueError("Music/effects volume must be between 0 and 2.")
    if ducking_threshold <= 0 or ducking_ratio < 1:
        raise ValueError("Invalid ducking threshold or ratio.")
    if ducking_attack <= 0 or ducking_release <= 0:
        raise ValueError("Ducking attack and release must be positive.")

    stems: list[tuple[str, str]] = []
    if background_audio_paths:
        for key in ("music", "effects"):
            value = background_audio_paths.get(key)
            if value:
                path = Path(value)
                if not path.is_file():
                    raise FileNotFoundError(f"Separated {key} stem not found: {path}")
                stems.append((key, str(path)))

    output_dir.mkdir(parents=True, exist_ok=True)
    safe_language = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(target_language).strip()).strip("_") or "dubbed"
    output_path = output_dir / f"dubbed_{safe_language}.mp4"
    video_duration = _probe_duration(video_path)

    command = ["ffmpeg", "-y", "-i", video_path, "-i", dubbed_audio_path]
    for _, stem_path in stems:
        command.extend(["-i", stem_path])

    # Prefer separated stems whenever provided. This prevents original speech
    # from leaking back into the final mix through the video's audio stream.
    if stems:
        filters = []
        bg_labels = []
        for index, (kind, _) in enumerate(stems, start=2):
            label = f"bg{index}"
            volume = music_volume if kind == "music" else effects_volume
            filters.append(f"[{index}:a]volume={volume}[{label}]")
            bg_labels.append(f"[{label}]")
        if len(bg_labels) == 1:
            filters.append(f"{bg_labels[0]}anull[background]")
        else:
            filters.append(
                f"{''.join(bg_labels)}amix=inputs={len(bg_labels)}:"
                "duration=longest:dropout_transition=0:normalize=0[background]"
            )
        filters.extend([
            "[1:a]asplit=2[dub_sidechain][dub_voice]",
            "[background][dub_sidechain]sidechaincompress="
            f"threshold={ducking_threshold}:ratio={ducking_ratio}:"
            f"attack={ducking_attack}:release={ducking_release}:"
            "detection=rms:makeup=1[ducked_background]",
            "[ducked_background][dub_voice]amix=inputs=2:duration=longest:"
            "dropout_transition=0:normalize=0,alimiter=limit=0.95[final_audio]",
        ])
        command.extend([
            "-filter_complex", ";".join(filters),
            "-map", "0:v:0", "-map", "[final_audio]",
        ])
    elif keep_original_audio and _has_audio_stream(video_path):
        # Backward-compatible fallback. This retains the complete original mix,
        # including original dialogue, so production should pass separated stems.
        filter_complex = (
            f"[0:a]volume={original_audio_volume}[original];"
            "[1:a]asplit=2[dub_sidechain][dub_voice];"
            "[original][dub_sidechain]sidechaincompress="
            f"threshold={ducking_threshold}:ratio={ducking_ratio}:"
            f"attack={ducking_attack}:release={ducking_release}:"
            "detection=rms:makeup=1[ducked];"
            "[ducked][dub_voice]amix=inputs=2:duration=longest:"
            "dropout_transition=0:normalize=0,alimiter=limit=0.95[final_audio]"
        )
        command.extend(["-filter_complex", filter_complex, "-map", "0:v:0", "-map", "[final_audio]"])
    else:
        command.extend(["-map", "0:v:0", "-map", "1:a:0"])

    command.extend([
        "-t", str(video_duration), "-c:v", "copy", "-c:a", "aac",
        "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart",
        str(output_path),
    ])
    _run(command)
    if not output_path.is_file() or output_path.stat().st_size == 0:
        raise RuntimeError("Video assembly failed: output file is missing.")
    print(f"Video assembled successfully: {output_path}")
    return str(output_path)
