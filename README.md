# UniXNU sheng

[简体中文](README.zh-CN.md)

This fork develops changes specifically for running macOS on the Xiaomi Pad
6S Pro 12.4 (`sheng`). The primary test target is macOS 27.3 (`26C5035r`)
on the China-market 12 GiB model.

The tablet uses Qualcomm SM8550. The device profile selects
[UniXNU-sm8550-common](https://github.com/UniXNU/UniXNU-sm8550-common). One
branch builds every OS profile; `--os 17|26|27` picks the target (the 27
profile is the one under active maintenance).

The comparison below uses
[`UniXNU/UniXNU-sheng`](https://github.com/UniXNU/UniXNU-sheng) at `639d6a0`
as its upstream baseline.

## Fixed problems on macOS 27.3

Scope: China-market 12 GiB `sheng`, macOS 27.3 (`26C5035r`).

| Symptom | Fix | Result |
| --- | --- | --- |
| Safari, Clash Verge and Chess quit at launch | Supplied a legacy GPU compatibility response only to the CGL renderer. | All three passed startup; CGL enumeration and a Metal blit passed. |
| Photos quit at launch even after the CGL fix | The Photos/Tungsten display view falls back to SDR for the unsupported extended-range format. | Photos opens without the extended-range format crash. |
| Preview briefly showed a blurred screenshot, then went black | Preview uses Core Image's built-in alpha clamp instead of the failing legacy shader path. | Screenshots display normally. PNG, transparent PNG and JPEG open correctly. |
| AirDrop could not discover the tablet | Corrected Wi-Fi P2P request routing and AWDL activation. | iPhone discovery and file transfer to the tablet work. |
| Weather quit when loading its animated background | Weather's background layer falls back to a supported SDR pixel format. | Weather opens and displays normally without crashing. |
| App Store / Apple ID | FairPlay / VMM-hide process filtering and compatibility support. | App Store sign-in, app downloads and installation work. |

## Known issues

| Issue | Current status |
| --- | --- |
| WeChat Input / WeType | **Not fixed.** Input-source registration alone does not resolve the issue in normal use; ordering or updating the WeType candidate window triggers a ~6 s `WindowServer` `display 1` swap-fence timeout. |
| Apps grid missing third-party apps | **Not fixed.** Third-party apps can appear in Spotlight search while missing from the Apps grid. |
| System sleep and wake | System sleep is not functional in this configuration. Display standby is separate. |
| AirDrop first pairing | First-time pairing can stall at code confirmation. Reverse-direction transfers are not verified. |
| iPhone Mirroring | Not verified; distinct from AirDrop and AirPlay. |

See the [macOS integration and test notes](integration/macos27/README.md)
and the [detailed issue record](docs/macos27-known-issues.md).

## Changes in this fork

| Area | Change |
| --- | --- |
| Memory | Extends the high-memory window to 10 GiB on the 12 GiB model. The [matching UEFI fix](https://github.com/lvmixj/uefi-sheng/commit/54b23397f7fb41c590f22d7f6891f1584f42fe77) preserves the reserved range that faults on access. A 12 GiB tablet reported 11.408 GiB usable memory. |
| Touchscreen | Integrates the Novatek common-mode noise guard and HID touch-release retry. The display standby path checks the touch controller after wake. |
| Focus Pen | Integrates [upstream PR #163](https://github.com/UniXNU/UniXNU-sheng/pull/163) for the Xiaomi Focus Pen M80p, including magnetic-dock pairing, BLE pressure and button input, and the macOS status app. The tablet reported nonzero pen pressure and the user confirmed pen input. See the [pen guide](scripts/pen/README.md). |
| Keyboard cover | Integrates [upstream PR #179](https://github.com/UniXNU/UniXNU-sheng/pull/179) for native `AppleMultitouchTrackpadHIDEventDriver` (`AppleTopCaseDriverV2`) and `AppleMultitouchDevice` multitouch support, while preserving startup cover-auth request coalescing. |
| Audio | Integrates [upstream PR #182](https://github.com/UniXNU/UniXNU-sheng/pull/182) for low-latency CoreAudio (`ShengAudioPlugIn` / `ShengAudioService`, default `Speaker` 2ch out / 1ch in at 48 kHz). |
| Power and display | Integrates [upstream PR #183](https://github.com/UniXNU/UniXNU-sheng/pull/183) for display standby, PSCI sleep incremental support, and Wi-Fi M3 preparation, alongside staged `UniXNU` #372–#373, `AdrenoMetal` #87–#90, `ArmCpu` #10–#11, and `Ath12kWifi` #20 patches. |

The boot image must match the installed macOS root and its Data seed. Build
with the matching UEFI and your own inputs. Device-specific images include the
platform seed and are kept outside this public fork. The [porting record](porting.toml)
holds subsystem evidence and test limits.

## Structure

| Path | Contents |
| --- | --- |
| `porting.toml` | Subsystem inputs, findings, evidence and completion criteria |
| `board.toml` | Device configuration and component selection |
| `feeds.toml` | Pinned SoC source |
| `configs/sheng_defconfig` | Device kernel settings |
| `dts/sheng.dts` | Memory, CPU selection, and peripheral configuration |
| `patches/xnu/series` | Board patches |
| `proprietary-files.txt` | Firmware input paths |
| `package/` | Device policy, display, input, and diagnostics |
| `scripts/` | Device build and inspection tools |

`Adreno740` and `AdrenoMetal` provide the GPU implementation. Shared GMU,
command database, and GPU SMMU operations are in the SoC repository's
`Sm8550Platform` kit. sheng supplies GPU votes, signed ZAP firmware,
reserved memory, and display integration. GPU initialization uses the
staged platform build. The hardware DTS contains GPU resources; the ADT
exports nodes with `unixnu,adt-name`.

`ShengUfs` includes the device's storage and persistence policy.
`ShengHidInput` and `ShengNovatekTouch` provide the input integration.
`QcomGeniSpi` provides the shared SPI controller interface.
`Ath12kWifi` supplies the Wi-Fi stack through board PCIe, MSI, DMA,
and network interfaces. The payload volume is 208 MiB. The device selects
sRGB display properties and a 120 Hz display timing request.

## Technical references

The [porting record](porting.toml) describes the hardware, subsystem
configuration and test results for this fork. The [upstream device
page](https://unixnu.com/devices/sheng) provides an overview of `sheng` support.

## Build

For the pinned macOS 27.3 workflow, start with the
[MacSheng build and deployment skill](skills/build-deploy-macsheng/SKILL.md).
It recommends GitHub Actions first and separates builds, temporary boots and
explicitly approved updates.

One command from this repository builds everything: dependencies, preflight,
patches, kernel, package, firmware, payload, boot image and the manifest.
The example below selects iPadOS; use the Skill above for macOS.

```sh
UNIXNU_UNIQUE_CHIP_ID=<8 hex digits> scripts/package.sh --os 27 --uefi ../uefi-sheng
```

- The firmware inputs come from the official fastboot archive pinned in
  `board.toml` `[firmware.image]`: the preflight downloads it with concurrent
  HTTP ranges, keeps only the porting inputs, deletes the archive and
  generates the `Binaries/sheng` modules the firmware volume builds from.
  Extracted firmware lives in no repository.
- `UNIXNU_UNIQUE_CHIP_ID` is the platform seed of the device, 8 hex digits.
  It is baked into the images and stays out of every repository.
- The kernelcache, trust caches and OS volumes come from the IPSW the OS
  profile pins; the generated GPU headers come from the pinned sources the
  kernel archives fetch.
- Outputs land under `out/sheng/<profile>/<config>/` of the UniXNU checkout:
  `boot/boot.img`, `payload/payload.img`, `kernel/kernel.macho` and
  `package.manifest.json`.
- `--check` stops after deps, preflight and patches; `--no-deps` skips
  fetching on a machine whose sources are already pinned.

See the [packaging script](https://unixnu.com/porting/packaging) page for the
fixed steps, the board.toml keys and the verification the run performs.
