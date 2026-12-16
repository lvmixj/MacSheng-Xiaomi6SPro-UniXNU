#!/usr/bin/env python3
"""Write a profile-verified stock root image into the macOS IPSW cache."""
import argparse
import hashlib
from pathlib import Path
import sys
import tempfile
import tomllib


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("core", type=Path)
    p.add_argument("component", choices=["OS", "SystemOS", "App"])
    p.add_argument("image", type=Path)
    p.add_argument("cache", type=Path)
    a = p.parse_args()
    core = a.core.resolve(strict=True)
    profile = core / "profiles/os/macos-27.3-26C5035r/profile.toml"
    pin = tomllib.loads(profile.read_text())["root"][a.component.lower() + "_image_sha256"]
    sys.path.insert(0, str(core / "scripts"))
    from unixnu.udif import Image
    target = a.cache / (a.component + ".raw.dmg")
    if target.exists():
        with target.open("rb") as f:
            actual = hashlib.file_digest(f, "sha256").hexdigest()
        if actual != pin:
            p.exit(1, "Existing cache hash does not match; refusing to replace it\n")
        print(f"{a.component}: existing raw stock SHA-256 verified")
        return
    source = Image(a.image)
    h = hashlib.sha256()
    count = 0
    with tempfile.TemporaryDirectory(prefix=".stock-check-", dir=a.cache) as tmp:
        candidate = Path(tmp) / "verified.dmg"
        with candidate.open("xb") as f:
            for block in source.blocks():
                h.update(block)
                count += len(block)
                f.write(block)
        if count != source.size or h.hexdigest() != pin:
            p.exit(1, f"{a.component}: raw disk byte count or profile SHA-256 mismatch\n")
        target.hardlink_to(candidate)  # Atomic publication; no replacement, including races.
    print(f"{a.component}: {count} bytes, SHA-256 {pin}")


if __name__ == "__main__":
    main()
