#!/usr/bin/env python3
"""Resolve the latest Soundscaper Linux x64 .deb and pin it.

Source of truth: GitHub API for LeoWattenberg/Soundscaper releases. Every
published Soundscaper release so far is a release candidate marked as a
prerelease, so the newest non-draft release is used on purpose. The .deb
carries the Electron app, codecs and native hosts; it is pinned as extra-data
by URL, SHA-256 and size. When the tag or URL changes (or --force is passed),
rewrite the managed block, VERSION and the AppStream release entry.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
import urllib.request

UPSTREAM = "LeoWattenberg/Soundscaper"
API_URL = f"https://api.github.com/repos/{UPSTREAM}/releases?per_page=10"
BEGIN = "      # BEGIN MANAGED EXTRA-DATA"
END = "      # END MANAGED EXTRA-DATA"
USER_AGENT = "soundscaper-flatpak-publisher"
MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}

HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": USER_AGENT,
}
token = os.environ.get("GITHUB_TOKEN")
if token:
    HEADERS["Authorization"] = f"Bearer {token}"


def set_output(key: str, value: str) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"{key}={value}\n")
    print(f"{key}={value}")


def fetch_json(url: str):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def render_block(asset: dict) -> str:
    url = asset["browser_download_url"]
    size = int(asset["size"])
    digest = asset.get("digest") or ""
    if not digest.startswith("sha256:"):
        raise SystemExit(f"resolve-release: no sha256 digest for {asset.get('name')}")
    sha256 = digest.split(":", 1)[1]
    if not re.fullmatch(r"[0-9a-f]{64}", sha256):
        raise SystemExit(f"resolve-release: invalid sha256 digest: {digest!r}")
    if not url.startswith("https://") or size <= 0:
        raise SystemExit(f"resolve-release: invalid metadata for {asset.get('name')}")
    return "\n".join(
        [
            BEGIN,
            "      # Managed by scripts/resolve-release.py from the publish workflow: official",
            "      # Soundscaper Linux x64 .deb (Electron app + codecs + native hosts), URL + SHA-256 + size pinned.",
            "      - type: extra-data",
            "        filename: soundscaper.deb",
            "        only-arches:",
            "          - x86_64",
            f"        url: {url}",
            f"        sha256: {sha256}",
            f"        size: {size}",
            END,
        ]
    )


def metainfo_release(tag: str, published: str) -> tuple[str, str]:
    """Turn 'Soundscaper-rc.2026.Dec.13.e' into AppStream version/date."""
    match = re.search(r"(\d{4})\.([A-Za-z]{3})\.(\d{1,2})\.([A-Za-z0-9]+)", tag)
    if match:
        year, mon_name, day, suffix = match.groups()
        month = MONTHS.get(mon_name.lower())
        if month:
            try:
                date = f"{int(year):04d}-{month:02d}-{int(day):02d}"
                return f"{int(year):04d}.{month:02d}.{int(day):02d}.{suffix}", date
            except ValueError:
                pass
    return tag, published


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="org.soundscaper.desktop.yml")
    parser.add_argument("--version-file", default="VERSION")
    parser.add_argument("--metainfo", default="org.soundscaper.desktop.metainfo.xml")
    parser.add_argument("--api-url", default=API_URL)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    releases = fetch_json(args.api_url)
    if not isinstance(releases, list):
        raise SystemExit("resolve-release: unexpected GitHub API response")
    release = next(
        (r for r in releases if isinstance(r, dict) and not r.get("draft") and r.get("tag_name")),
        None,
    )
    if release is None:
        raise SystemExit("resolve-release: no published release found")
    tag = str(release["tag_name"]).strip()
    if not re.fullmatch(r"[0-9A-Za-z._-]+", tag):
        raise SystemExit(f"resolve-release: unexpected release tag: {tag!r}")

    asset_name = f"{tag}-linux-x64.deb"
    assets = {a.get("name"): a for a in release.get("assets", []) if isinstance(a, dict)}
    asset = assets.get(asset_name)
    if asset is None:
        names = ", ".join(sorted(k for k in assets if k and k.endswith(".deb")))
        raise SystemExit(f"resolve-release: {tag} has no {asset_name} (found .deb: {names or 'none'})")
    new_block = render_block(asset)

    manifest_path = pathlib.Path(args.manifest)
    manifest = manifest_path.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.DOTALL)
    if not pattern.search(manifest):
        raise SystemExit(f"resolve-release: managed block not found in {manifest_path}")
    updated_manifest = pattern.sub(lambda _m: new_block, manifest, count=1)

    version_path = pathlib.Path(args.version_file)
    current = version_path.read_text(encoding="utf-8").strip() if version_path.exists() else ""
    set_output("version", tag)
    if tag == current and updated_manifest == manifest and not args.force:
        set_output("changed", "false")
        print(f"Soundscaper {tag} is already pinned; nothing to do.")
        return 0

    manifest_path.write_text(updated_manifest, encoding="utf-8")
    version_path.write_text(tag + "\n", encoding="utf-8")

    published = (release.get("published_at") or "")[:10]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", published):
        published = ""
    meta_version, meta_date = metainfo_release(tag, published)
    if not meta_date:
        meta_date = "2026-01-01"
    metainfo_path = pathlib.Path(args.metainfo)
    if metainfo_path.exists():
        metainfo = metainfo_path.read_text(encoding="utf-8")
        updated_meta = re.sub(
            r'<release version="[^"]*" date="[^"]*"/>',
            f'<release version="{meta_version}" date="{meta_date}"/>',
            metainfo,
            count=1,
        )
        if updated_meta != metainfo:
            metainfo_path.write_text(updated_meta, encoding="utf-8")

    set_output("changed", "true")
    print(f"Pinned Soundscaper {tag} ({meta_version}, {meta_date})")
    print(f"url={asset['browser_download_url']}")
    print(f"size={asset['size']} digest={asset.get('digest')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
