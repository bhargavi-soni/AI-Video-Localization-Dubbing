"""
assemble.py — Stage 6 of the DubFlow pipeline.
Replaces the original video audio with the dubbed track.
"""

import os
import subprocess


def assemble_video(
    video_path: str,
    dubbed_audio_path: str,
    language: str,
    output_dir: str = "outputs",
    keep_original_audio: bool = False,
) -> str:
    """Replace the audio in a video with the dubbed audio track."""
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video not found: {video_path}")
    if not os.path.exists(dubbed_audio_path):
        raise FileNotFoundError(f"Dubbed audio not found: {dubbed_audio_path}")

    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"dubbed_{language}.mp4")

    print(f"Assembling dubbed video for language: {language}...")

    if keep_original_audio:
        # Mix original audio at 10% volume under the dub
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", dubbed_audio_path,
            "-filter_complex",
            "[0:a]volume=0.1[orig];[1:a][orig]amix=inputs=2:normalize=0[audio_out]",
            "-map", "0:v",
            "-map", "[audio_out]",
            "-c:v", "copy",
            "-c:a", "aac",
            "-shortest",
            output_path
        ]
    else:
        # Simple replace: drop original audio, use dubbed track only
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", dubbed_audio_path,
            "-map", "0:v",
            "-map", "1:a",
            "-c:v", "copy",
            "-c:a", "aac",
            "-shortest",
            output_path
        ]

    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    if result.returncode != 0:
        err = result.stderr.decode("utf-8", errors="ignore")
        raise RuntimeError(f"ffmpeg assembly failed: {err}")

    file_size_mb = os.path.getsize(output_path) / (1024 * 1024)
    print(f"Done! Output: {output_path} ({file_size_mb:.1f} MB)")

    return output_path