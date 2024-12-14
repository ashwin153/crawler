# crawler

Use `crawl` to run a spider.

```bash
scrapy crawl crawler.spiders.infatuation_reviews
```

Use `shell` to launch an interactive Scrapy shell.

```bash
scrapy shell
```

Use `outputs.get` to get the output of a spider.

```python
from crawler import outputs
from crawler.spiders import resy_collections

outputs.get(resy_collections.Spider)
```
