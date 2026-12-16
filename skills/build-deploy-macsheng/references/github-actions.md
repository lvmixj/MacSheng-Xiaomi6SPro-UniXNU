# GitHub Actions is the default

Use the dedicated [MacSheng macOS 27.3 build workflow](../../../.github/workflows/macsheng-build.yml). Do not use the generic package workflow's 27 selector for macOS. The older sheng macOS lab targets a different baseline and is not this Skill's reproducible release entry point.

## Public: preflight

1. Open the project on GitHub → Actions → **MacSheng macOS 27.3 build** → **Run workflow** → **preflight**. This is also the default input.
2. Use only a trusted branch containing this workflow. GitHub requires the workflow on the default branch for manual dispatch to be available; a local-only branch cannot be dispatched.
3. Wait for the runner to stage pinned sources, select sheng_macos_defconfig and the explicit macOS profile, run packaging fixtures and finish the dependency-free patch preflight. No device secrets are needed.
4. A passing preflight verifies the locked source setup and patch plan. It does **not** compile macOS, create a boot image, or test a tablet.

Equivalent GitHub CLI, after authentication and once published:

```bash
gh workflow run macsheng-build.yml -R lvmixj/MacSheng-Xiaomi6SPro-UniXNU -f mode=preflight
gh run list -R lvmixj/MacSheng-Xiaomi6SPro-UniXNU --workflow macsheng-build.yml --limit 5
# Prefer the matching new run ID; do not watch an unrelated run.
gh run watch "${RUN_ID:?}" -R lvmixj/MacSheng-Xiaomi6SPro-UniXNU --exit-status
```

## Private: device-specific release

The full build still runs through Actions, but on a trusted self-hosted macOS runner in a **private repository or mirror**. This workflow deliberately rejects public release jobs. Do not enable a self-hosted runner for untrusted public contributions. Use a dedicated private runner labeled macsheng-build, a repository or runner group limited to trusted maintainers, and the macsheng-release environment restricted to a trusted branch with approval before deployment jobs if available. Using this Actions environment does not authorize tablet deployment.

Install Xcode and the [native build prerequisites](build.md#full-package-using-the-supported-macos-toolchain) on the runner first. Use a private runner account and outside-checkout input files which that account can read. Configure the following variables in the macsheng-release environment, not as workflow text or issue comments.

| Environment variable | Value |
| --- | --- |
| MACSHENG_OUTPUT_ROOT | Absolute existing private runner directory for isolated builds and outputs |
| MACSHENG_DATA_SEED | Absolute path to the target installation's original data.dbr |
| MACSHENG_DATA_SEED_SHA256 | Previously recorded SHA-256 of that exact seed |
| MACSHENG_ROOT_POLICIES | Absolute directory containing OS, SystemOS and App subdirs; each contains manifest.header.bin, trusted-key.bin and verification.json from the matching verified installation |
| MACSHENG_CN_DONOR | Absolute path to the same tablet's verified compatible China boot-image donor |
| MACSHENG_CN_DONOR_SHA256 | Previously recorded SHA-256 of that donor |
| MACSHENG_BOOT_MAX_BYTES | Measured target boot slot capacity in decimal bytes |

Set the original eight-hex platform seed as the environment **secret** UNIXNU_UNIQUE_CHIP_ID. Do not include the secret, Data seed, private signing keys or donor in Git or upload them as workflow artifacts.

In the private repository, run this workflow in **release** mode on its trusted branch. It checks inputs, builds and verifies the standard release, then repacks and checks a CN candidate. It keeps device-specific outputs and raw logs on the runner and uploads nothing. Retrieve the candidate and SHA256SUMS through the runner's existing private access path. The manifest, standard boot, payload and kernel remain in that run's out directory. Do not attach the device to the build workflow or add a deploy job. Follow [Deploy](deploy.md) for separate explicit Fastboot approval, on the target tablet only.

If a private runner is unavailable, use [the local guide](build.md) rather than enabling release on the public repository. If an Actions run is blocked, report its run ID, failing step and exact missing prerequisite rather than falling back silently to a different OS, revision or device.
