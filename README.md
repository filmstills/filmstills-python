# filmstills for Python

Official Python client for the [filmstills](https://filmstills.io/?utm_source=pypi) API: search reference shots from real films by description, by image or by a line of dialogue, and get stills and short clips.

```bash
pip install filmstills
```

Python 3.10 or newer. Create an API key at [filmstills.io/account/api](https://filmstills.io/account/api); the free plan includes the API.

## Quick start

```python
from filmstills import Filmstills

client = Filmstills()  # reads FILMSTILLS_API_KEY, or pass api_key="fs_…"

results = client.search("neon rain at night", shot="wide", light="low_key", limit=10)
for shot in results["data"]:
    print(shot["film"]["title"], shot["timecode"], shot["url"])

# Save the first one, 1280 px wide
link = client.image(results["data"][0]["id"], width=1280)
client.download(link["url"], "shot.webp")
```

Describe in English what one frame shows: people, objects, place, light, framing.

## More

```python
# By image: a file or a public link
client.search_by_image("reference.jpg", limit=20)
client.search_by_image(url="https://example.com/reference.jpg")

# By a line of dialogue, with a clip of the whole line
line = client.lines("you're gonna need a bigger boat")["data"][0]
if line["frame"].get("placeholder"):  # no clean shot at that line: nothing to download or cut
    print("No shot at", line["timecode"])
else:
    clip = client.order_clip(line["frame"]["id"], time=line["time"], end=line["end"])
    clip = client.wait_for_clip(clip["id"])
    client.download(clip["url"], "line.mp4")

# More like this shot
client.similar("1RNJ47E65GH2BH8VGS9ZM5H3BV")

# Films
client.film("blade-runner-2049-2017")["palette"]
client.film_frames("blade-runner-2049-2017")

# Who is in the shot: a box for each face, the actor and the character
for face in client.frame("1RNJ47E65GH2BH8VGS9ZM5H3BV", names=True).get("people") or []:
    print(face["box"], (face.get("person") or {}).get("name"), face.get("character"))

# Only shots with an actor (Pro ×10)
client.search("close-up, neon light", actor="ryan-gosling")
client.film_frames("blade-runner-2049-2017", actor="ryan-gosling")

# Every page, one by one (each page is one call of your plan)
for shot in client.paginate(client.search, "empty diner", max_items=100):
    print(shot["url"])

# Your saved shots
folder = client.create_folder("Neon nights")
client.save("1RNJ47E65GH2BH8VGS9ZM5H3BV", folders=[folder["id"]])
```

Answers are plain dicts, typed in `filmstills.types`, with the fields of the [API reference](https://filmstills.io/docs/api).

## Async

```python
from filmstills import AsyncFilmstills

async with AsyncFilmstills() as client:
    results = await client.search("neon rain at night")
```

The methods are the same; `paginate` is used with `async for`.

## Errors

```python
import filmstills

try:
    client.search("neon rain at night")
except filmstills.QuotaExceededError as error:
    print("Used up until", error.details["resets_at"])
except filmstills.APIError as error:
    print(error.status, error.code, error.message)
```

| Error | When |
|---|---|
| `InvalidRequestError` | 400, 409, 422: something in the request is wrong |
| `AuthenticationError` | 401: no key, or a wrong one |
| `PermissionDeniedError` | 403 |
| `NotFoundError` | 404, 410: no such shot, film, clip or folder |
| `RateLimitError` | 429: too many requests |
| `QuotaExceededError` | 429: your plan is used up for now (a kind of `RateLimitError`) |
| `ServerError` | 5xx |
| `APIConnectionError` | no answer |
| `ClipError` | a clip failed or was not ready in time |

All of them are `FilmstillsError`. When the API is busy or the connection breaks, the client tries again, twice by default: `Filmstills(max_retries=0)` turns this off.

## Building a package on it

Name your package in `user_agent`, so that its requests can be told apart:

```python
client = Filmstills(user_agent="my-package/1.0")  # User-Agent: my-package/1.0 filmstills-py/…
```

Leave the word "python" out of the name: the site may refuse such requests.

## Limits

Calls, searches, downloads and clips count against [your plan](https://filmstills.io/pricing). The API takes up to 60 requests a minute and up to 3 searches at a time.

## Other ways in

- [filmstills for JavaScript and TypeScript](https://github.com/filmstills/filmstills-js)
- [MCP server](https://filmstills.io/api) for Claude, ChatGPT, Cursor and other assistants

## License

MIT, for this client. Film stills belong to their rights holders; see the [terms](https://filmstills.io/terms).
