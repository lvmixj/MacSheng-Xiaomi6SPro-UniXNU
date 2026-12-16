#!/usr/bin/env python3
"""Run the pinned MacSheng recipe on the host. Never runs fastboot."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys

DEVICE = Path(__file__).resolve().parents[3]
PROFILE = "macos-27.3-26C5035r"


def rev(path):
    return subprocess.check_output(["git", "-C", path, "rev-parse", "HEAD"], text=True).strip()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase", choices=("configure", "status", "check", "kernel", "release"))
    p.add_argument("--stage", type=Path, required=True, help="Directory from prepare-macos27-upstream.py")
    p.add_argument("--out", type=Path, required=True, help="Dedicated output directory outside the source trees")
    p.add_argument("--jobs", type=int, default=8)
    p.add_argument("--ipsw", type=Path, help="Optional original local IPSW file; default is the profile URL")
    p.add_argument("--data-seed", type=Path)
    p.add_argument("--seed-sha256")
    p.add_argument("--no-deps", action="store_true", help="Only for a populated pinned release cache")
    p.add_argument("--print-plan", action="store_true", help="Print argv without building; never prints the platform seed")
    a = p.parse_args()
    try:
        stage, out = a.stage.resolve(), a.out.resolve()
        core, uefi = stage / "UniXNU", stage / "uefi"
        lock = json.loads((DEVICE / "integration/macos27/lock.json").read_text())
        recipe = json.loads((stage / "build-inputs.json").read_text())
        if a.jobs < 1 or any(x == out or x in out.parents for x in (DEVICE, stage)):
            raise ValueError("Set positive jobs and an output directory outside the device and staging trees")
        if a.no_deps and a.phase not in ("check", "release"):
            raise ValueError("--no-deps is only for check or release")
        if a.phase != "release" and (a.data_seed or a.seed_sha256):
            raise ValueError("Only release takes a Data seed")
        for key, path in (("core", core), ("uefi", uefi)):
            if lock[key] != recipe[key] or rev(path) != lock[key]:
                raise ValueError(f"{key} revision disagrees with the integration lock")
        if Path(recipe["unixnu"]).resolve() != core / "unixnu" or recipe["rustflags"] != lock["rustflags"]:
            raise ValueError("Unrecognized core entry point or Rust flags")
        options = ["--device", str(DEVICE), "--os", PROFILE, "--uefi", str(uefi)]
        for name, commit in {**lock["companions"], "Ath12kWifi": lock["ath12k"]}.items():
            module = stage / name
            if rev(module) != commit:
                raise ValueError(f"{name} does not match the integration lock")
            options += ["--local-module", f"driver:{name}={module}"]
        if options != recipe["options"] or Path(recipe["ath12k"]).resolve() != stage / "Ath12kWifi":
            raise ValueError("Use the stage generated from this checkout, without editing its recipe")
        commands = {"configure": ["defconfig", "sheng_macos_defconfig"], "status": ["status", "--json"],
                    "check": ["release", "--check"], "kernel": ["build", "kernel"], "release": ["release"]}
        argv = [sys.executable, str(core / "unixnu"), *commands[a.phase], *options, "--out", str(out),
                "--jobs", str(a.jobs)]
        env = dict(os.environ, ATH12K_WIFI_DIR=str(stage / "Ath12kWifi"), RUSTFLAGS=lock["rustflags"])
        if a.ipsw:
            ipsw = a.ipsw.resolve(strict=True)
            if not ipsw.is_file():
                raise ValueError("--ipsw requires a local file")
            argv += ["--ipsw", str(ipsw)]
        if a.no_deps:
            argv += ["--no-deps"]
        if a.phase == "release":
            if not a.data_seed or not re.fullmatch(r"[0-9a-fA-F]{64}", a.seed_sha256 or ""):
                raise ValueError("release requires --data-seed and its previously recorded --seed-sha256")
            seed = a.data_seed.resolve(strict=True)
            with seed.open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != a.seed_sha256.lower():
                    raise ValueError("The preserved installation Data seed has the wrong SHA-256")
            if not re.fullmatch(r"[0-9a-fA-F]{8}", env.get("UNIXNU_UNIQUE_CHIP_ID", "")):
                raise ValueError("Supply the installation's eight-hex platform seed privately")
            argv += ["--data-ramdisk", str(seed)]
        if a.print_plan:
            print(shlex.join(argv))
            return 0
        return subprocess.call(argv, cwd=core, env=env)
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as e:
        p.exit(1, f"MacSheng: {e}\n")


if __name__ == "__main__":
    raise SystemExit(main())
