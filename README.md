# hot100

> **This repo is archived. The code moved to [davidnmora/foundational-billboard-hits-data](https://github.com/davidnmora/foundational-billboard-hits-data) (private), folder `charts/` (weekly chart, `song_id`, alias map and songs).** Nothing here is updated any more.

One clean weekly Billboard Hot 100 table, from 1958-08-02 to the latest week, with one stable
`song_id` per song. It is the single chart source for the projects below.

## Related repos

| Repo | Relation |
|---|---|
| [pop-lyrics](https://github.com/davidnmora/pop-lyrics) | **Downstream.** Lyrics for the Top 20 songs. |
| [love-song-labels](https://github.com/davidnmora/love-song-labels) | **Downstream.** Love-song labels; feeds the Pudding piece [pop-love-songs](https://github.com/the-pudding/pop-love-songs). |
| [pop-music-social-network](https://github.com/davidnmora/pop-music-social-network) | **Downstream.** The collaboration graph. |

Because every project uses the same weeks and the same `song_id`, their outputs can be joined on `song_id`.

## Files (`data/`)

| File | One row per | Columns |
|---|---|---|
| `hot100.csv` | chart position per week | `chart_date, chart_position, song_id, song, performer, source` |
| `songs.csv` | song | `song_id, song, performer, chart_debut, last_chart_date, peak_position, weeks_on_chart` |
| `song_id_aliases.csv` | non-canonical id | `alias_song_id, song_id` |
| `build.json` | build | counts, source urls, weeks taken from the second source, weeks with ties |

- `song` and `performer` in `hot100.csv` are as billed that week; `songs.csv` holds one canonical spelling.
- `song_id` is always the canonical id. `song_id_aliases.csv` maps every other id either source has used
  (other spellings, the lower-case `title|performer` format the main source switched to on 2025-07-26) to it.
  Use it to re-key anything stored under an older id.
- `source` is `main` or `second` (see below).

## How projects read it

Each project downloads one tagged version and caches it, so a build never changes under it:

```
https://raw.githubusercontent.com/davidnmora/hot100/<tag>/data/hot100.csv
https://raw.githubusercontent.com/davidnmora/hot100/<tag>/data/songs.csv
https://raw.githubusercontent.com/davidnmora/hot100/<tag>/data/song_id_aliases.csv
```

To pick up new weeks: here, `make refresh`, commit, and tag `vYYYY.MM.DD` (the last chart week). Then bump the tag
in each project (`HOT100_VERSION`) and rebuild it.

## Sources and repairs

- **main**: [HipsterVizNinja/random-data](https://github.com/HipsterVizNinja/random-data) `Hot 100.csv`, updated a few times a year.
- **second**: [mhollingshead/billboard-hot-100](https://github.com/mhollingshead/billboard-hot-100), one JSON per week, crawled daily from billboard.com.

A week comes from the main file, after removing rows listed twice (from 2025-07-26 every song appears under
both id formats), unless the main week is missing (2024-05-04), has more than 100 rows (2023-01-07), or has
fewer rows than the second source (late 1990 and late 1991, where one song is missing). Those weeks, and every
week after the main file ends, come from the second source. `build.json` lists them.

**Ties are real.** In 24 weeks between 1958 and 1989 billboard.com itself prints two songs at one position and
none at the next (e.g. 1958-08-23: "Fever" and "Born Too Late" both at #8). The main file matches billboard.com
in all of them; the second source renumbers those rows in order and so gets peaks wrong. Checked against
billboard.com on 2026-12-20. Ties are kept.

**Two records, one name.** In late 1990 the Righteous Brothers' 1965 "Unchained Melody" and their 1990
re-recording charted together (billboard.com lists both). The main file merges them into one run.
`overrides/split_songs.csv` gives the re-recording its own id, `unchained melody|the righteous brothers|1990 re-recording`.
Each override row names the week, position and expected id, so the build stops if upstream data moves.

**Song identity.** Ids whose title and performer match once case, spacing and punctuation are removed are one
song. The canonical id is the old-format id (no `|`) if there is one, then the most charted, then the earliest.
This is the rule pop-lyrics used, so existing ids are unchanged.

## Checks (the build writes nothing if any fails)

- every week from the first to the last, 7 days apart, with at least 97 filled positions and at most 100 rows
- no `song_id` twice in one week
- `songs.csv` and `hot100.csv` agree on ids
- the number of weeks never falls, and the number of songs never falls by more than 1%, from the last build

## Run

```
make setup
make build      # from cached downloads in raw/
make refresh    # download both sources again
```
