import scrapy.settings.default_settings


AUTOTHROTTLE_ENABLED = True

BOT_NAME = "crawler"

CONCURRENT_REQUESTS = 16

DEFAULT_REQUEST_HEADERS = {
    **scrapy.settings.default_settings.DEFAULT_REQUEST_HEADERS,
    "Referer": "https://www.google.com/",
    "Upgrade-Insecure-Requests": "1",
}

DOWNLOAD_HANDLERS = {
    "http": "crawler.handlers.HTTPDownloadHandler",
    "https": "crawler.handlers.HTTPDownloadHandler",
}

DOWNLOADER_MIDDLEWARES = {
    "scrapy.downloadermiddlewares.useragent.UserAgentMiddleware": None,
    "scrapy.downloadermiddlewares.retry.RetryMiddleware": None,
    "scrapy_fake_useragent.middleware.RandomUserAgentMiddleware": 400,
    "scrapy_fake_useragent.middleware.RetryUserAgentMiddleware": 401,
}

DOWNLOAD_TIMEOUT = 60

GCS_PROJECT_ID = "wager-prod-1"

FAKEUSERAGENT_PROVIDERS = [
    "scrapy_fake_useragent.providers.FakeUserAgentProvider",
    "scrapy_fake_useragent.providers.FakerProvider",
    "scrapy_fake_useragent.providers.FixedUserAgentProvider",
]

FAKE_USERAGENT_RANDOM_UA_TYPE = "chrome"

FEEDS = {
    "gs://wager-crawler/%(name)s/%(time)s.json": {
        "format": "jsonlines",
        "indent": 2,
    },
}

FEED_STORE_EMPTY = False

LOG_LEVEL = "INFO"

NEWSPIDER_MODULE = "crawler.spiders"

RANDOMIZE_DOWNLOAD_DELAY = True

REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"

RETRY_EXCEPTIONS = [
    *scrapy.settings.default_settings.RETRY_EXCEPTIONS,
    "asyncio.exceptions.TimeoutError",
]

SCHEDULER_PRIORITY_QUEUE = "scrapy.pqueues.DownloaderAwarePriorityQueue"

SPIDER_MODULES = [
    "crawler.spiders",
]

TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36"  # noqa: E501
