# Atlas Copy — Sales Brochure Generator

A recruiter-facing demo that turns a company website into a short brochure.

Paste a company name and URL. The app scrapes the homepage, asks an LLM which pages actually belong in a brochure, reads those pages, then streams a markdown brochure you can copy, download, or print to PDF.

This is a production-style rewrite of the Week 1 brochure notebook from Ed Donner’s LLM Engineering course: packaged as an API, a live web UI, and a small test suite instead of a notebook.

## Why this project exists

Sales, recruiting, and investment teams often need a one-pager from a messy public website. Doing that by hand is slow. Ranking links with brittle CSS selectors is worse. An LLM is a good fit for “which of these 80 links are About / Customers / Careers?” and for turning the extracted text into a readable brief.

## Live demo

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
copy .env.example .env          # then add your OPENAI_API_KEY
uvicorn app.main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

- **Generate brochure** runs the live pipeline (needs `OPENAI_API_KEY`).
- **Load sample** shows the layout with no API call, useful when walking someone through the UI.

## Architecture

```text
Browser
  │  POST /api/brochure
  ▼
FastAPI  ──► scraper (homepage) ──► LLM JSON (relevant links)
                 │                         │
                 └──── extra pages ◄───────┘
                              │
                              ▼
                    LLM stream (markdown brochure)
                              │
                              ▼
                    SSE events → live UI
```

Two model calls, on purpose:

1. **Link selection** — structured JSON, low temperature, same-site filter, cap of a few pages.
2. **Brochure writing** — streamed markdown, tone chosen by the user (customers, investors, recruits, or witty).

The scraper fetches each page once, strips scripts/styles, resolves relative URLs, and rejects localhost / private hosts so the demo is not an open SSRF proxy.

## Project layout

```text
app/           FastAPI app, scraper, prompts, pipeline
static/        Demo website
tests/         URL safety and context assembly
Dockerfile     Optional container deploy
```

## API

`GET /api/health` — whether an API key is configured, plus model names.

`POST /api/brochure`

```json
{
  "company_name": "Hugging Face",
  "url": "https://huggingface.co",
  "tone": "professional"
}
```

Server-sent events: `status`, `home`, `links`, `token`, `done`, `error`.

## Skills this is meant to show

- Multi-step LLM workflow (tool-like scrape, then generate)
- Structured JSON from a model, then validated with Pydantic
- Streaming UX instead of a spinner that sits there for 20 seconds
- Basic web security on user-supplied URLs
- A demo you can actually click through in an interview

## Tests

```bash
pytest
```

## Hosting (GitHub + Vercel)

The site runs on **Vercel**, not on your laptop. After deploy, Vercel keeps it online even when your machine is off.

Do **not** put the OpenAI key in the repo, notebooks, or GitHub files. GitHub Actions secrets are for CI workflows; they are not injected into a live website. The live app reads **Vercel Environment Variables**.

1. Push this project to GitHub (public is fine for a portfolio). `.env` is gitignored.
2. Import the repo at [vercel.com/new](https://vercel.com/new). Vercel detects FastAPI from `app/main.py`.
3. In the Vercel project, open **Settings → Environment Variables** and add `OPENAI_API_KEY` with your key for Production only. Add Preview only if you need it, and use a separate key for previews from branches you do not fully trust. Keep the production key out of preview deployments.
4. Deploy. Confirm `/api/health` shows `"has_api_key": true`.

The key is kept on the server and is not sent to visitors' browsers. Anyone whose code is deployed with access to the environment variable could still expose it, so protect the production branch and rotate the key if it is ever exposed.
