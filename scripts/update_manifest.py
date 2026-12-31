#!/usr/bin/env python3
"""Update web/latest.json with a newly synced release (merged APK + original APKS) and prune history to N versions."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def collect_entry_keys(item: dict[str, Any]) -> list[str]:
    keys: list[str] = []
    primary_key = item.get("r2Key")
    if isinstance(primary_key, str) and primary_key:
        keys.append(primary_key)
    bundle = item.get("originalBundle")
    if isinstance(bundle, dict):
        bundle_key = bundle.get("r2Key")
        if isinstance(bundle_key, str) and bundle_key:
            keys.append(bundle_key)
    shared_lib = item.get("sharedLibrary")
    if isinstance(shared_lib, dict):
        sl_key = shared_lib.get("r2Key")
        if isinstance(sl_key, str) and sl_key:
            keys.append(sl_key)
    return keys


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Update latest.json manifest and output pruned R2 object keys."
    )
    parser.add_argument("--manifest", default="web/latest.json", help="Path to latest.json")
    parser.add_argument("--metadata", required=True, help="Path to release metadata JSON")
    parser.add_argument("--package-id", default="notion.id", help="Android package ID")
    parser.add_argument("--app-name", default="Notion", help="Display app name")
    parser.add_argument(
        "--public-base-url",
        default="https://s3-store.flyooo.uk",
        help="Public R2 base URL",
    )
    parser.add_argument(
        "--r2-prefix",
        default="notion-apk/releases",
        help="R2 key prefix for release files",
    )
    parser.add_argument("--min-android", default="", help="Minimum Android version")
    parser.add_argument("--build-run-url", default="", help="GitHub Actions run URL")
    parser.add_argument("--keep", type=int, default=3, help="Number of versions to keep")
    parser.add_argument(
        "--pruned-keys-out",
        default="",
        help="Optional file to write pruned R2 keys (one per line)",
    )
    args = parser.parse_args()

    manifest_path = Path(args.manifest)
    meta = json.loads(Path(args.metadata).read_text(encoding="utf-8"))

    if manifest_path.exists():
        manifest: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))
    else:
        manifest = {
            "status": "pending",
            "packageId": args.package_id,
            "appName": args.app_name,
            "source": "Google Play",
            "publicBaseUrl": args.public_base_url,
            "detectedVersion": meta["version"],
            "updatedAt": "",
            "latest": None,
            "history": [],
        }

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    base_url = args.public_base_url.rstrip("/")
    r2_prefix = args.r2_prefix.strip("/")
    version = meta["version"]
    filename = meta["filename"]
    r2_key = f"{r2_prefix}/{version}/{filename}"
    sha_tag = str(meta.get("sha256", ""))[:8]
    download_url = f"{base_url}/{r2_key}?v={sha_tag}" if sha_tag else f"{base_url}/{r2_key}"

    entry: dict[str, Any] = {
        "version": version,
        "filename": filename,
        "format": meta["format"],
        "sizeBytes": int(meta["sizeBytes"]),
        "sha256": meta["sha256"],
        "signerSha256": meta.get("signerSha256", ""),
        "originalSignerSha256": meta.get("originalSignerSha256", ""),
        "buildRunUrl": args.build_run_url,
        "r2Key": r2_key,
        "downloadUrl": download_url,
        "syncedAt": now_iso,
        "minAndroid": args.min_android,
        "abis": meta.get("abis", []),
        "splits": meta.get("splits", []),
    }
    if meta.get("versionCode") is not None:
        entry["versionCode"] = int(meta["versionCode"])

    raw_bundle = meta.get("originalBundle")
    if isinstance(raw_bundle, dict) and raw_bundle.get("filename"):
        bundle_filename = str(raw_bundle["filename"])
        bundle_r2_key = f"{r2_prefix}/{version}/{bundle_filename}"
        bundle_sha_tag = str(raw_bundle.get("sha256", ""))[:8]
        bundle_dl_url = (
            f"{base_url}/{bundle_r2_key}?v={bundle_sha_tag}"
            if bundle_sha_tag
            else f"{base_url}/{bundle_r2_key}"
        )
        entry["originalBundle"] = {
            "filename": bundle_filename,
            "format": str(raw_bundle.get("format", "APKS")),
            "sizeBytes": int(raw_bundle["sizeBytes"]),
            "sha256": str(raw_bundle["sha256"]),
            "signerSha256": str(raw_bundle.get("signerSha256", "")),
            "r2Key": bundle_r2_key,
            "downloadUrl": bundle_dl_url,
        }

    raw_shared = meta.get("sharedLibrary")
    if isinstance(raw_shared, dict) and raw_shared.get("filename"):
        sl_filename = str(raw_shared["filename"])
        sl_r2_key = f"{r2_prefix}/{version}/{sl_filename}"
        sl_sha_tag = str(raw_shared.get("sha256", ""))[:8]
        sl_dl_url = (
            f"{base_url}/{sl_r2_key}?v={sl_sha_tag}"
            if sl_sha_tag
            else f"{base_url}/{sl_r2_key}"
        )
        entry["sharedLibrary"] = {
            "name": str(raw_shared.get("name", "TrichromeLibrary")),
            "packageId": str(raw_shared.get("packageId", "com.google.android.trichromelibrary")),
            "version": str(raw_shared.get("version", version)),
            "versionCode": int(raw_shared["versionCode"]) if raw_shared.get("versionCode") is not None else None,
            "requiredVersion": int(raw_shared["requiredVersion"]) if raw_shared.get("requiredVersion") is not None else None,
            "certDigest": str(raw_shared.get("certDigest", "")),
            "filename": sl_filename,
            "format": str(raw_shared.get("format", "APK")),
            "sizeBytes": int(raw_shared["sizeBytes"]),
            "sha256": str(raw_shared["sha256"]),
            "signerSha256": str(raw_shared.get("signerSha256", "")),
            "abis": raw_shared.get("abis", []),
            "r2Key": sl_r2_key,
            "downloadUrl": sl_dl_url,
        }

    existing_history: list[dict[str, Any]] = []
    if isinstance(manifest.get("history"), list):
        existing_history = [item for item in manifest["history"] if isinstance(item, dict)]

    # Deduplicate by version and collect any replaced keys
    replaced_items: list[dict[str, Any]] = []
    filtered_history: list[dict[str, Any]] = []
    for item in existing_history:
        if item.get("version") == version:
            replaced_items.append(item)
            continue
        filtered_history.append(item)

    new_history = [entry, *filtered_history]
    kept_history = new_history[: max(1, args.keep)]
    dropped = new_history[max(1, args.keep) :]

    kept_keys: set[str] = set()
    for item in kept_history:
        kept_keys.update(collect_entry_keys(item))

    pruned_keys: list[str] = []
    seen_pruned: set[str] = set()
    for item in [*replaced_items, *dropped]:
        for old_key in collect_entry_keys(item):
            if old_key not in kept_keys and old_key not in seen_pruned:
                pruned_keys.append(old_key)
                seen_pruned.add(old_key)

    manifest["status"] = "ready"
    manifest["packageId"] = args.package_id or manifest.get("packageId", "notion.id")
    manifest["appName"] = args.app_name or manifest.get("appName", "Notion")
    manifest["source"] = manifest.get("source", "Google Play")
    manifest["publicBaseUrl"] = base_url
    manifest["detectedVersion"] = version
    manifest["updatedAt"] = now_iso
    manifest["latest"] = entry
    manifest["history"] = kept_history

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    if args.pruned_keys_out:
        Path(args.pruned_keys_out).write_text(
            "\n".join(pruned_keys) + ("\n" if pruned_keys else ""),
            encoding="utf-8",
        )

    print(
        json.dumps(
            {
                "updated_version": version,
                "r2_key": r2_key,
                "bundle_r2_key": entry.get("originalBundle", {}).get("r2Key", ""),
                "shared_library_r2_key": entry.get("sharedLibrary", {}).get("r2Key", ""),
                "kept_versions": [item["version"] for item in kept_history],
                "pruned_keys": pruned_keys,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
