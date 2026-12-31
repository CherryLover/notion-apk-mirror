#!/usr/bin/env python3
"""Fetch latest Notion Android version from Google Play and compare with web/latest.json."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

PLAY_STORE_URL = "https://play.google.com/store/apps/details?id={package_id}&hl=en&gl=US"
CHROME_VERSIONHISTORY_URL = (
    "https://versionhistory.googleapis.com/v1/chrome/platforms/android/"
    "channels/stable/versions?pageSize=1"
)
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


def fetch_play_store_html(package_id: str, timeout: int = 20) -> str:
    url = PLAY_STORE_URL.format(package_id=package_id)
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def parse_version_info(html: str) -> dict[str, str]:
    """Extract version name and minimum Android version from Google Play HTML."""
    # Pattern 1: Primary AF_initDataCallback ds:5 structure:
    # [[["0.6.4499"]],[[[36]],[[[26,"8.0"]]]]]
    primary = re.search(
        r'\[\[\["([0-9]+(?:\.[0-9]+){1,4}(?:[-+][0-9A-Za-z._-]+)?)"\]\]'
        r'\s*,\s*\[\[\[\d+\]\]\s*,\s*\[\[\[\d+\s*,\s*"([^"]+)"\]\]\]\]',
        html,
    )
    if primary:
        return {
            "version": primary.group(1),
            "min_android": primary.group(2),
        }

    # Pattern 2: Fallback without nested SDK version tuple
    fallback = re.search(
        r'\[\[\["([0-9]+(?:\.[0-9]+){1,4})"\]\]\s*,\s*\[\[\[\d+\]\]',
        html,
    )
    if fallback:
        return {
            "version": fallback.group(1),
            "min_android": "",
        }

    # Pattern 3: Generic "Current Version" / softwareVersion fallback
    meta = re.search(r'"softwareVersion"\s*:\s*"([^"]+)"', html)
    if meta:
        return {
            "version": meta.group(1),
            "min_android": "",
        }

    raise RuntimeError("Failed to parse app version from Google Play HTML.")


def fetch_chrome_stable_version(timeout: int = 20) -> dict[str, str]:
    """Fetch latest Chrome Android stable version from Google's official VersionHistory API."""
    req = urllib.request.Request(
        CHROME_VERSIONHISTORY_URL,
        headers={"User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    versions = payload.get("versions")
    if isinstance(versions, list) and versions and versions[0].get("version"):
        return {
            "version": str(versions[0]["version"]).strip(),
            "min_android": "",
        }
    raise RuntimeError("Failed to parse Chrome version from VersionHistory API.")


def fetch_latest_version_info(package_id: str, timeout: int = 20) -> dict[str, str]:
    if package_id == "com.android.chrome":
        return fetch_chrome_stable_version(timeout=timeout)
    html = fetch_play_store_html(package_id, timeout=timeout)
    return parse_version_info(html)


def load_current_version(manifest_path: Path) -> str:
    if not manifest_path.exists():
        return ""
    try:
        data: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ""
    latest = data.get("latest")
    if isinstance(latest, dict) and latest.get("version"):
        return str(latest["version"]).strip()
    return ""


def write_github_outputs(outputs: dict[str, str]) -> None:
    output_file = os.environ.get("GITHUB_OUTPUT")
    if not output_file:
        return
    with open(output_file, "a", encoding="utf-8") as fh:
        for key, value in outputs.items():
            fh.write(f"{key}={value}\n")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check latest Google Play version for an Android package."
    )
    parser.add_argument("--package-id", default="notion.id", help="Android package ID")
    parser.add_argument(
        "--manifest",
        default="web/latest.json",
        help="Path to local latest.json manifest",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force sync even when version matches current manifest",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Print structured JSON output",
    )
    args = parser.parse_args()

    try:
        info = fetch_latest_version_info(args.package_id)
    except (urllib.error.URLError, TimeoutError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"Error fetching Google Play version: {exc}", file=sys.stderr)
        return 1

    latest_version = info["version"]
    min_android = info["min_android"]
    current_version = load_current_version(Path(args.manifest))
    needs_update = args.force or (latest_version != current_version)

    result = {
        "package_id": args.package_id,
        "latest_version": latest_version,
        "min_android": min_android,
        "current_version": current_version,
        "needs_update": needs_update,
        "forced": args.force,
    }

    write_github_outputs(
        {
            "latest_version": latest_version,
            "min_android": min_android,
            "current_version": current_version,
            "needs_update": "true" if needs_update else "false",
        }
    )

    if args.as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(
            f"package={args.package_id} latest={latest_version} "
            f"current={current_version or 'none'} needs_update={needs_update}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
