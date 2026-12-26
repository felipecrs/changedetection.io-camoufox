"""Camoucat launch options from the CAMOUCAT_* environment variables."""

from __future__ import annotations

import os
import re
from typing import Any


def env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() not in {"", "0", "false", "no", "off"}


def launch_options(proxy: dict[str, str] | None = None) -> dict[str, Any]:
    virtual = os.getenv("CAMOUCAT_HEADLESS", "").strip().lower() == "virtual"
    options: dict[str, Any] = {
        "headless": "virtual" if virtual else env_bool("CAMOUCAT_HEADLESS", True),
        "humanize": env_bool("CAMOUCAT_HUMANIZE"),
        # always passed: left out, camoucat looks up the IP behind any proxy and sends telemetry
        "geoip": env_bool("CAMOUCAT_GEOIP"),
        "telemetry": env_bool("CAMOUCAT_TELEMETRY"),
    }
    if proxy:
        options["proxy"] = proxy
    if env_bool("CAMOUCAT_BLOCK_IMAGES"):
        options["block_images"] = True
    systems = [s.strip() for s in os.getenv("CAMOUCAT_OS", "").split(",") if s.strip()]
    if systems:
        options["os"] = systems
    return options


def without_credentials(proxy: dict[str, str] | None) -> dict[str, str] | None:
    """Playwright takes the username and password as their own fields, not in the server URL."""
    if not proxy or not proxy.get("username"):
        return proxy
    scheme, separator, address = proxy["server"].rpartition("://")
    return {**proxy, "server": scheme + separator + address.rpartition("@")[2]}


def redact(text: str) -> str:
    """Take the credentials out of every URL in a message."""
    return re.sub(r"://[^/\s]+@", "://***@", text)
