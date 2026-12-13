"""Daily job allowance checks for guest and registered DubFlow users."""
from datetime import datetime, timezone
from services.db import count_user_jobs_today

GUEST_DAILY_JOBS = 1
ACCOUNT_DAILY_JOBS = 3

def check_daily_allowance(user_id: str, is_guest: bool) -> tuple[bool, int, int]:
    limit = GUEST_DAILY_JOBS if is_guest else ACCOUNT_DAILY_JOBS
    used = count_user_jobs_today(user_id)
    return used < limit, used, limit
