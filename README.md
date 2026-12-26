# <img src="changedetectionio_camoucat/static/camoucat.svg" alt="" width="28"> changedetection.io-camoucat

A [changedetection.io](https://github.com/dgtlmoon/changedetection.io) plugin that fetches pages with [Camoucat](https://github.com/daijro/camoucat), the stealth Firefox [formerly called Camoufox](https://camoubrowser.com/blog/2026-12-08-camoufox-is-becoming-camoucat/), running inside the changedetection.io container.

It adds one fetch method, **Camoucat - stealth Firefox** (`html_camoucat`), with screenshots, the Visual Selector, Browser Steps and custom JavaScript. Camoucat runs your JavaScript apart from the page's own scripts: it can read and change the page, but not use the page's variables or functions.

## Requirements

- changedetection.io [0.71.5](https://github.com/dgtlmoon/changedetection.io/releases/tag/0.71.5) or newer
- Linux, with the [libraries Firefox needs](https://playwright.dev/python/docs/browsers#install-system-dependencies)
- About 1.5 GB of disk for the browser

## Install

### Custom image (recommended)

The browser and its libraries are part of the image, so they survive a new container:

```bash
git clone https://github.com/felipecrs/changedetection.io-camoucat
cd changedetection.io-camoucat
docker compose -f examples/docker-compose.yml up -d --build
```

### `EXTRA_PACKAGES` on the official image

```yaml
services:
  changedetection:
    image: ghcr.io/dgtlmoon/changedetection.io:0.71.5
    environment:
      - EXTRA_PACKAGES=changedetection.io-camoucat[geoip]@https://github.com/felipecrs/changedetection.io-camoucat/archive/refs/heads/main.tar.gz
```

The official image lacks the Firefox libraries, so install them and the browser once the container is up:

```bash
docker compose exec changedetection sh -c 'python -m playwright install-deps firefox && camoucat fetch'
```

Both are lost when the container is recreated. Run the command again after that.

## Use it

Edit a watch, open **Request** and choose **Camoucat - stealth Firefox** as the fetch method. A group can set it for all its watches. Through the API, set `"fetch_backend": "html_camoucat"`.

### Request settings the edit page hides

<!-- TODO: remove once the edit page shows these for plugin fetch methods -->
changedetection.io 0.71.5 shows several settings [only for its own two fetch methods](https://github.com/dgtlmoon/changedetection.io/blob/0.71.5/changedetectionio/blueprint/ui/templates/edit.html#L208-L279): custom JavaScript, the extra wait, custom headers and ignoring status codes. To set them on a Camoucat watch, choose Chrome, fill them in, switch back to Camoucat and save.

### The live Browser Steps editor

<!-- TODO: remove once https://github.com/dgtlmoon/changedetection.io/pull/4261 is released -->
changedetection.io 0.71.5 loads the editor only when [`PLAYWRIGHT_DRIVER_URL` is set](https://github.com/dgtlmoon/changedetection.io/blob/0.71.5/changedetectionio/blueprint/ui/templates/edit.html#L53-L55). If you don't run a Chrome for it, set any value, for example `PLAYWRIGHT_DRIVER_URL=ws://unused`. Camoucat never connects to it. Don't do this if your Chrome is Selenium (`WEBDRIVER_URL`): the variable switches Chrome to Playwright. Saved steps run during checks either way.

## Settings

All are optional environment variables.

| Variable | Default | What it does |
|---|---|---|
| `CAMOUCAT_HEADLESS` | `true` | `false` shows a window, which needs a display |
| `CAMOUCAT_HUMANIZE` | `false` | Human-like mouse and keyboard input, for Browser Steps |
| `CAMOUCAT_GEOIP` | `false` | Match timezone, language and location to the public IP, the proxy's if there is one. Needs `[geoip]` |
| `CAMOUCAT_OS` | any | Operating systems to pose as: `windows`, `macos`, `linux`, comma-separated |
| `CAMOUCAT_BLOCK_IMAGES` | `false` | Don't load images |
| `CAMOUCAT_CHECK_TIMEOUT` | `180` | Seconds before a check is given up. changedetection.io itself stops any check after 300 seconds (`PROCESSOR_MAX_RUNTIME_SECONDS`) |
| `CAMOUCAT_TELEMETRY` | `false` | Let Camoucat [report which anti-bot services the browser passes](https://github.com/CamouBrowser/camoucore/blob/main/python/core/src/telemetry.py). Camoucat turns this on by default, the plugin turns it off |

Camoucat's `CAMOUCAT_EXECUTABLE_PATH` (your own browser build) works too.

changedetection.io's own settings apply as they do to its browsers: the proxy of a watch or group, `playwright_proxy_server`, `playwright_proxy_username` and `playwright_proxy_password`, `PLAYWRIGHT_SERVICE_WORKERS`, `WEBDRIVER_DELAY_BEFORE_CONTENT_READY` and `SCREENSHOT_MAX_HEIGHT`.

## Development

```bash
uv run --no-project --with pytest --with loguru python -m pytest
uv run --no-project --with ruff ruff check .
```

The unit tests cover the settings and the resize workaround. The fetcher needs changedetection.io and a browser, so test it in the image from [`examples/Dockerfile`](examples/Dockerfile).

## Credits

Forked from [alexferrari88/changedetection.io-camoufox](https://github.com/alexferrari88/changedetection.io-camoufox). [MIT license](LICENSE).
