from app.schemas import Tone

LINK_SYSTEM_PROMPT = """
You select the most useful company website links for writing a sales brochure.
Prefer About, Product, Customers, Culture, Careers, Team, and Investors pages.
Skip Terms of Service, Privacy, login, cart, cookie, and email links.
Always return absolute https URLs.
Respond as JSON with this shape:
{"links": [{"type": "about page", "url": "https://example.com/about"}]}
""".strip()

TONE_INSTRUCTIONS: dict[Tone, str] = {
    "professional": "Write a clear, confident brochure for prospective customers.",
    "investor": "Write for investors: traction, market, differentiation, and why the company matters.",
    "recruiting": "Write for candidates: culture, mission, career paths, and why people join.",
    "witty": "Write a short, witty brochure that stays factual and never mean-spirited.",
}


def brochure_system_prompt(tone: Tone) -> str:
    return f"""
You analyze several pages from a company website and produce a short brochure.
{TONE_INSTRUCTIONS[tone]}
Respond in markdown without wrapping the whole document in a code fence.
Use a title, a one-paragraph positioning statement, then short sections such as
What we do, Who we serve, Why it matters, Culture, and Careers when the source supports them.
If a section is not supported by the source, omit it rather than inventing facts.
""".strip()


def links_user_prompt(url: str, links: list[str]) -> str:
    listed = "\n".join(links) if links else "(no links found)"
    return f"""
Here is the list of links on {url}.
Choose the most relevant brochure pages and return full https URLs as JSON.
Do not include Terms of Service, Privacy, email, or login links.

Links (some may be relative):

{listed}
""".strip()


def brochure_user_prompt(assembled_pages: str) -> str:
    return f"""
Identify the company from its website content. Use the name shown on the site, and do not invent one if it is unclear.
Here are the contents of the landing page and other relevant pages.
Build a short brochure in markdown without code fences.

{assembled_pages}
""".strip()
