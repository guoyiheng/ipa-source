#!/usr/bin/env python3

import argparse
import copy
import fnmatch
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path


API = "https://api.github.com"
HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "altstore-source-builder/1.0",
}

PROXY_BASE = os.environ.get("PROXY_BASE", "https://ipa.yiheng.run/p.ipa?u=").strip()

TOKEN = os.environ.get("GITHUB_TOKEN")
if TOKEN:
    HEADERS["Authorization"] = f"Bearer {TOKEN}"


def proxify(url):
    if not url or not PROXY_BASE:
        return url
    if str(url).startswith(PROXY_BASE):
        return url
    return PROXY_BASE + urllib.parse.quote(str(url), safe="")


def normalize_tint(value):
    if not value:
        return value
    value = str(value).strip()
    return value if value.startswith("#") else "#" + value


def remote_size(url):
    if not url:
        return None
    candidates = [url]
    proxied = proxify(url)
    if proxied and proxied != url:
        candidates.append(proxied)
    headers = {
        "User-Agent": "altstore-source-builder/1.0",
        "Accept": "*/*",
    }
    for candidate in candidates:
        try:
            request = urllib.request.Request(candidate, method="HEAD", headers=headers)
            with urllib.request.urlopen(request, timeout=15) as response:
                value = response.headers.get("Content-Length")
                if value and value.isdigit() and int(value) > 0:
                    return int(value)
        except Exception:
            pass
        try:
            request = urllib.request.Request(candidate, headers={**headers, "Range": "bytes=0-0"})
            with urllib.request.urlopen(request, timeout=15) as response:
                value = response.headers.get("Content-Range")
                if value and "/" in value:
                    total = value.rsplit("/", 1)[1]
                    if total.isdigit() and int(total) > 0:
                        return int(total)
        except Exception:
            pass
    return None


def apply_proxy(app):
    for key in ("downloadURL", "iconURL"):
        if app.get(key):
            app[key] = proxify(app[key])
    for version in app.get("versions") or []:
        for key in ("downloadURL", "iconURL"):
            if version.get(key):
                version[key] = proxify(version[key])
    if app.get("screenshotURLs"):
        app["screenshotURLs"] = [proxify(url) for url in app["screenshotURLs"]]


def get_json(url):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def get_release(repo, tag=None):
    suffix = f"/releases/tags/{tag}" if tag else "/releases/latest"
    return get_json(f"{API}/repos/{repo}{suffix}")


def pick_asset(release, pattern):
    for asset in release.get("assets", []):
        if fnmatch.fnmatchcase(asset.get("name", ""), pattern):
            return asset
    names = ", ".join(asset.get("name", "?") for asset in release.get("assets", []))
    raise RuntimeError(f"Asset {pattern!r} not found in release. Available: {names}")


def normalize_date(value):
    if not value:
        return None
    value = str(value)
    if re.match(r"^\d{4}-\d{2}-\d{2}$", value):
        return value
    if re.match(r"^\d{4}-\d{1,2}-\d{1,2}$", value):
        year, month, day = value.split("-")
        return f"{int(year):04d}-{int(month):02d}-{int(day):02d}"
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return value[:10]


def sha256_from_asset(asset):
    digest = asset.get("digest") or ""
    return digest.removeprefix("sha256:") if digest.startswith("sha256:") else None


def make_version(version, build, date, description, url, size, sha256=None, min_os=None):
    item = {
        "version": str(version),
        "date": normalize_date(date),
        "localizedDescription": description,
        "downloadURL": url,
        "size": size,
    }
    if build:
        item["buildNumber"] = str(build)
        item["buildVersion"] = str(build)
    if sha256:
        item["sha256"] = sha256
    if min_os:
        item["minOSVersion"] = str(min_os)
    return item


def make_app(name, bundle_id, developer, subtitle, description, icon_url, tint, category, latest, screenshots=None):
    app = {
        "name": name,
        "bundleIdentifier": bundle_id,
        "developerName": developer,
        "subtitle": subtitle,
        "localizedDescription": description,
        "iconURL": icon_url,
        "tintColor": tint,
        "category": category,
        "version": latest["version"],
        "versionDate": latest["date"],
        "versionDescription": latest.get("localizedDescription", ""),
        "downloadURL": latest["downloadURL"],
        "size": latest.get("size"),
        "versions": [latest],
    }
    if screenshots:
        app["screenshotURLs"] = screenshots
    return app


def build_neofreebird():
    source = get_json("https://raw.githubusercontent.com/NeoFreeBird/app/v7/resources/AltSource-X.json")
    app = copy.deepcopy(source["apps"][0])
    versions = app.get("versions") or []
    if not versions:
        raise RuntimeError("NeoFreeBird AltSource-X.json has no versions")
    for version in versions:
        version["date"] = normalize_date(version.get("date"))
    latest = versions[0]
    app["version"] = latest.get("version", "")
    app["versionDate"] = latest.get("date")
    app["versionDescription"] = latest.get("localizedDescription", "")
    app["downloadURL"] = latest.get("downloadURL", "")
    app["size"] = latest.get("size")
    app["screenshotURLs"] = app.pop("screenshots", [])
    app["versions"] = versions
    app["name"] = "NeoFreeBird (X)"
    return app


