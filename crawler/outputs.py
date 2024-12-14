import io
from typing import Literal, Type

import re
import google.cloud.storage
import pandas
import scrapy

from crawler.settings import FEEDS


def get(
    spider: Type[scrapy.Spider],
    *,
    select: Literal["all", "latest"] = "latest",
) -> pandas.DataFrame:
    """Get the output of the ``spider`` from GCS.

    :param spider: Spider to get the output of.
    :param select: Outputs to select. (latest)
    :return: Output of the spider.
    """
    client = google.cloud.storage.Client()
    bucket = client.bucket(_default_bucket())

    all_blobs = bucket.list_blobs(prefix=spider.name)
    assert all_blobs, f"{spider.name} has no stored output"

    if select == "all":
        blobs = all_blobs
    elif select == "latest":
        blobs = [max(all_blobs, key=lambda blob: blob.name)]
    else:
        raise NotImplementedError(f"{select} is not supported")

    return pandas.concat([
        pandas.read_json(io.BytesIO(blob.download_as_bytes()), lines=True)
        for blob in blobs
    ])


def _default_bucket() -> str:
    for feed in sorted(FEEDS):
        if match := re.match("gs://([^/]+).*", feed):
            return match.group(1)
    
    raise ValueError("no gcs bucket feed is defined in crawler.settings.FEEDS")
