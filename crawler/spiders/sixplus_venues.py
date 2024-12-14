import dataclasses
from typing import ClassVar, Iterator

import scrapy.http

from crawler.handlers import BrowserRequest


SIXPLUS_LOCATIONS = [
    "Boston",
    "Miami",
    "New-York",
    "San-Francisco",
    "Washington-DC",
]


@dataclasses.dataclass
class Item:
    address: str
    url: str
    venue: str


class Spider(scrapy.Spider):
    name = __name__

    allowed_domains: ClassVar[list[str]] = [
        "sixplus.com",
    ]

    def start_requests(
        self,
    ) -> Iterator[scrapy.Request]:
        for location in SIXPLUS_LOCATIONS:
            yield BrowserRequest(f"https://sixplus.com/search/{location}")

    def parse(
        self,
        response: scrapy.http.Response,
    ) -> Iterator[scrapy.http.Request]:
        yield from (
            BrowserRequest(f"https://sixplus.com{x}", callback=self._parse_venue)
            for x in list(response.css("venue-search-result-card a.pointer::attr(href)").getall())
        )

        # TODO: Figure out how to recurse on the next page. SixPlus detects when we set the page
        # through the URL, so we need to figure out how to navigate to the next page through JS.

    def _parse_venue(
        self,
        response: scrapy.http.Response,
    ) -> Iterator[Item]:
        yield Item(
            address=response.css('div.vvp-h-title h6[itemprop="location"]::text').get(),
            url=response.url,
            venue=response.css('div.vvp-h-title h1[itemprop="name"]::text').get(),
        )
