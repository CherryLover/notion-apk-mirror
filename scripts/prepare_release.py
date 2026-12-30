#!/usr/bin/env python3
"""Prepare apkeep download output for R2 upload and extract SHA-256 + signer cert fingerprint."""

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
    # Method 1: apksigner verify --print-certs (supports APK Signature Scheme v1/v2/v3/v4)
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

    # Method 2: keytool -printcert -jarfile <apk> (works for v1 JAR signatures)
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

        # Method 3: Extract META-INF/*.RSA|DSA|EC and inspect with keytool -printcert -file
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


def pick_base_apk(apk_files: list[Path]) -> Path:
    """Choose the primary base APK from a list of split APKs."""
    for candidate in apk_files:
        name = candidate.name.lower()
        if name == "base.apk" or name == "notion.id.apk":
            return candidate
    non_config = [p for p in apk_files if not p.name.lower().startswith("config.")]
    if non_config:
        return max(non_config, key=lambda p: p.stat().st_size)
    return max(apk_files, key=lambda p: p.stat().st_size)


def prepare_release(download_dir: Path, output_dir: Path, version: str) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_version = re.sub(r"[^0-9A-Za-z._-]", "_", version)

    xapk_files = sorted(download_dir.rglob("*.xapk"))
    apks_files = sorted(download_dir.rglob("*.apks"))
    apk_files = sorted(download_dir.rglob("*.apk"))

    # Case 1: apkeep produced an .xapk bundle
    if xapk_files:
        src = xapk_files[0]
        filename = f"Notion-{safe_version}.xapk"
        dest = output_dir / filename
        shutil.copy2(src, dest)
        splits: list[str] = []
        signer_sha256 = ""
        with zipfile.ZipFile(dest, "r") as zf:
            apk_members = sorted(n for n in zf.namelist() if n.lower().endswith(".apk"))
            splits = [Path(n).name for n in apk_members]
            if apk_members:
                with tempfile.TemporaryDirectory() as tmpdir:
                    extracted = []
                    for member in apk_members:
                        target = Path(tmpdir) / Path(member).name
                        target.write_bytes(zf.read(member))
                        extracted.append(target)
                    base_apk = pick_base_apk(extracted)
                    signer_sha256 = extract_signer_sha256(base_apk)
        return {
            "version": version,
            "filename": filename,
            "filepath": str(dest),
            "format": "XAPK",
            "sizeBytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "signerSha256": signer_sha256,
            "splits": splits,
        }

    # Case 2: apkeep produced a pre-packaged .apks bundle
    if apks_files:
        src = apks_files[0]
        filename = f"Notion-{safe_version}.apks"
        dest = output_dir / filename
        shutil.copy2(src, dest)
        splits = []
        signer_sha256 = ""
        with zipfile.ZipFile(dest, "r") as zf:
            apk_members = sorted(n for n in zf.namelist() if n.lower().endswith(".apk"))
            splits = [Path(n).name for n in apk_members]
            if apk_members:
                with tempfile.TemporaryDirectory() as tmpdir:
                    extracted = []
                    for member in apk_members:
                        target = Path(tmpdir) / Path(member).name
                        target.write_bytes(zf.read(member))
                        extracted.append(target)
                    base_apk = pick_base_apk(extracted)
                    signer_sha256 = extract_signer_sha256(base_apk)
        return {
            "version": version,
            "filename": filename,
            "filepath": str(dest),
            "format": "APKS",
            "sizeBytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "signerSha256": signer_sha256,
            "splits": splits,
        }

    # Case 3: Single standalone APK
    if len(apk_files) == 1:
        src = apk_files[0]
        filename = f"Notion-{safe_version}.apk"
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
            "splits": [],
        }

    # Case 4: Multiple split APKs -> package untouched original APKs into .apks archive
    if len(apk_files) > 1:
        filename = f"Notion-{safe_version}.apks"
        dest = output_dir / filename
        base_apk = pick_base_apk(apk_files)
        signer_sha256 = extract_signer_sha256(base_apk)
        splits = [p.name for p in apk_files]
        with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_STORED) as zf:
            for apk in apk_files:
                zf.write(apk, arcname=apk.name)
        return {
            "version": version,
            "filename": filename,
            "filepath": str(dest),
            "format": "APKS",
            "sizeBytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "signerSha256": signer_sha256,
            "splits": splits,
        }

    raise RuntimeError(f"No .apk, .apks, or .xapk files found in {download_dir}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Package apkeep output and compute SHA-256 + signer fingerprint."
    )
    parser.add_argument("--download-dir", required=True, help="Directory with apkeep output")
    parser.add_argument("--output-dir", required=True, help="Directory to write release artifact")
    parser.add_argument("--version", required=True, help="App version string")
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
