"""Guards on the built tables. The build stops, writing nothing, if any fails.

Run on the committed files with `python -m hot100.check`.
"""
import sys
from datetime import date, timedelta

import pandas as pd

MIN_POSITIONS = 97
CHART_SIZE = 100


def problems(weeks, songs, previous=None):
    found = []
    filled = weeks.groupby("chart_date")["chart_position"].nunique()
    thin = filled[filled < MIN_POSITIONS]
    if len(thin):
        found.append(f"{len(thin)} weeks have fewer than {MIN_POSITIONS} filled positions, e.g. {thin.index[0]}")
    rows = weeks.groupby("chart_date").size()
    if (rows > CHART_SIZE).any():
        found.append(f"{int((rows > CHART_SIZE).sum())} weeks have more than {CHART_SIZE} rows")
    out_of_range = ~weeks["chart_position"].between(1, CHART_SIZE)
    if out_of_range.any():
        found.append(f"{int(out_of_range.sum())} rows have a position outside 1-{CHART_SIZE}")
    doubled = weeks.duplicated(["chart_date", "song_id"], keep=False)
    if doubled.any():
        example = weeks.loc[doubled].iloc[0]
        found.append(f"{int(doubled.sum())} rows share a song_id within a week, e.g. {example.song_id} on {example.chart_date}")
    days = sorted(date.fromisoformat(value) for value in weeks["chart_date"].unique())
    gaps = [a.isoformat() for a, b in zip(days, days[1:]) if b - a != timedelta(days=7)]
    if gaps:
        found.append(f"{len(gaps)} gaps between chart weeks, e.g. after {gaps[0]}")
    if weeks[["song_id", "song", "performer"]].isna().any().any():
        found.append("empty song_id, song or performer")
    if set(songs["song_id"]) != set(weeks["song_id"]) or songs["song_id"].duplicated().any():
        found.append("songs.csv and hot100.csv disagree on song ids")
    if previous:
        if len(days) < previous["chart_weeks"]:
            found.append(f"chart weeks fell from {previous['chart_weeks']} to {len(days)}")
        if songs["song_id"].nunique() < previous["songs"] * 0.99:
            found.append(f"songs fell from {previous['songs']} to {songs['song_id'].nunique()}")
    return found


def check(weeks, songs, previous=None):
    found = problems(weeks, songs, previous)
    if found:
        sys.exit("hot100 check failed:\n- " + "\n- ".join(found))


if __name__ == "__main__":
    from hot100 import paths

    check(pd.read_csv(paths.HOT100), pd.read_csv(paths.SONGS))
    print("hot100 check passed")
