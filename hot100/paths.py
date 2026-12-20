from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"  # downloads, not committed
MAIN_RAW = RAW / "hot100_main.csv"
DATES_RAW = RAW / "valid_dates.json"
WEEKS_RAW = RAW / "weeks"

DATA = ROOT / "data"  # committed; what other projects read
HOT100 = DATA / "hot100.csv"
SONGS = DATA / "songs.csv"
ALIASES = DATA / "song_id_aliases.csv"
BUILD_REPORT = DATA / "build.json"

SPLITS = ROOT / "overrides" / "split_songs.csv"
