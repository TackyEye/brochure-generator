from app.pipeline import assemble_context
from app.prompts import brochure_user_prompt
from app.schemas import BrochureRequest, LinkItem
from app.scraper import WebsitePage


def test_assemble_context_includes_home_and_extra_pages():
    home = WebsitePage("https://example.com", "Example", "We build widgets.", [])
    about = WebsitePage("https://example.com/about", "About", "Founded in 2019.", [])
    text = assemble_context(home, [(LinkItem(type="about page", url=about.url), about)])
    assert "Landing Page" in text
    assert "About Page" in text or "About page" in text
    assert "widgets" in text
    assert "2019" in text


def test_brochure_request_requires_only_website_url():
    request = BrochureRequest(url="https://example.com")
    assert str(request.url) == "https://example.com/"


def test_brochure_prompt_identifies_company_from_website_content():
    website_content = "## Landing Page (https://example.com)\n\nExample builds widgets."
    prompt = brochure_user_prompt(website_content)
    assert website_content in prompt
    assert "do not invent one" in prompt
