from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any
from urllib.parse import urlparse

from app.config import settings
from app.llm import complete_json, stream_markdown
from app.prompts import (
    LINK_SYSTEM_PROMPT,
    brochure_system_prompt,
    brochure_user_prompt,
    links_user_prompt,
)
from app.schemas import LinkItem, LinkSelection, Tone
from app.scraper import ScrapeError, WebsitePage, fetch_page


def _same_site(candidate: str, home: str) -> bool:
    home_host = (urlparse(home).hostname or "").lower().removeprefix("www.")
    cand_host = (urlparse(candidate).hostname or "").lower().removeprefix("www.")
    return bool(home_host) and cand_host == home_host


def select_relevant_links(home_url: str, discovered: list[str]) -> list[LinkItem]:
    capped = discovered[: settings.max_links_to_llm]
    raw = complete_json(LINK_SYSTEM_PROMPT, links_user_prompt(home_url, capped))
    parsed = LinkSelection.model_validate(json.loads(raw))
    selected: list[LinkItem] = []
    seen: set[str] = set()
    for item in parsed.links:
        if item.url in seen or not _same_site(item.url, home_url):
            continue
        seen.add(item.url)
        selected.append(item)
        if len(selected) >= settings.max_relevant_pages:
            break
    return selected


def assemble_context(home: WebsitePage, extras: list[tuple[LinkItem, WebsitePage]]) -> str:
    parts = [f"## Landing Page ({home.url})\n\n{home.truncated_text}"]
    for link, page in extras:
        parts.append(f"## {link.type.title()} ({page.url})\n\n{page.truncated_text}")
    return "\n\n".join(parts)[: settings.max_prompt_chars]


def generate_brochure_events(company_name: str, url: str, tone: Tone) -> Iterator[dict[str, Any]]:
    yield {"event": "status", "data": {"stage": "fetch_home", "message": "Reading the company homepage"}}
    home = fetch_page(url)
    yield {
        "event": "home",
        "data": {"url": home.url, "title": home.title, "link_count": len(home.links)},
    }

    yield {
        "event": "status",
        "data": {"stage": "select_links", "message": "Choosing the pages that belong in a brochure"},
    }
    selected = select_relevant_links(home.url, home.links)
    yield {
        "event": "links",
        "data": {"links": [item.model_dump() for item in selected]},
    }

    extras: list[tuple[LinkItem, WebsitePage]] = []
    for item in selected:
        yield {
            "event": "status",
            "data": {"stage": "fetch_pages", "message": f"Reading {item.type}: {item.url}"},
        }
        try:
            extras.append((item, fetch_page(item.url)))
        except ScrapeError:
            continue

    yield {
        "event": "status",
        "data": {"stage": "write", "message": "Writing the brochure"},
    }
    context = assemble_context(home, extras)
    user_prompt = brochure_user_prompt(company_name, context)
    for token in stream_markdown(brochure_system_prompt(tone), user_prompt):
        yield {"event": "token", "data": {"text": token}}

    yield {"event": "done", "data": {"company": company_name, "source": home.url}}
