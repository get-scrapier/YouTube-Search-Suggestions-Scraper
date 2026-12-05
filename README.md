[![YouTube Search Suggestions Scraper API by Scrapier](assets/banner.svg)](https://scrapier.io?utm_source=github&utm_medium=referral&utm_content=youtube-search-suggestions-scraper)

# YouTube Search Suggestions Scraper for Python

Get YouTube search suggestions for any keyword, as JSON. Built on the [Scrapier API](https://scrapier.io?utm_source=github&utm_medium=referral&utm_content=youtube-search-suggestions-scraper):
one HTTPS request, no headless browser to run, no parser to maintain.

[![tests](https://github.com/get-scrapier/YouTube-Search-Suggestions-Scraper/actions/workflows/test.yml/badge.svg)](https://github.com/get-scrapier/YouTube-Search-Suggestions-Scraper/actions/workflows/test.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)](pyproject.toml)
[![Get a free API key](https://img.shields.io/badge/Get_a_free_API_key-F4511E)](https://app.scrapier.io/dashboard/api-keys?utm_source=github&utm_medium=referral&utm_content=youtube-search-suggestions-scraper)

[Quickstart](#quickstart) · [Fields](#what-it-does) · [CLI](#command-line) · [FAQ](#faq)

## Quickstart

1. Get an API key from the [Scrapier dashboard](https://app.scrapier.io/dashboard/api-keys?utm_source=github&utm_medium=referral&utm_content=youtube-search-suggestions-scraper). No credit card needed to start.
2. Install:

   ```bash
   pip install git+https://github.com/get-scrapier/YouTube-Search-Suggestions-Scraper
   ```

3. Run:

```python
from scrapier_youtube_search_suggestions import YoutubeSearchSuggestions

client = YoutubeSearchSuggestions(api_key="sk_live_...")   # or set SCRAPIER_API_KEY

alphabet = "abcdefghijklmnopqrstuvwxyz"
for s in client.iter_search_suggestions(
        "lofi", expansion_alphabet=alphabet, max_items=300):
    # text is the suggestion; seed_query echoes your seed
    print(s["text"], s["is_expansion"], s["is_entity"])
```

The same code is in [`examples/quickstart.py`](examples/quickstart.py).

## Use cases

- **Keyword research**
- **Video SEO**
- **Content ideas**
- **Trend discovery**

## What it does

Returns the search terms YouTube suggests for a seed query, and -- with
``expansion_alphabet`` -- sweeps the alphabet to pull far more of them
than the plain autocomplete shows.

The keyword-research endpoint. ``enrich_entities`` additionally tells
you which suggestions are real entities (a person, a song, a game)
rather than plain phrases.

Wraps the `youtube-search-suggestions` endpoint, 14 rows a page.

## Three ways to call

```python
# 1. A list. For scripts and one-liners.
rows = client.search_suggestions(query, max_items=100)

# 2. A generator. Streams, so you can stop early and stop paying.
for row in client.iter_search_suggestions(query):
    handle(row)

# 3. A page at a time. You hold the cursor, so you can resume later.
page = client.search_suggestions_page(query)
save(page.items)
while page.has_more:
    page = client.search_suggestions_page(cursor=page.next_cursor)
    save(page.items)
```

A `Page` carries the rows plus the envelope:

```python
page.items          # the rows
page.next_cursor    # opaque string, or None
page.has_more       # bool
page.raw_responses  # upstream payloads, when raw_data=True
page.data           # the whole envelope
len(page)           # number of rows
```

## Fields you actually get back

Observed on live responses, not copied from a schema.

| Field | Notes |
|---|---|
| `text` | **the suggested term** -- this is the field you want |
| `keyword` | the term as YouTube returns it |
| `seed_query`, `seed_position` | which seed produced it, and where that seed ranked |
| `is_expansion` | **whether it came from an alphabet sweep** rather than the plain autocomplete |
| `is_verbatim` | whether it matches the seed exactly |
| `entity`, `is_entity`, `subtypes` | what the term refers to, when ``enrich_entities`` resolved it |
| `type`, `type_code` | how YouTube classifies the suggestion |
| `depth` | how far from the seed it is |
| `word_count` | how many words it has |
| `search_url` | a ready-made search link for the term |
| `country`, `language` | locale |
| `position`, `scraped_at` | where it ranked, and when |

## Options

| Argument | What it does |
|---|---|
| `country` | Which market's suggestions to get. Defaults to ``US``. |
| `language` | Language for the suggestions. Defaults to the country's. |
| `enrich_entities` | Resolve which suggestions are known entities and attach what they are. On by default, and what populates ``entity`` and ``is_entity``. |
| `expansion_alphabet` | Characters to append to the seed to pull more suggestions -- pass ``"abcdefghijklmnopqrstuvwxyz"`` to sweep the alphabet. **This is how you get hundreds of terms instead of fourteen**; rows from a sweep are marked ``is_expansion``. |

## Quirks worth knowing

**The suggestion is in ``text``; ``seed_query`` echoes your input.**
Reading ``seed_query`` gives you back what you asked for on every row.

**``expansion_alphabet`` is the difference between a trickle and a
dataset.** A plain call returned fourteen suggestions when measured;
appending each letter of the alphabet to the seed pulls YouTube's
suggestions for ``lofi a``, ``lofi b`` and so on. Rows from the sweep
carry ``is_expansion`` true, so you can separate the two sources.

**``is_entity`` marks a term with a thing behind it** -- a named artist,
game or film rather than a descriptive phrase. That distinction is
usually what separates a term worth building content around from one
that just happens to be typed.

This endpoint **does** paginate, unlike several other suggestion
endpoints in this catalogue -- so ``iter_`` works and ``max_items`` is
worth setting.

## Pairs with

This endpoint's rows carry the input another package needs:

- `scrapier-youtube-search-full`

## Controlling what you spend

Each page is a billable request, so bound a broad walk:

```python
client.search_suggestions(query, max_items=200)   # stop after 200 rows
client.search_suggestions(query, max_pages=5)     # stop after 5 requests
```

`max_items` truncates mid-page rather than buying another page to fill a
quota. Checking your balance is free:

```python
print(client.credits())
print(client.account())
```

## Async

`AsyncYoutubeSearchSuggestions` exposes every method
`YoutubeSearchSuggestions` does, with identical arguments.

```python
import asyncio
from scrapier_youtube_search_suggestions import AsyncYoutubeSearchSuggestions

async def main():
    async with AsyncYoutubeSearchSuggestions() as client:
        rows = await client.search_suggestions(query)

asyncio.run(main())
```

## Bulk jobs

For hundreds of inputs, submit one background job instead of paging:

```python
job = client.bulk([...], max_items=1000)   # up to 10,000 per input
print(job.job_id, job.status)

rows = job.wait(timeout=1800, poll_interval=5)
```

Reattach from another process with `client.job(job_id)`, then read
`job.data`.

Submits are deduplicated server-side on the request parameters, so an
identical submit returns the job the first one created — including when
that job **failed**. Vary a parameter to force a fresh attempt.

## Errors

Everything derives from `ScrapierError`, so one `except` can catch the
lot while you still get to be specific when it matters.

```python
from scrapier_youtube_search_suggestions import InsufficientCreditsError, RateLimitError, ScrapierError

try:
    rows = client.search_suggestions(query)
except InsufficientCreditsError as exc:
    print(f"out of credits: {exc.balance} left, {exc.required} needed")
except RateLimitError as exc:
    print(f"slow down for {exc.retry_after}s")
except ScrapierError as exc:
    print(f"something else: {exc}")
```

| Exception | When |
|---|---|
| `ConfigurationError` | no API key, or a reserved parameter was passed |
| `TransportError` | the request never got a response |
| `BadRequestError` | 400 — bad input |
| `AuthenticationError` | 401 — bad or missing key |
| `InsufficientCreditsError` | 402 with a balance — carries `.balance` and `.required` |
| `NotFoundError` | 404 |
| `RateLimitError` | 429 — carries `.retry_after` |
| `ScrapeTimeoutError` | 504 — the scrape itself ran out of time |
| `ServiceUnavailableError` | 503 |
| `ServerError` | 5xx |
| `JobFailedError` | a bulk job finished in `failed` — carries `.errors` |
| `APIError` | the base for anything with a status code |

429, 503, 5xx and transport failures are retried automatically with
jittered backoff that honours `Retry-After`. 400, 401, 404 and a 402
about your balance are not — retrying those only wastes time.

## Command line

```bash
export SCRAPIER_API_KEY=sk_live_...

scrapier-youtube-search-suggestions <query> --max-items 50 --jsonl
```

JSON on stdout and nothing else, so it pipes. Global flags (`--api-key`,
`--base-url`, `--timeout`, `--jsonl`, `--indent`) work anywhere on the
line. Exit codes: `0` success, `2` usage or configuration, `3` API
error.

## Client reference

```python
YoutubeSearchSuggestions(
    api_key=None,        # falls back to $SCRAPIER_API_KEY
    base_url=None,       # falls back to $SCRAPIER_BASE_URL, then the default
    timeout=150.0,
    max_retries=3,       # for 429/503/5xx and transport failures
    http_client=None,    # bring your own httpx.Client
)
```

The key is sent in the `X-API-Key` header only — never in a URL or a
request body, so it will not end up in a proxy log.

Every call also accepts `method="GET"` if you would rather the
parameters went in the query string, `use_proxy=True` to route the
scrape through Scrapier's proxy pool, and `raw_data=True` to get the
upstream payloads instead of parsed rows.

Python 3.9+. The only dependency is `httpx`. Ships `py.typed`.

## FAQ

### Is this YouTube Search Suggestions Scraper free?
The client code is MIT-licensed. It needs a Scrapier API key, and requests are
billed in credits; failed requests are not billed. See
[pricing](https://scrapier.io/pricing?utm_source=github&utm_medium=referral&utm_content=youtube-search-suggestions-scraper). You can start without a credit card.

### Do I need proxies or a headless browser?
No. The scrape runs on Scrapier's servers and returns JSON.

### How do I scrape in bulk?
Use [bulk jobs](#bulk-jobs): submit many inputs as one background job, then `job.wait()`.

### Can an AI agent use this?
Yes. See [`AGENTS.md`](AGENTS.md), or connect the
[Scrapier MCP server](https://docs.scrapier.io/ai/mcp/?utm_source=github&utm_medium=referral&utm_content=youtube-search-suggestions-scraper).

## More from Scrapier

180+ endpoints across 35+ platforms: [browse them all](https://github.com/get-scrapier).

## Support

[Open an issue](https://github.com/get-scrapier/YouTube-Search-Suggestions-Scraper/issues) or read the [docs](https://docs.scrapier.io/?utm_source=github&utm_medium=referral&utm_content=youtube-search-suggestions-scraper).

## License

MIT. See [LICENSE](LICENSE).
