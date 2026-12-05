"""Entry point for the news-image-20261205 rebuild.

Pure standard library. The front page is rendered at build time into
entry.png next to this file; this program only checks that file and copies
it byte-for-byte to the output directory the harness asks for.
"""
import hashlib
import os
import struct
import sys
import zlib


def fail(message):
    sys.stderr.write("error: %s\n" % message)
    sys.exit(1)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    try:
        with open(source, "rb") as handle:
            data = handle.read()
    except OSError as exc:
        fail("cannot read entry.png: %s" % exc)

    if len(data) < 8 or data[:8] != b"\x89PNG\r\n\x1a\n":
        fail("entry.png is not a PNG file")

    # Walk the chunks: IHDR must say 1024x1024, IEND must close the file,
    # and every chunk's CRC must match its bytes.
    pos = 8
    saw_ihdr = False
    saw_iend = False
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        kind = data[pos + 4:pos + 8]
        end = pos + 8 + length + 4
        if end > len(data):
            fail("truncated PNG chunk %r" % kind)
        body = data[pos + 8:pos + 8 + length]
        want_crc = struct.unpack(">I", data[pos + 8 + length:end])[0]
        got_crc = zlib.crc32(kind + body) & 0xFFFFFFFF
        if got_crc != want_crc:
            fail("bad CRC in PNG chunk %r" % kind)
        if kind == b"IHDR":
            if length != 13:
                fail("bad IHDR length")
            width, height = struct.unpack(">II", body[:8])
            if (width, height) != (1024, 1024):
                fail("entry.png is %dx%d, expected 1024x1024"
                     % (width, height))
            saw_ihdr = True
        if kind == b"IEND":
            saw_iend = True
            if end != len(data):
                fail("trailing data after IEND")
            break
        pos = end
    if not saw_ihdr:
        fail("entry.png has no IHDR chunk")
    if not saw_iend:
        fail("entry.png has no IEND chunk")

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    if not out_dir:
        out_dir = "out"
    try:
        os.makedirs(out_dir, exist_ok=True)
        target = os.path.join(out_dir, "entry.png")
        with open(target, "wb") as handle:
            handle.write(data)
        with open(target, "rb") as handle:
            copied = handle.read()
    except OSError as exc:
        fail("cannot write output: %s" % exc)

    source_hash = hashlib.sha256(data).hexdigest()
    copied_hash = hashlib.sha256(copied).hexdigest()
    if copied_hash != source_hash:
        fail("output hash mismatch: %s != %s" % (copied_hash, source_hash))

    print("wrote %s (%d bytes, sha256 %s, src %s)"
          % (target, len(data), source_hash, source_hash[:12]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
