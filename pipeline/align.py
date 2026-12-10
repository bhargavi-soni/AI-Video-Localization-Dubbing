"""
align.py — Stage 5 of the DubFlow pipeline.
Fits each TTS segment into its time slot and mixes into one dubbed audio track.
"""

import os
import subprocess
import tempfile


def align_and_mix(
    segments: list[dict],
    video_duration: float,
    output_path: str = "dubbed_track.wav",
    sample_rate: int = 44100,
) -> str:
    """Fit each segment's TTS audio to its time slot, then mix into one track."""
    print(f"Aligning {len(segments)} segments...")

    fitted_files = []
    temp_dir = tempfile.mkdtemp(prefix="dubflow_")

    for seg in segments:
        audio_path = seg.get("audio_path")
        if not audio_path or not os.path.exists(audio_path):
            print(f"  Skipping segment {seg['id']}: no audio file")
            continue

        slot_duration = seg["end"] - seg["start"]
        tts_duration = seg.get("tts_duration", slot_duration)

        fitted_path = _fit_to_slot(
            audio_path=audio_path,
            slot_duration=slot_duration,
            tts_duration=tts_duration,
            seg_id=seg["id"],
            temp_dir=temp_dir,
        )
        fitted_files.append({"path": fitted_path, "start": seg["start"]})

    result = _mix_to_timeline(
        fitted_files=fitted_files,
        video_duration=video_duration,
        output_path=output_path,
        sample_rate=sample_rate,
    )

    # Clean up temporary fitted files
    for item in fitted_files:
        try:
            os.remove(item["path"])
        except Exception:
            pass
    try:
        os.rmdir(temp_dir)
    except Exception:
        pass

    print(f"Mixed audio saved to: {output_path}")
    return result


def _fit_to_slot(
    audio_path: str,
    slot_duration: float,
    tts_duration: float,
    seg_id: int,
    temp_dir: str,
) -> str:
    """Speed up (max 1.25x) or leave alone a TTS clip to fit its time slot."""
    output_path = os.path.join(temp_dir, f"_fitted_{seg_id}.wav")

    if tts_duration <= 0 or slot_duration <= 0:
        ratio = 1.0
    else:
        ratio = tts_duration / slot_duration  # > 1 means TTS is longer than slot

    if ratio <= 1.0:
        cmd = ["ffmpeg", "-y", "-i", audio_path, output_path]
    else:
        atempo = min(ratio, 1.25)
        if ratio > 1.25:
            print(f"  Segment {seg_id}: TTS ({tts_duration:.1f}s) > slot ({slot_duration:.1f}s), capping at 1.25x")
        cmd = ["ffmpeg", "-y", "-i", audio_path, "-filter:a", f"atempo={atempo:.4f}", output_path]

    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode != 0:
        err = result.stderr.decode("utf-8", errors="ignore")
        raise RuntimeError(f"ffmpeg could not fit segment {seg_id}: {err}")
    return output_path



def _mix_to_timeline(
    fitted_files: list[dict],
    video_duration: float,
    output_path: str,
    sample_rate: int,
) -> str:
    """Place audio clips on a full-length silent timeline."""

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    # Create a full-length silent track if there are no speech clips.
    if not fitted_files:
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi",
            "-i", f"anullsrc=r={sample_rate}:cl=mono",
            "-t", str(video_duration),
            "-c:a", "pcm_s16le",
            output_path,
        ]

        result = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )

        if result.returncode != 0:
            err = result.stderr.decode("utf-8", errors="ignore")
            raise RuntimeError(f"Creating silent track failed: {err}")

        return output_path

    # Input 0 is a silent track lasting the entire video.
    inputs = [
        "-f", "lavfi",
        "-i", f"anullsrc=r={sample_rate}:cl=mono",
    ]

    filter_parts = []
    mix_inputs = ["[0:a]"]

    for i, item in enumerate(fitted_files, start=1):
        inputs.extend(["-i", item["path"]])

        delay_ms = max(0, int(item["start"] * 1000))

        filter_parts.append(
            f"[{i}:a]adelay={delay_ms}|{delay_ms}[d{i}]"
        )
        mix_inputs.append(f"[d{i}]")

    # The first input (silence) determines the full output duration.
    mix_filter = (
        "".join(mix_inputs)
        + f"amix=inputs={len(mix_inputs)}:"
          "duration=first:normalize=0[out]"
    )

    filter_complex = ";".join(filter_parts + [mix_filter])

    cmd = (
        ["ffmpeg", "-y"]
        + inputs
        + [
            "-filter_complex", filter_complex,
            "-map", "[out]",
            "-t", str(video_duration),
            "-ar", str(sample_rate),
            "-c:a", "pcm_s16le",
            output_path,
        ]
    )

    result = subprocess.run(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )

    if result.returncode != 0:
        err = result.stderr.decode("utf-8", errors="ignore")
        raise RuntimeError(f"FFmpeg mixing failed: {err}")

    return output_path
