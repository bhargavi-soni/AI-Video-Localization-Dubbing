
"""The brain of DubFlow: runs all pipeline stages in order."""

import os
import traceback

from config import ACTIVE_MAX_DURATION_SECONDS, JobStatus
from utils.limits import check_duration
from services.db import update_job_status, save_segments, save_output
from services.storage import upload_file


def run_pipeline(
    job_id: str,
    video_path: str,
    target_languages: list[str],
    work_dir: str = "jobs",
) -> dict:
    """Run the full pipeline for one job and its requested target languages."""
    job_work_dir = os.path.join(work_dir, job_id)
    os.makedirs(job_work_dir, exist_ok=True)
    outputs = []

    try:
        # Stage 1: ingest and extract the source audio.
        _update(job_id, JobStatus.INGESTING, 5)
        print(f"[{job_id}] Stage 1: Ingest")

        from pipeline.ingest import extract_audio

        audio_path = os.path.join(job_work_dir, "audio.wav")
        ingest_result = extract_audio(video_path, audio_path)
        duration_sec = ingest_result["duration_sec"]
        check_duration(duration_sec, ACTIVE_MAX_DURATION_SECONDS)

        # Stage 1b: optionally separate dialogue from music and sound effects.
        # If the optional model/dependencies are unavailable (common on free
        # cloud deployments), continue with the original extracted audio.
        _update(job_id, JobStatus.INGESTING, 12)
        dialogue_path = audio_path
        music_path = None
        effects_path = None

        try:
            from pipeline.separate import separate_audio

            separation_dir = os.path.join(job_work_dir, "separated")
            separated = separate_audio(audio_path, separation_dir)
            candidate_dialogue = separated.get("dialogue")

            if candidate_dialogue and os.path.isfile(candidate_dialogue):
                dialogue_path = candidate_dialogue
                music_path = separated.get("music")
                effects_path = separated.get("effects")
                print(f"[{job_id}] Source separation completed.")
            else:
                print(f"[{job_id}] Source separation returned no dialogue stem; using original audio.")
        except Exception as separation_error:
            print(
                f"[{job_id}] Optional source separation unavailable; "
                f"using original audio. Reason: {separation_error}"
            )

        # Stage 2: transcribe the separated dialogue.
        _update(job_id, JobStatus.TRANSCRIBING, 20)
        print(f"[{job_id}] Stage 2: Transcribe original dialogue")

        from pipeline.transcribe import transcribe_audio

        segments = transcribe_audio(dialogue_path)
        print(f"  Whisper produced {len(segments)} segments")

        # Stage 2b: identify speakers from the original extracted audio.
        # Scribe is an external API; if it is unavailable, continue with
        # transcript-only dubbing rather than failing the entire job.
        print(f"[{job_id}] Stage 2b: Speaker diarization")

        try:
            from experiments.speech_intelligence.diarization import (
                diarize_audio,
                assign_speakers_to_segments,
            )

            diarization = diarize_audio(audio_path)

            print(f"  Diarization model: {diarization.get('model')}")
            print(f"  Detected speakers: {diarization.get('speakers', [])}")
            print(f"  Detected turns: {len(diarization.get('segments', []))}")

            for warning in diarization.get("warnings", []):
                print(f"  DIARIZATION WARNING: {warning}")

            segments = assign_speakers_to_segments(
                segments,
                diarization,
                min_overlap_ratio=0.2,
            )

            speaker_counts = {}
            for segment in segments:
                speaker = segment.get("speaker_id") or "UNKNOWN"
                speaker_counts[speaker] = speaker_counts.get(speaker, 0) + 1

            print(f"  Transcript speaker distribution: {speaker_counts}")

        except Exception as diarization_error:
            print(
                f"[{job_id}] WARNING: speaker diarization unavailable; "
                f"continuing with default voice selection. "
                f"Reason: {diarization_error}"
            )
            for segment in segments:
                segment["speaker"] = None
                segment["speaker_id"] = None

        # Stage 2c: emotion analysis.
        from pipeline.emotion import analyze_emotions

        segments = analyze_emotions(dialogue_path, segments)

        save_segments(job_id, segments)
        print(f"  Got {len(segments)} original-dialogue segments")

        # Stages 3-6: translate, synthesize, align, and assemble per language.
        progress_per_lang = 60 // max(len(target_languages), 1)

        for lang_index, lang in enumerate(target_languages):
            lang_progress_start = 30 + lang_index * progress_per_lang
            print(f"[{job_id}] Processing language: {lang}")

            # Stage 3: translation.
            _update(
                job_id,
                JobStatus.TRANSLATING,
                lang_progress_start + 5,
            )

            from pipeline.translate import translate_segments

            translated = translate_segments(segments, lang)

            # Stage 4: voice synthesis.
            _update(
                job_id,
                JobStatus.DUBBING,
                lang_progress_start + 15,
            )

            tts_dir = os.path.join(job_work_dir, f"tts_{lang}")

            from pipeline.tts import synthesize_all_segments

            segments_with_audio = synthesize_all_segments(
                translated,
                lang,
                tts_dir,
            )

            # Stage 5: timing and audio mixing.
            _update(
                job_id,
                JobStatus.DUBBING,
                lang_progress_start + 25,
            )

            dubbed_track = os.path.join(
                job_work_dir,
                f"dubbed_track_{lang}.wav",
            )

            from pipeline.align import align_and_mix

            align_and_mix(
                segments_with_audio,
                duration_sec,
                dubbed_track,
            )

            # Stage 6: video assembly.
            _update(
                job_id,
                JobStatus.ASSEMBLING,
                lang_progress_start + 35,
            )

            output_dir = os.path.join(job_work_dir, "outputs")

            from pipeline.assemble import assemble_video

            background_stems = {
                key: path
                for key, path in (
                    ("music", music_path),
                    ("effects", effects_path),
                )
                if path and os.path.isfile(path)
            }

            dubbed_video = assemble_video(
                video_path,
                dubbed_track,
                lang,
                output_dir,
                keep_original_audio=False,
                background_audio_paths=background_stems,
            )

            from utils.srt import build_srt

            srt_path = build_srt(translated, lang, output_dir)

            # Upload generated files and save output records.
            video_storage = f"{job_id}/dubbed_{lang}.mp4"
            srt_storage = f"{job_id}/subtitles_{lang}.srt"

            upload_file(dubbed_video, video_storage)
            upload_file(srt_path, srt_storage)

            save_output(
                job_id,
                lang,
                video_storage,
                srt_storage,
            )

            outputs.append({
                "language": lang,
                "video_storage": video_storage,
                "srt_storage": srt_storage,
            })

        _update(job_id, JobStatus.DONE, 100)
        print(f"[{job_id}] Pipeline complete!")

        return {
            "success": True,
            "outputs": outputs,
        }

    except Exception as e:
        print(f"[{job_id}] FAILED: {e}")
        traceback.print_exc()

        update_job_status(
            job_id,
            JobStatus.FAILED,
            error=str(e),
        )

        return {
            "success": False,
            "error": str(e),
            "outputs": [],
        }


def _update(job_id: str, status: str, progress: int):
    """Update the job status and print progress."""
    print(f"  → {status} ({progress}%)")
    update_job_status(job_id, status, progress)
