"""Discord notification and GitHub release services."""
import json
import re
import urllib.parse
import urllib.request

VERSION = "0.2.01"
REPOSITORY = "gatofile/roblox_death_alert_dc"
RELEASE_API = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"


def validate(url):
    parsed = urllib.parse.urlparse(url)
    parts = parsed.path.strip("/").split("/")
    if (parsed.scheme != "https" or parsed.netloc not in ("discord.com", "discordapp.com")
            or len(parts) != 4 or parts[:2] != ["api", "webhooks"] or not parts[2].isdigit() or not parts[3]):
        raise ValueError("Enter a valid Discord webhook URL")


def send(url, msg):
    validate(url)
    payload = json.dumps({"content": f"@everyone {msg}", "allowed_mentions": {"parse": ["everyone"]}}).encode()
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json", "User-Agent": "RobloxDeathAlert/"+VERSION}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as response:
        if not 200 <= response.status < 300:
            raise RuntimeError("Discord rejected the alert")


def version_tuple(version):
    if not isinstance(version, str) or not re.fullmatch(r"v?\d+\.\d+\.\d+", version):
        raise ValueError("Unrecognized release version")
    return tuple(int(part) for part in version.lstrip("v").split("."))


def newer_release(data, installed=VERSION):
    """Return a version and trusted EXE download URL if a newer stable release exists."""
    if data.get("draft") or data.get("prerelease"):
        return None
    tag = data.get("tag_name")
    latest = version_tuple(tag)
    if latest <= version_tuple(installed):
        return None
    name = f"RobloxDeathAlert-{tag.lstrip('v')}.exe"
    expected_url = f"https://github.com/{REPOSITORY}/releases/download/{tag}/{name}"
    for asset in data.get("assets", []):
        if asset.get("name") == name and asset.get("browser_download_url") == expected_url and asset.get("state") == "uploaded":
            return tag.lstrip("v"), expected_url
    raise ValueError("New release does not have a verified Windows download yet")


def check_update():
    req = urllib.request.Request(RELEASE_API, headers={"Accept":"application/vnd.github+json","User-Agent":"RobloxDeathAlert/"+VERSION})
    with urllib.request.urlopen(req, timeout=8) as response:
        return newer_release(json.load(response))
