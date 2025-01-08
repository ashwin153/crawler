import dataclasses
from collections.abc import Iterator
from typing import Any, ClassVar

import scrapy.exceptions
import scrapy.http
import scrapy.linkextractors


@dataclasses.dataclass(frozen=True)
class Item:
    url: str


class Spider(scrapy.Spider):
    name = __name__

    allowed_domains: ClassVar[list[str]] = [
        "ubereats.com",
    ]

    custom_settings: ClassVar[dict[str, Any]] = {
        "CONCURRENT_REQUESTS": 8,
        "DOWNLOAD_DELAY": 1,
    }

    start_urls: ClassVar[list[str]] = [
        "https://www.ubereats.com/location",
    ]

    def parse(
        self,
        response: scrapy.http.Response,
    ) -> Iterator[scrapy.http.Request]:
        link_extractor = scrapy.linkextractors.LinkExtractor(
            allow=r".*ubereats\.com/city/.*",
        )

        yield from response.follow_all(
            link_extractor.extract_links(response),
            callback=self._parse_city,
        )

    def _parse_city(
        self,
        response: scrapy.http.Response,
    ) -> Iterator[scrapy.http.Request]:
        link_extractor = scrapy.linkextractors.LinkExtractor(
            allow=r".*ubereats\.com/store/.*",
        )

        yield from response.follow_all(
            link_extractor.extract_links(response),
            callback=self._parse_store,
        )

    def _parse_store(
        self,
        response: scrapy.http.Response,
    ) -> Iterator[Item]:
        yield Item(
            url=response.url,
        )
