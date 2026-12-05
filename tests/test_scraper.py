from types import SimpleNamespace

from app.scraper import (
    UnsafeURLError,
    assert_public_http_url,
    fetch_page,
    normalize_link,
    unique_links,
)
import pytest


def test_normalize_link_resolves_relative_paths():
    assert (
        normalize_link("https://example.com/home", "/about")
        == "https://example.com/about"
    )


def test_normalize_link_skips_mailto_and_hashes():
    assert normalize_link("https://example.com", "mailto:hi@example.com") is None
    assert normalize_link("https://example.com", "#team") is None


def test_unique_links_dedupes():
    links = unique_links(
        "https://example.com",
        ["/about", "https://example.com/about", "/careers", "javascript:void(0)"],
    )
    assert links == ["https://example.com/about", "https://example.com/careers"]


def test_localhost_is_rejected():
    with pytest.raises(UnsafeURLError):
        assert_public_http_url("http://localhost:8000/secret")


def test_file_scheme_is_rejected():
    with pytest.raises(UnsafeURLError):
        assert_public_http_url("file:///etc/passwd")


def test_fetch_page_rejects_redirect_to_private_host(monkeypatch):
    requested_urls = []

    def fake_get(url, **kwargs):
        requested_urls.append(url)
        return SimpleNamespace(
            status_code=302,
            headers={"Location": "http://127.0.0.1/admin"},
        )

    monkeypatch.setattr("app.scraper.requests.get", fake_get)
    monkeypatch.setattr(
        "app.scraper.hostname_is_public",
        lambda hostname: hostname == "example.com",
    )

    with pytest.raises(UnsafeURLError):
        fetch_page("https://example.com")

    assert requested_urls == ["https://example.com"]
