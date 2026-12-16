# Local build fallback

Prefer the [dedicated GitHub Actions workflow](github-actions.md). Use this guide to prepare a private runner, build locally when Actions is unavailable, or diagnose a failed build stage.

Target: Xiaomi Pad 6S Pro 12.4 (sheng, SM8550), China-market 12 GiB, macOS 27.3 build 26C5035r. **27 by itself is ambiguous**: the repository's package workflow currently uses 27 for an iPadOS profile. This Skill always uses the full macOS profile name and the macOS defconfig.

## 1. Prepare a host and private inputs

- Start on Ubuntu with Git and Python 3.12. Verify that child scripts calling python3 also get Python 3.11 or newer; Ubuntu 22.04's stock 3.10 is too old. Use a workspace-local environment, not a replacement system Python. Start with roughly 100 GiB free, more if keeping several builds or a full IPSW.
- For an **existing installation update**, locate its original preserved Data seed (.dbr), recorded SHA-256, original device platform seed and unchanged signed root policies. Confirm the installed root is 26C5035r. These artifacts are not produced by Git clone. Do not regenerate any of them to fix a missing input. Keep them outside Git.
- Use the official Apple IPSW named in the selected UniXNU profile and the official board firmware named in board.toml. Verify the profile's hashes before making any host result a deployment candidate. Do not fetch third-party prebuilt boot images, infer the RAM SKU from filenames, or reuse somebody else's Data/identity.
- On the CN transport path also locate the tested boot-image donor from **this tablet**, its previously recorded SHA-256, and the target boot partition's verified capacity. Do not use a donor from a different RAM tier, region, ABL, or device. Do not calculate the donor hash and call it approved without comparing a trusted record.

## 2. Pin sources and configure

Start from an empty private directory. Use Bash for the snippets; use absolute paths. Replace only the named inputs. Do not use git pull to advance the included pins.

```bash
set -euo pipefail
umask 077
ROOT="$(mktemp -d "${TMPDIR:-/tmp}/macsheng.XXXXXXXX")"
# Choose a filesystem with enough free space for toolchain, IPSW and outputs.
cd "$ROOT"
git clone https://github.com/lvmixj/MacSheng-Xiaomi6SPro-UniXNU.git MacSheng
git clone https://github.com/UniXNU/UniXNU.git UniXNU-ref
git clone https://github.com/lvmixj/uefi-sheng.git uefi-ref
DEV="$ROOT/MacSheng"
STAGE="$ROOT/stage"
OUT="$ROOT/out"
git -C "$DEV" rev-parse HEAD
# If a maintainer requested a specific Skill/build revision, check it out before proceeding.
python3.12 "$DEV/scripts/prepare-macos27-upstream.py" \
  --core "$ROOT/UniXNU-ref" --uefi "$ROOT/uefi-ref" --stage "$STAGE"
BUILD="$DEV/skills/build-deploy-macsheng/scripts/run-build.py"
python3.12 "$BUILD" configure --stage "$STAGE" --out "$OUT"
python3.12 "$BUILD" status --stage "$STAGE" --out "$OUT" > "$ROOT/status.private.json"
```

The integration lock is the source of truth for core, companion commits and UEFI. The preparation script checks pins, applies public integration patches only inside the isolated stage and writes build-inputs.json. Expected configured target: sheng / macos-27.3-26C5035r / sheng_macos_defconfig. If firmware, dependencies or patch context differ, stop and report the first discrepancy. Do not fetch an unpinned branch to make the check pass.

## 3. Select the build path

### Ubuntu: host checks and kernel

Use the staged core's [Linux toolchain instructions](https://unixnu.com/guide/requirements#linux). Review the package plan first: the installer changes system packages and installs shims in /usr/bin, so obtain approval or use a dedicated build VM. Do not run the whole build as root.

```bash
python3.12 "$STAGE/UniXNU/scripts/linux/setup-toolchain.py" --print-packages
# After approval, on a dedicated build host:
sudo python3.12 "$STAGE/UniXNU/scripts/linux/setup-toolchain.py"
python3.12 "$STAGE/UniXNU/scripts/linux/setup-toolchain.py" --check
python3.12 "$BUILD" check --stage "$STAGE" --out "$OUT"
python3.12 "$BUILD" kernel --stage "$STAGE" --out "$OUT" --jobs 8
```

