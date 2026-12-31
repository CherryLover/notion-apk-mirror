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
    allow_no_native_libs: bool = False,
    shared_library_meta: dict[str, Any] | None = None,
    version_code: int | None = None,
) -> dict[str, Any]:
    if not apk_path.is_file():
        raise RuntimeError(f"Merged APK not found: {apk_path}")

    info = inspect_apk(apk_path)

    # 1. Must contain native arm64-v8a .so libraries (unless explicitly allowed when native libs live in a static library)
    with zipfile.ZipFile(apk_path, "r") as zf:
        arm64_sos = [
            name
            for name in zf.namelist()
            if name.startswith("lib/arm64-v8a/") and name.endswith(".so")
        ]
    bundle_had_arm64 = "arm64-v8a" in (bundle_meta.get("abis") or [])
    if not arm64_sos and (bundle_had_arm64 or not allow_no_native_libs):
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

    # 4. If a static shared library (e.g. TrichromeLibrary) is expected, confirm the merged APK
    # still declares the exact same uses-static-library version and certDigest after APKEditor merge.
    if shared_library_meta:
        from inspect_apk_manifest import inspect_apk_manifest, normalize_hex

        merged_manifest = inspect_apk_manifest(apk_path)
        tri_req = merged_manifest.get("trichromeRequirement")
        if not tri_req:
            raise RuntimeError(
                f"Merged APK {apk_path.name} lost <uses-static-library> declaration for "
                f"{shared_library_meta.get('packageId', 'com.google.android.trichromelibrary')}!"
            )
        expected_ver = int(shared_library_meta["versionCode"])
        actual_ver = tri_req.get("version")
        if actual_ver is None or int(actual_ver) != expected_ver:
            raise RuntimeError(
                f"Merged APK {apk_path.name} uses-static-library version ({actual_ver}) "
                f"does not match TrichromeLibrary versionCode ({expected_ver})."
            )
        expected_digest = normalize_hex(
            shared_library_meta.get("signerSha256") or shared_library_meta.get("certDigest", "")
        )
        actual_digest = normalize_hex(tri_req.get("certDigest", ""))
        if expected_digest and actual_digest and actual_digest != expected_digest:
            raise RuntimeError(
                f"Merged APK {apk_path.name} uses-static-library certDigest ({tri_req.get('certDigest')}) "
                f"does not match TrichromeLibrary signer ({shared_library_meta.get('signerSha256')})."
            )

    abis = info["abis"] or bundle_meta.get("abis", [])
    if not abis and shared_library_meta and shared_library_meta.get("abis"):
        abis = list(shared_library_meta["abis"])

    combined: dict[str, Any] = {
        "version": bundle_meta["version"],
        "filename": apk_path.name,
        "filepath": str(apk_path),
        "format": "APK",
        "sizeBytes": apk_path.stat().st_size,
        "sha256": sha256_file(apk_path),
        "signerSha256": merged_signer,
        "originalSignerSha256": bundle_meta.get("signerSha256", ""),
        "abis": abis,
        "splits": bundle_meta.get("splits", []),
        "nativeLibCount": len(arm64_sos),
    }
    if version_code is not None:
        combined["versionCode"] = int(version_code)

    if bundle_meta.get("format", "APKS").upper() != "APK":
        combined["originalBundle"] = {
            "filename": bundle_meta["filename"],
            "filepath": bundle_meta.get("filepath", ""),
            "format": bundle_meta.get("format", "APKS"),
            "sizeBytes": int(bundle_meta["sizeBytes"]),
            "sha256": bundle_meta["sha256"],
            "signerSha256": bundle_meta.get("signerSha256", ""),
        }

    if shared_library_meta:
        combined["sharedLibrary"] = shared_library_meta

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
    parser.add_argument(
        "--allow-no-native-libs",
        action="store_true",
        help="Allow merged APK without embedded arm64-v8a .so when native libs live in a static shared library",
    )
    parser.add_argument(
        "--shared-library-metadata",
        default="",
        help="Optional path to validated shared library (e.g. TrichromeLibrary) metadata JSON",
    )
    parser.add_argument(
        "--version-code",
        type=int,
        default=None,
        help="Optional integer versionCode of the app",
    )
    args = parser.parse_args()

    try:
        bundle_meta = json.loads(Path(args.bundle_metadata).read_text(encoding="utf-8"))
        shared_lib_meta = None
        if args.shared_library_metadata:
            sl_path = Path(args.shared_library_metadata)
            if sl_path.is_file():
                shared_lib_meta = json.loads(sl_path.read_text(encoding="utf-8"))
        combined = verify_merged_apk(
            Path(args.apk),
            bundle_meta,
            require_signature=not args.allow_unsigned,
            allow_no_native_libs=args.allow_no_native_libs,
            shared_library_meta=shared_lib_meta,
            version_code=args.version_code,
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
            if "originalBundle" in combined:
                fh.write(f"bundle_filename={combined['originalBundle']['filename']}\n")
                fh.write(f"bundle_filepath={combined['originalBundle']['filepath']}\n")
            else:
                fh.write("bundle_filename=\n")
                fh.write("bundle_filepath=\n")

    print(json.dumps(combined, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
