#!/usr/bin/env python3
"""Check MacSheng release receipts and optional CN candidate; no device access."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct


def file_info(path):
    with path.open("rb") as f:
        return {"bytes": path.stat().st_size, "sha256": hashlib.file_digest(f, "sha256").hexdigest()}


def candidate_info(path, limit):
    if not limit or limit <= 0 or not 4096 <= path.stat().st_size <= limit:
        raise ValueError("Candidate or measured boot partition capacity is missing/invalid")
    with path.open("rb") as f:
        h = f.read(4096)
        k, _, r, _, second, _, _, page, version, _ = struct.unpack_from("<10I", h, 8)
        if h[:8] != b"ANDROID!" or page != 4096 or version != 0 or second or not k or not r:
            raise ValueError("Expected a 4 KiB page Android v0 boot container")
        offset = page + ((k + page - 1) // page) * page
        if offset + r > path.stat().st_size:
            raise ValueError("Candidate ramdisk is truncated")
        f.seek(offset)
        if f.read(8) != b"UNXNFAT1":
            raise ValueError("Expected a packed UniXNU payload")
    return file_info(path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("--candidate", type=Path)
    p.add_argument("--max-bytes", type=int)
    a = p.parse_args()
    try:
        m = json.loads((a.work / "package.manifest.json").read_text())
        if (m["device"], m["os_profile"], m["configuration"]) != (
            "sheng", "macos-27.3-26C5035r", "sheng_macos_defconfig"
        ):
            raise ValueError("Manifest refers to a different device, OS or configuration")
        for name, path in {
            "boot.img": "boot/boot.img", "payload.img": "payload/payload.img",
            "kernel.macho": "kernel/kernel.macho",
        }.items():
            info = file_info(a.work / path)
            if not info["bytes"] or m["outputs"][name] != info:
                raise ValueError(f"Release manifest mismatch: {name}")
            print(name, info["bytes"], info["sha256"])
        args = m["kernel_command_line"]
        if not isinstance(args, str) or len(args) >= 1000 or re.search(r"(?:^|\s)(autoreset|data-reset)=", args):
            raise ValueError("Unsafe or invalid recorded normal boot arguments")
        if a.candidate:
            info = candidate_info(a.candidate, a.max_bytes)
            print("Candidate (host checks only)", info["bytes"], info["sha256"])
        print("Host checks passed. No tablet boot or flash was attempted.")
    except (OSError, KeyError, ValueError, struct.error) as e:
        p.exit(1, f"MacSheng: {e}\n")


if __name__ == "__main__":
    main()
