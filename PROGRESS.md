# Progress

Source of truth for the shared-chart work across projects. A fresh session should read this, then PLAN.md.

| Step | State |
|---|---|
| 1. hot100 repo | in progress |
| 2. pop-lyrics | not started |
| 3. love-song-labels | not started |
| 4. pop-music-social-network | not started |
| 5. Checks | not started |

## Decisions

- 2026-12-20: dedicated public repo, read by every project as a pinned tag (David).
- 2026-12-20: ties and gaps are kept where billboard.com prints them; the second source replaces a main week only
  when rows are missing or extra. Checked all 44 flawed weeks against billboard.com in the browser.
- 2026-12-20: the 1990 "Unchained Melody" re-recording gets its own id via `overrides/split_songs.csv`.

## Baselines

Pre-change outputs of each project were copied to the session scratchpad for diffing; the git history of each
project holds the same files.
