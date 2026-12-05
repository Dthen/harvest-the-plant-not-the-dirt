"""Remove the absolute build path from a Skyrim 3.2 PEX header.

Caprica records the source path in the PEX header. This keeps only the script
file name so builds from different directories are reproducible.
"""

import sys
from pathlib import Path
from struct import pack, unpack_from

MAGIC = bytes.fromhex("fa57c0de03020001")


def normalize(path: Path) -> None:
    data = path.read_bytes()
    if data[:8] != MAGIC:
        raise ValueError("Not a Skyrim 3.2 PEX")
    size, = unpack_from(">H", data, 16)
    end = 18 + size
    name = data[18:end].replace(b"\\", b"/").rsplit(b"/", 1)[-1]
    if not name.endswith(b".psc") or len(name) > 0xFFFF:
        raise ValueError("Unexpected PEX source path")
    path.write_bytes(data[:16] + pack(">H", len(name)) + name + data[end:])


if __name__ == "__main__":
    normalize(Path(sys.argv[1]))
