from __future__ import annotations

import asyncio
import datetime
import logging
import random
import shutil
from typing import TYPE_CHECKING, Awaitable, Callable

import nodriver
import scrapy.core.downloader.handlers.http
import scrapy.crawler
import scrapy.http
import scrapy.signals
import scrapy.utils.defer

from crawler.pool import Factory, Pool, Rule


if TYPE_CHECKING:
    import twisted.internet.defer


class BrowserRequest(scrapy.http.Request):
    """An HTTP request that is executed in Chrome.

    :param interaction: Interaction to perform after waiting for the page to load. (none)
    """

    def __init__(
        self,
        *args,
        interaction: Callable[[nodriver.Tab], Awaitable[None]] | None = None,
        **kwargs,
    ) -> None:
        super().__init__(*args, **kwargs)

        self.interaction = interaction


class BrowserFactory(Factory[nodriver.Browser]):
    """A factory that manages the lifetime of Chrome browsers.

    :param headless: Whether or not to launch a Chrome window.
    """

    def __init__(
        self,
        *,
        headless: bool,
    ) -> None:
        self.headless = headless

    async def create(
        self,
    ) -> nodriver.Browser:
        return await nodriver.start(
            browser_args=[
                "--disable-dev-shm-usage",
                f"--window-size={random.randint(500, 1000)},{random.randint(500, 1000)}",
            ],
            browser_executable_path="/usr/bin/google-chrome-stable",
            headless=self.headless,
        )

    def destroy(
        self,
        browser: nodriver.Browser,
    ) -> None:
        browser.stop()
        shutil.rmtree(browser.config.user_data_dir, ignore_errors=True)
        nodriver.util.get_registered_instances().remove(browser)


class HTTPDownloadHandler(scrapy.core.downloader.handlers.http.HTTPDownloadHandler):
    """An HTTP download handler that can also execute browser requests in Chrome."""

    @classmethod
    def from_crawler(
        cls,
        crawler: scrapy.crawler.Crawler,
    ) -> HTTPDownloadHandler:
        return cls(crawler)

    def __init__(
        self,
        crawler: scrapy.crawler.Crawler,
    ) -> None:
        super().__init__(crawler.settings, crawler)

        self._browser_pool = Pool(
            factory=BrowserFactory(
                headless=crawler.settings.getbool("HEADLESS_BROWSER", default=False),
            ),
            rules=[
                Rule.Age(max=datetime.timedelta(minutes=5)),
                Rule.Usage(count=100),
                Rule.Error(count=1),
            ],
            max_size=crawler.settings.getint("CONCURRENT_REQUESTS", default=1),
        )

        logging.getLogger("nodriver.core.browser").setLevel(logging.ERROR)
        crawler.signals.connect(self._browser_pool.close, scrapy.signals.engine_stopped)

    def download_request(
        self,
        request: scrapy.Request,
        spider: scrapy.Spider,
    ) -> twisted.internet.defer.Deferred:
        if isinstance(request, BrowserRequest):
            return scrapy.utils.defer.deferred_from_coro(
                asyncio.wait_for(
                    self._download_in_browser(request),
                    timeout=request.meta.get("download_timeout"),
                ),
            )
        else:
            return super().download_request(request, spider)

    async def _download_in_browser(
        self,
        request: BrowserRequest,
    ) -> scrapy.http.HtmlResponse:
        async with self._browser_pool.get() as browser:
            tab = await browser.get(request.url)

            if request.interaction:
                await request.interaction(tab)

            return scrapy.http.HtmlResponse(
                body=await tab.get_content(),
                encoding="utf-8",
                request=request,
                url=request.url,
            )

    def close(
        self,
    ) -> twisted.internet.defer.Deferred:
        self._browser_pool.close()

        return super().close()
