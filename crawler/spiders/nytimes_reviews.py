import asyncio
import dataclasses
from typing import Any, ClassVar, Iterator

import nodriver
import scrapy.exceptions
import scrapy.http
import scrapy.linkextractors

from crawler.handlers import BrowserRequest


PAYWALL = "We are having trouble retrieving the article content."


@dataclasses.dataclass(frozen=True)
class Item:
    author: str
    description: str
    body: str
    url: str


class Spider(scrapy.Spider):
    name = __name__

    allowed_domains: ClassVar[list[str]] = [
        "nytimes.com",
    ]

    custom_settings: ClassVar[dict[str, Any]] = {
        "CONCURRENT_REQUESTS": 3,
        "DOWNLOAD_DELAY": 10,
    }

    def start_requests(
        self,
    ) -> Iterator[scrapy.Request]:
        yield BrowserRequest(
            "https://www.nytimes.com/reviews/dining",
            interaction=self._click_show_more,
            meta={"download_timeout": 480},
        )

    def parse(
        self,
        response: scrapy.http.Response,
    ) -> Iterator[scrapy.http.Request]:
        link_extractor = scrapy.linkextractors.LinkExtractor(
            allow=r"^https://www\.nytimes\.com/\d+/\d+/\d+/dining/.*$",
            restrict_css="#reviews",
        )

        yield from (
            BrowserRequest(link.url, callback=self._parse_review)
            for link in link_extractor.extract_links(response)
        )

    def _parse_review(
        self,
        response: scrapy.http.Response,
    ) -> Iterator[Item]:
        body = "\n".join(response.css("section[name='articleBody'] p::text").getall())
        if PAYWALL in body:
            body = body[:body.index(PAYWALL)]

        yield Item(
            author=response.css("a.last-byline::text").get(),
            description=response.xpath("//meta[@name='description']/@content")[0].extract(),
            body=body,
            url=response.url,
        )

    async def _click_show_more(
        self,
        tab: nodriver.Tab,
    ) -> None:
        while True:
            try:
                button = await tab.select("#reviews button", timeout=3)
                await button.click()
            except asyncio.TimeoutError:
                return
