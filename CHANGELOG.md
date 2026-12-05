# Changelog

All notable changes to `scrapier-youtube-search-suggestions` are
recorded here. This project follows [Semantic
Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-10-28

First release. Wraps the `youtube-search-suggestions` endpoint.

### Added

- `YoutubeSearchSuggestions` and `AsyncYoutubeSearchSuggestions`, with identical surfaces.
- `search_suggestions`, `iter_search_suggestions` and `search_suggestions_page`, bounded by `max_items` and `max_pages`, with a repeated-cursor guard so a server that re-serves a cursor cannot bill an endless loop.
- `bulk()` and `job()` for the v1 background job form, with `Job`/`AsyncJob` handles that poll, wait and reattach by id.
- A typed error hierarchy under `ScrapierError`, including `InsufficientCreditsError` carrying `.balance` and `.required`, and `RateLimitError` carrying `.retry_after`. 429/503/5xx and transport failures retry with jittered backoff; 400/401/404 and a 402 about the balance do not.
- `scrapier-youtube-search-suggestions` command-line tool, JSON-only on stdout.
- `fetch()` as an escape hatch for parameters not yet wrapped.
- `py.typed`, so type checkers see the annotations.

### Renamed parameters

The wire name is kept in `_params.py` and nowhere else:

- `query` for the wire's `queries`.

### Notes on the API

Measured against the live endpoint and documented in the README rather
than smoothed over:

- **The suggestion is in ``text``; ``seed_query`` echoes your input.**
Reading ``seed_query`` gives you back what you asked for on every row.

- **``expansion_alphabet`` is the difference between a trickle and a
dataset.** A plain call returned fourteen suggestions when measured;
appending each letter of the alphabet to the seed pulls YouTube's
suggestions for ``lofi a``, ``lofi b`` and so on. Rows from the sweep
carry ``is_expansion`` true, so you can separate the two sources.

- **``is_entity`` marks a term with a thing behind it** -- a named
artist, game or film rather than a descriptive phrase. That distinction
is usually what separates a term worth building content around from one
that just happens to be typed.

- This endpoint **does** paginate, unlike several other suggestion
endpoints in this catalogue -- so ``iter_`` works and ``max_items`` is
worth setting.

[0.1.0]: https://github.com/devscraper-007/scrapier-youtube-search-suggestions/releases/tag/v0.1.0
