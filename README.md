# Morning AI briefing (podcast feed)

Each morning a scheduled Claude run writes the briefing, records it, and adds it here as an episode.

- Feed: https://happytrails299.github.io/morning-briefing-k7q3x/feed.xml
- `make_edition.py` records `edition.json` as `briefing.mp3` (Kokoro voice, offline).
- `publish_episode.py` adds it to `episodes/` and rewrites `feed.xml`, keeping the newest 14.

The history is replaced on every publish, so old recordings don't pile up.
