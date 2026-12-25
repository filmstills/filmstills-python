from __future__ import annotations

import asyncio
import inspect
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, get_args

import httpx
import pytest

import filmstills
from filmstills import AsyncFilmstills, Filmstills, types

ROOT = Path(__file__).resolve().parent.parent
SPEC = json.loads((ROOT / "openapi.json").read_text(encoding="utf-8"))
SHOT = "1RNJ47E65GH2BH8VGS9ZM5H3BV"
FILTERS = {
    "shot": "wide", "light": "low_key", "color": ["teal", "orange"], "faces": "1", "aspect": "2.39",
    "kind": "film", "decade": "1980", "film": "alien-1979", "limit": 5,
}  # fmt: skip

# operationId -> how to call it with every argument it has.
CALLS: dict[str, tuple[str, tuple[Any, ...], dict[str, Any]]] = {
    "search": ("search", ("neon rain",), {**FILTERS, "actor": "sigourney-weaver", "cursor": "c"}),
    "searchByImage": ("search_by_image", (), {"url": "https://example.com/a.jpg", **FILTERS}),
    "lines": ("lines", ("you are special",), {"film": "alien-1979", "limit": 5, "cursor": "c"}),
    "similar": ("similar", (SHOT,), FILTERS),
    "frame": ("frame", (SHOT,), {"faces": True, "names": True}),
    "image": ("image", (SHOT,), {"width": 1280}),
    "orderClip": ("order_clip", (SHOT,), {"format": "gif", "time": 1.5, "end": 3.0}),
    "clip": ("clip", ("clp_1",), {}),
    "films": (
        "films",
        (),
        {"letter": "#", "decade": 1980, "kind": "film", "sort": "year", "limit": 5, "cursor": "c"},
    ),
    "film": ("film", ("alien-1979",), {}),
    "filmFrames": ("film_frames", ("alien-1979",), {"actor": "sigourney-weaver", "limit": 5, "cursor": "c"}),
    "saved": ("saved", (), {"folder": 12, "limit": 5, "cursor": "c"}),
    "save": ("save", (SHOT,), {"folders": [12]}),
    "unsave": ("unsave", (SHOT,), {}),
    "folders": ("folders", (), {}),
    "createFolder": ("create_folder", ("Neon",), {}),
    "renameFolder": ("rename_folder", (12, "Neon"), {}),
    "deleteFolder": ("delete_folder", (12,), {}),
    "addToFolder": ("add_to_folder", (12, SHOT), {}),
    "removeFromFolder": ("remove_from_folder", (12, SHOT), {}),
}
OPERATIONS = {
    operation["operationId"]: (method.upper(), path, operation)
    for path, methods in SPEC["paths"].items()
    for method, operation in methods.items()
    if method != "parameters"
}


class Api:
    """Plays the API: gives the prepared answers in turn (the last one again and again) and keeps the requests."""

    def __init__(self, *answers: httpx.Response | Exception) -> None:
        self.answers = list(answers) or [httpx.Response(200, json={"data": [], "clip": {}})]
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        request.read()
        self.requests.append(request)
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, Exception):
            raise answer
        return httpx.Response(answer.status_code, headers=answer.headers, content=answer.content)


def run(kind: str, api: Api, name: str, /, *args: Any, **kwargs: Any) -> Any:
    """Calls a method of the sync or the async client."""
    transport = httpx.MockTransport(api)
    if kind == "sync":
        with Filmstills("fs_test", transport=transport) as client:
            result = getattr(client, name)(*args, **kwargs)
            return list(result) if inspect.isgenerator(result) else result

    async def go() -> Any:
        async with AsyncFilmstills("fs_test", transport=transport) as client:
            return await getattr(client, name)(*args, **kwargs)

    return asyncio.run(go())


def error(status: int, code: str, retry_after: int | None = None, **details: Any) -> httpx.Response:
    headers = {} if retry_after is None else {"Retry-After": str(retry_after)}
    body = {"error": {"code": code, "message": "Sorry.", "details": details}}
    return httpx.Response(status, json=body, headers=headers)


