"""Camoucat, a stealth Firefox, as a fetch method for changedetection.io."""

import os

from changedetectionio.plugin_api import hookimpl

# changedetection.io only resolves fetcher names that start with html_
FETCHER_NAME = "html_camoucat"


@hookimpl
def register_content_fetcher():
    # imported here: it subclasses a core fetcher, which can't be imported while plugins load
    from .fetcher import fetcher

    return FETCHER_NAME, fetcher


@hookimpl
def fetcher_status_icon(fetcher_name):
    if fetcher_name != FETCHER_NAME:
        return None
    return {
        "group": "plugin",
        "filename": "camoucat.svg",
        "alt": "Camoucat",
        "title": "Fetched with Camoucat",
        "style": "height: 1em;",
    }


@hookimpl
def plugin_static_path():
    return os.path.join(os.path.dirname(__file__), "static")
