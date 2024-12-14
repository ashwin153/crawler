from __future__ import annotations

import asyncio
import dataclasses
import datetime
import enum
import itertools
import json
import random
import re
from typing import TYPE_CHECKING, Any, ClassVar, Iterator

import dateutil.parser
import numpy
import scrapy.http

from crawler.handlers import BrowserRequest


if TYPE_CHECKING:
    import nodriver


APP_INITIALIZATION_STATE = re.compile(";window.APP_INITIALIZATION_STATE=(.*);window.APP_FLAGS=")


ZOOM_LEVEL = 19


def extract(
    place: Any,
    index: list[int],
) -> Any | None:
    value = place

    for i in index:
        if isinstance(value, list) and i < len(value):
            value = value[i]
        else:
            return None

    return value


@enum.unique
class DayOfWeek(str, enum.Enum):
    UNKNOWN = enum.auto()
    MONDAY = enum.auto()
    TUESDAY = enum.auto()
    WEDNESDAY = enum.auto()
    THURSDAY = enum.auto()
    FRIDAY = enum.auto()
    SATURDAY = enum.auto()
    SUNDAY = enum.auto()

    @staticmethod
    def from_int(
        value: int,
    ) -> DayOfWeek:
        try:
            # days of the week are one-indexed
            return list(DayOfWeek)[value-1]
        except IndexError:
            return DayOfWeek.UNKNOWN

    @staticmethod
    def from_str(
        value: str,
    ) -> DayOfWeek:
        try:
            return DayOfWeek[value.upper()]
        except KeyError:
            return DayOfWeek.UNKNOWN


@dataclasses.dataclass
class TimeOfDay:
    hour: int
    minute: int

    @staticmethod
    def from_int(
        value: int,
    ) -> TimeOfDay:
        return TimeOfDay(hour=value, minute=0)

    @staticmethod
    def from_str(
        value: str,
    ) -> TimeOfDay:
        time = dateutil.parser.parse(value).time()
        return TimeOfDay(hour=time.hour, minute=time.minute)


@dataclasses.dataclass
class OpenHour:
    day_of_week: DayOfWeek
    opens_at: TimeOfDay
    closes_at: TimeOfDay


@dataclasses.dataclass
class PopularTime:
    day_of_week: DayOfWeek
    time_of_day: TimeOfDay
    popularity: float


@dataclasses.dataclass
class Author:
    name: str
    is_local_guide: bool
    image_count: int
    review_count: int


@dataclasses.dataclass
class Review:
    author: Author
    id: str
    images: list[str]
    like_count: int
    published_at: datetime.datetime
    rating: float
    text: str


@dataclasses.dataclass
class Attribute:
    id: str
    group: str
    name: str
    bool_value: bool | None
    enum_value: str | None
    list_value: list[str] | None


@dataclasses.dataclass
class Item:
    address: str
    as_of: datetime.datetime
    attributes: list[Attribute]
    categories: list[str]
    cid: str
    description: str
    latitude: float
    longitude: float
    menu_url: str
    open_hours: list[OpenHour]
    phone_number: str
    place_id: str
    plus_code: str
    popular_times: list[PopularTime]
    price_range: str
    rating: float
    review_count: int
    review_url: str
    reviews: list[Review]
    reviews_by_rating: dict[int, int]
    timezone: str
    title: str
    website: str


