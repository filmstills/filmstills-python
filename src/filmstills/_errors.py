from __future__ import annotations

from typing import Any


class FilmstillsError(Exception):
    """Base of every error of this package."""


class APIConnectionError(FilmstillsError):
    """The API could not be reached, or did not answer in time."""


class ClipError(FilmstillsError):
    """The clip could not be made, or was not ready in time."""


class APIError(FilmstillsError):
    """The API answered with an error.

    code is stable and meant for programs, message is for people.
    """

    def __init__(
        self, status: int, code: str, message: str, details: dict[str, Any], retry_after: float | None
    ) -> None:
        super().__init__(f"{message} ({status} {code})")
        self.status = status
        self.code = code
        self.message = message
        self.details = details
        self.retry_after = retry_after


class InvalidRequestError(APIError):
    """400, 409 or 422: something in the request is wrong; details.field names it when known."""


class AuthenticationError(APIError):
    """401: no API key, or the key is wrong or revoked."""


class PermissionDeniedError(APIError):
    """403: the account may not do this."""


class NotFoundError(APIError):
    """404 or 410: there is no such shot, film, clip or folder, or it was removed."""


class RateLimitError(APIError):
    """429: too many requests; retry_after says how long to wait."""


class QuotaExceededError(RateLimitError):
    """429 quota_exceeded: the plan's calls, searches, downloads or clips are used up until details["resets_at"]."""


class ServerError(APIError):
    """5xx: a problem on our side."""


def from_response(status: int, body: Any, retry_after: float | None) -> APIError:
    error = body.get("error") if isinstance(body, dict) else None
    error = error if isinstance(error, dict) else {}
    code = str(error.get("code") or "unexpected_response")
    message = str(error.get("message") or f"The API answered {status}.")
    details = error.get("details")
    kind: type[APIError]
    if code == "quota_exceeded":
        kind = QuotaExceededError
    elif status in (400, 409, 422):
        kind = InvalidRequestError
    elif status in (404, 410):
        kind = NotFoundError
    elif status >= 500:
        kind = ServerError
    else:
        kind = {401: AuthenticationError, 403: PermissionDeniedError, 429: RateLimitError}.get(
            status, APIError
        )
    return kind(status, code, message, details if isinstance(details, dict) else {}, retry_after)
