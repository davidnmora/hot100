"""Build the clean weekly Hot 100 table, the song table and the alias table.

Two sources:
- main: HipsterVizNinja's single CSV of every week, updated a few times a year. It has faults:
  a missing week (2024-05-04), weeks with 99 rows, weeks with a position missing or doubled, and
  from 2025-07-26 weeks where every song is listed twice under two song_id formats.
- second: mhollingshead's one JSON file per week, crawled daily from billboard.com.

For each week from the first chart on, the main week is used, after duplicate rows are removed,
unless it is missing, has more than 100 rows, or has fewer rows than the second source; then the
week comes from the second source. Ties and gaps are kept: billboard.com itself prints them in about
two dozen old weeks (checked 2026-12-20), and the second source hides them by renumbering rows in
order. Weeks after the main file ends come from the second source. The build stops if a week has
fewer than 97 filled positions in the source used.

Song identity: every row gets the main file's song_id. A second-source row takes the id of the
main-file song with the same title and performer (case, spacing and punctuation removed), else the
main file's newer format, lower-case `title|performer`. Ids of one song are then merged into one
canonical id (see `canonical.py`).

Outputs, in data/:
- hot100.csv: chart_date, chart_position, song_id, song, performer, source. One row per position
  per week; song and performer as billed that week; song_id canonical.
- songs.csv: one row per song_id with its canonical spelling and chart stats.
- song_id_aliases.csv: every non-canonical id seen in either source, mapped to its canonical id.
- build.json: counts, source urls, and the weeks taken from the second source.
"""
import json
import sys
from datetime import date, timedelta

import pandas as pd
import requests

from hot100 import canonical, check, paths

MAIN_URL = "https://raw.githubusercontent.com/HipsterVizNinja/random-data/main/Music/hot-100/Hot%20100.csv"
WEEK_URL = "https://raw.githubusercontent.com/mhollingshead/billboard-hot-100/main/date/{chart_date}.json"
DATES_URL = "https://raw.githubusercontent.com/mhollingshead/billboard-hot-100/main/valid_dates.json"
TIMEOUT_SECONDS = 120
CHART_SIZE = 100
MIN_POSITIONS = 97  # a week with fewer filled positions in both sources stops the build
DATE_TOLERANCE_DAYS = 3  # the two sources date the earliest weeks a few days apart

WEEK_COLUMNS = ["chart_date", "chart_position", "song_id", "song", "performer", "source"]
SONG_COLUMNS = ["song_id", "song", "performer", "chart_debut", "last_chart_date", "peak_position", "weeks_on_chart"]


def _get(url):
    response = requests.get(url, timeout=TIMEOUT_SECONDS)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.content


def download(force=False):
    paths.RAW.mkdir(parents=True, exist_ok=True)
    if force or not paths.MAIN_RAW.exists():
        print("downloading main Hot 100 file ...")
        content = _get(MAIN_URL)
        if content is None:
            sys.exit("main Hot 100 file not found at " + MAIN_URL)
        paths.MAIN_RAW.write_bytes(content)
    if force or not paths.DATES_RAW.exists():
        paths.DATES_RAW.write_bytes(_get(DATES_URL))


def second_week(chart_date):
    """One week from the second source, cached under raw/weeks/; None if it has no such week."""
    paths.WEEKS_RAW.mkdir(parents=True, exist_ok=True)
    path = paths.WEEKS_RAW / f"{chart_date}.json"
    if not path.exists():
        content = _get(WEEK_URL.format(chart_date=chart_date))
        if content is None:
            return None
        path.write_bytes(content)
    rows = json.loads(path.read_text())["data"]
    return pd.DataFrame(
        [(row["this_week"], row["song"], row["artist"]) for row in rows],
        columns=["chart_position", "song", "performer"],
    )


def _coverage(week):
    if week is None:
        return 0
    return int(week["chart_position"].isin(range(1, CHART_SIZE + 1)).groupby(week["chart_position"]).any().sum())


def _is_complete(week):
    return sorted(week["chart_position"]) == list(range(1, CHART_SIZE + 1))


def _nearest(dates, target):
    target_day = date.fromisoformat(target)
    best = min(dates, key=lambda value: abs((date.fromisoformat(value) - target_day).days))
    if abs((date.fromisoformat(best) - target_day).days) > DATE_TOLERANCE_DAYS:
        return None
    return best


