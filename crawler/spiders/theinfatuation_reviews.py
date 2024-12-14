import dataclasses
import datetime
from typing import ClassVar, Iterator

import dateutil.parser
import scrapy.http


INFATUATION_LOCATIONS = [
    "atlanta",
    "austin",
    "chicago",
    "houston",
    "london",
    "los-angeles",
    "miami",
    "new-york",
    "philadelphia",
    "san-francisco",
    "seattle",
    "washington-dc",
]


@dataclasses.dataclass
class Item:
    author: str
    cuisine: str
    image_urls: list[str]
    modified_at: datetime.datetime
    neighborhood: str
    perfect_for: list[str]
    price: int
    published_at: datetime.datetime
    rating: float
    summary: str
    text: str
    url: str
    venue: str


class Spider(scrapy.Spider):
    name = __name__

    allowed_domains: ClassVar[list[str]] = [
        "www.theinfatuation.com",
    ]

    start_urls: ClassVar[list[str]] = [
        f"https://www.theinfatuation.com/{location}/reviews?page=1"
        for location in INFATUATION_LOCATIONS
    ]

    def parse(
        self,
        response: scrapy.http.Response,
    ) -> Iterator[scrapy.http.Request]:
        yield from response.follow_all(
            response.css('a[data-testid|="detailedStory-link"]'),
            self._parse_review,
        )

        yield from response.follow_all(
            response.css("a.styles_loadMoreButton___IN38"),
            self.parse,
        )

    def _parse_review(
        self,
        response: scrapy.http.Response,
    ) -> Iterator[Item]:
        yield Item(
            author=response.css("p.flatplan_authorName::text").get(),
            cuisine=response.css("span.cuisineTag span::text").get(),
            image_urls=response.css('div.flatplan_body img[src^="https://"]::attr(src)').getall(),
            modified_at=dateutil.parser.parse(response.xpath("//meta[@property='article:modified_time']/@content")[0].extract()),
            neighborhood=response.css("span.neighborhoodTag span::text").get(),
            perfect_for=response.css("span.perfectForTag span::text").getall(),
            price=int(response.css("span[data-price]::attr(data-price)").get(default="0")),
            published_at=dateutil.parser.parse(response.xpath("//meta[@property='article:published_time']/@content")[0].extract()),
            rating=float(response.css('div[data-testid="review-ratingFaqButton"]::text').get(default="0")),
            summary=response.xpath("//meta[@name='description']/@content")[0].extract(),
            text=" ".join(response.css("div.flatplan_body p::text").getall()),
            url=response.url,
            venue=response.css('h1[data-testid="venue-title"]::text').get(),
        )
