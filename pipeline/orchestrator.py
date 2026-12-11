"""
orchestrator.py — The brain of DubFlow.
Runs all pipeline stages in order and updates job status in Neon after each one.
If any stage fails, it marks the job as failed and stops.
"""

import os
import traceback
from config import ACTIVE_MAX_DURATION_SECONDS, JobStatus, SUPPORTED_LANGUAGES
from utils.limits import check_duration
from services.db import update_job_status, save_segments, save_output
from services.storage import upload_file, download_file, get_public_url


def run_pipeline(
    job_id: str,
    video_path: str,
    target_languages: list[str],
    work_dir: str = "jobs",
) -> dict:
    """
    Run the full DubFlow pipeline for one job.

    Args:
        job_id: The UUID of the job (already created in DB).
        video_path: Local path to the uploaded MP4 file.
        target_languages: List of language codes e.g. ['es', 'hi'].
        work_dir: Folder to store intermediate files.

    Returns:
        dict with 'success' (bool) and 'outputs' (list of dicts).
    """
    job_work_dir = os.path.join(work_dir, job_id)
    os.makedirs(job_work_dir, exist_ok=True)

    outputs = []

    try:
        # ── Stage 1: Ingest ───────────────────────────────────────
        _update(job_id, JobStatus.INGESTING, 5)
        print(f"[{job_id}] Stage 1: Ingest")

        from pipeline.ingest import extract_audio
        audio_path = os.path.join(job_work_dir, "audio.wav")
        ingest_result = extract_audio(video_path, audio_path)
        duration_sec = ingest_result["duration_sec"]
        check_duration(duration_sec, ACTIVE_MAX_DURATION_SECONDS)

        # ── Stage 2: Transcribe ───────────────────────────────────
        _update(job_id, JobStatus.TRANSCRIBING, 20)
        print(f"[{job_id}] Stage 2: Transcribe")

        from pipeline.transcribe import transcribe_audio
        segments = transcribe_audio(audio_path)
        save_segments(job_id, segments)
        print(f"  Got {len(segments)} segments")

        # ── Stage 3–6: Per language ───────────────────────────────
        progress_per_lang = 60 // max(len(target_languages), 1)

        for lang in target_languages:
            lang_progress_start = 30
            print(f"[{job_id}] Processing language: {lang}")

            # Stage 3: Translate
            _update(job_id, JobStatus.TRANSLATING, lang_progress_start + 5)
            from pipeline.translate import translate_segments
            translated = translate_segments(segments, lang)

            # Stage 4: TTS
            _update(job_id, JobStatus.DUBBING, lang_progress_start + 15)
            tts_dir = os.path.join(job_work_dir, f"tts_{lang}")
            from pipeline.tts import synthesize_all_segments
            segments_with_audio = synthesize_all_segments(translated, lang, tts_dir)

            # Stage 5: Align
            _update(job_id, JobStatus.DUBBING, lang_progress_start + 25)
            dubbed_track = os.path.join(job_work_dir, f"dubbed_track_{lang}.wav")
            from pipeline.align import align_and_mix
            align_and_mix(segments_with_audio, duration_sec, dubbed_track)

            # Stage 6: Assemble
            _update(job_id, JobStatus.ASSEMBLING, lang_progress_start + 35)
            output_dir = os.path.join(job_work_dir, "outputs")
            from pipeline.assemble import assemble_video
            dubbed_video = assemble_video(video_path, dubbed_track, lang, output_dir)

            # Build SRT
            from utils.srt import build_srt
            srt_path = build_srt(translated, lang, output_dir)

            # Upload outputs to Supabase
            video_storage = f"{job_id}/dubbed_{lang}.mp4"
            srt_storage   = f"{job_id}/subtitles_{lang}.srt"
            upload_file(dubbed_video, video_storage)
            upload_file(srt_path,    srt_storage)

            # Save output record in DB
            save_output(job_id, lang, video_storage, srt_storage)

            outputs.append({
                "language": lang,
                "video_storage": video_storage,
                "srt_storage":   srt_storage,
            })

            lang_progress_start += progress_per_lang

        # ── Done ──────────────────────────────────────────────────
        _update(job_id, JobStatus.DONE, 100)
        print(f"[{job_id}] Pipeline complete!")
        return {"success": True, "outputs": outputs}

    except Exception as e:
        error_msg = traceback.format_exc()
        print(f"[{job_id}] FAILED: {e}")
        update_job_status(job_id, JobStatus.FAILED, error=str(e))
        return {"success": False, "error": str(e), "outputs": []}


def _update(job_id: str, status: str, progress: int):
    """Helper: update job status and print it."""
    print(f"  → {status} ({progress}%)")
    update_job_status(job_id, status, progress)