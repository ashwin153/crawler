import os

import scrapy.cmdline

import crawler.settings


os.environ["SCRAPY_SETTINGS_MODULE"] = crawler.settings.__name__
scrapy.cmdline.execute()
