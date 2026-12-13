
"""
align.py — Stage 5 of the DubFlow pipeline.

Fits TTS segments into the available timeline, preserves speech,
detects timing conflicts, and mixes the final dubbed audio track.
"""

import math
import os
import subprocess
import tempfile


DEFAULT_MAX_SPEEDUP = 1.25


def _run_ffmpeg(cmd, error_message):
    """Run FFmpeg and raise a useful error if it fails."""

    result = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"{error_message}: {result.stderr[-3000:]}"
        )


def _validate_segment(seg, index, video_duration):
    """Validate the timing and audio path of one segment."""

    segment_id = seg.get("id", index)

    try:
        start = float(seg["start"])
        end = float(seg["end"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(
            f"Segment {segment_id} has invalid timestamps."
        ) from exc

    if (
        not math.isfinite(start)
        or not math.isfinite(end)
        or start < 0
        or end <= start
    ):
        raise ValueError(
            f"Segment {segment_id} has invalid timing: "
            f"start={start}, end={end}."
        )

    if start >= video_duration:
        raise ValueError(
            f"Segment {segment_id} starts outside the video."
        )

    audio_path = seg.get("audio_path")

    if not audio_path:
        raise FileNotFoundError(
            f"Segment {segment_id} has no audio_path."
        )

    if not os.path.isfile(audio_path):
        raise FileNotFoundError(
            f"Segment {segment_id} audio file does not exist: "
            f"{audio_path}"
        )

    return start, end, audio_path


def align_and_mix(
    segments: list[dict],
    video_duration: float,
    output_path: str = "dubbed_track.wav",
    sample_rate: int = 44100,
) -> str:
    """Fit TTS clips into the timeline and mix the final dubbed track."""

    print(f"Aligning {len(segments)} segments...")

    try:
        video_duration = float(video_duration)
        sample_rate = int(sample_rate)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "Video duration and sample rate must be valid numbers."
        ) from exc

    if not math.isfinite(video_duration) or video_duration <= 0:
        raise ValueError("Video duration must be greater than zero.")

    if sample_rate <= 0:
        raise ValueError("Sample rate must be greater than zero.")

    try:
        max_speedup = float(
            os.getenv(
                "DUBFLOW_MAX_TTS_SPEEDUP",
                str(DEFAULT_MAX_SPEEDUP)
            )
        )
    except ValueError as exc:
        raise ValueError(
            "DUBFLOW_MAX_TTS_SPEEDUP must be a number."
        ) from exc

    if not math.isfinite(max_speedup) or max_speedup < 1.0:
        raise ValueError(
            "DUBFLOW_MAX_TTS_SPEEDUP must be at least 1.0."
        )

    if not segments:
        print("No speech segments. Creating a silent track.")

        return _mix_to_timeline(
            fitted_files=[],
            video_duration=video_duration,
            output_path=output_path,
            sample_rate=sample_rate,
        )

    # Sort by timeline position without changing the caller's list.
    ordered = sorted(
        segments,
        key=lambda seg: float(seg["start"])
    )

    validated = []

    for index, seg in enumerate(ordered):
        start, end, audio_path = _validate_segment(
            seg,
            index,
            video_duration,
        )

        validated.append({
            "segment": seg,
            "start": start,
            "end": end,
            "audio_path": audio_path,
            "id": seg.get("id", index),
        })

    fitted_files = []
    # Keep the original order, but never start a new dubbed clip while the
    # previous generated clip is still playing. Longer translations may
    # move later dialogue forward rather than being allowed to overlap.
    timeline_cursor = 0.0

    with tempfile.TemporaryDirectory(
        prefix="dubflow_align_"
    ) as temp_dir:

        for index, item in enumerate(validated):

            start = max(item["start"], timeline_cursor)
            original_duration = max(0.05, item["end"] - item["start"])

            # Allocate the remaining gap before the next original segment.
            if index + 1 < len(validated):
                next_start = validated[index + 1]["start"]
                slot_duration = next_start - start
            else:
                slot_duration = min(item["end"], video_duration) - start

            # If earlier speech pushed this turn past its original start,
            # retain its natural source duration instead of creating a
            # negative/zero slot.
            if slot_duration <= 0:
                slot_duration = original_duration

            segment = item["segment"]

            try:
                tts_duration = float(
                    segment.get("tts_duration", 0)
                )
            except (TypeError, ValueError):
                tts_duration = 0

            if not math.isfinite(tts_duration) or tts_duration <= 0:
                tts_duration = 0

            fitted_path = _fit_to_slot(
                audio_path=item["audio_path"],
                slot_duration=slot_duration,
                tts_duration=tts_duration,
                seg_id=item["id"],
                temp_dir=temp_dir,
                max_speedup=max_speedup,
            )

            fitted_duration = _probe_duration(fitted_path)
            fitted_files.append({
                "path": fitted_path,
                "start": start,
                "id": item["id"],
                "slot_duration": slot_duration,
            })
            timeline_cursor = start + fitted_duration

        # Report actual fitted clip overlaps before mixing.
        _report_overlaps(fitted_files)

        result = _mix_to_timeline(
            fitted_files=fitted_files,
            video_duration=video_duration,
            output_path=output_path,
            sample_rate=sample_rate,
        )

    print(f"Mixed audio saved to: {result}")

    return result


def _fit_to_slot(
    audio_path: str,
    slot_duration: float,
    tts_duration: float,
    seg_id: int,
    temp_dir: str,
    max_speedup: float = DEFAULT_MAX_SPEEDUP,
) -> str:
    """Speed up a TTS clip when necessary without cutting off speech."""

    output_path = os.path.join(
        temp_dir,
        f"_fitted_{seg_id}.wav"
    )

    if not os.path.isfile(audio_path):
        raise FileNotFoundError(
            f"Audio file for segment {seg_id} not found: {audio_path}"
        )

    if slot_duration <= 0:
        raise ValueError(
            f"Segment {seg_id} has no available timeline slot."
        )

    if tts_duration <= 0:
        raise ValueError(
            f"Segment {seg_id} has an invalid TTS duration."
        )

    ratio = tts_duration / slot_duration

    if ratio <= 1.0:
        print(
            f"  Segment {seg_id}: fits naturally "
            f"({tts_duration:.2f}s / {slot_duration:.2f}s)"
        )

        cmd = [
            "ffmpeg", "-y",
            "-i", audio_path,
            "-ar", "44100",
            "-ac", "1",
            "-c:a", "pcm_s16le",
            output_path,
        ]

    else:
        speedup = min(ratio, max_speedup)

        if ratio > max_speedup:
            print(
                f"  WARNING Segment {seg_id}: speech needs "
                f"{ratio:.2f}x speed-up but limit is "
                f"{max_speedup:.2f}x. Preserving the full clip; "
                "it may overlap the following segment."
            )
        else:
            print(
                f"  Segment {seg_id}: applying "
                f"{speedup:.2f}x speed-up."
            )

        cmd = [
            "ffmpeg", "-y",
            "-i", audio_path,
            "-filter:a", f"atempo={speedup:.4f}",
            "-ar", "44100",
            "-ac", "1",
            "-c:a", "pcm_s16le",
            output_path,
        ]

    _run_ffmpeg(
        cmd,
        f"FFmpeg could not fit segment {seg_id}"
    )

    if not os.path.isfile(output_path) or os.path.getsize(output_path) == 0:
        raise RuntimeError(
            f"FFmpeg produced an empty fitted clip for segment {seg_id}."
        )

    return output_path


def _report_overlaps(fitted_files):
    """Report clips that extend into the following segment."""

    ordered = sorted(
        fitted_files,
        key=lambda item: item["start"]
    )

    for current, following in zip(ordered, ordered[1:]):

        try:
            duration = _probe_duration(current["path"])
        except RuntimeError:
            continue

        actual_end = current["start"] + duration

        if actual_end > following["start"] + 0.02:
            overlap = actual_end - following["start"]

            print(
                f"  WARNING Segments {current['id']} and "
                f"{following['id']} overlap by {overlap:.2f}s."
            )


def _probe_duration(audio_path):
    """Get actual audio duration using ffprobe."""

    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            audio_path,
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=20,
    )

    try:
        duration = float(result.stdout.strip())
    except ValueError as exc:
        raise RuntimeError(
            f"Could not read duration of {audio_path}."
        ) from exc

    if not math.isfinite(duration) or duration <= 0:
        raise RuntimeError(
            f"Invalid audio duration for {audio_path}."
        )

    return duration


