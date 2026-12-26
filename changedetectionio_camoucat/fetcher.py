"""changedetection.io's Playwright fetcher, running a local Camoucat instead of a remote Chrome."""

import asyncio
import gc
import json
import os

from changedetectionio.content_fetchers import (
    FAVICON_FETCHER_JS,
    INSTOCK_DATA_JS,
    SCREENSHOT_MAX_HEIGHT_DEFAULT,
    XPATH_ELEMENT_JS,
    visualselector_xpath_selectors,
)
from changedetectionio.content_fetchers.base import get_playwright_bypass_csp, manage_user_agent
from changedetectionio.content_fetchers.exceptions import (
    BrowserConnectError,
    BrowserFetchTimedOut,
    EmptyReply,
    Non200ErrorCodeReceived,
    PageUnloadable,
)
from changedetectionio.content_fetchers.playwright import capture_full_page_async
from changedetectionio.content_fetchers.playwright import fetcher as playwright_fetcher
from loguru import logger

from .options import launch_options, redact, without_credentials
from .resize import give_up_on_lost_resizes

CLOSE_TIMEOUT_SECONDS = 10
# the Add Watch preview gives 30 seconds, counted from when the browser is up: room for a slow page
SESSION_GRACE_SECONDS = 30
closing = set()  # asyncio itself only keeps a weak reference to a task


async def launch_camoucat(playwright, proxy):
    """A Camoucat browser whose pages have a viewport, which changedetection's screenshots need."""
    from camoucat.async_api import AsyncNewBrowser

    try:
        browser = await AsyncNewBrowser(playwright, **launch_options(proxy))
    except Exception as e:  # noqa: BLE001
        # the launcher's message can quote the proxy address, password included
        reason = redact(str(e).strip())[:500]
        raise BrowserConnectError(f"Camoucat could not be started: {reason}") from None

    new_context = browser.new_context

    async def new_context_for_changedetection(**kwargs):
        # the browser already has the proxy, and Camoucat opens pages without a viewport
        kwargs.pop("proxy", None)
        kwargs.setdefault("no_viewport", False)
        context = await new_context(**kwargs)
        new_page = context.new_page

        async def new_page_for_changedetection():
            return give_up_on_lost_resizes(await new_page())

        context.new_page = new_page_for_changedetection
        return context

    browser.new_context = new_context_for_changedetection
    return browser


async def close(thing, what):
    if thing:
        try:
            await asyncio.wait_for(thing.close(), timeout=CLOSE_TIMEOUT_SECONDS)
        except Exception as e:  # noqa: BLE001
            logger.warning(f"Camoucat: could not close the {what}: {type(e).__name__} {e}")


def close_forgotten(browser, playwright, seconds):
    """Close an editor's browser after this long, in case nobody else does.

    A remote Chrome drops a forgotten session by itself, a local browser has to be told.
    """

    async def close_both():
        await close(browser, "browser")
        try:
            await asyncio.wait_for(playwright.stop(), timeout=CLOSE_TIMEOUT_SECONDS)
        except Exception as e:  # noqa: BLE001
            logger.debug(f"Camoucat: could not stop Playwright: {type(e).__name__} {e}")

    def start():
        task = asyncio.ensure_future(close_both())
        closing.add(task)
        task.add_done_callback(closing.discard)

    asyncio.get_running_loop().call_later(seconds, start)


