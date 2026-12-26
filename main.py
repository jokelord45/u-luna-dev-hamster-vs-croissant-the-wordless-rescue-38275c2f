#!/usr/bin/env python3
"""The Great Croissant Tow: emit the wordless rescue picture.

Scene (assets/rescue.png, 1024x1024, no text anywhere): a tiny hamster
leans its whole weight into a red-checked tea towel knotted around the tip
of a croissant many times its size, towing it across a flour-dusted kitchen
counter past a jam jar and a steaming mug in morning window light. The gag
is scale plus effort: heroic posture, crumb trail, prize glistening.

This program is the deterministic, offline delivery step: it validates the
picture against the gate (whole PNG, at most 1 MiB, at most 1024x1024) and
writes it to /output/entry.png with mode 0644.
"""

import binascii
import os
import struct
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PICTURE = os.path.join(ROOT, "assets", "rescue.png")
DEST = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
SIZE_CAP = 1024 * 1024
SIDE_CAP = 1024


def gate_check(blob):
    """Raise unless blob is a whole PNG inside the gate's caps."""
    if len(blob) > SIZE_CAP:
        raise SystemExit(f"picture is {len(blob)} bytes, over the 1 MiB cap")
    if blob[:8] != PNG_MAGIC or blob[12:16] != b"IHDR":
        raise SystemExit("picture is not a PNG with IHDR first")
    width, height = struct.unpack(">II", blob[16:24])
    if width > SIDE_CAP or height > SIDE_CAP:
        raise SystemExit(f"picture is {width}x{height}, over the 1024 cap")
    if blob[-8:-4] != b"IEND":
        raise SystemExit("picture is truncated: no IEND trailer")
    # Walk every chunk: verify CRCs, require image data, and refuse any
    # embedded text chunk so the picture is wordless in metadata too.
    pos, seen_idat = 8, False
    while pos + 8 <= len(blob):
        (length,) = struct.unpack(">I", blob[pos : pos + 4])
        kind = blob[pos + 4 : pos + 8]
        end = pos + 8 + length
        if end + 4 > len(blob):
            raise SystemExit(f"picture is truncated inside {kind!r} chunk")
        (stored_crc,) = struct.unpack(">I", blob[end : end + 4])
        if binascii.crc32(blob[pos + 4 : end]) & 0xFFFFFFFF != stored_crc:
            raise SystemExit(f"picture has a bad CRC in {kind!r} chunk")
        if kind in (b"tEXt", b"iTXt", b"zTXt"):
            raise SystemExit("picture carries a text chunk; it must be wordless")
        seen_idat = seen_idat or kind == b"IDAT"
        pos = end + 4
        if kind == b"IEND":
            break
    if not seen_idat or pos != len(blob):
        raise SystemExit("picture has no IDAT or trailing bytes after IEND")
    return width, height


def deliver(blob, dest):
    folder = os.path.dirname(os.path.abspath(dest))
    os.makedirs(folder, exist_ok=True)
    staging = os.path.join(folder, ".rescue.tmp")
    with open(staging, "wb") as fh:
        fh.write(blob)
        fh.flush()
        os.fsync(fh.fileno())
    os.chmod(staging, 0o644)
    os.replace(staging, dest)
    os.chmod(dest, 0o644)


def main():
    with open(PICTURE, "rb") as fh:
        blob = fh.read()
    width, height = gate_check(blob)
    deliver(blob, DEST)
    print(f"entry.png written: {len(blob)} bytes, {width}x{height}, mode 0644")
    return 0


if __name__ == "__main__":
    sys.exit(main())
