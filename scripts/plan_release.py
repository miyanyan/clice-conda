"""Select official stable archives and the Conda platforms still to publish."""

import json
import os
import re
import subprocess
from datetime import datetime
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen


UPSTREAM = "clice-io/clice"
PLATFORMS = [
    ("linux-64", "ubuntu-24.04", "x86_64-unknown-linux-gnu.tar.gz"),
    ("linux-aarch64", "ubuntu-24.04-arm", "aarch64-unknown-linux-gnu.tar.gz"),
    ("osx-64", "macos-15-intel", "x86_64-apple-darwin.tar.gz"),
    ("osx-arm64", "macos-15", "aarch64-apple-darwin.tar.gz"),
    ("win-64", "windows-2025", "x86_64-w64-mingw32.zip"),
    ("win-arm64", "windows-11-arm", "aarch64-w64-mingw32.zip"),
]


def is_published(channel, subdir, version, build):
    url = f"https://prefix.dev/{quote(channel)}/{subdir}/repodata.json"
    request = Request(url, headers={"User-Agent": "clice-conda/1.0 (https://github.com/miyanyan/clice-conda)"})
    try:
        with urlopen(request, timeout=30) as response:
            records = json.load(response).get("packages.conda", {})
    except HTTPError as error:
        if error.code == 404:  # A new channel can have no index for this platform yet.
            return False
        raise
    return any(
        record["name"] == "clice" and record["version"] == version
        and record["build_number"] >= build
        for record in records.values()
    )


def main():
    tag = os.environ.get("RELEASE_TAG", "")
    if tag and not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise SystemExit("Expected a stable release tag such as v1.0.0")
    endpoint = f"tags/{tag}" if tag else "latest"
    release = json.loads(subprocess.check_output(
        ["gh", "api", f"repos/{UPSTREAM}/releases/{endpoint}"]
    ))
    match = re.fullmatch(r"v(\d+\.(\d+)\.\d+)", release["tag_name"])
    if release["draft"] or release["prerelease"] or not match or int(match[2]) % 2:
        raise SystemExit(f"{release['tag_name']} is not a published stable clice release")
    version = match[1]
    build = int(os.environ.get("BUILD_NUMBER") or "0")
    if build < 0:
        raise SystemExit("The build number must be non-negative")
    channel = os.environ.get("PREFIX_CHANNEL", "")
    publish = os.environ.get("PUBLISH") == "true"
    if publish and not channel:
        raise SystemExit("Set the PREFIX_CHANNEL repository variable before publishing")

    assets = {asset["name"]: asset for asset in release["assets"]}
    matrix = []
    for subdir, runner, suffix in PLATFORMS:
        if publish and is_published(channel, subdir, version, build):
            print(f"{subdir}: clice {version} build {build} or newer is already indexed")
            continue
        asset = assets[f"clice-{version}.{suffix}"]
        digest = re.fullmatch(r"sha256:([a-f0-9]{64})", asset.get("digest") or "")
        if not digest:
            raise SystemExit(f"Missing SHA-256 for {asset['name']}")
        matrix.append(dict(subdir=subdir, runner=runner, url=asset["browser_download_url"], sha256=digest[1]))

    timestamp = datetime.fromisoformat(release["published_at"].replace("Z", "+00:00"))
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        print(f"version={version}", f"build={build}", f"epoch={int(timestamp.timestamp())}",
              f"matrix={json.dumps(matrix)}", sep="\n", file=output)
    print(f"clice {version} build {build}: {len(matrix)} platform(s) to package")


if __name__ == "__main__":
    main()
