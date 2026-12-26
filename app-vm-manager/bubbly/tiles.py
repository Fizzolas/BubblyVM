"""Load and check tile definitions.

A tile is a small JSON file that describes one app: what it is called, which
base image it runs from, and what its virtual machine is allowed to have.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path

COLORS = ("blue", "green", "cyan", "red", "magenta", "yellow")
NETWORKS = ("none", "nat")
TEXT_LIMIT = 21  # What fits on one line of a tile.
ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9-]{0,31}")

REQUIRED = {"id", "name", "description", "base-image", "command"}
OPTIONAL = {"color": "blue", "memory-mb": 192, "vcpus": 1, "network": "none"}


class TileError(Exception):
    """A tile file is missing, unreadable, or contains a bad value."""


@dataclass(frozen=True)
class Tile:
    id: str
    name: str
    description: str
    base_image: str
    command: str
    color: str
    memory_mb: int
    vcpus: int
    network: str


def _check(condition, source, message):
    if not condition:
        raise TileError(f"{source}: {message}")


def _is_int_between(value, low, high):
    return type(value) is int and low <= value <= high


def parse_tile(data, source="tile"):
    _check(isinstance(data, dict), source, "must be a JSON object")
    missing = REQUIRED - data.keys()
    unknown = data.keys() - REQUIRED - OPTIONAL.keys()
    _check(not missing, source, f"missing {', '.join(sorted(missing))}")
    _check(not unknown, source, f"unknown setting {', '.join(sorted(unknown))}")

    values = {**OPTIONAL, **data}
    for key in REQUIRED:
        _check(
            isinstance(values[key], str) and values[key].strip(),
            source,
            f"{key} must be text",
        )
    for key in ("name", "description"):
        _check(
            len(values[key]) <= TEXT_LIMIT and values[key].isprintable(),
            source,
            f"{key} must fit on a tile ({TEXT_LIMIT} characters or fewer)",
        )
    # These two become file names, so they must never contain a path.
    for key in ("id", "base-image"):
        _check(
            ID_PATTERN.fullmatch(values[key]),
            source,
            f"{key} may only use a-z, 0-9 and '-'",
        )
    _check(values["color"] in COLORS, source, f"color must be one of {COLORS}")
    _check(
        values["network"] in NETWORKS, source, f"network must be one of {NETWORKS}"
    )
    _check(
        _is_int_between(values["memory-mb"], 96, 65536),
        source,
        "memory-mb must be a whole number from 96 to 65536",
    )
    _check(
        _is_int_between(values["vcpus"], 1, 64),
        source,
        "vcpus must be a whole number from 1 to 64",
    )
    return Tile(**{key.replace("-", "_"): value for key, value in values.items()})


def load_tiles(directory):
    """Return (tiles, problems). One broken file never hides the good ones."""
    tiles, problems = {}, []
    for path in sorted(Path(directory).glob("*.json")):
        try:
            tile = parse_tile(json.loads(path.read_text("utf-8")), path.name)
            _check(tile.id == path.stem, path.name, "id must match the file name")
            tiles[tile.id] = tile
        except (OSError, ValueError, TileError) as error:
            text = str(error)
            problems.append(text if path.name in text else f"{path.name}: {text}")
    return tiles, problems
