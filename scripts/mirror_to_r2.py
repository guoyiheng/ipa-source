#!/usr/bin/env python3

import argparse
import hashlib
import json
import os
import re
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError


def original_url(url):
    parsed = urllib.parse.urlsplit(url)
    if parsed.path in ("/p", "/p.ipa"):
        query = urllib.parse.parse_qs(parsed.query)
        if query.get("u"):
            return query["u"][0]
    return url


def safe_filename(url):
    name = urllib.parse.unquote(urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1])
    return re.sub(r"[^A-Za-z0-9._+-]+", "_", name or "app.ipa")


def object_key(app, version, url):
    bundle_id = re.sub(r"[^A-Za-z0-9._-]+", "_", app.get("bundleIdentifier", "app"))
    version_name = re.sub(r"[^A-Za-z0-9._-]+", "_", str(version.get("version", "latest")))
    return f"apps/{bundle_id}/{version_name}/{safe_filename(url)}"


def object_size(client, bucket, key):
    try:
        return client.head_object(Bucket=bucket, Key=key)
    except ClientError as error:
        if error.response.get("Error", {}).get("Code") in ("404", "NoSuchKey", "NotFound"):
            return None
        raise


def download(url, destination, expected_size):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "altstore-r2-mirror/1.0",
            "Accept": "*/*",
        },
    )
    digest = hashlib.sha256()
    total = 0
    with urllib.request.urlopen(request, timeout=180) as response, open(destination, "wb") as output:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            output.write(chunk)
            digest.update(chunk)
            total += len(chunk)
    if expected_size and total != expected_size:
        raise RuntimeError(f"Size mismatch for {url}: expected {expected_size}, got {total}")
    return total, digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description="Mirror source IPAs to Cloudflare R2.")
    parser.add_argument("--source", default="apps.json")
    parser.add_argument("--output", default="apps.json")
    parser.add_argument("--public-base", default=os.environ.get("R2_PUBLIC_BASE", "https://dl.yiheng.run"))
    args = parser.parse_args()

    access_key = os.environ["R2_ACCESS_KEY_ID"]
    secret_key = os.environ["R2_SECRET_ACCESS_KEY"]
    endpoint = os.environ["R2_ENDPOINT"]
    bucket = os.environ.get("R2_BUCKET", "ipa-source")
    public_base = args.public_base.rstrip("/")

    client = boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name="auto",
        config=Config(signature_version="s3v4"),
    )

    source_path = Path(args.source)
    source = json.loads(source_path.read_text(encoding="utf-8"))

    for app in source.get("apps", []):
        versions = app.get("versions") or []
        if not versions:
            continue
        version = versions[0]
        source_url = original_url(version.get("downloadURL", ""))
        if not source_url:
            continue

        key = object_key(app, version, source_url)
        expected_size = int(version.get("size") or 0)
        existing = object_size(client, bucket, key)
        digest = None
        actual_size = expected_size

        if existing and (not expected_size or int(existing.get("ContentLength", 0)) == expected_size):
            actual_size = int(existing.get("ContentLength", 0))
            digest = (existing.get("Metadata") or {}).get("sha256")
            print(f"skip {app.get('name')}: {key}")
        else:
            with tempfile.TemporaryDirectory() as temp_dir:
                local_file = Path(temp_dir) / safe_filename(source_url)
                actual_size, digest = download(source_url, local_file, expected_size)
                client.upload_file(
                    str(local_file),
                    bucket,
                    key,
                    ExtraArgs={
                        "ContentType": "application/octet-stream",
                        "ContentDisposition": f'attachment; filename="{safe_filename(source_url)}"',
                        "CacheControl": "public, max-age=31536000, immutable",
                        "Metadata": {"sha256": digest},
                    },
                )
            print(f"upload {app.get('name')}: {key} ({actual_size} bytes)")

        url = f"{public_base}/{urllib.parse.quote(key, safe='/')}"
        version["downloadURL"] = url
        version["size"] = actual_size
        if digest:
            version["sha256"] = digest
        app["downloadURL"] = url
        app["size"] = actual_size

    output_path = Path(args.output)
    temporary_path = output_path.with_suffix(output_path.suffix + ".tmp")
    temporary_path.write_text(json.dumps(source, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary_path.replace(output_path)
    print(f"Wrote {output_path.resolve()}")


if __name__ == "__main__":
    main()
