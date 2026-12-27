#!/usr/bin/env python3
"""Create trusted latest.json metadata for full APK and optional delta assets."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def github_https(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme == "https" and parsed.netloc == "github.com" and not parsed.username


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", required=True, type=Path)
    parser.add_argument("--target-apk", required=True, type=Path)
    parser.add_argument("--apk-url", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--patch", type=Path)
    parser.add_argument("--patch-url")
    parser.add_argument("--old-apk", type=Path)
    parser.add_argument("--from-version-code", type=int)
    args = parser.parse_args()

    if not github_https(args.apk_url):
        raise SystemExit("--apk-url must be a GitHub HTTPS release asset URL")
    data = json.loads(args.template.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit("template must be a JSON object")
    data["apkUrl"] = args.apk_url
    data["apkSha256"] = sha256(args.target_apk)
    data["patches"] = []

    delta_args = (args.patch, args.patch_url, args.old_apk, args.from_version_code)
    if any(value is not None for value in delta_args):
        if not all(value is not None for value in delta_args):
            raise SystemExit("delta metadata requires --patch, --patch-url, --old-apk and --from-version-code")
        if not github_https(args.patch_url):
            raise SystemExit("--patch-url must be a GitHub HTTPS release asset URL")
        if args.from_version_code >= int(data["versionCode"]):
            raise SystemExit("from-version-code must be lower than target versionCode")
        data["patches"] = [{
            "fromVersionCode": args.from_version_code,
            "toVersionCode": int(data["versionCode"]),
            "patchUrl": args.patch_url,
            "patchSha256": sha256(args.patch),
            "oldApkSha256": sha256(args.old_apk),
            "targetApkSha256": data["apkSha256"],
        }]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
