"""Generates src/filmstills/types.py from openapi.json and _async.py from _sync.py.

python scripts/generate.py            rewrite the generated files
python scripts/generate.py --check    fail when they are out of date
python scripts/generate.py --fetch    download the live API description first
"""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "openapi.json"
SPEC_URL = "https://filmstills.io/docs/api/openapi.json"
PACKAGE = ROOT / "src" / "filmstills"

# Names for the values of search filters: query parameter of GET /search -> type alias.
FILTERS = {
    "shot": "ShotSize",
    "light": "Light",
    "faces": "Faces",
    "aspect": "Aspect",
    "kind": "Kind",
    "decade": "Decade",
}


def literal(values: list[Any]) -> str:
    return "Literal[" + ", ".join(json.dumps(v) for v in values) + "]"


class Types:
    def __init__(self, spec: dict[str, Any]) -> None:
        self.spec = spec
        self.out: list[str] = []

    def expr(self, schema: dict[str, Any], name: str) -> str:
        """Python type of a schema; a nested object becomes its own TypedDict called `name`."""
        if "$ref" in schema:
            return str(schema["$ref"]).rsplit("/", 1)[-1]
        if "anyOf" in schema:
            return " | ".join(self.expr(s, name) for s in schema["anyOf"])
        kinds = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        return " | ".join(self.one(kind, schema, name) for kind in kinds)

    def one(self, kind: str, schema: dict[str, Any], name: str) -> str:
        if kind == "null":
            return "None"
        if kind == "string":
            # The API may add values at any time, so an enum in an answer stays open.
            return (
                literal([v for v in schema["enum"] if v is not None]) + " | str"
                if "enum" in schema
                else "str"
            )
        if kind == "array":
            item = self.expr(schema["items"], name)
            return f"list[{item}]"
        if kind == "object":
            if "properties" not in schema:
                return "dict[str, Any]"
            self.object(name, schema)
            return name
        return {"integer": "int", "number": "float", "boolean": "bool"}[kind]

    def object(self, name: str, schema: dict[str, Any]) -> None:
        required = set(schema.get("required", []))
        lines = [f"class {name}(TypedDict):"]
        if schema.get("description"):
            lines += [f'    """{schema["description"]}"""', ""]
        for prop, value in schema["properties"].items():
            kind = self.expr(value, name + "".join(p.title() for p in prop.split("_")))
            if value.get("description"):
                lines += [f"    # {value['description']}"]
            lines.append(f"    {prop}: {kind if prop in required else f'NotRequired[{kind}]'}")
        self.out.append("\n".join(lines))

    def render(self) -> str:
        search = {p["name"]: p for p in self.spec["paths"]["/search"]["get"]["parameters"]}
        clip = self.spec["paths"]["/frames/{id}/clips"]["post"]["requestBody"]["content"]["application/json"]
        sort = {p["name"]: p for p in self.spec["paths"]["/films"]["get"]["parameters"]}["sort"]
        aliases = [f"{alias} = {literal(search[p]['schema']['enum'])}" for p, alias in FILTERS.items()]
        aliases.append(f"ClipFormat = {literal(clip['schema']['properties']['format']['enum'])}")
        aliases.append(f"FilmSort = {literal(sort['schema']['enum'])}")
        for name, schema in self.spec["components"]["schemas"].items():
            if name != "Error":
                self.object(name, schema)
        names = "Any, Literal" if any("Any" in text for text in self.out) else "Literal"
        head = (
            '"""Types of the filmstills API. Generated from openapi.json by scripts/generate.py — do not edit."""\n\n'
            "# ruff: noqa: E501\n"
            f"from __future__ import annotations\n\nfrom typing import {names}\n\n"
            "from typing_extensions import NotRequired, TypedDict\n\n"
            f'API_VERSION = "{self.spec["info"]["version"]}"\n\n'
        )
        return head + "\n".join(aliases) + "\n\n\n" + "\n\n\n".join(self.out) + "\n"


def async_client(source: str) -> str:
    """The async client is the sync one with `await` where it waits."""
    for pattern, replacement in [
        (r'\A""".*?"""', '"""Async client. Generated from _sync.py by scripts/generate.py — do not edit."""'),
        (r"\bFilmstills\b", "AsyncFilmstills"),
        (r"\bhttpx\.Client\b", "httpx.AsyncClient"),
        (r"\bBaseTransport\b", "AsyncBaseTransport"),
        (r"^(    )def (?!__init__\b)", r"\1async def "),
        (r"\b__enter__\b", "__aenter__"),
        (r"\b__exit__\b", "__aexit__"),
        (r"\bself\._http\.close\(", "self._http.aclose("),
        (r"\bwith self\._http\.stream\(", "async with self._http.stream("),
        (r"\bfor chunk in response\.iter_bytes\(", "async for chunk in response.aiter_bytes("),
        (r"\bresponse\.read\(", "response.aread("),
        (r"\bIterator\b", "AsyncIterator"),
        (r"\bCallable\[\.\.\., Page\]", "Callable[..., Awaitable[Page]]"),
        (r"import Callable, AsyncIterator, Mapping", "import AsyncIterator, Awaitable, Callable, Mapping"),
        (r"\btime\.sleep\(", "asyncio.sleep("),
        (r"^import os$", "import asyncio\nimport os"),
        (
            r"(?<![\w.])(self\._call\(|self\._send\(|self\._http\.(?:request|aclose)\(|self\.(?:clip|order_clip|"
            r"wait_for_clip|close)\(|asyncio\.sleep\(|response\.aread\(|method\(\*)",
            r"await \1",
        ),
    ]:
        source = re.sub(
            pattern, replacement, source, flags=re.M | re.S if pattern.startswith(r"\A") else re.M
        )
    return source


def main() -> int:
    if "--fetch" in sys.argv:
        request = urllib.request.Request(SPEC_URL, headers={"User-Agent": "filmstills-codegen"})
        with urllib.request.urlopen(request, timeout=30) as response:
            spec = json.load(response)
        SPEC.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    files = {
        PACKAGE / "types.py": Types(json.loads(SPEC.read_text(encoding="utf-8"))).render(),
        PACKAGE / "_async.py": async_client((PACKAGE / "_sync.py").read_text(encoding="utf-8")),
    }
    stale = [
        path for path, text in files.items() if not path.exists() or path.read_text(encoding="utf-8") != text
    ]
    if "--check" in sys.argv:
        for path in stale:
            print(f"{path.relative_to(ROOT)} is out of date: run python scripts/generate.py")
        return 1 if stale else 0
    for path in stale:
        path.write_text(files[path], encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
