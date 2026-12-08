"""
storage.py — Supabase Storage helpers for DubFlow.
Handles uploading and downloading video, audio and SRT files.
"""

import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

BUCKET = "videos"


def get_client() -> Client:
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_KEY")
    if not url or not key:
        raise ValueError("SUPABASE_URL or SUPABASE_SERVICE_KEY not found in .env")
    return create_client(url, key)


def upload_file(local_path: str, storage_path: str) -> str:
    """
    Upload a local file to Supabase Storage.

    Args:
        local_path: Path to the file on your computer.
        storage_path: Where to save it in Supabase e.g. 'job_123/video.mp4'

    Returns:
        The storage_path (use this to download later).
    """
    client = get_client()
    with open(local_path, "rb") as f:
        data = f.read()

    # Remove existing file if it's there (upsert)
    try:
        client.storage.from_(BUCKET).remove([storage_path])
    except Exception:
        pass

    client.storage.from_(BUCKET).upload(storage_path, data)
    print(f"Uploaded: {local_path} → {storage_path}")
    return storage_path


def download_file(storage_path: str, local_path: str) -> str:
    """
    Download a file from Supabase Storage to your computer.

    Args:
        storage_path: Path in Supabase e.g. 'job_123/video.mp4'
        local_path: Where to save it locally.

    Returns:
        local_path
    """
    client = get_client()
    data = client.storage.from_(BUCKET).download(storage_path)
    os.makedirs(os.path.dirname(local_path), exist_ok=True)
    with open(local_path, "wb") as f:
        f.write(data)
    print(f"Downloaded: {storage_path} → {local_path}")
    return local_path


def get_public_url(storage_path: str) -> str:
    """
    Get a temporary signed URL for a file (valid 1 hour).
    Use this to show download links in the UI.
    """
    client = get_client()
    result = client.storage.from_(BUCKET).create_signed_url(storage_path, 3600)
    return result["signedURL"]


def delete_file(storage_path: str):
    """Delete a file from Supabase Storage."""
    client = get_client()
    client.storage.from_(BUCKET).remove([storage_path])
    print(f"Deleted: {storage_path}")