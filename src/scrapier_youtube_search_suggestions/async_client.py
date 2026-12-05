"""Asynchronous client for ``youtube-search-suggestions``.

A mirror of :mod:`scrapier_youtube_search_suggestions.client`: same
method names, same arguments, same return shapes, awaited. The two send
byte-identical payloads because both build them through
:mod:`scrapier_youtube_search_suggestions._params`, and a test asserts
the two surfaces stay in step.
"""
from __future__ import annotations

import asyncio
from typing import Any, AsyncIterator, Dict, List, Optional, Sequence, Union

import httpx

from . import _endpoints as ep
from . import _http
from . import _params as p
from .jobs import AsyncJob
from .models import Page
from .client import _UNLOCKED

__all__ = ["AsyncYoutubeSearchSuggestions"]


class AsyncYoutubeSearchSuggestions:
    """Expand a YouTube keyword into its autocomplete suggestions.

    Returns the search terms YouTube suggests for a seed query, and --
    with ``expansion_alphabet`` -- sweeps the alphabet to pull far more of
    them than the plain autocomplete shows.

    The keyword-research endpoint. ``enrich_entities`` additionally tells
    you which suggestions are real entities (a person, a song, a game)
    rather than plain phrases.

    Every call is authenticated with your Scrapier API key, sent in the
    ``X-API-Key`` header. The key is read from the ``api_key`` argument
    or, failing that, the ``SCRAPIER_API_KEY`` environment variable.

    ::

        async with AsyncYoutubeSearchSuggestions() as client:
            alphabet = "abcdefghijklmnopqrstuvwxyz"
            for s in await client.iter_search_suggestions(
                    "lofi", expansion_alphabet=alphabet, max_items=300):
                # text is the suggestion; seed_query echoes your seed
                print(s["text"], s["is_expansion"], s["is_entity"])

    Worth knowing before you parse the output:

    * **The suggestion is in ``text``; ``seed_query`` echoes your input.**
      Reading ``seed_query`` gives you back what you asked for on every row.

    * **``expansion_alphabet`` is the difference between a trickle and a
      dataset.** A plain call returned fourteen suggestions when measured;
      appending each letter of the alphabet to the seed pulls YouTube's
      suggestions for ``lofi a``, ``lofi b`` and so on. Rows from the sweep
      carry ``is_expansion`` true, so you can separate the two sources.

    * **``is_entity`` marks a term with a thing behind it** -- a named artist,
      game or film rather than a descriptive phrase. That distinction is
      usually what separates a term worth building content around from one that
      just happens to be typed.

    * This endpoint **does** paginate, unlike several other suggestion
      endpoints in this catalogue -- so ``iter_`` works and ``max_items`` is
      worth setting.

    Args:
        api_key: Your Scrapier key. Defaults to ``$SCRAPIER_API_KEY``.
        base_url: API root. Defaults to ``$SCRAPIER_BASE_URL`` or
            ``https://proxy.scrapier.io``.
        timeout: Per-request read timeout in seconds. The server allows
            itself 90s for this endpoint.
        max_retries: Retries for 429/503/5xx and transport failures, with
            jittered backoff that honours ``Retry-After``.
        http_client: An ``httpx.AsyncClient`` to reuse.
            When given, the caller owns closing it; otherwise this client
            manages its own.

    Raises:
        ConfigurationError: No API key was found.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: float = 150.0,
        max_retries: int = 3,
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        self._config = _http.Config.build(api_key, base_url, timeout, max_retries)
        self._owns_client = http_client is None
        self._client = http_client or httpx.AsyncClient(
            timeout=self._config.http_timeout()
        )

    # ── lifecycle ─────────────────────────────────────────────────────────
    @property
    def base_url(self) -> str:
        return self._config.base_url

    async def aclose(self) -> None:
        """Close the underlying connection pool, if this client owns it."""
        if self._owns_client:
            await self._client.aclose()

    async def __aenter__(self) -> "AsyncYoutubeSearchSuggestions":
        return self

    async def __aexit__(self, *exc_info: Any) -> None:
        await self.aclose()

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"<AsyncYoutubeSearchSuggestions base_url={self._config.base_url!r}>"

    # ── transport ─────────────────────────────────────────────────────────
    async def _send(self, endpoint: str, request: Dict[str, Any]) -> Dict[str, Any]:
        """Send one request, retrying what is worth retrying."""
        headers = dict(self._config.headers())
        headers.update(request.pop("headers", None) or {})
        attempt = 0
        while True:
            response: Optional[httpx.Response] = None
            try:
                response = await self._client.request(
                    headers=headers, timeout=self._config.http_timeout(), **request
                )
            except httpx.HTTPError as exc:
                if not _http.should_retry(None, attempt, self._config.max_retries):
                    raise _http.wrap_transport_error(exc, endpoint) from exc
            else:
                if not _http.should_retry(response, attempt, self._config.max_retries):
                    return _http.raise_for_response(response, endpoint)
            await asyncio.sleep(_http.backoff_delay(attempt, response))
            attempt += 1

    # ── account ───────────────────────────────────────────────────────────
    async def account(self) -> Dict[str, Any]:
        """Who your Scrapier key belongs to, and what it has left. Free."""
        return await self._send("me", _http.account_request(self._config))

    async def credits(self) -> Optional[int]:
        """Credit balance on this key, or ``None`` if the API did not report one."""
        return ((await self.account()).get("credits") or {}).get("balance")

    # ── generic access ────────────────────────────────────────────────────
    async def fetch(
        self,
        params: Optional[Dict[str, Any]] = None,
        *,
        method: str = "POST",
    ) -> Page:
        """Call the endpoint with a raw payload and return one :class:`Page`."""
        body = await self._send(
            ep.SLUG, _http.v2_request(self._config, ep.SLUG, params or {}, method)
        )
        return _http.to_page(body, ep.SLUG, ep.ITEMS_KEY)

    async def _page(
        self, params: Dict[str, Any], method: str, items_key: Optional[str] = None
    ) -> Page:
        body = await self._send(
            ep.SLUG, _http.v2_request(self._config, ep.SLUG, params, method)
        )
        return _http.to_page(body, ep.SLUG, items_key or ep.ITEMS_KEY)

    async def _walk(
        self,
        params: Dict[str, Any],
        *,
        max_items: Optional[int],
        max_pages: Optional[int],
        method: str,
        items_key: Optional[str] = None,
        carry: Sequence[str] = (),
    ) -> AsyncIterator[Dict[str, Any]]:
        """Yield rows across pages until the cursor runs out."""
        if max_items is not None and max_items <= 0:
            return
        keep = tuple(_UNLOCKED) + tuple(carry)
        carried = {k: params[k] for k in keep if params.get(k) is not None}
        taken, pages, seen_cursors = 0, 0, set()
        while True:
            page = await self._page(params, method, items_key)
            pages += 1
            rows, hit_limit = _http.truncate(page.items, max_items, taken)
            for row in rows:
                yield row
            taken += len(rows)
            if hit_limit or not page.has_more:
                return
            if max_pages is not None and pages >= max_pages:
                return
            cursor = page.next_cursor
            if cursor in seen_cursors:
                return
            seen_cursors.add(cursor)
            params = dict(carried, cursor=cursor)

    @staticmethod
    async def _collect(rows: AsyncIterator[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [row async for row in rows]

    # ── bulk jobs ─────────────────────────────────────────────────────────
    async def _poll(self, job_id: str) -> Dict[str, Any]:
        return await self._send(
            f"jobs/{job_id}", _http.job_request(self._config, job_id)
        )

    async def job(self, job_id: str) -> AsyncJob:
        """Re-attach to a job submitted earlier, by id, and poll it once."""
        handle = AsyncJob({"job": {"job_id": job_id}}, self._poll)
        return await handle.refresh()

    async def search_suggestions_page(
        self,
        query: Optional[str] = None,
        *,
        country: Optional[str] = None,
        language: Optional[str] = None,
        enrich_entities: Optional[bool] = None,
        expansion_alphabet: Optional[str] = None,
        cursor: Optional[str] = None,
        use_proxy: Optional[bool] = None,
        raw_data: Optional[bool] = None,
        method: str = "POST",
    ) -> Page:
        """One page from ``youtube-search-suggestions`` - 14 rows, envelope included.

        The envelope is on :class:`Page`, so you can hold the cursor
        yourself and resume later.

        Args:
            query: The seed term to expand. Required unless ``cursor`` is given.
            country: Which market's suggestions to get. Defaults to ``US``.
            language: Language for the suggestions. Defaults to the
                    country's.
            enrich_entities: Resolve which suggestions are known entities
                    and attach what they are. On by default, and what populates
                    ``entity`` and ``is_entity``.
            expansion_alphabet: Characters to append to the seed to pull
                    more suggestions -- pass ``"abcdefghijklmnopqrstuvwxyz"``
                    to sweep the alphabet. **This is how you get hundreds of
                    terms instead of fourteen**; rows from a sweep are marked
                    ``is_expansion``.
            cursor: ``next_cursor`` from the previous page.
        """
        p.require(query, cursor, "search_suggestions_page")
        return await self._page(
            p.build(
                query,
                country,
                language,
                enrich_entities,
                expansion_alphabet,
                cursor,
                use_proxy,
                raw_data,
            ),
            method,
        )

    def iter_search_suggestions(
        self,
        query: Any,
        *,
        country: Optional[str] = None,
        language: Optional[str] = None,
        enrich_entities: Optional[bool] = None,
        expansion_alphabet: Optional[str] = None,
        max_items: Optional[int] = None,
        max_pages: Optional[int] = None,
        use_proxy: Optional[bool] = None,
        method: str = "POST",
    ) -> AsyncIterator[Dict[str, Any]]:
        """Walk ``youtube-search-suggestions``, yielding one row at a time.

        Streaming, so you can stop early and stop paying. Bound it with
        ``max_items`` or ``max_pages``: every page is a billable
        request.

        Args:
            query: The seed term to expand.
            country: Which market's suggestions to get. Defaults to ``US``.
            language: Language for the suggestions. Defaults to the
                    country's.
            enrich_entities: Resolve which suggestions are known entities
                    and attach what they are. On by default, and what populates
                    ``entity`` and ``is_entity``.
            expansion_alphabet: Characters to append to the seed to pull
                    more suggestions -- pass ``"abcdefghijklmnopqrstuvwxyz"``
                    to sweep the alphabet. **This is how you get hundreds of
                    terms instead of fourteen**; rows from a sweep are marked
                    ``is_expansion``.
            max_items: Stop after this many rows. Each page is a billable
                request, so this is the main control on what a walk costs.
            max_pages: Stop after this many requests.
        """
        return self._walk(
            p.build(
                query,
                country,
                language,
                enrich_entities,
                expansion_alphabet,
                None,
                use_proxy,
            ),
            max_items=max_items,
            max_pages=max_pages,
            method=method,
        )

    async def search_suggestions(
        self,
        query: Any,
        **kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """:meth:`iter_search_suggestions` collected into a list."""
        return await self._collect(self.iter_search_suggestions(query, **kwargs))

    async def bulk(
        self,
        queries: Union[Any, Sequence[Any]],
        *,
        country: Optional[str] = None,
        language: Optional[str] = None,
        enrich_entities: Optional[bool] = None,
        expansion_alphabet: Optional[str] = None,
        max_items: Optional[int] = None,
        use_proxy: Optional[bool] = None,
        idempotency_key: Optional[str] = None,
    ) -> AsyncJob:
        """Submit many inputs as one background job.

        Where :meth:`search_suggestions` runs one scrape inside the HTTP
        request, this queues the work and hands back a
        :class:`~scrapier_youtube_search_suggestions.jobs.AsyncJob` to
        poll - the right shape for hundreds of inputs.

        ::

            job = await client.bulk([...], max_items=1000)
            rows = await job.wait(timeout=1800)

        Args:
            queries: One input or a sequence of them.
            max_items: Rows per input, up to 10,000.
            idempotency_key: Sent as an ``Idempotency-Key`` header for
                first-party callers that honour it. Measured against
                ``proxy.scrapier.io`` it makes no difference, because
                dedupe there is already keyed on the parameters.

        Submits are deduplicated server-side on the request's own
        parameters, so an identical request returns the job the first
        one created - **including when that job failed**. Vary a
        parameter to force a fresh attempt.
        """
        body = await self._send(
            ep.SLUG,
            _http.v1_request(
                self._config,
                ep.SLUG,
                p.bulk_build(
                    queries,
                    country,
                    language,
                    enrich_entities,
                    expansion_alphabet,
                    max_items,
                    use_proxy,
                ),
                idempotency_key,
            ),
        )
        return AsyncJob(body, self._poll)
