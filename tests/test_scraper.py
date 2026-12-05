from app.scraper import UnsafeURLError, assert_public_http_url, normalize_link, unique_links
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
