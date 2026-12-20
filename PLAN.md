# Plan: one shared Hot 100 source

Moved here from `pop-lyrics/CHART_DATA_PLAN.md` (2026-12-20) when David chose a dedicated repo over pop-lyrics
owning the repair. Goal: every project that feeds the Pudding piece or the social network reads the same weeks
and the same `song_id`, so their outputs can be compared and joined.
`billboard-lyric-exploration` (early prototyping) is left as it is.

## Faults in the main source

| Fault | Weeks | Handling |
|---|---|---|
| Week missing | 2024-05-04 | second source |
| One song missing (99 rows) | 18 weeks in 1990–1991 | second source |
| Extra row (101 rows) | 2023-01-07 | second source |
| Every song twice, old and new id formats | 2025-07-26 to 2025-08-30 | duplicate rows removed |
| Position tied, next position empty | 24 weeks, 1958–1989 | kept: billboard.com prints the same |

## Steps

1. **hot100 repo.** Build `hot100.csv`, `songs.csv`, `song_id_aliases.csv` with the checks in the README. Publish
   on GitHub (public) and tag a version.
2. **pop-lyrics.** `load_hot100()` reads the tagged version. Drop the HipsterVizNinja download, `chart_supplement.py`
   and the alias computation (aliases come from hot100). Rebuild the catalog, run `sync_attempts_to_catalog()`,
   fetch lyrics for the new songs.
3. **love-song-labels.** Read the weekly table from the tagged version (no supplement concat, no double-counted
   weeks in July–August 2025). Rerun stage 1, label the new songs, rebuild export and the piece data.
4. **pop-music-social-network.** Replace `pipeline/charts.py` with a download of the tagged version. Key songs by
   `song_id`. Rebuild the graph and confirm only the expected songs change.
5. **Checks.** Top 20 catalog = 8,594 songs in all three projects; "Down Bad" peaks at 2; `weeks_top20` for a
   summer-2025 hit matches billboard.com; diffs before and after contain only the expected songs.

The original plan expected 8,595 Top 20 songs. That count came from taking whole tied weeks from the second
source, which wrongly split "Volare" and "We Are The Champions" and moved some peaks ("Fever": 9 instead of 8).
