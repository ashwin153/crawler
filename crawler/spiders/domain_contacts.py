from __future__ import annotations

import dataclasses
import datetime
import logging
import re
from typing import Any, ClassVar, Iterator, Set
import urllib.parse

import scrapy.exceptions
import scrapy.http
import scrapy.linkextractors

from crawler import outputs
from crawler.spiders import google_maps


PATTERNS = [
    (
        "email",
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"),
    ),
    (
        "facebook",
        re.compile(r"(?<=https://www.facebook.com/)\w+"),
    ),
    (
        "instagram",
        re.compile(r"(?<=https://www.instagram.com/)\w+"),
    ),
    (
        "phone_number",
        re.compile(r"^(\+\d{1,2}\s)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}$"),
    ),
]


ALLOWED_PROTOCOLS = [
    "http",
    "https",
]


FORBIDDEN_DOMAINS = [
    "app.urbanspacetogo.com",
    "order.online",
    "order.toasttab.com",
]


@dataclasses.dataclass(frozen=True)
class Item:
    as_of: datetime.datetime = dataclasses.field(compare=False)
    contact: str
    contact_type: str
    domain: str


class Spider(scrapy.Spider):
    name = __name__

    custom_settings: ClassVar[dict[str, Any]] = {
        "CONCURRENT_REQUESTS": 100,
        "DEPTH_LIMIT": 1,
    }

    def __init__(
        self,
        *args,
        **kwargs,
    ) -> None:
        logger = logging.getLogger("scrapy.spidermiddlewares.httperror")
        logger.setLevel(logging.WARNING)
        super().__init__(*args, **kwargs)

        self._items: Set[Item] = set()

    def start_requests(
        self,
    ) -> Iterator[scrapy.Request]:
        urls = set()

        df = outputs.get(google_maps.Spider)
        for website in df["website"]:
            url = urllib.parse.urlparse(website)
            if url.scheme in ALLOWED_PROTOCOLS and url.netloc not in FORBIDDEN_DOMAINS:
                urls.add(f"{url.scheme}://{url.netloc}")

        yield from (scrapy.Request(url, priority=1) for url in urls)

    def parse(
        self,
        response: scrapy.http.Response,
    ) -> Iterator[scrapy.http.Request | Item]:
        domain = urllib.parse.urlparse(response.url).netloc

        for contact_type, contact_pattern in PATTERNS:
            for contact in re.findall(contact_pattern, response.text):
                item = Item(
                    as_of=datetime.datetime.now(datetime.timezone.utc),
                    contact=contact,
                    contact_type=contact_type,
                    domain=domain,
                )

                if item not in self._items:
                    self._items.add(item)
                    yield item

        link_extractor = scrapy.linkextractors.LinkExtractor(
            allow_domains=domain,
            deny_domains=FORBIDDEN_DOMAINS,
        )

        yield from response.follow_all(
            link_extractor.extract_links(response),
            callback=self.parse,
        )
