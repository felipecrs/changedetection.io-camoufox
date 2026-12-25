# changedetection.io-camoufox

`changedetection.io-camoufox` is a changedetection.io plugin that adds [Camoucat](https://github.com/daijro/camoucat)-backed fetchers without patching changedetection.io source. Camoucat is [the new name of Camoufox](https://camoubrowser.com/blog/2026-12-08-camoufox-is-becoming-camoucat/).

It registers two fetch backends:

```text
html_camoufox       Native Camoucat Python/Playwright fetcher; best compatibility.
html_camofox_rest   Experimental adapter for a running jo-inc/camofox-browser REST server.
```

## Upgrading

### From the `camoufox` package

The plugin now uses the [`camoucat`](https://pypi.org/project/camoucat/) package, which needs Python 3.11 or newer. The fetcher is still called `html_camoufox`, so watches don't need to change, and the `CAMOUFOX_*` variables still work. When both names of a variable are set, `CAMOUCAT_*` wins.

### From the `extra_browser_` names

Earlier versions of this plugin registered `extra_browser_camoufox` and `extra_browser_camofox_rest`. Switch every watch and group set to one of them to `html_camoufox` or `html_camofox_rest`. Until you do, changedetection.io fetches such a watch with its plain HTTP client without reporting an error, and such a group reports that the fetch method doesn't exist.

## Recommended approach

Use `html_camoufox`.

It launches Camoucat directly inside the changedetection.io container via the Python `camoucat` package. The returned objects are normal Playwright Firefox `browser/context/page` objects, so changedetection.io browser steps, screenshots, custom JS, visual selectors, and restock processors can reuse changedetection.io's existing Playwright-oriented internals.

Use `html_camofox_rest` only when you already operate [`jo-inc/camofox-browser`](https://github.com/jo-inc/camofox-browser) and want a low-risk first smoke test. The REST adapter can fetch HTML and screenshots through `/tabs`, `/evaluate`, and `/screenshot`, but it does **not** yet implement changedetection.io browser steps.

## Requirements

- changedetection.io [0.70.1](https://github.com/dgtlmoon/changedetection.io/releases/tag/0.70.1) or newer (the first release whose API accepts plugin fetchers), already installed/running.
- Python 3.11 or newer.
- Linux container/host dependencies required by Playwright Firefox/Camoucat.
- The Camoucat browser, fetched with `camoucat fetch` before production use.

The package intentionally does **not** declare `changedetection.io` as a dependency, because it is meant to be installed inside an existing changedetection.io image/runtime and should not cause pip to reinstall the host app.

## Install in Docker Compose

### Option A — `EXTRA_PACKAGES` from GitHub

```yaml
services:
  changedetection:
    image: ghcr.io/dgtlmoon/changedetection.io:0.71.5
    environment:
      - EXTRA_PACKAGES=changedetection.io-camoufox[geoip]@https://github.com/felipecrs/changedetection.io-camoufox/archive/refs/heads/fix/html-fetcher-names.tar.gz
      - CAMOUCAT_HEADLESS=true
      - CAMOUCAT_HUMANIZE=false
      - CAMOUCAT_GEOIP=false
      - PLAYWRIGHT_SERVICE_WORKERS=block
```

Then install the Firefox libraries and the browser inside the container:

```bash
docker compose exec changedetection sh -c 'python -m playwright install-deps firefox && camoucat fetch'
```

Both are lost when the container is recreated. Run the command again after that, or use the custom image.

### Option B — custom image

See [`examples/Dockerfile`](examples/Dockerfile). This is better for production because browser binaries are fetched during image build rather than at first check.

## Select per watch

UI: Watch → Edit → Fetch → choose **Camoucat - stealth Firefox (plugin)**.

API:

```bash
curl -X PUT "$CHANGEDETECTION_BASE_URL/api/v1/watch/$WATCH_UUID" \
  -H "x-api-key: $CHANGEDETECTION_API_KEY" \
  -H "content-type: application/json" \
  -d '{"fetch_backend":"html_camoufox"}'
```

## Runtime environment

```text
CAMOUCAT_HEADLESS=true|false|virtual   default true
CAMOUCAT_HUMANIZE=true|false|1.5       default false
CAMOUCAT_GEOIP=true|false              default false; requires camoucat[geoip]
CAMOUCAT_BLOCK_IMAGES=true|false       default false
CAMOUCAT_OS=windows,macos,linux        optional fingerprint OS pool
CAMOUCAT_EXECUTABLE=/path/to/camoucat  optional externally managed Camoucat bundle
PLAYWRIGHT_SERVICE_WORKERS=block       recommended for deterministic monitoring
WEBDRIVER_DELAY_BEFORE_CONTENT_READY=5 changedetection-compatible wait
```

Proxy support reuses changedetection.io's `proxy_override` (the watch, group or system proxy) and `playwright_proxy_*` environment variables.

For Camoucat IP/timezone/locale consistency, enable `CAMOUCAT_GEOIP=true` when using a residential proxy and the `camoucat[geoip]` extra.

## Current status

Alpha. The native fetcher is the target production path. The REST fetcher is intentionally narrower and exists to prove integration with an already-running `camofox-browser` service.

See [`docs/architecture.md`](docs/architecture.md) for the design trade-offs and known risks.
