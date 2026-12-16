---
name: build-deploy-macsheng
description: Build, verify, temporarily boot, or deploy MacSheng (UniXNU macOS 27.3 build 26C5035r) for Xiaomi Pad 6S Pro 12.4, codename sheng, China-market 12 GiB. Use for pinned source setup, Ubuntu kernel builds, boot image packaging, or updating an existing matching installation without replacing Data. Not for other variants or triple boot.
---

# Build and deploy MacSheng

Use the MacSheng integration recipe. The [reference project's Skill](https://github.com/mccding/UniXNU-xiaomipad6spro/tree/main/skills/install-sheng-macos) is useful for its step-by-step format, not as a source of GPT, ESP, identity, or slot settings.

| Request | Read | Stop after |
| --- | --- | --- |
| Build, compile, or make an image | [GitHub Actions first](references/github-actions.md); [local fallback](references/build.md) | Host checks; no device commands |
| Test on the tablet | Build, then [Deploy](references/deploy.md) Gates 1–3 | Temporary boot and live checks; no flash |
| Update a matching installation | Build, then all deployment gates | Exactly one explicitly approved boot slot |
| First install, different OS build or RAM variant, repartition, or triple boot | [Deployment scope](references/deploy.md#scope) | Identify the missing prerequisites; don't use the update procedure |

Default to **build only**. Host verification, temporary boot, and persistent boot are different results; report each separately. Build permission is not permission to reboot or flash.

1. Read this repo's AGENTS.md and [integration lock](../../integration/macos27/lock.json). Use pinned revisions and isolated source and output directories. Do not use the old custom branch.
2. Start with [GitHub Actions](references/github-actions.md): hosted preflight on the public project, private runner for a device-specific release. Use [the local guide](references/build.md) if Actions is unavailable. Use only the installation's own Data seed, platform seed and compatible signed root policies; never copy them from a different tablet.
3. On a CN 12 GiB tablet, qualify the boot transport as well as the kernel and payload. A generic boot.img is not automatically ready for the tablet.
4. Record the output path, SHA-256, source pins, validation tier and blockers. Never share private seeds, identifiers, credentials, private backup paths or proprietary image files in public logs or Git.

Do not disable signing, root verification or data safeguards to make an image boot.
