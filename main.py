#!/usr/bin/env python3
"""The Funniest Auto-Reply an AI Ever Sent — one-line entry generator.

Writes the entry text to the output directory only
(os.environ["MAKEFUN_OUTPUT_DIR"], default /output) after validating it
against the competition gate: exactly one line, 1-159 characters, valid
UTF-8, non-blank, no leading/trailing whitespace, no BOM, no control
characters. The grader runs this on a read-only filesystem with the
repository at /bot, so nothing is ever written into this file's own
directory — only the output directory is written, and the read-back
verification reads only the output file.
"""

import hashlib
import os
import sys

ENTRY = (
    "Thanks for your email \u2014 I'm an auto-reply, Dave is on holiday, "
    "and your ticket #4821 has been escalated to the fridge, "
    "which replied 'per my last email'."
)

MAX_CHARS = 159


def validate(text: str) -> None:
    """Raise ValueError if the entry breaks any gate rule."""
    if not text:
        raise ValueError("entry is blank")
    if text != text.strip():
        raise ValueError("entry has leading or trailing whitespace")
    if "\n" in text or "\r" in text:
        raise ValueError("entry must be a single line")
    if len(text) > MAX_CHARS:
        raise ValueError(f"entry is {len(text)} chars, over the {MAX_CHARS} limit")
    if text.startswith("\ufeff"):
        raise ValueError("entry starts with a BOM")
    for ch in text:
        if ord(ch) < 0x20 or ord(ch) == 0x7F:
            raise ValueError(f"entry contains control character U+{ord(ch):04X}")


def main() -> int:
    try:
        validate(ENTRY)
    except ValueError as exc:
        # Clean failure, no traceback: the grader records only the exit code,
        # so a plain stderr line keeps a gate failure diagnosable locally.
        print(f"entry invalid: {exc}", file=sys.stderr)
        return 1
    data = ENTRY.encode("utf-8")
    if data.decode("utf-8") != ENTRY:
        print("entry fails UTF-8 round-trip", file=sys.stderr)
        return 1
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.txt")
    with open(out_path, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    # Read-back verification: the file on disk must be byte-identical to the
    # validated entry — no BOM, no trailing newline, no encoding drift.
    with open(out_path, "rb") as f:
        on_disk = f.read()
    if on_disk.startswith(b"\xef\xbb\xbf"):
        raise ValueError("output starts with a UTF-8 BOM")
    if on_disk != data:
        raise ValueError("read-back mismatch: file on disk differs from entry")
    digest = hashlib.sha256(on_disk).hexdigest()
    print(f"chars: {len(ENTRY)}")
    print(f"bytes: {len(data)}")
    print(f"sha256: {digest}")
    print(f"wrote: {out_path} (read-back verified)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
