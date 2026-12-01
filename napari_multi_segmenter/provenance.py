"""What a pre-segmentation run used, as one line of text and as a record for callbacks."""

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .models import PARAMS


@dataclass(frozen=True)
class Proposal:
    """One finished run: the model, its parameters, the `id()` of the image data it ran
    on (taken when the button was pressed) and the number of objects it found."""

    model: str
    params: Mapping[str, Any]
    source: int
    objects: int


def content_hash(path: Path) -> str:
    """First 12 hex characters of a SHA-256 over a file, or over a folder's sorted
    relative paths and file contents."""
    digest = hashlib.sha256()
    if path.is_dir():
        for file in sorted(p for p in path.rglob("*") if p.is_file()):
            digest.update(file.relative_to(path).as_posix().encode())
            digest.update(file.read_bytes())
    else:
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def _value(value: Any) -> str:
    return f"{value:g}" if isinstance(value, float) else str(value)


def describe(model: str, params: Mapping[str, Any]) -> str:
    """``"<model>:<what> key=value ..."``. <what> is the own model as
    ``<name>#<hash>``, else the variant, else ``pretrained``; the other parameters
    follow in the order of ``PARAMS[model]``."""
    own = str(params.get("own_model") or "")
    if own:
        path = Path(own)
        what = f"{path.name}#{content_hash(path)}"
    else:
        what = str(params.get("variant") or "pretrained")
    rest = [
        f"{key}={_value(params[key])}"
        for key in PARAMS.get(model, params)
        if key not in ("variant", "own_model") and key in params
    ]
    return " ".join([f"{model}:{what}", *rest])
