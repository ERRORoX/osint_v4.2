# Local OSINT Panel integration changes by ERRORoX, 2026-12-06. See ../INTEGRATION.md.
import re
import requests
import random
from urllib.parse import urljoin, urlparse

from core.utils import verb, xml_parser
from core.config import DISALLOWED_PATHS
from core.colors import run, good
from plugins.wayback import time_machine


def zap(input_url, archive, domain, host, internal, robots, proxies):
    """Discover same-host seeds without crawling robots.txt disallowed paths."""
    target_host = (urlparse(input_url).hostname or "").lower()
    if archive:
        print("%s Fetching URLs from archive.org" % run)
        try:
            archived_urls = time_machine(host, "host")
            same_host = [
                item for item in archived_urls
                if (urlparse(item).hostname or "").lower() == target_host
            ]
            for item in same_host:
                internal.add(item)
                verb("Wayback seed", item)
            print("%s Retrieved %i same-host URLs from archive.org" % (good, len(same_host)))
        except Exception as exc:
            print("%s Wayback lookup unavailable: %s" % (good, type(exc).__name__))

    try:
        response = requests.get(
            urljoin(input_url.rstrip("/") + "/", "robots.txt"),
            proxies=random.choice(proxies), timeout=10, verify=True
        ).text
    except requests.RequestException:
        response = ""

    if response and "<body" not in response.lower():
        matches = re.findall(r"^\s*(Allow|Disallow):\s*(.*?)\s*$", response, re.I | re.M)
        for directive, path in matches:
            if not path:
                continue
            absolute = urljoin(input_url.rstrip("/") + "/", path.lstrip("/"))
            if (urlparse(absolute).hostname or "").lower() != target_host:
                continue
            robots.add(absolute)
            if directive.lower() == "disallow":
                DISALLOWED_PATHS.add(absolute)
            else:
                internal.add(absolute)
        if matches:
            print("%s robots.txt paths discovered: %s" % (good, len(matches)))

    try:
        sitemap = requests.get(
            urljoin(input_url.rstrip("/") + "/", "sitemap.xml"),
            proxies=random.choice(proxies), timeout=10, verify=True
        ).text
    except requests.RequestException:
        sitemap = ""

    if sitemap and "<body" not in sitemap.lower():
        matches = xml_parser(sitemap)
        same_host = [
            item for item in matches
            if (urlparse(item).hostname or "").lower() == target_host
        ]
        for item in same_host:
            internal.add(item)
        if same_host:
            print("%s Same-host sitemap URLs retrieved: %s" % (good, len(same_host)))
