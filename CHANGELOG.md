# Changelog

## 0.2.2

API 1.9.0: who is in the shot.

- `frame(id, faces=True)` adds `people`: where each face is. `names=True` also adds the actor and the character. Names have a daily limit: past it `person` is empty, `named` is true and `people_note` says so.
- New argument `actor` in `search` and `film_frames`: only shots with this actor, by name or slug. Only on Pro ×10, otherwise the API answers 403 `actor_filter_not_in_plan`.

## 0.2.1

API 1.8.2. `thumbnail_url`, `preview_url` and 480 px links now open in scripts and on servers too, for at least 24 hours after the answer (in a browser, still 30 to 31 days); before, only browsers could open them. The color filter of `search` now finds every shot of that color in the catalog, not only the closest matches. No new methods or arguments.

## 0.2.0

- Security: an API key with a line break, common when it is read from a file, was shown in full in the text of `APIConnectionError`, and so could get into logs. Spaces and line breaks around the key are now removed, and a key with characters that cannot be sent is refused when the client is created, with an error that does not show the key. If your logs have the error `Illegal header value`, replace the key.
- New argument `user_agent`: a package built on this client can name itself, as in `Filmstills(user_agent="my-package/1.0")`.

## 0.1.1

API 1.8.0: a line with no clean shot now comes back too, with a placeholder instead of a shot. Its `frame` has `placeholder: true`, `shot` and `light` are `unknown`, and its id opens nothing: check it before you download the still or order a clip.

## 0.1.0

First version: every method of API 1.7.0, sync and async.
