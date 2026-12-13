"""
db.py — Neon Postgres connection and all database queries for DubFlow.
"""

import os
import uuid
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv
from config import JobStatus

load_dotenv()


def get_connection():
    """Open and return a database connection."""
    url = os.getenv("NEON_DATABASE_URL")
    if not url:
        raise ValueError("NEON_DATABASE_URL not found in .env file")
    return psycopg2.connect(url, sslmode="require")


def create_tables():
    """
    Create all DubFlow tables if they don't exist yet.
    Safe to run multiple times (uses IF NOT EXISTS).
    """
    sql = """
    CREATE TABLE IF NOT EXISTS jobs (
        id               TEXT PRIMARY KEY,
        user_id          TEXT,
        source_type      TEXT,
        source_ref       TEXT,
        source_language  TEXT,
        target_languages TEXT[],
        status           TEXT DEFAULT 'queued',
        progress         INT DEFAULT 0,
        error_message    TEXT,
        duration_sec     REAL,
        created_at       TIMESTAMPTZ DEFAULT now(),
        updated_at       TIMESTAMPTZ DEFAULT now()
    );

    CREATE TABLE IF NOT EXISTS segments (
        id          SERIAL PRIMARY KEY,
        job_id      TEXT REFERENCES jobs(id) ON DELETE CASCADE,
        idx         INT,
        start_sec   REAL,
        end_sec     REAL,
        speaker     TEXT,
        source_text TEXT
    );

    CREATE TABLE IF NOT EXISTS translations (
        id              SERIAL PRIMARY KEY,
        segment_id      INT REFERENCES segments(id) ON DELETE CASCADE,
        language        TEXT,
        translated_text TEXT,
        audio_path      TEXT,
        audio_duration  REAL,
        speed_factor    REAL,
        edited_by_user  BOOLEAN DEFAULT FALSE
    );

    CREATE TABLE IF NOT EXISTS outputs (
        id         SERIAL PRIMARY KEY,
        job_id     TEXT REFERENCES jobs(id) ON DELETE CASCADE,
        language   TEXT,
        video_path TEXT,
        srt_path   TEXT
    );
    """
    sql += "\n    ALTER TABLE jobs ADD COLUMN IF NOT EXISTS user_id TEXT;"
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
        conn.commit()
        print("Tables created (or already exist).")
    finally:
        conn.close()


def create_job(source_type: str, source_ref: str, target_languages: list[str], user_id: str) -> str:
    """
    Insert a new job row and return its UUID.
    source_type: 'upload' or 'youtube'
    source_ref: storage path or YouTube URL
    target_languages: e.g. ['es', 'hi']
    """
    job_id = str(uuid.uuid4())
    sql = """
        INSERT INTO jobs (id, user_id, source_type, source_ref, target_languages, status, progress)
        VALUES (%s, %s, %s, %s, %s, %s, 0)
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (job_id, user_id, source_type, source_ref, target_languages, JobStatus.QUEUED))
        conn.commit()
    finally:
        conn.close()
    return job_id


def update_job_status(job_id: str, status: str, progress: int = None, error: str = None):
    """Update a job's status, progress, and optional error message."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            if progress is not None and error:
                cur.execute(
                    "UPDATE jobs SET status=%s, progress=%s, error_message=%s, updated_at=now() WHERE id=%s",
                    (status, progress, error, job_id)
                )
            elif progress is not None:
                cur.execute(
                    "UPDATE jobs SET status=%s, progress=%s, updated_at=now() WHERE id=%s",
                    (status, progress, job_id)
                )
            else:
                cur.execute(
                    "UPDATE jobs SET status=%s, updated_at=now() WHERE id=%s",
                    (status, job_id)
                )
        conn.commit()
    finally:
        conn.close()


def save_segments(job_id: str, segments: list[dict]):
    """Save all transcribed segments for a job."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            for index, seg in enumerate(segments):
                # idx is the database's integer ordering column. Transcript IDs
                # such as "turn_00000" are application identifiers, not integers.
                cur.execute("""
                    INSERT INTO segments (job_id, idx, start_sec, end_sec, speaker, source_text)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (job_id, index, seg["start"], seg["end"],
                      seg.get("speaker", "SPEAKER_1"), seg["text"]))
        conn.commit()
    finally:
        conn.close()


def get_job(job_id: str) -> dict | None:
    """Fetch one job row as a dict. Returns None if not found."""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM jobs WHERE id = %s", (job_id,))
            row = cur.fetchone()
            return dict(row) if row else None
    finally:
        conn.close()


def get_all_jobs(user_id: str) -> list[dict]:
    """Fetch only this authenticated user's jobs, newest first."""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM jobs WHERE user_id = %s ORDER BY created_at DESC", (user_id,))
            return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def save_output(job_id: str, language: str, video_path: str, srt_path: str):
    """Save the final output paths for a completed job."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO outputs (job_id, language, video_path, srt_path)
                VALUES (%s, %s, %s, %s)
            """, (job_id, language, video_path, srt_path))
        conn.commit()
    finally:
        conn.close()


def get_outputs(job_id: str) -> list[dict]:
    """Get all output files for a job."""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM outputs WHERE job_id = %s", (job_id,))
            return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()

def count_user_jobs_today(user_id: str) -> int:
    """Count successfully completed jobs by this identity since the current UTC day began."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) FROM jobs
                WHERE user_id = %s
                  AND status = %s
                  AND created_at >= date_trunc('day', now() AT TIME ZONE 'UTC') AT TIME ZONE 'UTC'
            """, (user_id, JobStatus.DONE))
            return int(cur.fetchone()[0])
    finally:
        conn.close()