def read_main():
    main = pd.read_csv(paths.MAIN_RAW, usecols=["chart_date", "chart_position", "song", "performer", "song_id"])
    return main.assign(_order=range(len(main)))


def select_weeks(main, second_dates):
    """One frame per chart week, each tagged with its source."""
    # Duplicate rows of one week share position, title and performer once case is ignored.
    deduped = main.assign(_k=main["song"].str.lower() + "|" + main["performer"].str.lower())
    deduped = deduped.drop_duplicates(["chart_date", "chart_position", "_k"]).drop(columns="_k")
    by_week = dict(tuple(deduped.groupby("chart_date")))

    first = date.fromisoformat(min(by_week))
    last_main = date.fromisoformat(max(by_week))
    last_second = date.fromisoformat(second_dates[-1])
    frames, repaired, extended, ties = [], [], [], []
    day = first
    while day <= max(last_main, last_second):
        key = day.isoformat()
        main_week = by_week.get(key)
        if main_week is not None and _is_complete(main_week):
            frames.append(main_week.assign(source="main"))
            day += timedelta(days=7)
            continue
        # Billboard's own archive prints ties and gaps in some weeks (two songs at #8, none at #9), and
        # the main file copies them faithfully; the second source renumbers such rows in order. So a main
        # week with ties or gaps is kept unless rows are missing (fewer than the second source has) or
        # extra (more than 100).
        other_key = _nearest(second_dates, key)
        other_week = second_week(other_key) if other_key else None
        main_rows = 0 if main_week is None else len(main_week)
        other_rows = 0 if other_week is None else len(other_week)
        use_other = other_rows > 0 and (main_rows > CHART_SIZE or main_rows < other_rows)
        week, source = (other_week, "second") if use_other else (main_week, "main")
        if _coverage(week) < MIN_POSITIONS:
            sys.exit(f"chart week {key} is missing or incomplete in both sources")
        if not _is_complete(week):
            ties.append(key)
        if use_other:
            (extended if day > last_main else repaired).append(key)
        frames.append(week.assign(chart_date=key, source=source))
        day += timedelta(days=7)
    report = {
        "weeks_repaired_from_second_source": repaired,
        "weeks_after_main_source": extended,
        "weeks_with_ties_or_gaps_as_printed_by_billboard": ties,
        "main_source_last_week": last_main.isoformat(),
    }
    return frames, report


def assign_ids(weeks, main):
    """Give second-source rows the main file's id for the same song, else `title|performer`."""
    keys = canonical.match_keys(main["song"], main["performer"])
    # latest main id per match key, as pop-lyrics' chart supplement did
    by_key = main.assign(_key=keys).sort_values("chart_date").drop_duplicates("_key", keep="last")
    known = dict(zip(by_key["_key"], by_key["song_id"]))
    second = weeks["source"] == "second"
    second_keys = canonical.match_keys(weeks.loc[second, "song"], weeks.loc[second, "performer"])
    new_ids = (weeks.loc[second, "song"] + canonical.NEW_FORMAT_SEPARATOR + weeks.loc[second, "performer"]).str.lower()
    weeks.loc[second, "song_id"] = [known.get(k, n) for k, n in zip(second_keys, new_ids)]
    return weeks


def apply_splits(weeks):
    """Give a second record of the same title and performer its own id (overrides/split_songs.csv).

    Each override row names one chart row by week and position, and the id it must hold now, so an
    upstream change that moves the row stops the build instead of splitting the wrong song.
    """
    splits = pd.read_csv(paths.SPLITS)
    index = {(d, int(p)): i for i, d, p in zip(weeks.index, weeks["chart_date"], weeks["chart_position"])}
    for row in splits.itertuples(index=False):
        i = index.get((row.chart_date, row.chart_position))
        if i is None or weeks.at[i, "song_id"] != row.song_id:
            sys.exit(f"split override does not match the chart: {row.chart_date} #{row.chart_position} {row.song_id}")
        weeks.loc[i, ["song_id", "_raw", "song", "performer"]] = [row.new_song_id, row.new_song_id, row.new_song, row.new_performer]
    return weeks


