"""
limits.py — Video length limits for DubFlow plans.
"""


def check_duration(duration_sec: float, max_seconds: int) -> None:
    """Raise a friendly ValueError if a video is longer than the plan allows."""
    if duration_sec <= max_seconds:
        return
    video_min = duration_sec / 60
    max_min = max_seconds / 60
    raise ValueError(
        f"This video is {video_min:.0f} minutes long, but your plan allows "
        f"up to {max_min:.0f} minutes. Please upload a shorter video."
    )