When the pinned sources and IPSW cache are already populated, check can use --no-deps. Neither check nor kernel produces a flash-qualified CN image. Do not add --skip-prelink to make a deployable result; it makes a compile-only kernel.

**Public Linux boundary:** host staging, configuration and patch checks are independent of the tablet. Prior Ubuntu macOS ARM64e bring-up used an adapted toolchain and local build changes; the public integration lock alone is not that full Linux recipe. Availability of the macOS-family SDK headers, Mach-O tools, pointer-authentication-compatible XNU/IIG/Block and prelink behavior, and matching EDK II/FD inputs must be established on the host before claiming a Linux-only release. If those [toolchain](https://unixnu.com/guide/build-kernel) requirements are missing, return the exact failed command and missing input, or use the supported macOS host tooling below. Never try generic edits to turn a PAC or loader rejection into a passing test.

Stock IPSW AEA decryption can run on Ubuntu with the upstream blacktop ipsw tool. The pinned UniXNU driver itself may still require the macOS aea utility on cache miss. Use [Stock inputs on Ubuntu](stock-inputs.md) if needed. Creating a fresh APFS Data seed is outside the update flow.

### Full package using the supported macOS toolchain

Use a Mac with Xcode selected, the iPhoneOS and macOS SDKs, and the rest of the pinned core's [host requirements](https://unixnu.com/guide/requirements#host). Check the target OS/build with the same lock and staging steps. Do not substitute the repo's existing iPadOS GitHub Actions workflow for this macOS release, or place per-device inputs in public CI artifacts.

```bash
xcrun --sdk iphoneos --show-sdk-path
xcrun --sdk macosx --show-sdk-path
python3.12 "$BUILD" check --stage "$STAGE" --out "$OUT"

# DATA_SEED_FILE and DATA_SEED_SHA256 must point to the existing installation's saved input.
# Enter the original platform seed locally, with shell tracing off.
set +x
read -rsp 'Original eight-hex platform seed: ' UNIXNU_UNIQUE_CHIP_ID; printf '\n'
export UNIXNU_UNIQUE_CHIP_ID
python3.12 "$BUILD" release --stage "$STAGE" --out "$OUT" \
  --data-seed "${DATA_SEED_FILE:?}" --seed-sha256 "${DATA_SEED_SHA256:?}"
unset UNIXNU_UNIQUE_CHIP_ID
```

Use --ipsw /absolute/path/to/UniversalMac_27.3_26C5035r_Restore.ipsw with the helper if you have the official local file. The release command checks the preserved seed SHA-256 before invoking the build; keep the same Data UUID and platform seed as the current installation. Use an original matching installed root and policy inputs via the board's existing build layout. If they are missing, read [the pinned core's root-policy section](https://unixnu.com/porting/macos#build) and the board's policy importer. Do not run the first-install seed helper and do not change installed storage as a build workaround. Host output and logs are private because they can contain installation-specific metadata.

## 4. Find and check host outputs

Set WORK to the output directory reported by status.private.json:

```bash
WORK="$(python3.12 -c 'import json,sys; print(json.load(open(sys.argv[1]))["output"])' "$ROOT/status.private.json")"
ls -l "$WORK/boot/boot.img" "$WORK/payload/payload.img" \
  "$WORK/kernel/kernel.macho" "$WORK/package.manifest.json"
python3.12 "$DEV/scripts/tests/test-sheng-payload-ab.py"
```

Require a successful release verification and matching manifest hashes and sizes for all three outputs. Review the manifest/profile, prelink logs and payload for an ARM64e fileset accepted by the pinned DarwinBoot parser, unchanged installation seed/policies, and no automatic reset or data reset in the **normal** boot entry. A deliberate, separately confirmed recovery entry is not the default boot entry. A transport repack changes the boot hash: recompute and keep a separate record for the exact file delivered for testing. If the build is the intended full firmware + payload replacement, go to [deployment Gate 1](deploy.md#gate-1-host-qualification). A payload-only repack is a one-variable comparison, not a full UEFI update.

Never report a newly compiled build as known-good unless that exact image hash has passed live validation. Return the phase, exact failed command, missing input or first meaningful error, and whether the tablet was untouched.
