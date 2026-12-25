"""Types of the filmstills API. Generated from openapi.json by scripts/generate.py — do not edit."""

# ruff: noqa: E501
from __future__ import annotations

from typing import Literal

from typing_extensions import NotRequired, TypedDict

API_VERSION = "1.9.0"

ShotSize = Literal["closeup", "medium", "wide"]
Light = Literal["low_key", "normal", "high_key"]
Faces = Literal["0", "1", "2", "3+"]
Aspect = Literal["1.33", "1.66", "1.78", "1.85", "2.0", "2.39"]
Kind = Literal["film", "animation", "series"]
Decade = Literal["1930", "1940", "1950", "1960", "1970", "1980", "1990", "2000", "2010", "2020"]
ClipFormat = Literal["mp4", "gif", "webm"]
FilmSort = Literal["title", "frames", "year"]


class Episode(TypedDict):
    season: int
    episode: int


class ShotFilm(TypedDict):
    id: str
    # Use it in /films/{slug} and in the film filter. Can change when a title is corrected; the old slug keeps working.
    slug: str
    # English title.
    title: str | None
    original_title: str | None
    year: int | None
    directors: list[str]
    cinematographers: list[str]
    # Film page on filmstills.io.
    url: str


class Shot(TypedDict):
    # 26 characters.
    id: str
    # Second of the film (of the episode, in a series).
    time: float
    # HH:MM:SS.
    timecode: str
    episode: Episode | None
    width: int
    # Without letterbox bars.
    height: int
    aspect: float
    shot: Literal["closeup", "medium", "wide", "unknown"] | str
    light: Literal["low_key", "normal", "high_key", "unknown"] | str
    # null — not computed yet.
    colors: list[Literal["red", "orange", "yellow", "green", "teal", "blue", "purple", "pink", "brown", "bw"] | str] | None
    # 0–9, where 9 is nine or more.
    faces: int
    # Whether the shot has video: a preview and clips.
    has_preview: bool
    # Shot page on filmstills.io.
    url: str
    # 480 px WebP. Signed, works for 30 to 31 days in a browser and for at least 24 hours in scripts and on servers: keep the id and ask again, not the link.
    thumbnail_url: str
    # Silent mp4. Signed like thumbnail_url; null without video.
    preview_url: str | None
    # Filled only in GET /frames/{id}.
    shot_seconds: float | None
    # Filled only in GET /frames/{id}.
    clip_seconds: float | None
    film: ShotFilm | None
    # Only in GET /lines, always true there: no clean shot at that line, thumbnail_url is a card with the timecode and id opens nothing. Absent on real shots.
    placeholder: NotRequired[bool]


class FoundShot(TypedDict):
    # 26 characters.
    id: str
    # How close the shot is, higher is closer. Compare only within one search.
    score: float
    # Second of the film (of the episode, in a series).
    time: float
    # HH:MM:SS.
    timecode: str
    episode: Episode | None
    width: int
    # Without letterbox bars.
    height: int
    aspect: float
    shot: Literal["closeup", "medium", "wide"] | str
    light: Literal["low_key", "normal", "high_key"] | str
    # null — not computed yet.
    colors: list[Literal["red", "orange", "yellow", "green", "teal", "blue", "purple", "pink", "brown", "bw"] | str] | None
    # 0–9, where 9 is nine or more.
    faces: int
    # Whether the shot has video: a preview and clips.
    has_preview: bool
    # Shot page on filmstills.io.
    url: str
    # 480 px WebP. Signed, works for 30 to 31 days in a browser and for at least 24 hours in scripts and on servers: keep the id and ask again, not the link.
    thumbnail_url: str
    # Silent mp4. Signed like thumbnail_url; null without video.
    preview_url: str | None
    # Filled only in GET /frames/{id}.
    shot_seconds: float | None
    # Filled only in GET /frames/{id}.
    clip_seconds: float | None
    film: ShotFilm | None


