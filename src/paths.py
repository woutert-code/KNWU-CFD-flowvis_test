"""Technische leesblokkade voor verboden paden (zie AGENTS.md)."""
from pathlib import Path

FORBIDDEN_FILENAMES = {".env"}
FORBIDDEN_DIR_PATHS = ("data/private", "logs/runtime", "logs/test")


class PathBlockedError(PermissionError):
    """Toegang tot een verboden pad."""


def check_path(path):
    """Controleer een pad vóór het lezen; geef het geresolvede pad terug.

    Blokkeert .env-bestanden en de mappen data/private, logs/runtime en
    logs/test, waar ongeacht de locatie in het pad.
    """
    resolved = Path(path).resolve()
    parts = [part.lower() for part in resolved.parts]
    for name in FORBIDDEN_FILENAMES:
        if name in parts:
            raise PathBlockedError(f"Lezen geblokkeerd: {resolved} (verboden bestandsnaam {name})")
    for i, part in enumerate(parts[:-1]):
        pair = f"{part}/{parts[i + 1]}"
        if pair in FORBIDDEN_DIR_PATHS:
            raise PathBlockedError(f"Lezen geblokkeerd: {resolved} (verboden map {pair})")
    return resolved
