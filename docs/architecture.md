# Architecture notes

Camoucat is the new name of Camoufox. The fetcher name and this package keep the old one.

## Candidate integrations evaluated

1. **Set `PLAYWRIGHT_DRIVER_URL` to a Camoucat server** — rejected for stock changedetection.io 0.55.3. changedetection.io's built-in Playwright fetcher connects to Chromium/CDP-style endpoints; Camoucat exposes Firefox Playwright connections (`p.firefox.connect(...)`). That mismatch requires a changedetection.io code patch or a fetcher plugin.

2. **Use `jo-inc/camofox-browser` REST API directly** — viable as a plugin adapter for simple checks. It can create a tab, evaluate `document.documentElement.outerHTML`, and collect screenshots. It is not a full Playwright `Page`, so changedetection.io browser steps and visual selector internals need reimplementation or a native fetcher.

3. **Native changedetection.io plugin using the `camoucat` Python package** — recommended. It registers through changedetection.io's pluggy entry point and returns a normal Playwright Firefox page object. This keeps changedetection.io unchanged and preserves browser steps/custom JS/screenshot behavior.

## Fetcher names start with `html_`

changedetection.io 0.71.4 and newer only resolve fetcher names that start with `html_`, and since 0.70.1 its API accepts every installed fetcher. The `extra_browser_` prefix, which this plugin used to get past the hardcoded API pattern of 0.55.3, belongs to the custom browser endpoints added in Settings.

## Operational risks

- Camoucat is Firefox-based. Sites that specifically expect Chromium may behave differently from changedetection.io's default `html_webdriver` stack.
- The Camoucat browser fetch should happen at image build time for deterministic production deploys.
- `CAMOUCAT_GEOIP=true` may perform an external IP lookup; keep it off unless proxy geolocation alignment matters.
- Anti-bot bypass is not guaranteed. IP quality, cookies, rate limits, TLS/network fingerprinting, and site-specific challenges still matter.
- The REST adapter currently does not implement changedetection.io browser steps; use native Camoucat for product-watch normalization flows.

## Open-source shape

This repository is designed to be published independently:

- no changedetection.io source patches
- pluggy entry points only
- Docker examples instead of instance-specific config
- `html_*` fetcher names, as changedetection.io's plugin hook asks
- no embedded secrets or proxy credentials
