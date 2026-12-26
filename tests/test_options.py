import importlib.util
from pathlib import Path

import pytest

# loaded by path: the package itself imports changedetection.io, which is not installed here
spec = importlib.util.spec_from_file_location(
    "options", Path(__file__).parents[1] / "changedetectionio_camoucat" / "options.py"
)
options = importlib.util.module_from_spec(spec)
spec.loader.exec_module(options)


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for name in ("HEADLESS", "HUMANIZE", "GEOIP", "TELEMETRY", "BLOCK_IMAGES", "OS"):
        monkeypatch.delenv(f"CAMOUCAT_{name}", raising=False)


def test_defaults_send_nothing_and_look_nothing_up():
    assert options.launch_options() == {
        "headless": True,
        "humanize": False,
        "geoip": False,
        "telemetry": False,
    }


def test_an_empty_variable_keeps_the_default(monkeypatch):
    monkeypatch.setenv("CAMOUCAT_HEADLESS", "")
    assert options.launch_options()["headless"] is True


def test_variables(monkeypatch):
    monkeypatch.setenv("CAMOUCAT_HEADLESS", "false")
    monkeypatch.setenv("CAMOUCAT_HUMANIZE", "true")
    monkeypatch.setenv("CAMOUCAT_GEOIP", "1")
    monkeypatch.setenv("CAMOUCAT_BLOCK_IMAGES", "yes")
    monkeypatch.setenv("CAMOUCAT_OS", "windows, macos")
    launch = options.launch_options({"server": "http://proxy:1"})
    assert launch["headless"] is False
    assert launch["humanize"] is True
    assert launch["geoip"] is True
    assert launch["block_images"] is True
    assert launch["os"] == ["windows", "macos"]
    assert launch["proxy"] == {"server": "http://proxy:1"}


def test_without_credentials():
    proxy = {"server": "http://user:p%40ss@host:823", "username": "user", "password": "p@ss"}
    assert options.without_credentials(proxy)["server"] == "http://host:823"
    assert options.without_credentials({"server": "http://host:823"}) == {
        "server": "http://host:823"
    }
    assert options.without_credentials(None) is None


def test_redact():
    text = "failed: http://user:p@ss@host:823/ and socks5://a:b@other"
    assert options.redact(text) == "failed: http://***@host:823/ and socks5://***@other"