def build_piliplus():
    release = get_release("bggRGjQaUbCoE/PiliPlus")
    asset = pick_asset(release, "PiliPlus_ios_*.ipa")
    match = re.search(r"PiliPlus_ios_(?P<version>[^+]+)\+(?P<build>\d+)\.ipa$", asset["name"])
    version = match.group("version") if match else release["tag_name"].lstrip("v")
    build = match.group("build") if match else ""
    latest = make_version(
        version,
        build,
        release.get("published_at"),
        release.get("body", "")[:2500],
        asset["browser_download_url"],
        asset.get("size"),
        sha256_from_asset(asset),
    )
    return make_app(
        "PiliPlus",
        "com.example.piliplus",
        "bggRGjQaUbCoE",
        "Bilibili 第三方客户端",
        "使用 Flutter 开发的 Bilibili 第三方客户端，支持 iOS、iPad、Android、Windows 和 Linux。",
        "https://raw.githubusercontent.com/bggRGjQaUbCoE/PiliPlus/main/assets/images/logo/logo.png",
        "#FB7299",
        "entertainment",
        latest,
    )


def build_swipt():
    altstore_url = "https://github.com/swipt-automation/swipt/releases/download/nightly/altstore.json"
    source = get_json(altstore_url)
    app = copy.deepcopy(source["apps"][0])
    versions = app.get("versions") or []
    if not versions:
        raise RuntimeError("Swipt altstore.json has no versions")
    latest = versions[0]
    latest["date"] = normalize_date(latest.get("date"))
    if latest.get("buildVersion") and "buildNumber" not in latest:
        latest["buildNumber"] = latest["buildVersion"]
    app["version"] = latest.get("version", "")
    app["versionDate"] = latest.get("date")
    app["versionDescription"] = latest.get("localizedDescription", "")
    app["downloadURL"] = latest.get("downloadURL", "")
    app["size"] = latest.get("size")
    app["subtitle"] = "iOS automation platform"
    app["tintColor"] = app.get("tintColor", "#0A84FF")
    app["category"] = app.get("category", "utilities")
    app["versions"] = versions
    return app


def build_eevee():
    source = get_json(
        "https://raw.githubusercontent.com/SideloadLabs/SideloasLabs-AltSource/refs/heads/main/apps.json"
    )
    app = next((item for item in source.get("apps", []) if item.get("name") == "EeveeSpotifyReincarnated"), None)
    if app is None:
        raise RuntimeError("EeveeSpotifyReincarnated (non-patched) not found in SideloadLabs source")
    app = copy.deepcopy(app)
    versions = app.get("versions") or []
    if not versions:
        raise RuntimeError("EeveeSpotifyReincarnated source has no versions")
    latest = versions[0]
    latest["date"] = normalize_date(latest.get("date"))
    app["version"] = latest.get("version", app.get("version", ""))
    app["versionDate"] = latest.get("date")
    app["versionDescription"] = latest.get("localizedDescription", app.get("versionDescription", ""))
    app["downloadURL"] = latest.get("downloadURL", app.get("downloadURL", ""))
    app["size"] = latest.get("size", app.get("size"))
    app["subtitle"] = "Spotify 9.2.2 + EeveeSpotify 7.5.1 (Unpatched)"
    app["category"] = "music"
    app["versions"] = versions
    return app


def main():
    global PROXY_BASE

    parser = argparse.ArgumentParser(description="Build an AltStore source for LiveContainer.")
    parser.add_argument("--output", default="apps.json", help="Output JSON path")
    parser.add_argument("--source-url", default=os.environ.get("SOURCE_URL"), help="Final public URL of this JSON")
    parser.add_argument("--proxy-base", default=os.environ.get("PROXY_BASE"), help="Download proxy base URL")
    args = parser.parse_args()

    if args.proxy_base is not None:
        PROXY_BASE = args.proxy_base.strip()

    apps = [
        build_neofreebird(),
        build_piliplus(),
        build_swipt(),
        build_eevee(),
    ]

    source = {
        "name": "我的 IPA 源",
        "identifier": "com.custom.sideloadsource",
        "subtitle": "NeoFreeBird、PiliPlus、Swipt、EeveeSpotify",
        "description": "个人使用的 AltStore / LiveContainer 源。",
        "iconURL": "https://avatars.githubusercontent.com/u/223575074?v=4",
        "tintColor": "#0A84FF",
        "apps": apps,
    }
    for app in apps:
        if app.get("tintColor"):
            app["tintColor"] = normalize_tint(app["tintColor"])
        versions = app.get("versions") or []
        for version in versions:
            size = remote_size(version.get("downloadURL"))
            if size:
                version["size"] = size
        if versions and versions[0].get("size"):
            app["size"] = versions[0]["size"]
        apply_proxy(app)
    if source.get("iconURL"):
        source["iconURL"] = proxify(source["iconURL"])
    if source.get("tintColor"):
        source["tintColor"] = normalize_tint(source["tintColor"])
    if args.source_url:
        source["sourceURL"] = args.source_url

    output = Path(args.output)
    output.write_text(json.dumps(source, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {output.resolve()} with {len(apps)} apps")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