def song_table(weeks, raw_ids, main):
    """Canonical spelling and chart stats per song_id."""
    # Spelling: the main file's first row (file order) under the canonical id itself, else the
    # first row of the week table under it.
    main_spelling = main.loc[main["song_id"].isin(set(weeks["song_id"]))].sort_values("_order")
    main_spelling = main_spelling.drop_duplicates("song_id").set_index("song_id")[["song", "performer"]]
    week_spelling = (
        weeks.loc[raw_ids == weeks["song_id"]]
        .sort_values(["chart_date", "chart_position"]).drop_duplicates("song_id").set_index("song_id")[["song", "performer"]]
    )
    spelling = pd.concat([main_spelling, week_spelling.loc[~week_spelling.index.isin(main_spelling.index)]])
    stats = weeks.groupby("song_id").agg(
        chart_debut=("chart_date", "min"),
        last_chart_date=("chart_date", "max"),
        peak_position=("chart_position", "min"),
        weeks_on_chart=("chart_date", "nunique"),
    )
    songs = stats.join(spelling, how="left").reset_index()
    missing = songs["song"].isna()
    if missing.any():
        sys.exit(f"{int(missing.sum())} songs have no spelling, e.g. {songs.loc[missing, 'song_id'].iloc[0]}")
    return songs[SONG_COLUMNS].sort_values(["chart_debut", "song_id"], ignore_index=True)


def build(force=False):
    download(force=force)
    second_dates = json.loads(paths.DATES_RAW.read_text())
    main = read_main()
    frames, report = select_weeks(main, second_dates)
    weeks = pd.concat(frames, ignore_index=True)
    weeks = assign_ids(weeks, main)

    # Aliases are computed over every id either source uses, including rows dropped as duplicates,
    # so any id a project has stored maps to its canonical id.
    all_rows = pd.concat(
        [main[["chart_date", "song", "performer", "song_id"]], weeks.loc[weeks["source"] == "second", ["chart_date", "song", "performer", "song_id"]]],
        ignore_index=True,
    )
    aliases = canonical.alias_map(all_rows)
    weeks = weeks.assign(_raw=weeks["song_id"], song_id=weeks["song_id"].map(lambda value: aliases.get(value, value)))
    weeks = apply_splits(weeks)
    weeks = weeks.sort_values(["chart_date", "chart_position", "song_id"], ignore_index=True)
    weeks["chart_position"] = weeks["chart_position"].astype(int)
    songs = song_table(weeks, weeks["_raw"], main)
    weeks = weeks[WEEK_COLUMNS]

    check.check(weeks, songs, previous=_previous_counts())

    paths.DATA.mkdir(parents=True, exist_ok=True)
    weeks.to_csv(paths.HOT100, index=False)
    songs.to_csv(paths.SONGS, index=False)
    pd.DataFrame(sorted(aliases.items()), columns=["alias_song_id", "song_id"]).to_csv(paths.ALIASES, index=False)
    counts = {
        "chart_weeks": int(weeks["chart_date"].nunique()),
        "first_week": weeks["chart_date"].min(),
        "last_week": weeks["chart_date"].max(),
        "rows": len(weeks),
        "songs": len(songs),
        "songs_top10": int((songs["peak_position"] <= 10).sum()),
        "songs_top20": int((songs["peak_position"] <= 20).sum()),
        "alias_ids": len(aliases),
    }
    paths.BUILD_REPORT.write_text(
        json.dumps({"sources": {"main": MAIN_URL, "second": WEEK_URL}, "counts": counts, **report}, indent=2) + "\n"
    )
    print(
        f"chart weeks: {counts['chart_weeks']} ({counts['first_week']} to {counts['last_week']}); "
        f"songs: {counts['songs']} ({counts['songs_top20']} Top 20); "
        f"repaired from second source: {len(report['weeks_repaired_from_second_source'])}; "
        f"after main source: {len(report['weeks_after_main_source'])}; "
        f"weeks with ties or gaps: {len(report['weeks_with_ties_or_gaps_as_printed_by_billboard'])}"
    )
    return weeks, songs, aliases


def _previous_counts():
    if not paths.BUILD_REPORT.exists():
        return None
    return json.loads(paths.BUILD_REPORT.read_text())["counts"]


if __name__ == "__main__":
    build(force="--force" in sys.argv)