class ShotDetailsNeighbors(TypedDict):
    prev: str | None
    next: str | None


class ShotDetails(TypedDict):
    # 26 characters.
    id: str
    # Second of the film (of the episode, in a series).
    time: float
    # HH:MM:SS.
    timecode: str
    episode: Episode | None
    width: int
    # Without letterbox bars.
    height: int
    aspect: float
    shot: Literal["closeup", "medium", "wide"] | str
    light: Literal["low_key", "normal", "high_key"] | str
    # null — not computed yet.
    colors: list[Literal["red", "orange", "yellow", "green", "teal", "blue", "purple", "pink", "brown", "bw"] | str] | None
    # 0–9, where 9 is nine or more.
    faces: int
    # Whether the shot has video: a preview and clips.
    has_preview: bool
    # Shot page on filmstills.io.
    url: str
    # 480 px WebP. Signed, works for 30 to 31 days in a browser and for at least 24 hours in scripts and on servers: keep the id and ask again, not the link.
    thumbnail_url: str
    # Silent mp4. Signed like thumbnail_url; null without video.
    preview_url: str | None
    # Filled only in GET /frames/{id}.
    shot_seconds: float | None
    # Filled only in GET /frames/{id}.
    clip_seconds: float | None
    film: ShotFilm | None
    neighbors: ShotDetailsNeighbors
    # Only with faces=1 or names=1; null — faces of this shot are not counted yet.
    people: NotRequired[list[Face] | None]
    people_note: NotRequired[str]


class FaceBox(TypedDict):
    x: float
    y: float
    w: float
    h: float


class FacePerson(TypedDict):
    name: str
    url: str


class Face(TypedDict):
    face: str
    box: FaceBox
    named: bool
    # Only with names=1.
    person: NotRequired[FacePerson | None]
    character: NotRequired[str | None]


class SearchResultsQuery(TypedDict):
    text: str
    lang: str | None


class SearchResultsActor(TypedDict):
    """Only with actor: who was found."""

    name: str
    slug: str
    url: str


class SearchResults(TypedDict):
    data: list[FoundShot]
    # Send it as cursor for the next page; null — no more.
    next_cursor: str | None
    query: SearchResultsQuery
    # Only with actor: who was found.
    actor: NotRequired[SearchResultsActor]
    # Only with actor: why some shots, or all, are missing.
    actor_note: NotRequired[str]


class ImageSearchResults(TypedDict):
    data: list[FoundShot]
    # Only when the image is a link to a filmstills.io shot: its id.
    similar_to: NotRequired[str]


class SimilarShots(TypedDict):
    data: list[FoundShot]


class Line(TypedDict):
    text: str
    time: float
    end: float | None
    timecode: str
    episode: Episode | None
    film: ShotFilm | None
    frame: Shot


class Lines(TypedDict):
    data: list[Line]
    # Send it as cursor for the next page; null — no more.
    next_cursor: str | None


class ImageLink(TypedDict):
    id: str
    width: int
    height: int
    format: Literal["webp"] | str
    url: str
    # null for 480 px: that link works like thumbnail_url.
    expires_at: str | None


class Clip(TypedDict):
    id: str
    frame_id: str
    format: Literal["mp4", "gif", "webm"] | str
    status: Literal["queued", "running", "done", "failed"] | str
    start: float | None
    end: float | None
    duration: float | None
    # null — not known until the clip is cut.
    has_audio: bool | None
    # Bytes.
    size: int | None
    # Download link, only when status is done.
    url: str | None
    expires_at: str | None
    # What happened, in words, when status is failed.
    error: str | None


class ClipAnswer(TypedDict):
    clip: Clip


