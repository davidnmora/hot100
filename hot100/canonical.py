"""One song_id per song.

The main source spells some songs more than one way (case, punctuation, missing spaces around
"Featuring" or "&"), and from chart week 2025-07-26 it writes ids as lower-case `title|performer`.
Each spelling gets its own id upstream, which splits a song's chart run in two. Every id whose
title and performer are the same once case, spacing and punctuation are removed is mapped to one
canonical id.

Canonical id of a group: an old-format id (no `|`) if there is one, then the id with the most
chart rows, then the earliest. Ids alone in their group are unchanged.

Moved from pop-lyrics (`pop_lyrics.canonical.alias_map`) unchanged, so existing ids keep working.
"""
import re

NEW_FORMAT_SEPARATOR = "|"


def _squash(value):
    return re.sub(r"[^a-z0-9]+", "", str(value).lower())


def match_key(song, performer):
    return f"{_squash(song)}|{_squash(performer)}"


def match_keys(songs, performers):
    return [match_key(s, p) for s, p in zip(songs, performers)]


def alias_map(rows):
    """{alias_id: canonical_id} for rows with song, performer, song_id and chart_date."""
    keyed = rows.assign(match_key=match_keys(rows["song"], rows["performer"]))
    per_id = keyed.groupby("song_id", as_index=False).agg(
        match_key=("match_key", "first"),
        weeks=("chart_date", "size"),
        first_week=("chart_date", "min"),
    )
    per_id = per_id.assign(
        new_format=per_id["song_id"].str.contains(NEW_FORMAT_SEPARATOR, regex=False),
        neg_weeks=-per_id["weeks"],
    ).sort_values(["match_key", "new_format", "neg_weeks", "first_week", "song_id"])
    canonical = per_id.groupby("match_key")["song_id"].transform("first")
    changed = per_id.loc[per_id["song_id"] != canonical, "song_id"]
    return dict(zip(changed, canonical.loc[changed.index]))
