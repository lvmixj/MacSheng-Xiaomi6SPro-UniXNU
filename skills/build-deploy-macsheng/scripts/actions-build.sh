#!/usr/bin/env bash
# Shared GitHub Actions entry point; host files only, no device commands.
set -euo pipefail
umask 077
python3 -c 'import sys; sys.exit("Python 3.11+ must be available as python3" if sys.version_info < (3, 11) else 0)'
mode=${1:?Use preflight or release}
case "$mode" in preflight|release) ;; *) exit 2 ;; esac
DEV=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
WORK=$(cd "${MACSHENG_WORK:?Create an empty scratch directory first}" && pwd)
test "$DEV" != "$WORK"
case "$WORK/" in "$DEV/"*) echo "Scratch must be outside the checkout" >&2; exit 2 ;; esac
test -z "$(ls -A "$WORK")"
SCRIPT="$DEV/skills/build-deploy-macsheng/scripts"
if [[ "$mode" == release ]]; then
  [[ "$(uname -s)" == Darwin ]]
  for cmd in xcrun xcodebuild make git cmake ninja dtc fdtget fdtput mformat mcopy ipsw aea compression_tool rustup unifdef; do
    command -v "$cmd" >/dev/null || { echo "Missing required host tool: $cmd" >&2; exit 2; }
  done
  xcrun --sdk iphoneos --show-sdk-path >/dev/null
  xcrun --sdk macosx --show-sdk-path >/dev/null
  [[ "${UNIXNU_UNIQUE_CHIP_ID:-}" =~ ^[[:xdigit:]]{8}$ ]] || { echo 'Missing original platform seed' >&2; exit 2; }
  [[ "${MACSHENG_DATA_SEED_SHA256:-}" =~ ^[[:xdigit:]]{64}$ ]]
  [[ "${MACSHENG_CN_DONOR_SHA256:-}" =~ ^[[:xdigit:]]{64}$ ]]
  [[ "${MACSHENG_BOOT_MAX_BYTES:-}" =~ ^[1-9][0-9]+$ ]]
  test -f "${MACSHENG_DATA_SEED:?Set preserved data.dbr path}"
  test -f "${MACSHENG_CN_DONOR:?Set matching tested CN donor path}"
  python3 - <<'PY'
import hashlib, os
for label in ('MACSHENG_DATA_SEED', 'MACSHENG_CN_DONOR'):
    with open(os.environ[label], 'rb') as handle:
        valid = hashlib.file_digest(handle, 'sha256').hexdigest() == os.environ[label + '_SHA256'].lower()
    if not valid:
        raise SystemExit(label + ' does not match its recorded SHA-256')
PY
  policies=${MACSHENG_ROOT_POLICIES:?Set preserved matching root policy directory}
  for window in OS SystemOS App; do
    for file in manifest.header.bin trusted-key.bin verification.json; do
      test -f "$policies/$window/$file" || { echo "Missing root policy: $window/$file" >&2; exit 2; }
    done
  done
  for window in OS SystemOS App; do
    target="$DEV/scripts/policies/macos-27.3-26C5035r/$window"
    for file in manifest.header.bin trusted-key.bin verification.json; do
      cp "$policies/$window/$file" "$target/$file"
    done
  done
fi

git clone --quiet --no-checkout https://github.com/UniXNU/UniXNU.git "$WORK/core-ref"
git clone --quiet --no-checkout https://github.com/lvmixj/uefi-sheng.git "$WORK/uefi-ref"
stage="$WORK/stage"
out="$WORK/out"
python3 "$DEV/scripts/prepare-macos27-upstream.py" --core "$WORK/core-ref" --uefi "$WORK/uefi-ref" --stage "$stage"
run=(python3 "$SCRIPT/run-build.py")
"${run[@]}" configure --stage "$stage" --out "$out"
"${run[@]}" status --stage "$stage" --out "$out" > "$WORK/status.private.json"
python3 "$DEV/scripts/tests/test-sheng-payload-ab.py"

if [[ "$mode" == preflight ]]; then
  "${run[@]}" check --stage "$stage" --out "$out" --no-deps
  echo 'Host preflight passed. No compilation, firmware packaging or tablet action.'
  exit
fi

# Native build output can contain identifiers; retain it only on the private runner.
if ! "${run[@]}" release --stage "$stage" --out "$out" \
  --data-seed "$MACSHENG_DATA_SEED" --seed-sha256 "$MACSHENG_DATA_SEED_SHA256" \
  > "$WORK/release.private.log" 2>&1; then
  echo 'Release failed. Inspect release.private.log on the private runner; no artifact was uploaded.' >&2
  exit 1
fi
package="$out/sheng/macos-27.3-26C5035r/sheng_macos"
candidate="$WORK/boot-sheng-cn12g-26C5035r-candidate.img"
python3 "$SCRIPT/verify-release.py" "$package"
python3 "$DEV/scripts/package-sheng-cn-boot.py" "$package/boot/boot.img" "$MACSHENG_CN_DONOR" \
  "$stage/uefi/Build/shengPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd" "$candidate" \
  --donor-sha256 "$(printf %s "$MACSHENG_CN_DONOR_SHA256" | tr "A-F" "a-f")" --max-bytes "$MACSHENG_BOOT_MAX_BYTES"
python3 "$SCRIPT/verify-release.py" "$package" --candidate "$candidate" --max-bytes "$MACSHENG_BOOT_MAX_BYTES"
( cd "$WORK"; shasum -a 256 "$(basename "$candidate")" > SHA256SUMS )
printf 'Host-verified candidate and SHA256SUMS retained on the private runner in %s\n' "$WORK"
echo 'No artifact upload. No tablet boot or flash was attempted.'
