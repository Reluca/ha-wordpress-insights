"""Liest PHP-serialisierte Werte. Erzeugt nur Zahlen, Texte und dicts, nie Objekte."""

from __future__ import annotations

from typing import Any

_MAX_DEPTH = 40


def loads(raw: str | bytes | None) -> Any:
    """Wert einlesen; ``None`` bei fehlenden oder unlesbaren Daten."""
    if raw is None:
        return None
    data = raw.encode() if isinstance(raw, str) else raw
    try:
        value, _ = _read(data, 0, 0)
    except (ValueError, IndexError, TypeError, OverflowError):
        return None
    return value


def _until(data: bytes, pos: int, mark: bytes) -> tuple[bytes, int]:
    end = data.index(mark, pos)
    return data[pos:end], end + len(mark)


def _text(data: bytes, pos: int) -> tuple[str, int]:
    """``<Länge>:"<Bytes>"`` ab ``pos``; die Länge zählt Bytes."""
    length_raw, pos = _until(data, pos, b':"')
    length = int(length_raw)
    if length < 0 or pos + length >= len(data) or data[pos + length : pos + length + 1] != b'"':
        raise ValueError("bad string")
    return data[pos : pos + length].decode("utf-8", "replace"), pos + length + 1


def _members(data: bytes, pos: int, depth: int) -> tuple[dict, int]:
    count_raw, pos = _until(data, pos, b":{")
    result: dict = {}
    for _ in range(int(count_raw)):
        key, pos = _read(data, pos, depth + 1)
        value, pos = _read(data, pos, depth + 1)
        result[key] = value
    if data[pos : pos + 1] != b"}":
        raise ValueError("bad array")
    return result, pos + 1


def _read(data: bytes, pos: int, depth: int) -> tuple[Any, int]:
    if depth > _MAX_DEPTH:
        raise ValueError("too deep")
    kind = data[pos : pos + 1]
    pos += 2
    if kind == b"N":
        return None, pos
    if kind in (b"b", b"i", b"d", b"r", b"R"):
        raw, pos = _until(data, pos, b";")
        if kind == b"b":
            return raw == b"1", pos
        if kind == b"i":
            return int(raw), pos
        if kind == b"d":
            return float(raw), pos
        return None, pos  # Verweise werden nicht aufgelöst
    if kind in (b"s", b"E"):
        value, pos = _text(data, pos)
        return value, pos + 1
    if kind == b"a":
        return _members(data, pos, depth)
    if kind == b"O":
        _, pos = _text(data, pos)
        return _members(data, pos + 1, depth)
    raise ValueError("unsupported type")
