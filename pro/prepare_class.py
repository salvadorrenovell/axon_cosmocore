# SPDX-License-Identifier: GPL-3.0-only
"""Restore only the unmodified upstream CLASS files listed in class_sources.json."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile
from urllib.request import urlopen

BASE = Path(__file__).resolve().parent
VERSION = "3.3.4.0"
ARCHIVE = f"classy-{VERSION}.tar.gz"
SHA256 = "9696ae51ac759315cee62ba1fe223f2a6bc0c89eff8ee542c02fbb6597a37fff"


def verify(data, expected):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Unexpected SHA-256. Check the archive or local modifications.")


def restore(archive):
    manifest = json.loads((BASE / "class_sources.json").read_text("utf8"))
    root = (BASE / "engines" / "class").resolve()
    with archive.open("rb") as stream:
        verify(stream.read(), SHA256)
        stream.seek(0)
        pending = []
        with tarfile.open(fileobj=stream, mode="r:gz") as source:
            for name, digest in manifest.items():
                target = (root / name).resolve()
                if not target.is_relative_to(root):
                    raise ValueError(name)
                if target.exists():
                    verify(target.read_bytes(), digest)
                    continue
                member = source.getmember(f"classy-{VERSION}/{name}")
                if not member.isfile():
                    raise ValueError(name)
                data = source.extractfile(member).read()
                verify(data, digest)
                pending.append((target, data))
    for target, data in pending:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as output:
            output.write(data)
    print(f"CLASS: {len(manifest)} verified, {len(pending)} restored.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path, help="Local classy source archive")
    args = parser.parse_args()
    archive = args.archive or (BASE / ARCHIVE)
    if not args.archive and not archive.exists():
        with urlopen(f"https://pypi.org/pypi/classy/{VERSION}/json", timeout=30) as page:
            entry, = [item for item in json.load(page)["urls"] if item["filename"] == ARCHIVE]
        if not entry["url"].startswith("https://files.pythonhosted.org/"):
            raise ValueError("Unexpected source host")
        with urlopen(entry["url"], timeout=60) as response:
            data = response.read(8 * 1024 * 1024)
        verify(data, SHA256)
        with archive.open("xb") as output:
            output.write(data)
    restore(archive)


if __name__ == "__main__":
    main()
