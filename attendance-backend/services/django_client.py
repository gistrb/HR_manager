import os
from typing import Any, Optional

import httpx
from dotenv import load_dotenv

load_dotenv()

DJANGO_BASE_URL = os.getenv("DJANGO_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "change-me")

DEFAULT_HEADERS = {
    "X-Internal-API-Key": INTERNAL_API_KEY,
    "Content-Type": "application/json",
}


async def fetch_from_django(
    endpoint: str,
    method: str = "GET",
    payload: Optional[dict[str, Any]] = None,
    extra_headers: Optional[dict[str, str]] = None,
) -> dict[str, Any]:
    url = f"{DJANGO_BASE_URL}/api/internal/{endpoint.lstrip('/')}"

    headers = {**DEFAULT_HEADERS}
    if extra_headers:
        headers.update(extra_headers)

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.request(
            method=method.upper(),
            url=url,
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
        return response.json()


async def fetch_with_actor(
    endpoint: str,
    method: str,
    actor_code: str,
    payload: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    return await fetch_from_django(
        endpoint=endpoint,
        method=method,
        payload=payload,
        extra_headers={"X-Actor-Employee-Code": actor_code},
    )
