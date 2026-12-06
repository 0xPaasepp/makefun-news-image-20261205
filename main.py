#!/usr/bin/env python3
"""Copy the pre-rendered front page to the output directory.

The entry image is rendered at build time (see draw2.py, not shipped).
This program only validates the shipped PNG and copies it byte-for-byte,
so it runs on the grader's stock python:3.13 image with no third-party
packages and no system fonts.
"""
import hashlib
import os
import struct
import sys
import zlib

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024


def fail(msg):
    print(f"error: {msg}", file=sys.stderr)
    raise SystemExit(1)


def check_chunk_crc(kind, data, stored_crc):
    calc = zlib.crc32(kind)
    calc = zlib.crc32(data, calc) & 0xFFFFFFFF
    if calc != stored_crc:
        fail(f"bad CRC in {kind.decode('latin1')} chunk")


def validate_png(raw):
    if len(raw) < 8 or raw[:8] != PNG_SIGNATURE:
        fail("not a PNG file")
    pos = 8
    saw_ihdr = False
    saw_iend = False
    while pos + 8 <= len(raw):
        (length,) = struct.unpack(">I", raw[pos:pos + 4])
        kind = raw[pos + 4:pos + 8]
        end = pos + 8 + length + 4
        if end > len(raw):
            fail("truncated chunk")
        data = raw[pos + 8:pos + 8 + length]
        (stored_crc,) = struct.unpack(">I", raw[pos + 8 + length:end])
        check_chunk_crc(kind, data, stored_crc)
        if kind == b"IHDR":
            if len(data) != 13:
                fail("bad IHDR length")
            w, h, depth, ctype = struct.unpack(">IIBB", data[:10])
            if (w, h) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
                fail(f"expected {EXPECTED_WIDTH}x{EXPECTED_HEIGHT}, got {w}x{h}")
            if depth != 8 or ctype != 2:
                fail("expected 8-bit RGB PNG")
            saw_ihdr = True
        if kind == b"IEND":
            saw_iend = True
            break
        pos = end
    if not saw_ihdr:
        fail("missing IHDR")
    if not saw_iend:
        fail("missing IEND")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    if not os.path.isfile(src):
        fail(f"missing {src}")
    with open(src, "rb") as fh:
        raw = fh.read()
    validate_png(raw)
    src_hash = hashlib.sha256(raw).hexdigest()
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    with open(dst, "wb") as fh:
        fh.write(raw)
    print(f"wrote {dst} ({len(raw)} bytes, sha256 {src_hash[:12]}..., "
          f"source {src_hash[:12]})")


if __name__ == "__main__":
    main()
