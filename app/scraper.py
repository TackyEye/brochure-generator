from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from app.config import settings

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}

SKIP_SCHEMES = ("mailto:", "javascript:", "tel:", "data:")
REDIRECT_STATUS_CODES = {301, 302, 303, 307, 308}
MAX_REDIRECTS = 5


class ScrapeError(Exception):
    pass


class UnsafeURLError(ScrapeError):
    pass


class WebsitePage:
    def __init__(self, url: str, title: str, text: str, links: list[str]):
        self.url = url
        self.title = title
        self.text = text
        self.links = links

    @property
    def truncated_text(self) -> str:
        body = f"{self.title}\n\n{self.text}"
        return body[: settings.max_chars_per_page]


def hostname_is_public(hostname: str) -> bool:
    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror as exc:
        raise UnsafeURLError(f"Could not resolve host: {hostname}") from exc

    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
        ):
            return False
    return True


def assert_public_http_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise UnsafeURLError("Only http and https URLs are allowed.")
    if not parsed.hostname:
        raise UnsafeURLError("URL is missing a hostname.")
    if parsed.hostname.lower() in {"localhost"}:
        raise UnsafeURLError("Localhost URLs are not allowed.")
    if not hostname_is_public(parsed.hostname):
        raise UnsafeURLError("That host resolves to a private or reserved address.")


def normalize_link(base_url: str, href: str) -> str | None:
    if not href:
        return None
    cleaned = href.strip()
    if cleaned.startswith("#") or cleaned.lower().startswith(SKIP_SCHEMES):
        return None
    absolute = urljoin(base_url, cleaned)
    parsed = urlparse(absolute)
    if parsed.scheme not in ("http", "https"):
        return None
    return absolute


def unique_links(base_url: str, hrefs: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for href in hrefs:
        absolute = normalize_link(base_url, href)
        if not absolute or absolute in seen:
            continue
        seen.add(absolute)
        ordered.append(absolute)
    return ordered


def fetch_page(url: str) -> WebsitePage:
    try:
        current_url = url
        for redirect_count in range(MAX_REDIRECTS + 1):
            assert_public_http_url(current_url)
            response = requests.get(
                current_url,
                headers=HEADERS,
                timeout=settings.request_timeout_seconds,
                allow_redirects=False,
            )
            if response.status_code not in REDIRECT_STATUS_CODES:
                response.raise_for_status()
                break

            location = response.headers.get("Location")
            if not location:
                raise ScrapeError("The website returned a redirect without a destination.")
            if redirect_count == MAX_REDIRECTS:
                raise ScrapeError("The website redirected too many times.")
            current_url = urljoin(current_url, location)
    except requests.RequestException as exc:
        raise ScrapeError(f"Could not fetch {url}: {exc}") from exc

    soup = BeautifulSoup(response.content, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else "No title found"
    if soup.body:
        for tag in soup.body(["script", "style", "noscript", "svg", "img", "input"]):
            tag.decompose()
        text = soup.body.get_text(separator="\n", strip=True)
    else:
        text = soup.get_text(separator="\n", strip=True)

    hrefs = [anchor.get("href") for anchor in soup.find_all("a")]
    links = unique_links(str(response.url), [h for h in hrefs if h])
    return WebsitePage(url=str(response.url), title=title, text=text, links=links)