class CatalogFilm(TypedDict):
    id: str
    # Use it in /films/{slug} and in the film filter. Can change when a title is corrected; the old slug keeps working.
    slug: str
    # English title.
    title: str | None
    original_title: str | None
    year: int | None
    directors: list[str]
    cinematographers: list[str]
    # Film page on filmstills.io.
    url: str
    # Not the same words as the kind filter: animation finds cartoon and cartoon_series, series finds series and cartoon_series.
    kind: Literal["film", "cartoon", "series", "cartoon_series"] | str
    # Number of best shots, as in GET /films/{slug}/frames.
    frames: int | None


class Films(TypedDict):
    data: list[CatalogFilm]
    # Send it as cursor for the next page; null — no more.
    next_cursor: str | None
    total: int | None


class FilmStats(TypedDict):
    frames: int | None
    # Seconds.
    duration: float | None
    # Seconds.
    average_shot_length: float | None
    aspect: float | None
    # 0–1.
    closeup_share: float | None
    # 0–1.
    low_key_share: float | None


class Film(TypedDict):
    id: str
    # Use it in /films/{slug} and in the film filter. Can change when a title is corrected; the old slug keeps working.
    slug: str
    # English title.
    title: str | None
    original_title: str | None
    year: int | None
    directors: list[str]
    cinematographers: list[str]
    # Film page on filmstills.io.
    url: str
    # Not the same words as the kind filter: animation finds cartoon and cartoon_series, series finds series and cartoon_series.
    kind: Literal["film", "cartoon", "series", "cartoon_series"] | str
    # Number of best shots, as in GET /films/{slug}/frames.
    frames: int | None
    countries: list[str]
    imdb_id: str | None
    stats: FilmStats
    palette: list[str] | None
    poster_url: str | None


class FilmShotsActor(TypedDict):
    """Only with actor: who was found."""

    name: str
    slug: str
    url: str


class FilmShots(TypedDict):
    film: FilmOfShots
    data: list[Shot]
    # Send it as cursor for the next page; null — no more.
    next_cursor: str | None
    # Only with actor: who was found.
    actor: NotRequired[FilmShotsActor]
    # Only with actor: why some shots, or all, are missing.
    actor_note: NotRequired[str]
    # Only with actor: how many shots in all.
    total: NotRequired[int | None]


class FilmOfShots(TypedDict):
    id: str
    # Use it in /films/{slug} and in the film filter. Can change when a title is corrected; the old slug keeps working.
    slug: str
    # English title.
    title: str | None
    original_title: str | None
    year: int | None
    directors: list[str]
    cinematographers: list[str]
    # Film page on filmstills.io.
    url: str
    # Not the same words as the kind filter: animation finds cartoon and cartoon_series, series finds series and cartoon_series.
    kind: NotRequired[Literal["film", "cartoon", "series", "cartoon_series"] | str]
    # Number of best shots, as in GET /films/{slug}/frames.
    frames: NotRequired[int | None]


class SavedShotFilm(TypedDict):
    id: str | None
    slug: str | None
    title: str | None
    url: str | None


class SavedShotFolders(TypedDict):
    id: int
    name: str


class SavedShot(TypedDict):
    id: str
    saved_at: str | None
    # Only in GET /saved?folder=….
    added_to_folder_at: NotRequired[str]
    # true — taken off the site, no links.
    removed: bool
    time: float
    timecode: str
    width: int
    height: int
    aspect: float
    shot: str | None
    has_preview: bool
    url: str | None
    thumbnail_url: str | None
    preview_url: str | None
    film: SavedShotFilm
    folders: list[SavedShotFolders]


class SavedShots(TypedDict):
    data: list[SavedShot]
    # Send it as cursor for the next page; null — no more.
    next_cursor: str | None
    total: int
    # Only with folder: the folder itself.
    folder: NotRequired[Folder]


class RemovedShot(TypedDict):
    id: str
    saved: bool


class Folder(TypedDict):
    id: int
    name: str
    count: int
    url: str
    created_at: str | None
    last_added_at: str | None


class Folders(TypedDict):
    data: list[Folder]


class DeletedFolder(TypedDict):
    id: int
    deleted: bool
