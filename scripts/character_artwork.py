"""Decode and verify the production artwork inventory."""
from hashlib import sha256

from PIL import Image

CANDIDATE = "quality-reviewed-candidate"
ART_MIMES = {".png": "image/png", ".webp": "image/webp"}
FORMATS = {".png": "PNG", ".webp": "WEBP"}


def validate_image(path, row, seen, require):
    suffix = path.suffix
    require(suffix in FORMATS, f"{row['id']}: unsupported image type")
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    require(digest not in seen, f"{row['id']}: duplicate production image")
    seen.add(digest)
    try:
        with Image.open(path) as image:
            size, kind = image.size, image.format
            image.load()
    except (OSError, ValueError) as exc:
        raise ValueError(f"{row['id']}: image failed to decode") from exc
    require(kind == FORMATS[suffix] and min(size) > 0, f"{row['id']}: invalid image dimensions or format")
    if row["approval"] == CANDIDATE:
        require(suffix == ".webp" and 384 <= min(size) <= max(size) <= 2048
                and row["width"] == size[0] and row["height"] == size[1]
                and row["format"] == kind and row["bytes"] == len(raw) and row["sha256"] == digest,
                f"{row['id']}: candidate image metadata mismatch")
