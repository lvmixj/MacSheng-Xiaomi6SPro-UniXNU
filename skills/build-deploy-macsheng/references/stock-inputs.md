# Verified stock inputs on Ubuntu

Use this only if the pinned macOS profile needs Apple stock files and the host's UniXNU driver cannot unpack AEA itself. No macOS host or tablet is required for the archive extraction and hash checks below. This is not a complete Linux release recipe.

1. Use the pinned core and the same build output path. Read profiles/os/macos-27.3-26C5035r/profile.toml in the staged core. With the workspace variables in [Build](build.md), identify members with:

```bash
python3.12 "$STAGE/UniXNU/unixnu" ipsw info --device "$DEV" \
  --os macos-27.3-26C5035r --out "$OUT"
python3.12 "$STAGE/UniXNU/unixnu" ipsw fetch OS Cryptex1,SystemOS Cryptex1,AppOS \
  --device "$DEV" --os macos-27.3-26C5035r --out "$OUT"
```

2. Under OUT/ipsw/26C5035r, expect 141-22233-021.dmg.aea (OS), 141-22145-021.dmg.aea (SystemOS) and 141-22106-021.dmg (AppOS). Confirm the files came from the official manifest. Use a checksum-verified [blacktop ipsw release](https://github.com/blacktop/ipsw/releases); Linux x86-64 v3.1.763 was used to unpack these exact stock inputs. Extract to an empty scratch directory. No root privileges are needed.

```bash
STOCK="$OUT/ipsw/26C5035r"
DECODE="$(mktemp -d "$ROOT/stock.XXXXXXXX")"
ipsw fw aea "$STOCK/141-22233-021.dmg.aea" --output "$DECODE"
ipsw fw aea "$STOCK/141-22145-021.dmg.aea" --output "$DECODE"
```

3. Check the **raw disk bytes** against the profile's [root] pins, not the outer IPSW or AEA file hashes. Do not edit root pins to accept a mismatching image. The helper below reads a raw or UDIF image using the pinned core reader; if UDIF needs LZFSE, the Linux toolchain must provide lzfse on PATH. After verification it writes the named raw images that this core accepts from the pinned cache, without overwriting an existing cache file. Allow additional disk space. Run once per component:

```bash
CACHE_HELPER="$DEV/skills/build-deploy-macsheng/scripts/cache-stock.py"
python3.12 "$CACHE_HELPER" "$STAGE/UniXNU" OS "$DECODE/141-22233-021.dmg" "$STOCK"
python3.12 "$CACHE_HELPER" "$STAGE/UniXNU" SystemOS "$DECODE/141-22145-021.dmg" "$STOCK"
python3.12 "$CACHE_HELPER" "$STAGE/UniXNU" App "$STOCK/141-22106-021.dmg" "$STOCK"
```

4. Keep the source archives and verified cache private for this build. None of these steps writes or mounts a tablet partition. Do not re-download or discard an entire IPSW just because a tool or one component failed.
