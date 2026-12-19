"""Project paths, built from this file's location so scripts work from any working directory."""
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]                    # the order-book/ folder
DATA_FILE = ROOT / "data" / "S120825-v50.txt"                 # default ITCH file
RECORDINGS = ROOT / "recordings" / "recorded_trades.parquet"  # BBO output: stock=<X>/date=<YYYY-MM-DD>/


def trading_date(itch_file) -> str:
    """Trading day of a NASDAQ file named S<MMDDYY>-v50..., as 'YYYY-MM-DD' (S120825 -> 2025-12-08)."""
    return datetime.strptime(Path(itch_file).name[1:7], "%m%d%y").date().isoformat()
