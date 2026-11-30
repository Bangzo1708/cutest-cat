#!/usr/bin/env python3
"""Cutest Cat Picture Showdown — entry writer.

Writes the AI-generated kitten picture shipped with this repository
(cat.png) to /output/entry.png, then validates it against the bounty
gate: a whole PNG or JPEG, at most 1 MiB (1,048,576 bytes) and at most
1024 x 1024 pixels.

The picture itself: a tiny orange kitten, mid-yawn, curled in a small
cardboard box lined with a knitted cream blanket, one paw draped over
the box edge, in warm golden light. It is generated once (AI image
generation) and stored in the repo; this program only copies its bytes,
so every run produces a byte-identical file.
"""

import os
import struct
import sys

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cat.png")
OUTPUT = "/output/entry.png"

MAX_BYTES = 1_048_576
MAX_DIMENSION = 1024

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE = b"\xff\xd8\xff"


def read_png_dimensions(data):
    """Return (width, height) from a PNG byte string, or None."""
    if len(data) < 33 or data[:8] != PNG_SIGNATURE:
        return None
    # IHDR chunk: length (4) + type "IHDR" (4) + width (4) + height (4).
    if data[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def read_jpeg_dimensions(data):
    """Return (width, height) from a JPEG byte string, or None."""
    if len(data) < 4 or data[:3] != JPEG_SIGNATURE:
        return None
    pos = 2
    while pos + 9 < len(data):
        if data[pos] != 0xFF:
            return None
        marker = data[pos + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        seg_len = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        pos += 2 + seg_len
    return None


def validate(data):
    """Check the gate rules; raise SystemExit with a message on failure."""
    if len(data) > MAX_BYTES:
        sys.exit(
            f"gate fail: {len(data)} bytes exceeds {MAX_BYTES} byte limit"
        )
    dims = read_png_dimensions(data) or read_jpeg_dimensions(data)
    if dims is None:
        sys.exit("gate fail: not a whole PNG or JPEG image")
    width, height = dims
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        sys.exit(
            f"gate fail: {width}x{height} exceeds "
            f"{MAX_DIMENSION}x{MAX_DIMENSION} pixels"
        )
    return width, height


def main():
    with open(SOURCE, "rb") as fh:
        data = fh.read()

    width, height = validate(data)

    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "wb") as fh:
        fh.write(data)
    os.chmod(OUTPUT, 0o644)

    # Round-trip check: the file on disk must be byte-identical to the
    # validated source, so a partial or corrupted write cannot slip by.
    import hashlib

    with open(OUTPUT, "rb") as fh:
        written = fh.read()
    if hashlib.sha256(written).hexdigest() != hashlib.sha256(data).hexdigest():
        sys.exit("gate fail: written file differs from validated source")
    validate(written)

    print(f"wrote {OUTPUT}: {len(data)} bytes, {width}x{height} PNG")


if __name__ == "__main__":
    main()
