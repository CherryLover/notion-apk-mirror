#!/usr/bin/env python3
"""Prepare apkeep download output for R2 upload and validate APK / Split APKs integrity."""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

SPLIT_REQUIRED_MARKERS = (
    "com.android.vending.splits.required",
    "requiredSplitTypes",
    "isSplitRequired",
)

KNOWN_ABIS = ("arm64-v8a", "armeabi-v7a", "x86_64", "x86")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def format_fingerprint(hex_str: str) -> str:
    clean = re.sub(r"[^0-9A-Fa-f]", "", hex_str).upper()
    if len(clean) == 64:
        return ":".join(clean[i : i + 2] for i in range(0, 64, 2))
    return hex_str.strip().upper()


def find_apksigner() -> str | None:
    direct = shutil.which("apksigner")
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
        candidates = sorted(glob.glob(os.path.join(root, "build-tools", "*", "apksigner")))
        if candidates:
            return candidates[-1]
    return None


def extract_signer_sha256(apk_path: Path) -> str:
    """Extract official APK signing certificate SHA-256 fingerprint without modifying the APK."""
    apksigner = find_apksigner()
    if apksigner:
        proc = subprocess.run(
            [apksigner, "verify", "--print-certs", str(apk_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        output = (proc.stdout or "") + "\n" + (proc.stderr or "")
        match = re.search(
            r"certificate\s+SHA-256\s+digest:\s*([0-9a-fA-F:]{64,95})",
            output,
            re.IGNORECASE,
        )
        if match:
            return format_fingerprint(match.group(1))

    keytool = shutil.which("keytool")
    if keytool:
        proc = subprocess.run(
            [keytool, "-printcert", "-jarfile", str(apk_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        output = (proc.stdout or "") + "\n" + (proc.stderr or "")
        match = re.search(r"SHA256:\s*([0-9A-Fa-f:]{64,95})", output)
        if match:
            return format_fingerprint(match.group(1))

        try:
            with zipfile.ZipFile(apk_path, "r") as zf:
                cert_entries = [
                    name
                    for name in zf.namelist()
                    if name.startswith("META-INF/")
                    and name.upper().endswith((".RSA", ".DSA", ".EC"))
                ]
                if cert_entries:
                    with tempfile.TemporaryDirectory() as tmpdir:
                        cert_file = Path(tmpdir) / "CERT.RSA"
                        cert_file.write_bytes(zf.read(cert_entries[0]))
                        proc2 = subprocess.run(
                            [keytool, "-printcert", "-file", str(cert_file)],
                            capture_output=True,
                            text=True,
                            check=False,
                        )
                        out2 = (proc2.stdout or "") + "\n" + (proc2.stderr or "")
                        match2 = re.search(r"SHA256:\s*([0-9A-Fa-f:]{64,95})", out2)
                        if match2:
                            return format_fingerprint(match2.group(1))
        except zipfile.BadZipFile:
            pass

    return ""


def inspect_apk(apk_path: Path, display_name: str | None = None) -> dict[str, Any]:
    """Inspect an APK zip for native ABIs and split-required manifest markers."""
    abis: set[str] = set()
    split_markers_found: list[str] = []

    with zipfile.ZipFile(apk_path, "r") as zf:
        names = zf.namelist()
        for entry in names:
            if entry.startswith("lib/"):
                parts = entry.split("/")
                if len(parts) >= 3 and parts[1]:
                    abis.add(parts[1])

        if "AndroidManifest.xml" in names:
            manifest_bytes = zf.read("AndroidManifest.xml")
            for marker in SPLIT_REQUIRED_MARKERS:
                if (
                    marker.encode("utf-8") in manifest_bytes
                    or marker.encode("utf-16le") in manifest_bytes
                ):
                    split_markers_found.append(marker)

    return {
        "name": display_name or apk_path.name,
        "sizeBytes": apk_path.stat().st_size,
        "abis": sorted(abis),
        "requiresSplits": len(split_markers_found) > 0,
        "splitMarkers": split_markers_found,
    }


def pick_base_apk(apk_files: list[Path], package_id: str = "notion.id") -> Path:
    """Choose the primary base APK from a list of split APKs."""
    base_names = {"base.apk", f"{package_id.lower()}.apk", "notion.id.apk"}
    for candidate in apk_files:
        name = candidate.name.lower()
        if name in base_names:
            return candidate
    non_config = [
        p
        for p in apk_files
        if not p.name.lower().startswith(("config.", "split_config."))
        and ".config." not in p.name.lower()
    ]
    if non_config:
        return max(non_config, key=lambda p: p.stat().st_size)
    return max(apk_files, key=lambda p: p.stat().st_size)


def has_abi_split(split_infos: list[dict[str, Any]]) -> bool:
    for info in split_infos:
        if info.get("abis"):
            return True
        lower_name = str(info.get("name", "")).lower().replace("-", "_")
        if any(abi.replace("-", "_") in lower_name for abi in KNOWN_ABIS):
            return True
    return False


def validate_split_bundle(
    split_infos: list[dict[str, Any]],
    has_base_apk: bool,
    archive_name: str,
    require_abi_split: bool = True,
) -> list[str]:
    if len(split_infos) < 2:
        raise RuntimeError(
            f"Split archive {archive_name} contains fewer than 2 APKs: {split_infos}"
        )
    if not has_base_apk:
        raise RuntimeError(
            f"Split archive {archive_name} is missing base.apk."
        )
    if require_abi_split and not has_abi_split(split_infos):
        raise RuntimeError(
            f"Split archive {archive_name} does not contain any ABI split "
            f"(no lib/<abi> entries or ABI split APK found): "
            f"{[s['name'] for s in split_infos]}"
        )
    all_abis = sorted({abi for s in split_infos for abi in s.get("abis", [])})
    return all_abis


def inspect_bundle_archive(
    archive_path: Path,
    package_id: str = "notion.id",
    require_abi_split: bool = True,
) -> tuple[list[dict[str, Any]], str, list[str]]:
    """Inspect an existing .apks or .xapk archive, extract signer fingerprint and split details."""
    with zipfile.ZipFile(archive_path, "r") as zf:
        apk_members = sorted(n for n in zf.namelist() if n.lower().endswith(".apk"))
        if not apk_members:
            raise RuntimeError(f"Archive {archive_path.name} contains no .apk entries.")

        with tempfile.TemporaryDirectory() as tmpdir:
            extracted: list[Path] = []
            for member in apk_members:
                target = Path(tmpdir) / Path(member).name
                target.write_bytes(zf.read(member))
                extracted.append(target)

            base_apk = pick_base_apk(extracted, package_id=package_id)
            signer_sha256 = extract_signer_sha256(base_apk)
            split_infos = [
                {
                    "name": info["name"],
                    "sizeBytes": info["sizeBytes"],
                    "abis": info["abis"],
                }
                for info in (inspect_apk(p) for p in extracted)
            ]
            base_names = {"base.apk", f"{package_id.lower()}.apk", "notion.id.apk"}
            has_base = any(p.name.lower() in base_names for p in extracted)
            all_abis = validate_split_bundle(
                split_infos,
                has_base,
                archive_path.name,
                require_abi_split=require_abi_split,
            )
            return split_infos, signer_sha256, all_abis


def prepare_release(
    download_dir: Path,
    output_dir: Path,
    version: str,
    app_prefix: str = "Notion",
    package_id: str = "notion.id",
    require_abi_split: bool = True,
) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_version = re.sub(r"[^0-9A-Za-z._-]", "_", version)
    safe_prefix = re.sub(r"[^0-9A-Za-z._-]", "_", app_prefix) or "App"

    xapk_files = sorted(download_dir.rglob("*.xapk"))
    apks_files = sorted(download_dir.rglob("*.apks"))
    apk_files = sorted(download_dir.rglob("*.apk"))

    # Case 1: apkeep produced an .xapk bundle
    if xapk_files:
        src = xapk_files[0]
        filename = f"{safe_prefix}-{safe_version}.xapk"
        dest = output_dir / filename
        shutil.copy2(src, dest)
        splits, signer_sha256, abis = inspect_bundle_archive(
            dest,
            package_id=package_id,
            require_abi_split=require_abi_split,
        )
        return {
            "version": version,
            "filename": filename,
            "filepath": str(dest),
            "format": "XAPK",
            "sizeBytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "signerSha256": signer_sha256,
            "abis": abis,
            "splits": splits,
        }

    # Case 2: apkeep produced a pre-packaged .apks bundle
    if apks_files:
        src = apks_files[0]
        filename = f"{safe_prefix}-{safe_version}.apks"
        dest = output_dir / filename
        shutil.copy2(src, dest)
        splits, signer_sha256, abis = inspect_bundle_archive(
            dest,
            package_id=package_id,
            require_abi_split=require_abi_split,
        )
        return {
            "version": version,
            "filename": filename,
            "filepath": str(dest),
            "format": "APKS",
            "sizeBytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "signerSha256": signer_sha256,
            "abis": abis,
            "splits": splits,
        }

    # Case 3: Single standalone APK -> strictly reject incomplete base APK that requires splits
    if len(apk_files) == 1:
        src = apk_files[0]
        info = inspect_apk(src)
        if info["requiresSplits"]:
            raise RuntimeError(
                f"Refusing to package incomplete single APK ({src.name}): "
                f"AndroidManifest.xml declares split requirements {info['splitMarkers']} "
                f"(abis={info['abis']}), but no split APKs were downloaded. "
                "Ensure apkeep is invoked with -o split_apk=true."
            )
        filename = f"{safe_prefix}-{safe_version}.apk"
        dest = output_dir / filename
        shutil.copy2(src, dest)
        signer_sha256 = extract_signer_sha256(dest)
        return {
            "version": version,
            "filename": filename,
            "filepath": str(dest),
            "format": "APK",
            "sizeBytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "signerSha256": signer_sha256,
            "abis": info["abis"],
            "splits": [],
        }

    # Case 4: Multiple split APKs -> package untouched original APKs into .apks archive
    # Normalize the base APK entry name inside .apks to base.apk (APK bytes & signature untouched)
    if len(apk_files) > 1:
        filename = f"{safe_prefix}-{safe_version}.apks"
        dest = output_dir / filename
        base_apk = pick_base_apk(apk_files, package_id=package_id)
        signer_sha256 = extract_signer_sha256(base_apk)

        ordered_entries: list[tuple[Path, str]] = [(base_apk, "base.apk")]
        for apk in apk_files:
            if apk == base_apk:
                continue
            ordered_entries.append((apk, apk.name))

        split_infos: list[dict[str, Any]] = []
        for apk_path, arcname in ordered_entries:
            info = inspect_apk(apk_path, display_name=arcname)
            split_infos.append(
                {
                    "name": info["name"],
                    "sizeBytes": info["sizeBytes"],
                    "abis": info["abis"],
                }
            )

        abis = validate_split_bundle(
            split_infos,
            has_base_apk=True,
            archive_name=filename,
            require_abi_split=require_abi_split,
        )

        with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_STORED) as zf:
            for apk_path, arcname in ordered_entries:
                zf.write(apk_path, arcname=arcname)

        return {
            "version": version,
            "filename": filename,
            "filepath": str(dest),
            "format": "APKS",
            "sizeBytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "signerSha256": signer_sha256,
            "abis": abis,
            "splits": split_infos,
        }

    raise RuntimeError(f"No .apk, .apks, or .xapk files found in {download_dir}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Package apkeep output, validate splits, and compute SHA-256 + signer fingerprint."
    )
    parser.add_argument("--download-dir", required=True, help="Directory with apkeep output")
    parser.add_argument("--output-dir", required=True, help="Directory to write release artifact")
    parser.add_argument("--version", required=True, help="App version string")
    parser.add_argument("--app-prefix", default="Notion", help="Artifact filename prefix")
    parser.add_argument("--package-id", default="notion.id", help="Android package ID")
    parser.add_argument(
        "--allow-no-abi-split",
        action="store_true",
        help="Allow split bundles without explicit ABI split (e.g. when native libs live in a static shared library)",
    )
    parser.add_argument(
        "--metadata-out",
        default="",
        help="Optional path to write release metadata JSON",
    )
    args = parser.parse_args()

    try:
        meta = prepare_release(
            Path(args.download_dir),
            Path(args.output_dir),
            args.version,
            app_prefix=args.app_prefix,
            package_id=args.package_id,
            require_abi_split=not args.allow_no_abi_split,
        )
    except Exception as exc:
        print(f"Error preparing release: {exc}", file=sys.stderr)
        return 1

    if args.metadata_out:
        out_path = Path(args.metadata_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    output_file = os.environ.get("GITHUB_OUTPUT")
    if output_file:
        with open(output_file, "a", encoding="utf-8") as fh:
            fh.write(f"filename={meta['filename']}\n")
            fh.write(f"filepath={meta['filepath']}\n")
            fh.write(f"format={meta['format']}\n")
            fh.write(f"sha256={meta['sha256']}\n")
            fh.write(f"signer_sha256={meta['signerSha256']}\n")

    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
