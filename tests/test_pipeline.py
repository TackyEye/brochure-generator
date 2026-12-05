from app.pipeline import assemble_context
from app.schemas import LinkItem
from app.scraper import WebsitePage


def test_assemble_context_includes_home_and_extra_pages():
    home = WebsitePage("https://example.com", "Example", "We build widgets.", [])
    about = WebsitePage("https://example.com/about", "About", "Founded in 2019.", [])
    text = assemble_context(home, [(LinkItem(type="about page", url=about.url), about)])
    assert "Landing Page" in text
    assert "About Page" in text or "About page" in text
    assert "widgets" in text
    assert "2019" in text
