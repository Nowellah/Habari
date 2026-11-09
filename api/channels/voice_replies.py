"""Voice replies: an officer records a short message and the child plays it from the case page.

Files live under MEDIA_ROOT/voice_reply. A reply is recorded on the case as a message
whose text is a marker, so only the case it belongs to can play it.
"""
import re
import uuid
from pathlib import Path

from django.conf import settings

MARKER = "[voice:"
MAX_BYTES = 4 * 1024 * 1024
_NAME = re.compile(r"^[0-9a-f]{32}\.(webm|ogg|mp4)$")
_TYPES = {"webm": "audio/webm", "ogg": "audio/ogg", "mp4": "audio/mp4"}


def kind_of(data: bytes):
    """The container by its first bytes, or None. The browser's claimed type is not trusted."""
    if data[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    if data[:4] == b"OggS":
        return "ogg"
    if data[4:8] == b"ftyp":
        return "mp4"
    return None


def save(data: bytes):
    """Store a recording and return its file name, or None if it is empty, too big or not audio."""
    ext = kind_of(data)
    if not ext or len(data) > MAX_BYTES or len(data) < 200:
        return None
    name = f"{uuid.uuid4().hex}.{ext}"
    path = Path(settings.MEDIA_ROOT) / "voice_reply" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return name


def marker(name: str) -> str:
    return f"{MARKER}{name}]"


def name_from(text: str):
    if text.startswith(MARKER) and text.endswith("]") and _NAME.match(text[len(MARKER):-1]):
        return text[len(MARKER):-1]
    return None


def path_for(name: str) -> Path:
    if not _NAME.match(name or ""):
        raise ValueError("not a voice reply file")
    return Path(settings.MEDIA_ROOT) / "voice_reply" / name


def content_type(name: str) -> str:
    return _TYPES[name.rsplit(".", 1)[1]]
