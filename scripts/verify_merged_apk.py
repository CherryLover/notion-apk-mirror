#!/usr/bin/env python3
"""Verify merged single APK integrity (arm64-v8a libs, no split requirement, valid signature) and build combined metadata."""

from __future__ import annotations

import argparse
import json
import os
import sys
import zipfile
from pathlib import Path
from typing import Any

from prepare_release import (
    extract_signer_sha256,
    inspect_apk,
    sha256_file,
)


def verify_merged_apk(
    apk_path: Path,
    bundle_meta: dict[str, Any],
    require_signature: bool = True,
) -> dict[str, Any]:
    if not apk_path.is_file():
        raise RuntimeError(f"Merged APK not found: {apk_path}")

    info = inspect_apk(apk_path)

    # 1. Must contain native arm64-v8a .so libraries
    with zipfile.ZipFile(apk_path, "r") as zf:
        arm64_sos = [
            name
            for name in zf.namelist()
            if name.startswith("lib/arm64-v8a/") and name.endswith(".so")
        ]
    if not arm64_sos:
        raise RuntimeError(
            f"Merged APK {apk_path.name} is missing lib/arm64-v8a/*.so native libraries "
            f"(detected abis={info['abis']})."
        )

    # 2. Must no longer declare split requirements in AndroidManifest.xml
    if info["requiresSplits"]:
        raise RuntimeError(
            f"Merged APK {apk_path.name} still declares split requirements in "
            f"AndroidManifest.xml: {info['splitMarkers']}"
        )

    # 3. Extract signing certificate SHA-256 fingerprint
    merged_signer = extract_signer_sha256(apk_path)
    if require_signature and not merged_signer:
        raise RuntimeError(
            f"Failed to verify/extract signing certificate SHA-256 from {apk_path.name}."
        )

    combined: dict[str, Any] = {
        "version": bundle_meta["version"],
        "filename": apk_path.name,
        "filepath": str(apk_path),
        "format": "APK",
        "sizeBytes": apk_path.stat().st_size,
        "sha256": sha256_file(apk_path),
        "signerSha256": merged_signer,
        "originalSignerSha256": bundle_meta.get("signerSha256", ""),
        "abis": info["abis"] or bundle_meta.get("abis", []),
        "splits": bundle_meta.get("splits", []),
        "nativeLibCount": len(arm64_sos),
        "originalBundle": {
            "filename": bundle_meta["filename"],
            "filepath": bundle_meta.get("filepath", ""),
            "format": bundle_meta.get("format", "APKS"),
            "sizeBytes": int(bundle_meta["sizeBytes"]),
            "sha256": bundle_meta["sha256"],
            "signerSha256": bundle_meta.get("signerSha256", ""),
        },
    }
    return combined


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify merged single APK and combine with original bundle metadata."
    )
    parser.add_argument("--apk", required=True, help="Path to merged signed .apk")
    parser.add_argument(
        "--bundle-metadata",
        required=True,
        help="Path to bundle metadata JSON produced by prepare_release.py",
    )
    parser.add_argument(
        "--out",
        required=True,
        help="Path to write combined release metadata JSON",
    )
    parser.add_argument(
        "--allow-unsigned",
        action="store_true",
        help="Allow empty signerSha256 (for local unit tests without apksigner/keytool)",
    )
    args = parser.parse_args()

    try:
        bundle_meta = json.loads(Path(args.bundle_metadata).read_text(encoding="utf-8"))
        combined = verify_merged_apk(
            Path(args.apk),
            bundle_meta,
            require_signature=not args.allow_unsigned,
        )
    except Exception as exc:
        print(f"Error verifying merged APK: {exc}", file=sys.stderr)
        return 1

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(combined, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    output_file = os.environ.get("GITHUB_OUTPUT")
    if output_file:
        with open(output_file, "a", encoding="utf-8") as fh:
            fh.write(f"apk_filename={combined['filename']}\n")
            fh.write(f"apk_filepath={combined['filepath']}\n")
            fh.write(f"apk_sha256={combined['sha256']}\n")
            fh.write(f"signer_sha256={combined['signerSha256']}\n")
            fh.write(f"original_signer_sha256={combined['originalSignerSha256']}\n")
            fh.write(f"bundle_filename={combined['originalBundle']['filename']}\n")
            fh.write(f"bundle_filepath={combined['originalBundle']['filepath']}\n")

    print(json.dumps(combined, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