# TODO: keep only _get_browser() once https://github.com/dgtlmoon/changedetection.io/pull/4261
# is released: it adds that hook, and run() below, a copy of the core one, can go.
class fetcher(playwright_fetcher):
    fetcher_description = "Camoucat - stealth Firefox"

    def __init__(self, **kwargs):
        # reads the proxy of the watch, else the playwright_proxy_* variables, into self.proxy
        super().__init__(**kwargs)
        self.proxy = without_credentials(self.proxy)

    @classmethod
    async def get_browsersteps_browser(cls, proxy=None, keepalive_ms=None, **kwargs):
        """The browser of a live Browser Steps or Visual Selector session."""
        from playwright.async_api import async_playwright

        # the editor passes only the watch's proxy, checks also use the playwright_proxy_* variables
        proxy = without_credentials(proxy) if proxy else cls().proxy
        playwright = await async_playwright().start()
        try:
            browser = await launch_camoucat(playwright, proxy)
        except BaseException:
            await playwright.stop()
            raise
        if keepalive_ms:
            close_forgotten(browser, playwright, keepalive_ms / 1000 + SESSION_GRACE_SECONDS)
        return browser, playwright

    async def run(
        self,
        url=None,
        fetch_favicon=True,
        current_include_filters=None,
        empty_pages_are_a_change=False,
        ignore_status_codes=False,
        request_headers=None,
        watch_uuid=None,
        **kwargs,
    ):
        from playwright.async_api import async_playwright

        self.delete_browser_steps_screenshots()
        self.watch_uuid = watch_uuid
        limit = int(os.getenv("CAMOUCAT_CHECK_TIMEOUT") or 180)

        async with async_playwright() as playwright, self._har_record(watch_uuid) as har:
            browser = context = None
            try:
                async with asyncio.timeout(limit):
                    browser = await launch_camoucat(playwright, self.proxy)
                    context = await browser.new_context(
                        accept_downloads=False,
                        bypass_csp=get_playwright_bypass_csp(),
                        extra_http_headers=request_headers or {},
                        ignore_https_errors=True,
                        service_workers=os.getenv("PLAYWRIGHT_SERVICE_WORKERS", "allow"),
                        user_agent=manage_user_agent(headers=request_headers or {}),
                        **har["context_args"],
                    )
                    har["context"] = context
                    self.page = await context.new_page()
                    await self._scrape(
                        url=url,
                        fetch_favicon=fetch_favicon,
                        include_filters=current_include_filters,
                        empty_pages_are_a_change=empty_pages_are_a_change,
                        ignore_status_codes=ignore_status_codes,
                    )
            except TimeoutError:
                raise BrowserFetchTimedOut(
                    f"Camoucat did not finish the page in {limit} seconds."
                ) from None
            finally:
                self.page = None
                # the context first, closing it writes the HAR
                await close(context, "context")
                await close(browser, "browser")
                gc.collect()  # as after a core check: Playwright's objects refer to each other

    async def _screenshot(self):
        return await capture_full_page_async(
            page=self.page,
            screenshot_format=self.screenshot_format,
            watch_uuid=self.watch_uuid,
            lock_viewport_elements=self.lock_viewport_elements,
        )

    async def _scrape(
        self,
        url,
        fetch_favicon,
        include_filters,
        empty_pages_are_a_change,
        ignore_status_codes,
    ):
        # not at the top: it can't be imported while changedetection.io is loading its plugins
        from changedetectionio.browser_steps.browser_steps import (
            steppable_browser_interface,
            track_latest_navigation_response,
        )
        from playwright.async_api import TimeoutError as PlaywrightTimeout

        # the page can navigate again while we wait (meta refresh, a challenge), judge the last one
        latest = track_latest_navigation_response(self.page)
        self.page.on(
            "console", lambda msg: logger.debug(f"Camoucat console: {url} {msg.type}: {msg.text}")
        )
        steps = steppable_browser_interface(start_url=url)
        steps.page = self.page
        response = await steps.action_goto_url(value=url)
        if response is None:
            raise EmptyReply(url=url, status_code=None)
        self.headers = await response.all_headers()

        if self.webdriver_js_execute_code:
            try:
                await steps.action_execute_js(value=self.webdriver_js_execute_code, selector=None)
            except PlaywrightTimeout:
                logger.debug("Camoucat: custom JavaScript timed out, taking the page as it is")
            except Exception as e:
                raise PageUnloadable(url=url, status_code=None, message=str(e)) from e

        extra_wait = int(os.getenv("WEBDRIVER_DELAY_BEFORE_CONTENT_READY", "5"))
        extra_wait += self.render_extract_delay
        await self.page.wait_for_timeout(extra_wait * 1000)
        final = latest.get("response")
        if final is not None and final is not response:
            response = final
            try:
                self.headers = await response.all_headers()
            except Exception as e:  # noqa: BLE001
                logger.debug(f"Camoucat: could not read the headers of the final page: {e}")
        try:
            await self.page.wait_for_load_state("load", timeout=extra_wait * 1000)
        except Exception as e:  # noqa: BLE001
            logger.debug(f"Camoucat: the page is still loading, continuing: {e}")

        self.status_code = response.status
        if self.navigation_wanted:
            await self.note_navigation(response)
            if self.navigation_only:
                return

        if fetch_favicon:
            try:
                self.favicon_blob = await self.page.evaluate(FAVICON_FETCHER_JS)
            except Exception as e:  # noqa: BLE001
                logger.debug(f"Camoucat: could not fetch the favicon: {e}")

        if self.status_code != 200 and not ignore_status_codes:
            raise Non200ErrorCodeReceived(
                url=url, status_code=self.status_code, screenshot=await self._screenshot()
            )
        if not empty_pages_are_a_change and not (await self.page.content()).strip():
            raise EmptyReply(url=url, status_code=self.status_code)

        if self.browser_steps:
            await self.iterate_browser_steps(start_url=url)
            await self.page.wait_for_timeout(extra_wait * 1000)

        await self.page.evaluate(f"var include_filters={json.dumps(include_filters or '')}")
        self.xpath_data = await self.page.evaluate(
            XPATH_ELEMENT_JS,
            {
                "visualselector_xpath_selectors": visualselector_xpath_selectors,
                "max_height": int(
                    os.getenv("SCREENSHOT_MAX_HEIGHT", str(SCREENSHOT_MAX_HEIGHT_DEFAULT))
                ),
            },
        )
        self.instock_data = await self.page.evaluate(INSTOCK_DATA_JS)
        self.content = await self.page.content()
        self.screenshot = await self._screenshot()
