"""Access the official Minecraft Java version manifest."""
from __future__ import annotations

import json
import urllib.request
from typing import Any

MANIFEST_URL = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"


def fetch_minecraft_versions(timeout: int = 15) -> list[dict[str, Any]]:
    """Return version entries from Mojang's official manifest."""
    request = urllib.request.Request(
        MANIFEST_URL,
        headers={"User-Agent": "StarLauncher/0.1 (version manifest reader)"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.loads(response.read().decode("utf-8"))

    versions = data.get("versions")
    if not isinstance(versions, list):
        raise ValueError("Official manifest did not contain a versions list")

    return [
        {
            "id": item["id"],
            "type": item["type"],
            "releaseTime": item.get("releaseTime", ""),
            "url": item["url"],
        }
        for item in versions
        if isinstance(item, dict) and all(key in item for key in ("id", "type", "url"))
    ]
