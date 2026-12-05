"""YouTube Search Suggestions Scraper: quickstart.

    export SCRAPIER_API_KEY=sk_live_...
    python examples/quickstart.py
"""
from scrapier_youtube_search_suggestions import YoutubeSearchSuggestions

client = YoutubeSearchSuggestions()  # reads SCRAPIER_API_KEY

alphabet = "abcdefghijklmnopqrstuvwxyz"
for s in client.iter_search_suggestions(
        "lofi", expansion_alphabet=alphabet, max_items=300):
    # text is the suggestion; seed_query echoes your seed
    print(s["text"], s["is_expansion"], s["is_entity"])
