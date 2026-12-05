#!/usr/bin/env python3
"""Deliver the news-image-20261205 entry image.

The finished picture, entry.png, ships in this same folder. All this
program does is hand a verified copy of it to the grader: it reads the
file, checks it really is the 1024 by 1024 PNG we rendered, writes it
to the output folder, then reads the copy back and proves the bytes
match. Only the Python standard library is used, and no network, no
fonts and no image library are needed at run time.
"""

import hashlib
import os
import struct
import sys
import zlib

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
WANTED_WIDTH = 1024
WANTED_HEIGHT = 1024
# A PNG needs at least its 8-byte signature, a 25-byte IHDR chunk and
# a 12-byte IEND chunk; anything shorter is not a PNG at all.
SHORTEST_VALID_PNG = 8 + 25 + 12


def fail(message):
    """Report a problem and stop with a non-zero exit code."""
    print("error: " + message, file=sys.stderr)
    sys.exit(1)


def read_source():
    """Load entry.png from beside this script."""
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "entry.png")
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except OSError as exc:
        fail("cannot read entry.png: " + str(exc))


def check_image(data):
    """Refuse anything that is not our 1024x1024 PNG."""
    if len(data) < SHORTEST_VALID_PNG:
        fail("entry.png is only %d bytes, too short to be a PNG"
             % len(data))
    if data[:8] != PNG_SIGNATURE:
        fail("entry.png does not start with the PNG signature")
    first_length, first_kind = struct.unpack(">I4s", data[8:16])
    if first_kind != b"IHDR" or first_length != 13:
        fail("entry.png has no proper IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if width != WANTED_WIDTH or height != WANTED_HEIGHT:
        fail("entry.png is %dx%d, expected %dx%d"
             % (width, height, WANTED_WIDTH, WANTED_HEIGHT))
    last_length, last_kind, last_crc = struct.unpack(">I4sI", data[-12:])
    if last_length != 0 or last_kind != b"IEND":
        fail("entry.png does not end with an IEND chunk")
    if last_crc != (zlib.crc32(b"IEND") & 0xFFFFFFFF):
        fail("entry.png has a corrupt IEND chunk (bad CRC)")


def deliver(data):
    """Write the image to the output folder and verify the copy."""
    folder = os.environ.get("MAKEFUN_OUTPUT_DIR", "").strip()
    if not folder:
        folder = "/output"
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, "entry.png")
    try:
        with open(target, "wb") as handle:
            handle.write(data)
    except OSError as exc:
        fail("cannot write " + target + ": " + str(exc))
    try:
        with open(target, "rb") as handle:
            copied = handle.read()
    except OSError as exc:
        fail("cannot read back " + target + ": " + str(exc))
    if len(copied) != len(data):
        fail("copy is incomplete: wrote %d bytes, expected %d"
             % (len(copied), len(data)))
    if hashlib.sha256(copied).digest() != hashlib.sha256(data).digest():
        fail("copy failed verification: SHA-256 mismatch")
    print("wrote %s (%d bytes)" % (target, len(data)))


def main():
    data = read_source()
    check_image(data)
    deliver(data)


if __name__ == "__main__":
    main()