def _mix_to_timeline(
    fitted_files: list[dict],
    video_duration: float,
    output_path: str,
    sample_rate: int,
) -> str:
    """Place fitted audio clips on a full-length silent timeline."""

    os.makedirs(
        os.path.dirname(output_path) or ".",
        exist_ok=True
    )

    if not fitted_files:
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi",
            "-i", f"anullsrc=r={sample_rate}:cl=mono",
            "-t", str(video_duration),
            "-ar", str(sample_rate),
            "-ac", "1",
            "-c:a", "pcm_s16le",
            output_path,
        ]

        _run_ffmpeg(
            cmd,
            "Creating silent track failed"
        )

        return output_path

    inputs = [
        "-f", "lavfi",
        "-i", f"anullsrc=r={sample_rate}:cl=mono",
    ]

    filter_parts = []
    mix_inputs = ["[0:a]"]

    for i, item in enumerate(fitted_files, start=1):

        inputs.extend([
            "-i",
            item["path"]
        ])

        delay_ms = max(
            0,
            int(round(item["start"] * 1000))
        )

        filter_parts.append(
            f"[{i}:a]adelay={delay_ms}|{delay_ms}[d{i}]"
        )

        mix_inputs.append(f"[d{i}]")

    mix_filter = (
        "".join(mix_inputs)
        + f"amix=inputs={len(mix_inputs)}:"
          "duration=first:normalize=0[out]"
    )

    filter_complex = ";".join(
        filter_parts + [mix_filter]
    )

    cmd = (
        ["ffmpeg", "-y"]
        + inputs
        + [
            "-filter_complex", filter_complex,
            "-map", "[out]",
            "-t", str(video_duration),
            "-ar", str(sample_rate),
            "-ac", "1",
            "-c:a", "pcm_s16le",
            output_path,
        ]
    )

    _run_ffmpeg(
        cmd,
        "FFmpeg timeline mixing failed"
    )

    if not os.path.isfile(output_path) or os.path.getsize(output_path) == 0:
        raise RuntimeError(
            "Timeline mixing produced an empty output file."
        )

    return output_path
