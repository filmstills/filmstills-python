"""Async client. Generated from _sync.py by scripts/generate.py — do not edit."""

from __future__ import annotations

import asyncio
import os
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping
from pathlib import Path
from types import TracebackType
from typing import IO, Any, cast

import httpx

from . import _base, types
from ._errors import APIConnectionError, APIError, ClipError

Page = Any


class AsyncFilmstills:
    """Client of the filmstills API. Methods return plain dicts, typed as in filmstills.types.

    api_key defaults to the FILMSTILLS_API_KEY environment variable. Requests refused because the API is busy, and
    broken connections, are repeated up to max_retries times, waiting as long as the API asks but no more than
    max_retry_wait seconds.

    A package built on this client names itself in user_agent, such as "my-package/1.0": it goes before the name of
    the client in the User-Agent header. Leave the word "python" out of it: the site may refuse such requests.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = _base.BASE_URL,
        timeout: float = 30.0,
        max_retries: int = 2,
        max_retry_wait: float = 60.0,
        user_agent: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._headers = {"Authorization": f"Bearer {_base.api_key(api_key)}", "Accept": "application/json"}
        self._base_url = base_url.rstrip("/")
        self._max_retries = max_retries
        self._max_retry_wait = max_retry_wait
        self._http = httpx.AsyncClient(
            timeout=timeout, transport=transport, headers={"User-Agent": _base.user_agent(user_agent)}
        )

    async def __aenter__(self) -> AsyncFilmstills:
        return self

    async def __aexit__(
        self, kind: type[BaseException] | None, error: BaseException | None, trace: TracebackType | None
    ) -> None:
        await self.close()

    async def close(self) -> None:
        """Closes the connections."""
        await self._http.aclose()

    # Search

    async def search(
        self,
        q: str,
        *,
        shot: types.ShotSize | None = None,
        light: types.Light | None = None,
        color: str | list[str] | None = None,
        faces: types.Faces | None = None,
        aspect: types.Aspect | None = None,
        kind: types.Kind | None = None,
        decade: types.Decade | None = None,
        film: str | None = None,
        actor: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> types.SearchResults:
        """Finds shots by a description in English of what one frame shows.

        color is one color or two ("teal,orange" or ["teal", "orange"]), film is a film slug, limit is 1-60.
        actor is a name or a slug: only shots with this actor (Pro x10 only).
        """
        query = {
            "q": q, "shot": shot, "light": light, "color": _base.join(color), "faces": faces, "aspect": aspect,
            "kind": kind, "decade": decade, "film": film, "actor": actor, "limit": limit, "cursor": cursor,
        }  # fmt: skip
        return cast(types.SearchResults, await self._call("GET", "/search", query=query))

    async def search_by_image(
        self,
        image: bytes | str | os.PathLike[str] | IO[bytes] | None = None,
        *,
        url: str | None = None,
        shot: types.ShotSize | None = None,
        light: types.Light | None = None,
        color: str | list[str] | None = None,
        faces: types.Faces | None = None,
        aspect: types.Aspect | None = None,
        kind: types.Kind | None = None,
        decade: types.Decade | None = None,
        film: str | None = None,
        limit: int | None = None,
    ) -> types.ImageSearchResults:
        """Finds shots that look like an image: a file (its path, bytes or an open file) or a public link in url.

        JPEG, PNG or WebP up to 5 MB; limit is 1-120.
        """
        if (image is None) == (url is None):
            raise ValueError("pass either image or url")
        fields = {
            "url": url, "shot": shot, "light": light, "color": _base.join(color), "faces": faces, "aspect": aspect,
            "kind": kind, "decade": decade, "film": film, "limit": limit,
        }  # fmt: skip
        if image is None:
            return cast(types.ImageSearchResults, await self._call("POST", "/search/image", json=fields))
        file = _base.image_bytes(image)
        return cast(types.ImageSearchResults, await self._call("POST", "/search/image", form=fields, image=file))

    async def lines(
        self, q: str, *, film: str | None = None, limit: int | None = None, cursor: str | None = None
    ) -> types.Lines:
        """Finds where a line of dialogue is spoken, in English, and the shot on screen. limit is 1-50.

        No clean shot at that line: its frame has placeholder: True, and the id of that frame opens nothing.
        """
        query = {"q": q, "film": film, "limit": limit, "cursor": cursor}
        return cast(types.Lines, await self._call("GET", "/lines", query=query))

    async def similar(
        self,
        frame_id: str,
        *,
        shot: types.ShotSize | None = None,
        light: types.Light | None = None,
        color: str | list[str] | None = None,
        faces: types.Faces | None = None,
        aspect: types.Aspect | None = None,
        kind: types.Kind | None = None,
        decade: types.Decade | None = None,
        film: str | None = None,
        limit: int | None = None,
    ) -> types.SimilarShots:
        """Shots that look like this one, from any film. limit is 1-60."""
        query = {
            "shot": shot, "light": light, "color": _base.join(color), "faces": faces, "aspect": aspect,
            "kind": kind, "decade": decade, "film": film, "limit": limit,
        }  # fmt: skip
        path = f"/frames/{_base.segment(frame_id)}/similar"
        return cast(types.SimilarShots, await self._call("GET", path, query=query))

    # Shots and clips

    async def frame(
        self, frame_id: str, *, faces: bool | None = None, names: bool | None = None
    ) -> types.ShotDetails:
        """One shot with its film and its neighbours. Lists already carry each shot: do not fetch them one by one.

        faces=True adds people: where each face is. names=True also adds the actor and the character of each face;
        names have a daily limit, and people_note says when it is used up.
        """
        query = {"faces": faces, "names": names}
        return cast(types.ShotDetails, await self._call("GET", f"/frames/{_base.segment(frame_id)}", query=query))

    async def image(self, frame_id: str, *, width: int | None = None) -> types.ImageLink:
        """A link to the image: 480, 960 (default), 1280 or 1920 px wide. Above 480 px it counts as a download."""
        path = f"/frames/{_base.segment(frame_id)}/image"
        return cast(types.ImageLink, await self._call("GET", path, query={"w": width}))

    async def order_clip(
        self,
        frame_id: str,
        *,
        format: types.ClipFormat | None = None,
        time: float | None = None,
        end: float | None = None,
    ) -> types.Clip:
        """Orders a clip of the shot; for a line of dialogue pass its time and end. It may not be ready yet."""
        path = f"/frames/{_base.segment(frame_id)}/clips"
        answer = await self._call("POST", path, json={"format": format, "time": time, "end": end})
        return cast(types.Clip, answer["clip"])

    async def clip(self, clip_id: str) -> types.Clip:
        """The state of an ordered clip. Asking about a clip that is not ready is free."""
        answer = await self._call("GET", f"/clips/{_base.segment(clip_id)}")
        return cast(types.Clip, answer["clip"])

    async def wait_for_clip(self, clip_id: str, *, timeout: float = 120.0, interval: float = 2.0) -> types.Clip:
        """Waits until the clip is ready and returns it with its url. Raises ClipError if it failed or took too long."""
        deadline = time.monotonic() + timeout
        while True:
            clip = await self.clip(clip_id)
            if clip["status"] == "done":
                return clip
            if clip["status"] == "failed":
                raise ClipError(clip["error"] or "The clip could not be made.")
            if time.monotonic() + interval > deadline:
                raise ClipError(
                    f"Clip {clip_id} is not ready after {timeout:g} s; ask again later with clip()."
                )
            await asyncio.sleep(interval)

    async def download(self, url: str, path: str | os.PathLike[str]) -> Path:
        """Saves the file behind a link from image(), 960 px or wider, or from a clip. The API key is not sent.

        Thumbnails and previews are for showing to people: the site may refuse them to programs.
        """
        target = Path(path)
        part = target.with_name(target.name + ".part")
        try:
            async with self._http.stream("GET", url, follow_redirects=True) as response:
                if not response.is_success:
                    await response.aread()
                    _base.parse(response)
                with part.open("wb") as file:
                    async for chunk in response.aiter_bytes():
                        file.write(chunk)
        except httpx.TransportError as error:
            part.unlink(missing_ok=True)
            raise APIConnectionError(f"The download failed: {error}") from error
        part.replace(target)
        return target

    # Films

    async def films(
        self,
        *,
        letter: str | None = None,
        decade: int | None = None,
        kind: types.Kind | None = None,
        sort: types.FilmSort | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> types.Films:
        """The catalog. letter is A-Z or # for digits and other; limit is 1-100."""
        query = {
            "letter": letter,
            "decade": decade,
            "kind": kind,
            "sort": sort,
            "limit": limit,
            "cursor": cursor,
        }
        return cast(types.Films, await self._call("GET", "/films", query=query))

    async def film(self, slug: str) -> types.Film:
        """A film and its numbers: shot length, aspect ratio, palette and more."""
        return cast(types.Film, await self._call("GET", f"/films/{_base.segment(slug)}"))

    async def film_frames(
        self,
        slug: str,
        *,
        actor: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> types.FilmShots:
        """The best shots of a film. limit is 1-100.

        actor is a name or a slug: all shots of this actor in the film, in story order (Pro x10 only).
        """
        path = f"/films/{_base.segment(slug)}/frames"
        return cast(
            types.FilmShots, await self._call("GET", path, query={"actor": actor, "limit": limit, "cursor": cursor})
        )

    # Saved shots and folders

    async def saved(
        self, *, folder: int | None = None, limit: int | None = None, cursor: str | None = None
    ) -> types.SavedShots:
        """Your saved shots, newest first; with folder, only the shots of that folder. limit is 1-100."""
        query = {"folder": folder, "limit": limit, "cursor": cursor}
        return cast(types.SavedShots, await self._call("GET", "/saved", query=query))

    async def save(self, frame_id: str, *, folders: list[int] | None = None) -> types.SavedShot:
        """Saves a shot. With folders, puts it in exactly these folders; without, its folders stay as they are."""
        path = f"/saved/{_base.segment(frame_id)}"
        return cast(types.SavedShot, await self._call("PUT", path, json={"folders": folders}))

    async def unsave(self, frame_id: str) -> types.RemovedShot:
        """Takes a shot out of your saved shots and every folder."""
        return cast(types.RemovedShot, await self._call("DELETE", f"/saved/{_base.segment(frame_id)}"))

    async def folders(self) -> list[types.Folder]:
        """Your folders."""
        answer = await self._call("GET", "/folders")
        return cast("list[types.Folder]", answer["data"])

    async def create_folder(self, name: str) -> types.Folder:
        """Creates a folder, or returns the one you already have with this name."""
        return cast(types.Folder, await self._call("POST", "/folders", json={"name": name}))

    async def rename_folder(self, folder_id: int, name: str) -> types.Folder:
        """Renames a folder."""
        return cast(
            types.Folder, await self._call("PATCH", f"/folders/{_base.segment(folder_id)}", json={"name": name})
        )

    async def delete_folder(self, folder_id: int) -> types.DeletedFolder:
        """Deletes a folder; its shots stay saved."""
        return cast(types.DeletedFolder, await self._call("DELETE", f"/folders/{_base.segment(folder_id)}"))

    async def add_to_folder(self, folder_id: int, frame_id: str) -> types.SavedShot:
        """Adds a shot to a folder, saving it if needed."""
        path = f"/folders/{_base.segment(folder_id)}/frames/{_base.segment(frame_id)}"
        return cast(types.SavedShot, await self._call("PUT", path))

    async def remove_from_folder(self, folder_id: int, frame_id: str) -> types.SavedShot:
        """Takes a shot out of a folder; it stays saved."""
        path = f"/folders/{_base.segment(folder_id)}/frames/{_base.segment(frame_id)}"
        return cast(types.SavedShot, await self._call("DELETE", path))

    # Pages

    async def paginate(
        self, method: Callable[..., Awaitable[Page]], *args: Any, max_items: int | None = None, **params: Any
    ) -> AsyncIterator[Any]:
        """Goes through the items of every page: paginate(client.search, "neon rain", max_items=200).

        Works with search, lines, films, film_frames and saved. Each page is one call of your plan.
        """
        count = 0
        while max_items is None or count < max_items:
            page = await method(*args, **params)
            for item in page["data"]:
                yield item
                count += 1
                if count == max_items:
                    return
            params["cursor"] = page["next_cursor"]
            if not params["cursor"]:
                return

    # Requests

    async def _call(
        self,
        method: str,
        path: str,
        *,
        query: Mapping[str, Any] | None = None,
        json: Mapping[str, Any] | None = None,
        form: Mapping[str, Any] | None = None,
        image: bytes | None = None,
    ) -> Any:
        options: dict[str, Any] = {"headers": self._headers}
        if query is not None:
            options["params"] = _base.clean(query)
        if json is not None:
            options["json"] = _base.clean(json)
        if form is not None:
            options["data"] = _base.clean(form)
        if image is not None:
            options["files"] = {"image": ("image", image)}

        attempt = 0
        while True:
            cause: httpx.TransportError | None = None
            refusal: APIError | None = None
            try:
                return _base.parse(await self._http.request(method, self._base_url + path, **options))
            except httpx.TransportError as error:
                cause = error
            except APIError as error:
                refusal = error
            delay = _base.retry_delay(refusal, method, attempt, self._max_retry_wait)
            if delay is None or attempt >= self._max_retries:
                if refusal is not None:
                    raise refusal
                raise APIConnectionError(f"Could not reach the filmstills API: {cause!r}") from cause
            attempt += 1
            await asyncio.sleep(delay)
