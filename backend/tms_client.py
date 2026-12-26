import os
import threading
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import httpx
from dotenv import load_dotenv


# Load environment variables
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

TMS_BASE_URL = os.getenv("TMS_BASE_URL")
TMS_API_KEY = os.getenv("TMS_API_KEY")

if not TMS_BASE_URL or not TMS_API_KEY:
    raise RuntimeError("TMS credentials are missing from .env")


# Retry configuration
MAX_ATTEMPTS = 4
MAX_RETRY_DELAY = 60

# TMS rate limiting
MIN_REQUEST_INTERVAL = 2.1

_last_request_at = 0.0
_request_lock = threading.Lock()

def wait_for_request_slot():
    """Ensure requests are spaced at least 2.1 seconds apart."""

    global _last_request_at

    with _request_lock:
        now = time.monotonic()
        elapsed = now - _last_request_at

        wait_time = MIN_REQUEST_INTERVAL - elapsed

        if wait_time > 0:
            time.sleep(wait_time)

        _last_request_at = time.monotonic()


def get_retry_delay(attempt: int, retry_after: str | None = None):
    """Determine the delay before retrying a TMS request."""

    if retry_after:
        try:
            delay = float(retry_after)
            return max(delay, 0)

        except ValueError:
            try:
                retry_time = parsedate_to_datetime(retry_after)

                if retry_time.tzinfo is None:
                    retry_time = retry_time.replace(
                        tzinfo=timezone.utc
                    )

                delay = (
                    retry_time - datetime.now(timezone.utc)
                ).total_seconds()

                return max(delay, 0)

            except (TypeError, ValueError, OverflowError):
                pass

    return min(2 ** (attempt - 1), MAX_RETRY_DELAY)


class TMSClient:
    def __init__(self):
        self.base_url = TMS_BASE_URL.rstrip("/")

        self.headers = {
            "Authorization": f"Bearer {TMS_API_KEY}",
            "Content-Type": "application/json",
        }

    def _get(self, url: str, params: dict | None = None):
        """Send a GET request with retries for temporary failures."""

        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                wait_for_request_slot()
                response = httpx.get(
                    url,
                    headers=self.headers,
                    params=params,
                    timeout=30.0,
                )

                if (
                    response.status_code == 429
                    or response.status_code in {
                        500, 502, 503, 504
                    }
                ):
                    if attempt < MAX_ATTEMPTS:
                        delay = get_retry_delay(
                            attempt,
                            response.headers.get("Retry-After"),
                        )

                        print(
                            f"TMS returned HTTP "
                            f"{response.status_code}. "
                            f"Retrying in {delay:.1f}s "
                            f"(attempt {attempt}/{MAX_ATTEMPTS})."
                        )

                        time.sleep(delay)
                        continue

                response.raise_for_status()
                return response

            except httpx.TransportError:
                if attempt == MAX_ATTEMPTS:
                    raise

                delay = get_retry_delay(attempt)

                print(
                    f"TMS network error. "
                    f"Retrying in {delay:.1f}s "
                    f"(attempt {attempt}/{MAX_ATTEMPTS})."
                )

                time.sleep(delay)

        raise RuntimeError(
            "TMS request failed after all retry attempts."
        )

    def get_ndrs(self, status="open", page=1, per_page=50):
        """Fetch NDR records from the TMS."""

        url = f"{self.base_url}/v1/ndr"

        params = {
            "status": status,
            "page": page,
            "per_page": per_page,
        }

        response = self._get(url, params=params)

        return response.json()
