#!/usr/bin/env python3
"""Where the OTA container pad comes from, for every tool that needs it.

The miner's updaters only accept images in the vendor's container, which is
XORed with a repeating 16-byte pad (docs/OTA-FORMAT.md). The pad is not kept
in this repository. It lives in a local file, by default `ota-pad.hex` at the
top of the tree (gitignored), or wherever STAYOPEN_OTA_PAD_FILE points.

Nothing about it is secret, and it is not withheld from anyone: every update
image this project publishes carries it, and the recovery command below gets
it back from one of them with no key, in one pass. It is simply not written
out as text here.

Set it up once per clone, from any published Stay Open update image (an
-ota.bin or -www-ota.bin release asset) or any stock vendor update file:

    python tools/ota_pad.py setup <update image>

The firmware build (main/CMakeLists.txt), make_release.py and
`ota_tool.py pack` all read the same file, and all of them check it against
PAD_SHA256 below. A file that is merely well-formed is not enough: a wrong
pad builds firmware and update images that agree with each other, so every
check that compares the two passes, while no miner in the field accepts the
images and miners flashed with that firmware refuse every real update.

A relative STAYOPEN_OTA_PAD_FILE is taken from the top of the tree, the same
as the build takes it. The build reads the variable when it configures, so
after changing it run `python tools/build_board.py <board> reconfigure`.

    python tools/ota_pad.py            # show which file is used and whether it is valid
"""

import hashlib
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_VAR = "STAYOPEN_OTA_PAD_FILE"
DEFAULT_FILE = os.path.join(ROOT, "ota-pad.hex")
PAD_SIZE = 16

# SHA-256 of the pad written as 32 lowercase hex digits. The hex text rather
# than the raw bytes, because CMake can only hash a string and the build has
# to reach the same answer. Publishing it reveals nothing: the input is a
# 128-bit value. main/CMakeLists.txt carries the same digest.
PAD_SHA256 = "bffe7b546cbf83af57db7be1c28381f490218c7dd0e607acfce8030d1d624ecc"


class PadError(Exception):
    pass


def pad_path():
    path = os.environ.get(ENV_VAR) or DEFAULT_FILE
    return path if os.path.isabs(path) else os.path.join(ROOT, path)


def parse(text, check_digest=True):
    """Hex digits only; spaces, colons, newlines and # comments are ignored.

    check_digest=False is for ota_tool.py pack --other-pad, which packs for
    another project's updater on purpose; everything else keeps the pin."""
    digits = []
    for line in text.splitlines():
        line = line.split("#", 1)[0]
        digits.append("".join(c for c in line if c not in " \t:,"))
    hexstr = "".join(digits)
    try:
        pad = bytes.fromhex(hexstr)
    except ValueError:
        raise PadError("not hex")
    if len(pad) != PAD_SIZE:
        raise PadError("holds %d bytes, not %d" % (len(pad), PAD_SIZE))
    if check_digest and hashlib.sha256(pad.hex().encode()).hexdigest() != PAD_SHA256:
        raise PadError("holds 16 bytes, but not the pad the miners use "
                       "(its SHA-256 does not match PAD_SHA256)")
    return pad


def how_to_set_up():
    return ("Create it once from any published update image, e.g. a release's\n"
            "  stay-open-<board>-<version>-www-ota.bin:\n"
            "    python tools/ota_pad.py setup <update image>\n"
            "or point %s at an existing pad file. See docs/OTA-FORMAT.md."
            % ENV_VAR)


def load_pad():
    path = pad_path()
    if not os.path.isfile(path):
        raise PadError("no OTA pad file at %s\n%s" % (path, how_to_set_up()))
    with open(path, encoding="utf-8") as fh:
        try:
            return parse(fh.read())
        except PadError as exc:
            raise PadError("%s %s.\n%s" % (path, exc, how_to_set_up()))


def setup(image):
    """Recover the pad from an image with ota_tool and write the pad file."""
    tool = os.path.join(ROOT, "tools", "ota_tool.py")
    out = subprocess.run([sys.executable, tool, "recover", image],
                         capture_output=True, text=True)
    lines = out.stdout.strip().splitlines()
    if out.returncode != 0 or not lines:
        sys.exit("recovery failed:\n" + (out.stderr or out.stdout).strip())
    # ota_tool prints the pad first; anything after it is a caveat, and a
    # caveat means part of the pad is unproven. Refuse rather than write it.
    if len(lines) > 1:
        sys.exit("recovery was not conclusive for %s:\n  %s\n"
                 "Try another image; a -www-ota.bin settles every byte."
                 % (image, "\n  ".join(lines)))
    pad = parse(lines[0])
    path = pad_path()
    if os.path.isfile(path):
        try:
            existing = load_pad()
        except PadError:
            existing = None
        if existing == pad:
            print("%s already holds this pad." % path)
            return
        sys.exit("%s exists and differs; remove it first if you mean to "
                 "replace it." % path)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# OTA container pad, recovered from %s.\n"
                 "# Local only: see tools/ota_pad.py.\n%s\n"
                 % (os.path.basename(image), pad.hex(" ")))
    print("wrote %s" % path)


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "setup":
        setup(sys.argv[2])
        return
    if len(sys.argv) != 1:
        sys.exit(__doc__)
    try:
        load_pad()
    except PadError as exc:
        sys.exit(str(exc))
    print("OTA pad: %s (valid)" % pad_path())


if __name__ == "__main__":
    main()