class Spider(scrapy.Spider):
    name = __name__

    allowed_domains: ClassVar[list[str]] = [
        "google.com",
    ]

    custom_settings: ClassVar[dict[str, Any]] = {
        "CONCURRENT_REQUESTS": 3,
        "DOWNLOAD_DELAY": 2,
        "RETRY_TIMES": 5,
    }

    def start_requests(
        self,
    ) -> Iterator[scrapy.Request]:
        for query, lat, lon in itertools.product(
            ["restaurants"],
            numpy.arange(40.715000, 40.735000, 360 / (2**ZOOM_LEVEL)),
            numpy.arange(-74.000000, -73.975000, 360 / (2**ZOOM_LEVEL)),
        ):
            yield BrowserRequest(
                f"https://www.google.com/maps/search/{query}/@{lat},{lon},{ZOOM_LEVEL}z",
                interaction=self._scroll_feed,
                meta={"download_timeout": 240},
            )

    def parse(
        self,
        response: scrapy.http.Response,
    ) -> Iterator[scrapy.Request]:
        yield from (
            BrowserRequest(
                href,
                callback=self._parse_place,
                interaction=self._wait_for_app_initialization_state,
                meta={"download_timeout": 10},
                priority=3,
            )
            for href in list(response.css("div[role=feed] div[jsaction] > a::attr(href)").getall())
        )

    def _parse_place(
        self,
        response: scrapy.http.Response,
    ) -> Iterator[Item]:
        # The data required to render a place is a json-encoded list prefixed by )]}' that is stored
        # in the json-encoded window.APP_INITIALIZATION_STATE global variable at index 3, 6.
        match = APP_INITIALIZATION_STATE.search(response.text)
        assert match is not None, "window.APP_INITIALIZATION_STATE is not defined"
        place = json.loads(json.loads(match.group(1))[3][6].removeprefix(")]}'"))

        # Indices into `place` are magic numbers taken from the following sources:
        # - https://github.com/gosom/google-maps-scraper/blob/main/gmaps/entry.go
        # - https://github.com/omkarcloud/google-maps-scraper/blob/master/src/extract_data.py
        yield Item(
            address=extract(place, [6, 39]) or "",
            as_of=datetime.datetime.now(datetime.timezone.utc),
            attributes=[
                Attribute(
                    id=extract(attribute, [0]) or "",
                    group=extract(group, [1]) or "",
                    name=extract(attribute, [1]) or "",
                    bool_value=(
                        (extract(attribute, [2, 1, 0, 0]) or 0) == 1
                        if (extract(attribute, [2, 0]) or 0) == 1
                        else None
                    ),
                    enum_value=(
                        (extract(attribute, [2, 3, 2]) or "")
                        if (extract(attribute, [2, 0]) or 0) == 2
                        else None
                    ),
                    list_value=(
                        [value[2] for value in (extract(attribute, [2, 4, 1, 0, 0]) or [])]
                        if (extract(attribute, [2, 0]) or 0) == 3
                        else None
                    ),
                )
                for group in (extract(place, [6, 100, 1]) or [])
                for attribute in (extract(group, [2]) or [])
            ],
            categories=extract(place, [6, 13]) or [],
            cid=extract(place, [25, 3, 0, 13, 0, 0, 1]) or "",
            description=extract(place, [6, 32, 1, 1]) or "",
            latitude=extract(place, [6, 9, 2]) or 0,
            longitude=extract(place, [6, 9, 3]) or 0,
            menu_url=extract(place, [6, 38, 0]) or "",
            open_hours=[
                OpenHour(
                    closes_at=TimeOfDay.from_str(open_hour.split("–")[1]),  # noqa: RUF001
                    day_of_week=DayOfWeek.from_str(extract(day_of_week, [0]) or ""),
                    opens_at=TimeOfDay.from_str(open_hour.split("–")[0]),  # noqa: RUF001
                )
                for day_of_week in (extract(place, [6, 34, 1]) or [])
                for open_hour in (extract(day_of_week, [1]) or [])
            ],
            phone_number=extract(place, [6, 178, 0, 0]) or "",
            place_id=extract(place, [6, 78]) or "",
            plus_code=extract(place, [6, 183, 2, 2, 0]) or "",
            popular_times=[
                PopularTime(
                    day_of_week=DayOfWeek.from_int(extract(day_of_week, [0]) or -1),
                    popularity=popular_time[1],
                    time_of_day=TimeOfDay.from_int(popular_time[0]),
                )
                for day_of_week in (extract(place, [6, 84, 0]) or [])
                for popular_time in (extract(day_of_week, [1]) or [])
            ],
            price_range=extract(place, [6, 4, 2]) or "",
            rating=extract(place, [6, 4, 7]) or 0,
            review_count=extract(place, [6, 4, 8]) or 0,
            review_url=extract(place, [6, 4, 3, 0]) or "",
            reviews=[
                Review(
                    author=Author(
                        name=extract(review, [0, 1, 4, 5, 0]) or "",
                        is_local_guide=(
                            "Local Guide" in (extract(review, [0, 1, 4, 5, 10, 0]) or "")
                        ),
                        image_count=extract(review, [0, 1, 4, 5, 6]) or 0,
                        review_count=extract(review, [0, 1, 4, 5, 5]) or 0,
                    ),
                    id=extract(review, [0, 0]) or "",
                    images=[
                        extract(image, [1, 6, 0]) or ""
                        for image in (extract(review, [0, 2, 2]) or [])
                    ],
                    like_count=extract(review, [0, 4, 1]) or 0,
                    published_at=datetime.datetime.fromtimestamp(
                        (extract(review, [0, 1, 2]) or 0) / 1e6,
                        datetime.timezone.utc,
                    ),
                    rating=extract(review, [0, 2, 0, 0]) or 0,
                    text=extract(review, [0, 2, 15, 0, 0]) or "",
                )
                for review in (extract(place, [6, 175, 9, 0, 0]) or [])
            ],
            reviews_by_rating={
                1: extract(place, [6, 175, 3, 0]) or 0,
                2: extract(place, [6, 175, 3, 1]) or 0,
                3: extract(place, [6, 175, 3, 2]) or 0,
                4: extract(place, [6, 175, 3, 3]) or 0,
                5: extract(place, [6, 175, 3, 4]) or 0,
            },
            timezone=extract(place, [6, 30]) or "",
            title=extract(place, [6, 11]) or "",
            website=extract(place, [6, 7, 0]) or "",
        )

    async def _scroll_feed(
        self,
        tab: nodriver.Tab,
    ) -> None:
        feed = await tab.select("div[role='feed']")

        while not await tab.find_elements_by_text("You've reached the end of the list."):
            await feed.apply(f"(el) => el.scrollBy(0, {random.randint(90, 110)} )")
            await asyncio.sleep(random.random() * 1)

    async def _wait_for_app_initialization_state(
        self,
        tab: nodriver.Tab,
    ) -> None:
        while True:
            try:
                if await tab.evaluate("window.APP_INITIALIZATION_STATE !== undefined"):
                    return
            except Exception:
                await asyncio.sleep(0.1)
