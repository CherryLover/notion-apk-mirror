#!/usr/bin/env python3
"""Inspect Android APK manifest (version, minSdk, uses-static-library) and validate TrichromeLibrary."""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any

from prepare_release import (
    extract_signer_sha256,
    format_fingerprint,
    inspect_apk,
    pick_base_apk,
    sha256_file,
)

SDK_TO_ANDROID: dict[int, str] = {
    21: "5.0",
    22: "5.1",
    23: "6.0",
    24: "7.0",
    25: "7.1",
    26: "8.0",
    27: "8.1",
    28: "9",
    29: "10",
    30: "11",
    31: "12",
    32: "12L",
    33: "13",
    34: "14",
    35: "15",
    36: "16",
}


def find_aapt2() -> str | None:
    direct = shutil.which("aapt2")
    if direct:
        return direct
    sdk_roots = [
        os.environ.get("ANDROID_HOME"),
        os.environ.get("ANDROID_SDK_ROOT"),
        "/usr/local/lib/android/sdk",
    ]
    for root in sdk_roots:
        if not root:
            continue
        candidates = sorted(glob.glob(os.path.join(root, "build-tools", "*", "aapt2")))
        if candidates:
            return candidates[-1]
    return None


def _run_aapt2(args: list[str]) -> str:
    aapt2 = find_aapt2()
    if not aapt2:
        raise RuntimeError("aapt2 not found in PATH or Android SDK build-tools.")
    proc = subprocess.run(
        [aapt2, *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"aapt2 {' '.join(args)} failed (exit {proc.returncode}): {proc.stderr.strip()}"
        )
    return proc.stdout


def parse_badging(badging_output: str) -> dict[str, Any]:
    pkg_match = re.search(
        r"package:\s+name='([^']+)'\s+versionCode='([^']+)'\s+versionName='([^']*)'",
        badging_output,
    )
    if not pkg_match:
        raise RuntimeError("Failed to parse package line from aapt2 dump badging output.")

    package_name = pkg_match.group(1)
    version_code = int(pkg_match.group(2))
    version_name = pkg_match.group(3)

    min_sdk_match = re.search(r"sdkVersion:'(\d+)'", badging_output)
    min_sdk = int(min_sdk_match.group(1)) if min_sdk_match else 0
    min_android = SDK_TO_ANDROID.get(min_sdk, str(min_sdk) if min_sdk else "")

    native_codes: list[str] = []
    native_match = re.search(r"native-code:\s*(.+)", badging_output)
    if native_match:
        native_codes = re.findall(r"'([^']+)'", native_match.group(1))

    return {
        "packageName": package_name,
        "versionCode": version_code,
        "versionName": version_name,
        "minSdkVersion": min_sdk,
        "minAndroid": min_android,
        "nativeCode": native_codes,
    }


def _parse_int_attr(raw: str) -> int | None:
    text = raw.strip()
    if not text:
        return None
    # Strip leading type annotation such as "(type 0x10)0x30d99121" or "(type 0x10)819506033"
    text = re.sub(r"\(type\s+0x[0-9a-fA-F]+\)", "", text).strip()
    hex_match = re.search(r"0x([0-9a-fA-F]+)", text)
    if hex_match:
        return int(hex_match.group(1), 16)
    dec_match = re.search(r"(-?\d+)", text)
    if dec_match:
        return int(dec_match.group(1))
    return None


def parse_uses_static_libraries(xmltree_output: str) -> list[dict[str, Any]]:
    """Parse <uses-static-library> elements from `aapt2 dump xmltree` output."""
    libraries: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    current_indent = -1

    for line in xmltree_output.splitlines():
        stripped = line.lstrip(" ")
        indent = len(line) - len(stripped)

        if current is not None and indent <= current_indent:
            libraries.append(current)
            current = None
            current_indent = -1

        if re.match(r"^E:\s+uses-static-library\b", stripped):
            current = {
                "name": "",
                "version": None,
                "certDigest": "",
            }
            current_indent = indent
            continue

        if current is not None and stripped.startswith("A:"):
            # Example lines:
            # A: http://schemas.android.com/apk/res/android:name(0x01010003)="com.google.android.trichromelibrary" (Raw: "com.google.android.trichromelibrary")
            # A: http://schemas.android.com/apk/res/android:version(0x01010519)=819506033
            # A: http://schemas.android.com/apk/res/android:certDigest(0x01010548)="1975b2f17177bc89a5dff31f9e64a6cae281a53dc1d1d59b1d147fe1c82afa00" (Raw: "...")
            if ":name(" in stripped or " name(" in stripped:
                m = re.search(r'="([^"]+)"', stripped)
                if m:
                    current["name"] = m.group(1)
            elif ":version(" in stripped or " version(" in stripped:
                rhs = stripped.split("=", 1)[1] if "=" in stripped else ""
                m_raw = re.search(r'"(\d+)"', rhs)
                if m_raw:
                    current["version"] = int(m_raw.group(1))
                else:
                    current["version"] = _parse_int_attr(rhs)
            elif ":certDigest(" in stripped or " certDigest(" in stripped:
                m = re.search(r'="([^"]+)"', stripped)
                if m:
                    current["certDigest"] = format_fingerprint(m.group(1))

    if current is not None:
        libraries.append(current)

    return [lib for lib in libraries if lib.get("name")]


def inspect_apk_manifest(apk_path: Path) -> dict[str, Any]:
    badging = _run_aapt2(["dump", "badging", str(apk_path)])
    xmltree = _run_aapt2(["dump", "xmltree", str(apk_path), "--file", "AndroidManifest.xml"])

    info = parse_badging(badging)
    static_libs = parse_uses_static_libraries(xmltree)
    trichrome_req = next(
        (lib for lib in static_libs if lib.get("name") == "com.google.android.trichromelibrary"),
        None,
    )

    return {
        **info,
        "usesStaticLibraries": static_libs,
        "trichromeRequirement": trichrome_req,
    }


def normalize_hex(fingerprint: str) -> str:
    return re.sub(r"[^0-9A-Fa-f]", "", fingerprint or "").upper()


def inspect_chrome_download_dir(download_dir: Path, package_id: str) -> dict[str, Any]:
    apk_files = sorted(download_dir.rglob("*.apk"))
    if not apk_files:
        raise RuntimeError(f"No .apk files found in {download_dir}")
    base_apk = pick_base_apk(apk_files, package_id=package_id)
    manifest = inspect_apk_manifest(base_apk)
    manifest["baseApk"] = str(base_apk)
    manifest["apkCount"] = len(apk_files)
    return manifest


def prepare_trichrome_library(
    download_dir: Path,
    output_dir: Path,
    chrome_version: str,
    required_version: int,
    required_cert_digest: str,
) -> dict[str, Any]:
    """Validate and copy untouched official TrichromeLibrary APK into output_dir."""
    apk_files = sorted(download_dir.rglob("*.apk"))
    if not apk_files:
        raise RuntimeError(f"No TrichromeLibrary .apk files found in {download_dir}")
    if len(apk_files) > 1:
        # Check if any single APK is the standalone trichromelibrary (not split)
        non_config = [
            p for p in apk_files if not p.name.lower().startswith(("config.", "split_config."))
        ]
        if len(non_config) != 1:
            raise RuntimeError(
                f"Expected a single standalone TrichromeLibrary APK, got multiple APKs: "
                f"{[p.name for p in apk_files]}. Cannot re-sign TrichromeLibrary."
            )
        src_apk = non_config[0]
    else:
        src_apk = apk_files[0]

    apk_info = inspect_apk(src_apk)
    if apk_info["requiresSplits"]:
        raise RuntimeError(
            f"TrichromeLibrary APK {src_apk.name} declares split requirements "
            f"{apk_info['splitMarkers']}, which cannot be merged without breaking official signature."
        )

    manifest = inspect_apk_manifest(src_apk)
    if manifest["packageName"] != "com.google.android.trichromelibrary":
        raise RuntimeError(
            f"Unexpected package name for TrichromeLibrary: {manifest['packageName']}"
        )

    actual_version_code = int(manifest["versionCode"])
    if actual_version_code != int(required_version):
        raise RuntimeError(
            f"TrichromeLibrary versionCode mismatch! Chrome requires {required_version}, "
            f"but downloaded TrichromeLibrary has versionCode={actual_version_code} "
            f"(versionName={manifest['versionName']}). Refusing to publish mismatched library."
        )

    signer_sha256 = extract_signer_sha256(src_apk)
    if not signer_sha256:
        raise RuntimeError(f"Failed to verify/extract official signer SHA-256 from {src_apk.name}.")

    if required_cert_digest:
        if normalize_hex(signer_sha256) != normalize_hex(required_cert_digest):
            raise RuntimeError(
                f"TrichromeLibrary certificate digest mismatch! Chrome requires "
                f"{format_fingerprint(required_cert_digest)}, but downloaded APK is signed by "
                f"{signer_sha256}."
            )

    output_dir.mkdir(parents=True, exist_ok=True)
    safe_version = re.sub(r"[^0-9A-Za-z._-]", "_", chrome_version or manifest["versionName"])
    filename = f"TrichromeLibrary-{safe_version}.apk"
    dest = output_dir / filename
    shutil.copy2(src_apk, dest)

    abis = apk_info["abis"] or manifest.get("nativeCode") or []
    return {
        "name": "TrichromeLibrary",
        "packageId": manifest["packageName"],
        "version": manifest["versionName"] or chrome_version,
        "versionCode": actual_version_code,
        "requiredVersion": int(required_version),
        "certDigest": format_fingerprint(required_cert_digest) if required_cert_digest else signer_sha256,
        "filename": filename,
        "filepath": str(dest),
        "format": "APK",
        "sizeBytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
        "signerSha256": signer_sha256,
        "abis": abis,
    }


def write_github_outputs(outputs: dict[str, str]) -> None:
    output_file = os.environ.get("GITHUB_OUTPUT")
    if not output_file:
        return
    with open(output_file, "a", encoding="utf-8") as fh:
        for key, value in outputs.items():
            fh.write(f"{key}={value}\n")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inspect Chrome APK manifest or prepare/validate TrichromeLibrary."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_inspect = sub.add_parser("inspect-chrome", help="Inspect downloaded Chrome APKs")
    p_inspect.add_argument("--download-dir", required=True)
    p_inspect.add_argument("--package-id", default="com.android.chrome")
    p_inspect.add_argument("--manifest", default="", help="Optional local latest.json to compare version")
    p_inspect.add_argument("--force", action="store_true")
    p_inspect.add_argument("--out", default="")

    p_tri = sub.add_parser("prepare-trichrome", help="Validate and prepare TrichromeLibrary APK")
    p_tri.add_argument("--download-dir", required=True)
    p_tri.add_argument("--output-dir", required=True)
    p_tri.add_argument("--chrome-version", required=True)
    p_tri.add_argument("--required-version", type=int, required=True)
    p_tri.add_argument("--required-cert-digest", default="")
    p_tri.add_argument("--metadata-out", required=True)

    args = parser.parse_args()

    try:
        if args.cmd == "inspect-chrome":
            result = inspect_chrome_download_dir(Path(args.download_dir), args.package_id)
            tri = result.get("trichromeRequirement")
            requires_trichrome = tri is not None

            already_synced = False
            if args.manifest and not args.force:
                mpath = Path(args.manifest)
                if mpath.exists():
                    try:
                        mdata = json.loads(mpath.read_text(encoding="utf-8"))
                        cur_ver = (mdata.get("latest") or {}).get("version", "")
                        if cur_ver and cur_ver == result["versionName"]:
                            already_synced = True
                    except (OSError, json.JSONDecodeError):
                        pass

            result["alreadySynced"] = already_synced
            if args.out:
                Path(args.out).parent.mkdir(parents=True, exist_ok=True)
                Path(args.out).write_text(
                    json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )

            write_github_outputs(
                {
                    "version_name": str(result["versionName"]),
                    "version_code": str(result["versionCode"]),
                    "min_android": str(result["minAndroid"]),
                    "requires_trichrome": "true" if requires_trichrome else "false",
                    "trichrome_version": str(tri["version"]) if tri and tri.get("version") is not None else "",
                    "trichrome_cert_digest": str(tri["certDigest"]) if tri and tri.get("certDigest") else "",
                    "already_synced": "true" if already_synced else "false",
                }
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0

        if args.cmd == "prepare-trichrome":
            meta = prepare_trichrome_library(
                download_dir=Path(args.download_dir),
                output_dir=Path(args.output_dir),
                chrome_version=args.chrome_version,
                required_version=args.required_version,
                required_cert_digest=args.required_cert_digest,
            )
            out_path = Path(args.metadata_out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(
                json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            write_github_outputs(
                {
                    "trichrome_filename": meta["filename"],
                    "trichrome_filepath": meta["filepath"],
                    "trichrome_sha256": meta["sha256"],
                    "trichrome_signer_sha256": meta["signerSha256"],
                    "trichrome_version_code": str(meta["versionCode"]),
                }
            )
            print(json.dumps(meta, ensure_ascii=False, indent=2))
            return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
