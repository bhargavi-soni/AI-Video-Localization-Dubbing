import os


def seconds_to_srt_time(seconds: float) -> str:
    """
    Convert a float number of seconds to SRT timestamp format.
    Example: 65.5 -> '00:01:05,500'
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int(round((seconds % 1) * 1000))
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def build_srt(segments: list[dict], language: str, output_dir: str = ".") -> str:
    """
    Build a .srt subtitle file from translated segments.

    Args:
        segments: List of segment dicts. Must have 'start', 'end',
                  and 'translated_text' (or 'text' as fallback).
        language: Language code e.g. "es". Used in the filename.
        output_dir: Folder to save the file in. Default: current folder.

    Returns:
        Path to the saved .srt file.
    """
    lines = []

    for i, seg in enumerate(segments, start=1):
        start_time = seconds_to_srt_time(seg["start"])
        end_time = seconds_to_srt_time(seg["end"])

        # Use translated_text if available, fall back to original text
        text = seg.get("translated_text") or seg.get("text", "")

        lines.append(str(i))
        lines.append(f"{start_time} --> {end_time}")
        lines.append(text)
        lines.append("")  # blank line between subtitles

    srt_content = "\n".join(lines)

    # Save the file
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"subtitles_{language}.srt")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(srt_content)

    print(f"SRT file saved: {output_path}")
    return output_path


def build_original_srt(segments: list[dict], output_dir: str = ".") -> str:
    """
    Build an SRT file for the original (untranslated) language.
    Uses the 'text' field instead of 'translated_text'.
    """
    # Temporarily copy 'text' into 'translated_text' so build_srt works
    temp_segments = [
        {**seg, "translated_text": seg.get("text", "")}
        for seg in segments
    ]
    return build_srt(temp_segments, "original", output_dir)