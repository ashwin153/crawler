import dataclasses
import datetime
import json
from typing import Any, ClassVar, Iterator

import scrapy.exceptions
import scrapy.http
import scrapy.linkextractors


@dataclasses.dataclass(frozen=True)
class Item:
    author: str
    content: str
    description: str
    headline: str
    mentions: list[str]
    modified_at: datetime.datetime
    published_at: datetime.datetime
    url: str


class Spider(scrapy.Spider):
    name = __name__

    allowed_domains: ClassVar[list[str]] = [
        "ny.eater.com",
    ]

    custom_settings: ClassVar[dict[str, Any]] = {
        "CONCURRENT_REQUESTS": 8,
        "DOWNLOAD_DELAY": 1,
    }

    start_urls: ClassVar[list[str]] = [
        "https://ny.eater.com/maps/best-new-queens-restaurants-heatmap",
    ]

    def parse(
        self,
        response: scrapy.http.Response,
    ) -> Iterator[scrapy.http.Request | Item]:
        link_extractor = scrapy.linkextractors.LinkExtractor()

        yield from response.follow_all(
            link_extractor.extract_links(response),
            callback=self.parse,
        )

        metadata = json.loads(response.css("div.map_stack script::text").get(default="{}"))

        if not metadata:
            return

        yield Item(
            author=metadata["author"]["name"],
            content=response.css("#content::text").get(),
            description=metadata["description"],
            headline=metadata["headline"],
            mentions=[item["item"]["name"] for item in metadata["itemListElement"]],
            modified_at=datetime.datetime.fromisoformat(metadata["dateModified"]),
            published_at=datetime.datetime.fromisoformat(metadata["datePublished"]),
            url=response.url,
        )
