from changedetection_camofox.common import camoucat_launch_kwargs, env_bool, proxy_url_to_dict


def test_proxy_url_to_dict_splits_auth():
    assert proxy_url_to_dict("http://user:pass@example.com:823") == {
        "server": "http://example.com:823",
        "username": "user",
        "password": "pass",
    }


def test_env_bool(monkeypatch):
    monkeypatch.setenv("X", "false")
    assert env_bool("X", True) is False
    monkeypatch.setenv("X", "yes")
    assert env_bool("X", False) is True


def test_proxy_url_to_dict_decodes_credentials():
    proxy = proxy_url_to_dict("http://user:p%40ss%23word@example.com:823")
    assert proxy["password"] == "p@ss#word"


def test_geoip_is_off_unless_enabled(monkeypatch):
    monkeypatch.delenv("CAMOUFOX_GEOIP", raising=False)
    monkeypatch.delenv("CAMOUCAT_GEOIP", raising=False)
    assert camoucat_launch_kwargs()["geoip"] is False


def test_old_camoufox_variables_still_work_and_new_ones_win(monkeypatch):
    monkeypatch.delenv("CAMOUCAT_GEOIP", raising=False)
    monkeypatch.setenv("CAMOUFOX_GEOIP", "true")
    assert camoucat_launch_kwargs()["geoip"] is True
    monkeypatch.setenv("CAMOUCAT_GEOIP", "false")
    assert camoucat_launch_kwargs()["geoip"] is False