@pytest.fixture(autouse=True)
def waits(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """No real waiting; the list keeps how long the client wanted to wait."""
    slept: list[float] = []
    sleep = asyncio.sleep

    async def fake(seconds: float) -> None:
        slept.append(seconds)
        await sleep(0)

    monkeypatch.setattr("filmstills._sync.time.sleep", slept.append)
    monkeypatch.setattr("filmstills._async.asyncio.sleep", fake)
    return slept


both = pytest.mark.parametrize("kind", ["sync", "async"])


def test_every_operation_of_the_api_has_a_method() -> None:
    assert set(CALLS) == set(OPERATIONS)


@both
@pytest.mark.parametrize("operation_id", sorted(CALLS))
def test_requests_match_the_api_description(kind: str, operation_id: str) -> None:
    name, args, kwargs = CALLS[operation_id]
    method, path, operation = OPERATIONS[operation_id]
    api = Api()
    run(kind, api, name, *args, **kwargs)

    request = api.requests[0]
    assert request.method == method
    assert re.fullmatch("/api/v1" + re.sub(r"{\w+}", "[^/]+", path), request.url.path)
    assert request.headers["Authorization"] == "Bearer fs_test"
    assert request.headers["User-Agent"] == f"filmstills-py/{filmstills.__version__}"
    # Every parameter the API has is sent, and nothing else: a new one in openapi.json fails here.
    expected = {p["name"] for p in operation.get("parameters", []) if p["in"] == "query"}
    assert set(request.url.params) == expected
    content = operation.get("requestBody", {}).get("content", {})
    body = set(json.loads(request.content)) if request.content else set()
    assert body == set(
        content.get("application/json", {"schema": {"properties": {}}})["schema"]["properties"]
    )
    # The call above uses every argument the method has.
    parameters = list(inspect.signature(getattr(Filmstills, name)).parameters)[1:]
    unused = set(parameters[len(args) :]) - set(kwargs)
    assert unused == ({"image"} if name == "search_by_image" else set())  # a file is tested below


def test_both_clients_have_the_same_methods() -> None:
    def public(cls: type) -> dict[str, list[str]]:
        return {n: list(inspect.signature(f).parameters) for n, f in vars(cls).items() if n[0] != "_"}

    assert public(Filmstills) == public(AsyncFilmstills)


def test_generated_files_are_up_to_date() -> None:
    subprocess.run([sys.executable, str(ROOT / "scripts" / "generate.py"), "--check"], check=True)


@both
def test_answers_are_unwrapped(kind: str) -> None:
    api = Api(httpx.Response(200, json={"clip": {"id": "clp_1"}, "data": [{"id": 12}]}))
    assert run(kind, api, "clip", "clp_1") == {"id": "clp_1"}
    assert run(kind, api, "order_clip", SHOT) == {"id": "clp_1"}
    assert run(kind, api, "folders") == [{"id": 12}]


@both
def test_a_line_without_a_clean_shot(kind: str) -> None:
    frame = {
        "id": "N0SH0T00000000120000012345", "placeholder": True, "time": 123.45, "timecode": "00:02:03",
        "episode": None, "width": 480, "height": 200, "aspect": 2.4, "shot": "unknown", "light": "unknown",
        "colors": None, "faces": 0, "has_preview": False, "url": "https://filmstills.io/films/alien-1979",
        "thumbnail_url": "https://filmstills.io/no-shot/123.5/125.0", "preview_url": None,
        "shot_seconds": None, "clip_seconds": None, "film": None,
    }  # fmt: skip
    real = {key: value for key, value in frame.items() if key != "placeholder"} | {"id": SHOT, "shot": "wide"}
    data = [{"text": "In space", "frame": frame}, {"text": "In space", "frame": real}]
    lines = run(kind, Api(httpx.Response(200, json={"data": data, "next_cursor": None})), "lines", "in space")
    assert lines["data"] == data
    assert [line["frame"]["id"] for line in lines["data"] if not line["frame"].get("placeholder")] == [SHOT]
    assert set(frame) == set(types.Shot.__annotations__)


def test_unknown_is_only_in_answers() -> None:
    for field, alias in (("shot", types.ShotSize), ("light", types.Light)):
        assert "unknown" in SPEC["components"]["schemas"]["Shot"]["properties"][field]["enum"]
        assert "unknown" not in get_args(alias)


@both
def test_image_file_is_uploaded(kind: str, tmp_path: Path) -> None:
    (tmp_path / "a.jpg").write_bytes(b"JPEG!")
    for image in (b"JPEG!", tmp_path / "a.jpg", str(tmp_path / "a.jpg")):
        api = Api()
        run(kind, api, "search_by_image", image, shot="wide", limit=3)
        assert api.requests[0].headers["Content-Type"].startswith("multipart/form-data")
        assert b'name="image"' in api.requests[0].content and b"JPEG!" in api.requests[0].content
        assert b'name="shot"' in api.requests[0].content and b'name="light"' not in api.requests[0].content


def test_image_or_url_but_not_both() -> None:
    with pytest.raises(ValueError):
        run("sync", Api(), "search_by_image")
    with pytest.raises(ValueError):
        run("sync", Api(), "search_by_image", b"x", url="https://example.com/a.jpg")


@both
def test_empty_folder_list_is_sent_and_no_list_is_not(kind: str) -> None:
    api = Api()
    run(kind, api, "save", SHOT, folders=[])
    run(kind, api, "save", SHOT)
    assert [json.loads(r.content) for r in api.requests] == [{"folders": []}, {}]


def test_ids_stay_in_their_place() -> None:
    api = Api()
    run("sync", api, "film", "../saved?x=1")
    assert api.requests[0].url.raw_path == b"/api/v1/films/..%2Fsaved%3Fx%3D1"
    with pytest.raises(ValueError):
        run("sync", api, "film", "..")


@both
@pytest.mark.parametrize(
    ("status", "code", "expected"),
    [
        (400, "bad_cursor", filmstills.InvalidRequestError),
        (401, "unauthenticated", filmstills.AuthenticationError),
        (403, "account_blocked", filmstills.PermissionDeniedError),
        (404, "film_not_found", filmstills.NotFoundError),
        (409, "folder_exists", filmstills.InvalidRequestError),
        (410, "frame_removed", filmstills.NotFoundError),
        (422, "validation_failed", filmstills.InvalidRequestError),
        (429, "account_paused", filmstills.RateLimitError),
        (429, "quota_exceeded", filmstills.QuotaExceededError),
        (500, "server_error", filmstills.ServerError),
    ],
)
def test_errors(kind: str, status: int, code: str, expected: type[filmstills.APIError]) -> None:
    api = Api(error(status, code, 5, field="q"))
    with pytest.raises(expected) as caught:
        run(kind, api, "search", "neon")
    assert type(caught.value) is expected
    assert (caught.value.status, caught.value.code, caught.value.details) == (status, code, {"field": "q"})
    assert caught.value.retry_after == 5
    assert len(api.requests) == 1, "an error that will not go away must not be repeated"


def test_an_answer_that_is_not_json() -> None:
    with pytest.raises(filmstills.PermissionDeniedError) as caught:
        run("sync", Api(httpx.Response(403, text="<html>")), "folders")
    assert caught.value.code == "unexpected_response"


@both
def test_busy_is_repeated_after_the_wait_the_api_asks_for(kind: str, waits: list[float]) -> None:
    api = Api(
        error(429, "too_many_at_once", 3), error(503, "busy", 30), httpx.Response(200, json={"data": []})
    )
    assert run(kind, api, "search", "neon") == {"data": []}
    assert waits == [3, 30]


@both
def test_gives_up(kind: str, waits: list[float]) -> None:
    api = Api(error(503, "busy", 1))
    with pytest.raises(filmstills.ServerError):
        run(kind, api, "search", "neon")
    assert len(api.requests) == 3

    api = Api(error(429, "rate_limited", 3600))
    with pytest.raises(filmstills.RateLimitError):
        run(kind, api, "search", "neon")
    assert len(api.requests) == 1, "a wait longer than max_retry_wait is left to the caller"


@both
def test_broken_connection(kind: str, waits: list[float]) -> None:
    api = Api(httpx.ConnectError("no"), httpx.Response(200, json={"data": []}))
    assert run(kind, api, "folders") == []

    api = Api(httpx.ReadTimeout("slow"))
    with pytest.raises(filmstills.APIConnectionError):
        run(kind, api, "order_clip", SHOT)
    assert len(api.requests) == 1, "an order may have gone through: it must not be sent twice"


@both
def test_wait_for_clip(kind: str, waits: list[float]) -> None:
    def clip(status: str, **more: Any) -> httpx.Response:
        return httpx.Response(200, json={"clip": {"id": "clp_1", "status": status, "error": None, **more}})

    api = Api(clip("queued"), clip("running"), clip("done", url="https://filmstills.io/c/1.mp4"))
    assert run(kind, api, "wait_for_clip", "clp_1")["url"] == "https://filmstills.io/c/1.mp4"
    assert waits == [2, 2]
    with pytest.raises(filmstills.ClipError, match="No video"):
        run(kind, Api(clip("failed", error="No video")), "wait_for_clip", "clp_1")
    with pytest.raises(filmstills.ClipError, match="not ready"):
        run(kind, Api(clip("running")), "wait_for_clip", "clp_1", timeout=1)


def pages() -> Api:
    return Api(
        httpx.Response(200, json={"data": [1, 2], "next_cursor": "two"}),
        httpx.Response(200, json={"data": [3], "next_cursor": None}),
    )


def test_paginate() -> None:
    api = pages()
    with Filmstills("fs_test", transport=httpx.MockTransport(api)) as client:
        assert list(client.paginate(client.search, "neon", limit=2)) == [1, 2, 3]
    assert [r.url.params.get("cursor") for r in api.requests] == [None, "two"]

    api = pages()
    with Filmstills("fs_test", transport=httpx.MockTransport(api)) as client:
        assert list(client.paginate(client.search, "neon", max_items=2)) == [1, 2]
    assert len(api.requests) == 1, "a page nobody needs must not be spent"


def test_paginate_async() -> None:
    async def go() -> list[Any]:
        async with AsyncFilmstills("fs_test", transport=httpx.MockTransport(pages())) as client:
            return [item async for item in client.paginate(client.search, "neon")]

    assert asyncio.run(go()) == [1, 2, 3]


@both
def test_download(kind: str, tmp_path: Path) -> None:
    api = Api(httpx.Response(200, content=b"WEBP"))
    target = tmp_path / "shot.webp"
    assert run(kind, api, "download", "https://filmstills.io/d/1.webp?signature=x", target) == target
    assert target.read_bytes() == b"WEBP"
    assert "Authorization" not in api.requests[0].headers

    with pytest.raises(filmstills.PermissionDeniedError):
        run(
            kind,
            Api(httpx.Response(403, text="expired")),
            "download",
            "https://filmstills.io/d/1.webp",
            target,
        )
    with pytest.raises(filmstills.APIConnectionError):
        run(kind, Api(httpx.ConnectError("no")), "download", "https://filmstills.io/d/1.webp", target)
    assert [p.name for p in tmp_path.iterdir()] == ["shot.webp"] and target.read_bytes() == b"WEBP"


def test_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("FILMSTILLS_API_KEY", raising=False)
    with pytest.raises(filmstills.FilmstillsError, match="FILMSTILLS_API_KEY"):
        Filmstills()
    monkeypatch.setenv("FILMSTILLS_API_KEY", "fs_env")
    api = Api()
    with Filmstills(transport=httpx.MockTransport(api)) as client:
        client.folders()
    assert api.requests[0].headers["Authorization"] == "Bearer fs_env"


def first_request(kind: str, *args: Any, **kwargs: Any) -> httpx.Request:
    """Makes a client with these arguments and gives the first request it sends."""
    api = Api()
    transport = httpx.MockTransport(api)
    if kind == "sync":
        with Filmstills(*args, transport=transport, **kwargs) as client:
            client.folders()
        return api.requests[0]

    async def go() -> None:
        async with AsyncFilmstills(*args, transport=transport, **kwargs) as client:
            await client.folders()

    asyncio.run(go())
    return api.requests[0]


@both
@pytest.mark.parametrize("key", ["fs_secret\n", "fs_secret\r\n", " \tfs_secret "])
def test_space_around_the_key_is_removed(kind: str, key: str, monkeypatch: pytest.MonkeyPatch) -> None:
    assert first_request(kind, key).headers["Authorization"] == "Bearer fs_secret"
    monkeypatch.setenv("FILMSTILLS_API_KEY", key)
    assert first_request(kind).headers["Authorization"] == "Bearer fs_secret"


@both
@pytest.mark.parametrize(
    "key", ["fs_se\ncret", "fs_se\x1bcret", "fs_se\x7fcret", "fs_se\u0441ret", "fs_se\u200bcret"]
)
def test_a_key_that_cannot_be_sent_is_not_shown(kind: str, key: str, monkeypatch: pytest.MonkeyPatch) -> None:
    def refused(*args: str) -> None:
        with pytest.raises(filmstills.FilmstillsError, match="characters") as caught:
            first_request(kind, *args)
        assert "fs_" not in str(caught.value) + repr(caught.value)
        assert caught.value.__cause__ is None and caught.value.__context__ is None

    refused(key)
    monkeypatch.setenv("FILMSTILLS_API_KEY", key)
    refused()


@both
def test_a_key_of_spaces_is_no_key(kind: str) -> None:
    with pytest.raises(filmstills.FilmstillsError, match="No API key"):
        first_request(kind, " \n")


@both
def test_user_agent(kind: str) -> None:
    client = f"filmstills-py/{filmstills.__version__}"
    for name, expected in [(None, client), ("", client), ("my-package/1.0", f"my-package/1.0 {client}")]:
        assert first_request(kind, "fs_test", user_agent=name).headers["User-Agent"] == expected
    for name in ("my\npackage", "пакет/1.0"):
        with pytest.raises(ValueError, match="user_agent"):
            first_request(kind, "fs_test", user_agent=name)
