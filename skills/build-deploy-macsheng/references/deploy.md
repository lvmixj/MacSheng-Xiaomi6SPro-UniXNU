# Deploy an update safely

## Scope

This is an update for an **already bootable** MacSheng installation on the China-market 12 GiB sheng. The installed OS/root build, Data seed, firmware family and device platform seed must match the candidate. A new device, first install, different OS build, changed partition map or another SKU needs its own reviewed installation plan. Start there with the core's [macOS profile](https://unixnu.com/porting/macos) and the board's documented partition/policy setup; do not adapt one device's partition geometry to another.

Assume the connected tablet is in use. Do not reboot it without approval. A user's request to build an image never authorizes a test boot or flash.

## Gate 1: Host qualification

1. Verify the three release artifacts against package.manifest.json with the host helper below. Confirm the source pins, profile, expected Data UUID and unchanged signed root policy correspond to the same installation. Keep the donor known-good and backed up separately. The script checks the file hashes, sizes and boot header; it does not check the contents of the installed tablet or replace downstream loader/payload checks.

```bash
VERIFY="$DEV/skills/build-deploy-macsheng/scripts/verify-release.py"
python3.12 "$VERIFY" "$WORK"
```

2. If the standard output needs the CN full-image transport, use a known-good **same-tablet** CN donor, exact FD from that standard release, and boot capacity in **decimal bytes**. Locate the FD from the board's firmware fd template; the DEBUG path for this profile is shown below. Use the same target as the build if not DEBUG. Back up and verify the donor and maintain a clear stock/recovery route before changing a boot slot.

```bash
FD="$STAGE/uefi/Build/shengPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd"
CANDIDATE="$ROOT/boot-sheng-cn12g-26C5035r-candidate.img"
python3.12 "$DEV/scripts/package-sheng-cn-boot.py" \
  "$WORK/boot/boot.img" "${CN_DONOR:?}" "$FD" "$CANDIDATE" \
  --donor-sha256 "${CN_DONOR_SHA256:?}" --max-bytes "${BOOT_MAX_BYTES:?}"
python3.12 "$VERIFY" "$WORK" --candidate "$CANDIDATE" --max-bytes "$BOOT_MAX_BYTES"
```

The CN packer verifies its donor, matches the FD to the standard build and checks the Qualcomm/Android boot wrapper. If only a payload experiment is intended, see the separate package-sheng-payload-ab.py and its host test; it intentionally keeps the donor firmware/outer boot transport, so it cannot deliver new UEFI. Keep an explicit label for which route was used.

3. Confirm the packed EFI entries, DarwinBoot-compatible Mach-O and correct ADT/board/firmware, original Data identity and signed root policies. Check the packer's readback and the candidate's own hash. No autoreset, diagnostic-only normal entry or data-reset flags in the normal boot entry. Keep the package manifest, candidate SHA-256, prior working image hash and rollback plan privately. A generic check script which prints hard-coded slot advice is **not** a deployment plan for your tablet.

## Gate 2: Read-only Fastboot inventory

If the tablet is already in Bootloader Fastboot, use read-only commands. Otherwise obtain reboot approval separately. Confirm the target serial privately, not in public logs, and set LOGICAL_SLOT only after agreement about which boot slot is intended. Never assume a or b. Never use an unscoped command that may select another connected device.

```bash
fastboot devices
FB=(fastboot -s "${FASTBOOT_SERIAL:?}")
"${FB[@]}" getvar product
"${FB[@]}" getvar is-userspace
"${FB[@]}" getvar current-slot
"${FB[@]}" getvar slot-count
"${FB[@]}" getvar unlocked
"${FB[@]}" getvar "partition-size:boot_${LOGICAL_SLOT:?}"
"${FB[@]}" getvar "slot-unbootable:$LOGICAL_SLOT"
"${FB[@]}" getvar "slot-successful:$LOGICAL_SLOT"
```

Require product sheng, actual Bootloader Fastboot (not userspace fastbootd), an already unlocked device, a known slot state and enough target capacity. Fail closed if an essential answer is missing, ambiguous, or surprising. Serial and verified hardware SKU are independent checks: product does not identify RAM tier. Read Fastboot output including stderr. This workflow never unlocks a bootloader.

## Gate 3: Temporary boot and actually check the device

After the operator approves a temporary boot of the exact recorded candidate:

```bash
"${FB[@]}" boot "$CANDIDATE"
```

Fastboot OKAY only acknowledges the command. Stop rather than flash on a timeout, black screen, frozen progress bar, kernel panic, flashback to Fastboot or absence of a verification path. Preserve the first failure evidence.

- Tablet-visible: Finder desktop appears, touch (tap, drag, release) works, and the existing files and expected user account are visible. SSH alone cannot prove the display works.
- Version: sw_vers -buildVersion reports 26C5035r and sysctl kern.boottime is new; sysctl hw.memsize is consistent with the target model. If using established SSH, verify the existing host identity and normal Wi-Fi.
- Validate the requested change and basic stability. Record untested features separately. Do not report the Apps grid, sleep or other known issues as fixed by a build alone.

## Gate 4: Persistent deployment (optional and separately authorized)

Only after Gate 3 passes for the **same SHA-256**, have the operator approve the exact serial and named boot slot, verify a rollback image/copy is available, and re-enter Bootloader Fastboot with permission. Repeat Gate 2 and recompute the candidate SHA-256. Require a reviewed boot-slot plan that preserves the fallback slot and does not unexpectedly select a different OS on reboot. If installing to an inactive slot would require activation, stop and get separate approval for that slot change; do not guess or auto-switch.

For a reviewed update where the intended current boot slot is to be overwritten, the explicit write is:

```bash
case "${LOGICAL_SLOT:?}" in a|b) ;; *) exit 1 ;; esac
"${FB[@]}" flash "boot_$LOGICAL_SLOT" "$CANDIDATE"
```

Do not flash or erase userdata, super, vbmeta, vendor_boot, bootloader partitions, any other slot, or any unrelated partition using this Skill. Never use a bulk flash script or set_active implicitly. When and only when the validated flash succeeds and the reboot is approved, run an ordinary fastboot reboot (not fastboot boot). Verify Gates 2–3 as applicable after the reboot, without falsely claiming a byte-for-byte partition readback. If something fails, preserve the evidence and use the separately reviewed recovery path; do not automatically flash a second slot.
