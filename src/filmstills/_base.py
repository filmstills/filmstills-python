"""What the sync and the async client share: no input or output here."""

from __future__ import annotations

import os
import random
from collections.abc import Mapping
from pathlib import Path
from typing import IO, Any
from urllib.parse import quote

import httpx

from ._errors import APIError, FilmstillsError, from_response
from ._version import __version__

BASE_URL = "https://filmstills.io/api/v1"
USER_AGENT = f"filmstills-py/{__version__}"

# Worth another try: the request was refused before any work was done.
RETRY_CODES = {"rate_limited", "too_many_at_once", "busy"}


def api_key(value: str | None) -> str:
    """The key, fit for a header. httpx puts a header it cannot send in its error: the key must not get there."""
    key = (value or os.environ.get("FILMSTILLS_API_KEY") or "").strip()
    if not key:
        raise FilmstillsError(
            "No API key: pass api_key or set FILMSTILLS_API_KEY. Get a key at https://filmstills.io/account/api"
        )
    if not (key.isascii() and key.isprintable()):
        raise FilmstillsError(
            "The API key has characters that no key has, such as a line break inside it or a letter that is not "
            "Latin. Check api_key or FILMSTILLS_API_KEY."
        )
    return key


def user_agent(product: str | None) -> str:
    """The User-Agent: the name of the package built on the client, if it gave one, then the client itself."""
    product = (product or "").strip()
    if not (product.isascii() and product.isprintable()):
        raise ValueError("user_agent must be plain ASCII text in one line, such as my-package/1.0")
    return f"{product} {USER_AGENT}".lstrip()


def segment(value: str | int) -> str:
    """One part of a path. Never lets an id reach another endpoint."""
    text = str(value)
    if not text.strip("."):
        raise ValueError(f"not a valid id: {text!r}")
    return quote(text, safe="")


def clean(values: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in values.items() if value is not None}


def join(color: str | list[str] | tuple[str, ...] | None) -> str | None:
    return color if color is None or isinstance(color, str) else ",".join(color)


def image_bytes(image: bytes | str | os.PathLike[str] | IO[bytes]) -> bytes:
    if isinstance(image, bytes):
        return image
    if isinstance(image, (str, os.PathLike)):
        return Path(image).read_bytes()
    return image.read()


def parse(response: httpx.Response) -> Any:
    """The JSON of a good answer; an APIError otherwise."""
    try:
        body = response.json()
    except ValueError:
        body = None
    if response.is_success and body is not None:
        return body
    try:
        retry_after = float(response.headers["Retry-After"])
    except (KeyError, ValueError):
        retry_after = None
    raise from_response(response.status_code, body, retry_after)


def retry_delay(error: APIError | None, method: str, attempt: int, max_wait: float) -> float | None:
    """Seconds to wait before another try, or None when there should be none. No APIError — the connection broke."""
    safe = method != "POST"  # a POST may have worked before the connection broke
    if error is None:
        again = safe
    else:
        again = error.code in RETRY_CODES or (safe and error.status in (502, 503, 504))
    if not again:
        return None
    if error is not None and error.retry_after is not None:
        return error.retry_after if error.retry_after <= max_wait else None
    return min(max_wait, 0.5 * 2**attempt * (1 + random.random() / 4))
