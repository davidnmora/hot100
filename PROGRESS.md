# Progress

Source of truth for the shared-chart work across projects. A fresh session should read this, then PLAN.md.

| Step | State |
|---|---|
| 1. hot100 repo | done 2026-12-20, tag `v2026.12.19` |
| 2. pop-lyrics | done: 8,594 catalog songs; 8 new songs have lyrics (7 from LRCLIB, Genius blocks scripts) |
| 3. love-song-labels | done: 8 new songs labelled, export 8,594 rows, no existing label changed. piece updated and GitHub Pages redeployed |
| 4. pop-music-social-network | done: catalog 8,594; graph unchanged except "Die For You" debut |
| 5. Checks | done |

## Next

- Done 2026-12-20: the piece uses the new data (5,313 Top 10 songs) and GitHub Pages is redeployed. pudding.cool
  (`make pudding`, AWS) was not touched.
- New weeks: `make refresh` here, commit, tag, then bump `HOT100_VERSION` in each project (see each README).

## Decisions

- 2026-12-20: dedicated public repo, read by every project as a pinned tag (David).
- 2026-12-20: ties and gaps are kept where billboard.com prints them; the second source replaces a main week only
  when rows are missing or extra. Checked all 44 flawed weeks against billboard.com in the browser.
- 2026-12-20: the 1990 "Unchained Melody" re-recording gets its own id via `overrides/split_songs.csv`.

## Check results (2026-12-20)

- Top 20 catalog: 8,594 songs in all three projects (the original plan said 8,595; that number came from the
  second source splitting "Volare" and "We Are The Champions").
- "Down Bad" peaks at 2. No song holds two rows in any week (hot100 check).
- "Golden" 44 and "Manchild" 17 Top 20 weeks since 2025-07-19, the same as billboard.com counted week by week.
- love-song-labels before/after: only the 8 new songs and chart stats of 40 songs changed.

## Baselines

Pre-change outputs of each project were copied to the session scratchpad for diffing; the git history of each
project holds the same files.
