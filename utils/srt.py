"""
srt.py - Builds .srt subtitle files from translated segments.
"""

import os


def seconds_to_srt_time(seconds: float) -> str:
    """Convert seconds to SRT timestamp format."""
    if seconds is None or seconds < 0:
        seconds = 0

    total_millis = int(round(float(seconds) * 1000))
    hours, remainder = divmod(total_millis, 3600 * 1000)
    minutes, remainder = divmod(remainder, 60 * 1000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def build_srt(
    segments: list[dict],
    language: str,
    output_dir: str = ".",
) -> str:
    """Build and save an SRT file from translated segments."""
    lines = []

    for i, seg in enumerate(segments, start=1):
        start_time = seconds_to_srt_time(seg["start"])
        end_time = seconds_to_srt_time(seg["end"])
        text = seg.get("translated_text") or seg.get("text", "")

        lines.append(str(i))
        lines.append(f"{start_time} --> {end_time}")
        lines.append(text)
        lines.append("")

    srt_content = "\n".join(lines)
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"subtitles_{language}.srt")

    with open(output_path, "w", encoding="utf-8") as srt_file:
        srt_file.write(srt_content)

    print(f"SRT file saved: {output_path}")
    return output_path


def build_original_srt(segments: list[dict], output_dir: str = ".") -> str:
    """Build an SRT file using each segment's original text."""
    temp_segments = [
        {**seg, "translated_text": seg.get("text", "")}
        for seg in segments
    ]
    return build_srt(temp_segments, "original", output_dir)