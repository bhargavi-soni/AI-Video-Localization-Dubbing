
import os


def seconds_to_srt_time(seconds: float) -> str:
    """Convert seconds into the SRT timestamp format HH:MM:SS,mmm."""
    if seconds < 0:
        raise ValueError("Timestamp cannot be negative")

    total_milliseconds = round(seconds * 1000)

    hours, remainder = divmod(total_milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    whole_seconds, milliseconds = divmod(remainder, 1000)

    return (
        f"{hours:02d}:{minutes:02d}:{whole_seconds:02d},"
        f"{milliseconds:03d}"
    )


def build_srt(
    segments: list[dict],
    language: str,
    output_dir: str = "outputs",
) -> str:
    """Build an SRT subtitle file from translated segments."""
    os.makedirs(output_dir, exist_ok=True)

    output_path = os.path.join(output_dir, f"subtitles_{language}.srt")

    with open(output_path, "w", encoding="utf-8") as srt_file:
        subtitle_number = 1

        for segment in segments:
            text = segment.get("translated_text") or segment.get("text", "")
            text = str(text).strip()

            if not text:
                continue

            start = seconds_to_srt_time(float(segment["start"]))
            end = seconds_to_srt_time(float(segment["end"]))

            srt_file.write(
                f"{subtitle_number}\n"
                f"{start} --> {end}\n"
                f"{text}\n\n"
            )

            subtitle_number += 1

    return output_path
