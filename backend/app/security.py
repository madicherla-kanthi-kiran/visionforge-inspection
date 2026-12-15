import time
from collections import defaultdict, deque
from threading import Lock
from fastapi import HTTPException, Request

from app.config import get_settings


class SlidingWindowRateLimiter:
    def __init__(self, max_requests: int = 120, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (now - bucket[0])))
                return False, retry_after
            bucket.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter(
    max_requests=get_settings().rate_limit_requests,
    window_seconds=get_settings().rate_limit_window_seconds,
)


def client_identifier(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")
    return f"{ip}:vf"


def sanitize_csv_cell(value: object) -> str:
    text = str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text


def validate_image_bytes(raw: bytes, max_bytes: int) -> None:
    if len(raw) > max_bytes:
        raise HTTPException(status_code=413, detail="Uploaded image exceeds 5 MB limit")
    if len(raw) < 16:
        raise HTTPException(status_code=422, detail="Image payload too small or corrupted")
