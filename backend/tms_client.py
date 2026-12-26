import os

import httpx
from dotenv import load_dotenv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

TMS_BASE_URL = os.getenv("TMS_BASE_URL")
TMS_API_KEY = os.getenv("TMS_API_KEY")

if not TMS_BASE_URL or not TMS_API_KEY:
    raise RuntimeError("TMS credentials are missing from .env")


class TMSClient:
    def __init__(self):
        self.base_url = TMS_BASE_URL.rstrip("/")

        self.headers = {
            "Authorization": f"Bearer {TMS_API_KEY}",
            "Content-Type": "application/json",
        }

    def get_ndrs(self, status="open", page=1, per_page=50):
        url = f"{self.base_url}/v1/ndr"

        params = {
            "status": status,
            "page": page,
            "per_page": per_page,
        }

        response = httpx.get(
            url,
            headers=self.headers,
            params=params,
            timeout=30.0,
        )

        response.raise_for_status()

        return response.json()