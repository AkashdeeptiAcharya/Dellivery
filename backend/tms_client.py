
import os
import threading
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote

import httpx
from dotenv import load_dotenv


# Load environment variables
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

TMS_BASE_URL = os.getenv("TMS_BASE_URL")
TMS_API_KEY = os.getenv("TMS_API_KEY")

if not TMS_BASE_URL:
    raise RuntimeError("TMS_BASE_URL is missing from .env")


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
            return max(float(retry_after), 0)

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
    def __init__(self, api_key: str | None = None):
        self.base_url = TMS_BASE_URL.rstrip("/")

        effective_api_key = api_key or TMS_API_KEY

        if not effective_api_key:
            raise RuntimeError("A TMS API key must be supplied.")

        self.headers = {
            "Authorization": f"Bearer {effective_api_key}",
            "Content-Type": "application/json",
        }

    def _request(
        self,
        method: str,
        path: str,
        params: dict | None = None,
        payload: dict | None = None,
        idempotency_key: str | None = None,
    ):
        """Make a rate-limited TMS request with retries."""

        headers = self.headers.copy()

        if method.upper() == "POST":
            if not idempotency_key:
                raise ValueError(
                    "TMS writes require an Idempotency-Key."
                )

            headers["Idempotency-Key"] = idempotency_key

        url = f"{self.base_url}{path}"

        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                wait_for_request_slot()

                response = httpx.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=params,
                    json=payload,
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

    def _get(self, path: str, params: dict | None = None):
        return self._request(
            method="GET",
            path=path,
            params=params,
        )

    def _post(
        self,
        path: str,
        payload: dict,
        idempotency_key: str,
    ):
        return self._request(
            method="POST",
            path=path,
            payload=payload,
            idempotency_key=idempotency_key,
        )

    # -------------------------
    # READ OPERATIONS
    # -------------------------

    def get_ndrs(self, status="open", page=1, per_page=50):
        response = self._get(
            "/v1/ndr",
            params={
                "status": status,
                "page": page,
                "per_page": per_page,
            },
        )
        return response.json()

    def get_ndr_by_awb(self, awb: str):
        response = self._get(
            "/v1/ndr",
            params={"awb": awb},
        )
        return response.json()

    def get_shipment(self, awb: str):
        response = self._get(
            f"/v1/shipments/{quote(awb, safe='')}"
        )
        return response.json()

    def check_pincode(self, pincode: str):
        response = self._get(
            f"/v1/pincodes/{quote(pincode, safe='')}"
        )
        return response.json()

    # -------------------------
    # WRITE OPERATIONS
    # -------------------------

    def schedule_reattempt(
        self,
        awb: str,
        date: str,
        slot: str,
        note: str,
        idempotency_key: str,
    ):
        return self._post(
            f"/v1/shipments/{quote(awb, safe='')}/reattempt",
            {
                "date": date,
                "slot": slot,
                "note": note,
            },
            idempotency_key,
        ).json()

    def update_address(
        self,
        awb: str,
        line1: str,
        landmark: str,
        city: str,
        pincode: str,
        idempotency_key: str,
    ):
        return self._post(
            f"/v1/shipments/{quote(awb, safe='')}/address",
            {
                "line1": line1,
                "landmark": landmark,
                "city": city,
                "pincode": pincode,
            },
            idempotency_key,
        ).json()

    def switch_to_prepaid(
        self,
        awb: str,
        idempotency_key: str,
    ):
        return self._post(
            f"/v1/shipments/{quote(awb, safe='')}/payment-mode",
            {"mode": "prepaid"},
            idempotency_key,
        ).json()

    def mark_rto(
        self,
        awb: str,
        reason: str,
        idempotency_key: str,
    ):
        return self._post(
            f"/v1/shipments/{quote(awb, safe='')}/rto",
            {"reason": reason},
            idempotency_key,
        ).json()

    def opt_out(
        self,
        awb: str,
        idempotency_key: str,
    ):
        return self._post(
            f"/v1/shipments/{quote(awb, safe='')}/opt-out",
            {},
            idempotency_key,
        ).json()
