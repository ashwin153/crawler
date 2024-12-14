import dataclasses
import datetime
from typing import ClassVar, Iterator

import nodriver
import scrapy.http

from crawler.handlers import BrowserRequest


RESY_LOCATIONS = [
    "atlanta-ga",
    "austin-tx",
    "barcelona-spain",
    "boston-ma",
    "charleston-sc",
    "chicago-il",
    "dallas-fort-worth-tx",
    "detroit-mi",
    "hamptons-ny",
    "hong-kong",
    "houston-tx",
    "london-england",
    "los-angeles-ca",
    "madrid-spain",
    "miami-fl",
    "minneapolis-mn",
    "nashville-tn",
    "new-orleans-la",
    "new-york-ny",
    "philadelphia-pa",
    "portland-or",
    "san-francisco-ca",
    "seattle-wa",
    "tokyo-japan",
    "washington-dc",
]


RESY_COLLECTIONS = [
    "climbing",
    "new-on-resy",
    "top-rated",
]


@dataclasses.dataclass
class Item:
    collection: str
    date: datetime.date
    location: str
    rank: int
    ratings: int
    score: float
    venue: str


class Spider(scrapy.Spider):
    name = __name__

    allowed_domains: ClassVar[list[str]] = [
        "resy.com",
    ]

    def start_requests(
        self,
    ) -> Iterator[scrapy.Request]:
        for location in RESY_LOCATIONS:
            for collection in RESY_COLLECTIONS:
                yield BrowserRequest(
                    f"https://resy.com/cities/{location}/list/{collection}",
                    interaction=self._wait_for_venue_name,
                )

    def parse(
        self,
        response: scrapy.http.Response,
    ) -> Iterator[Item]:
        date = datetime.date.today()
        location = response.css("div.Selector__title::text").get()
        collection = response.css("h3.SearchResultsContainer__metadata--collection-name span::text").get()  # noqa: E501

        for rank, (venue, score, ratings) in enumerate(
            zip(
                response.css("h3.SearchResult__venue-name::text").getall(),
                response.css("span.score::text").getall(),
                response.css("span.ratings::text").getall(),
            ),
        ):
            yield Item(
                collection=collection,
                date=date,
                location=location,
                rank=rank + 1,
                ratings=int(float(ratings.replace("(", "").replace(")", "").replace("k", "e3"))),
                score=float(score),
                venue=venue,
            )

    async def _wait_for_venue_name(
        self,
        tab: nodriver.Tab,
    ) -> None:
        await tab.wait_for("h3.SearchResult__venue-name")
