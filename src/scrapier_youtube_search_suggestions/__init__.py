"""Official Python client for the Scrapier ``youtube-search-suggestions`` endpoint.

Expand a YouTube keyword into its autocomplete suggestions.

Returns the search terms YouTube suggests for a seed query, and -- with
``expansion_alphabet`` -- sweeps the alphabet to pull far more of them
than the plain autocomplete shows.

The keyword-research endpoint. ``enrich_entities`` additionally tells
you which suggestions are real entities (a person, a song, a game)
rather than plain phrases.

::

    from scrapier_youtube_search_suggestions import YoutubeSearchSuggestions

    client = YoutubeSearchSuggestions(api_key="sk_live_...")   # or $SCRAPIER_API_KEY

    alphabet = "abcdefghijklmnopqrstuvwxyz"
    for s in client.iter_search_suggestions(
            "lofi", expansion_alphabet=alphabet, max_items=300):
        # text is the suggestion; seed_query echoes your seed
        print(s["text"], s["is_expansion"], s["is_entity"])

For many inputs at once there is ``client.bulk(...)``, which submits a
background job instead of paging.

:class:`AsyncYoutubeSearchSuggestions` is the same surface, awaited.

One package per endpoint: this one wraps ``youtube-search-suggestions``
and nothing else. See the README for the other Scrapier endpoint
packages.

Create a key at https://app.scrapier.io/dashboard/api-keys.
"""
from ._endpoints import ENDPOINT, ITEMS_KEY, SLUG, BULK_INPUT_KEY
from ._http import DEFAULT_BASE_URL, ENV_API_KEY, ENV_BASE_URL
from ._version import __version__
from .async_client import AsyncYoutubeSearchSuggestions
from .client import YoutubeSearchSuggestions
from .errors import (
    APIError,
    AuthenticationError,
    BadRequestError,
    ConfigurationError,
    InsufficientCreditsError,
    JobFailedError,
    NotFoundError,
    RateLimitError,
    ScrapeTimeoutError,
    ScrapierError,
    ServerError,
    ServiceUnavailableError,
    TransportError,
)
from .jobs import AsyncJob, Job
from .models import Page

__all__ = [
    "__version__",
    "YoutubeSearchSuggestions",
    "AsyncYoutubeSearchSuggestions",
    "Page",
    "Job",
    "AsyncJob",
    "ScrapierError",
    "ConfigurationError",
    "TransportError",
    "APIError",
    "BadRequestError",
    "AuthenticationError",
    "InsufficientCreditsError",
    "NotFoundError",
    "RateLimitError",
    "ServiceUnavailableError",
    "ScrapeTimeoutError",
    "ServerError",
    "JobFailedError",
    "DEFAULT_BASE_URL",
    "ENV_API_KEY",
    "ENV_BASE_URL",
    "ENDPOINT",
    "SLUG",
    "ITEMS_KEY",
    "BULK_INPUT_KEY",
]
