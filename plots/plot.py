import pandas as pd
import pyarrow as pa
import pyarrow.dataset as ds
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

DAY = pd.Timestamp("2025-12-08")
PATH = "recordings/recorded_trades.parquet"      # the partitioned folder (stock=AAPL/, stock=JPM/, ...)

# Tell pyarrow the partition column "stock" is a plain string (default: dictionary type)
PART = ds.partitioning(pa.schema([("stock", pa.string())]), flavor="hive")


def load_bbo(path, symbol):
    """Read only the stock=<symbol> folder."""
    df = pd.read_parquet(path, partitioning=PART, filters=[("stock", "==", symbol)])
    df["t"] = DAY + pd.to_timedelta(df["timestamp"], unit="ns")
    df["bid"] = df["bid_px"] / 10_000
    df["ask"] = df["ask_px"] / 10_000
    df["spread"] = (df["ask_px"] - df["bid_px"]) / 100          # cents
    return df.set_index("t").sort_index()


def plot_bbo(path, symbol, start=None, end=None, freq="1s"):
    """Show bid/ask + spread for one symbol.
    start/end: 'HH:MM' strings to zoom. freq=None -> raw data, no resampling."""
    df = load_bbo(path, symbol)

    if start or end:
        df = df.loc[f"{DAY.date()} {start or '00:00'}":f"{DAY.date()} {end or '23:59:59'}"]
    if freq:
        df = df[["bid", "ask", "spread"]].resample(freq).last().ffill()

    fig, (ax_px, ax_sp) = plt.subplots(2, 1, sharex=True, figsize=(12, 6), height_ratios=[3, 1])
    ax_px.step(df.index, df["bid"], where="post", lw=0.6, label="bid")
    ax_px.step(df.index, df["ask"], where="post", lw=0.6, label="ask")
    ax_px.fill_between(df.index, df["bid"], df["ask"], step="post", alpha=0.2)
    ax_sp.step(df.index, df["spread"].where(df["spread"] > 0), where="post", lw=0.6, color="k")
    ax_sp.set_yscale("log")

    for h in (9.5, 16):                                          # session open / close
        ts = DAY + pd.Timedelta(hours=h)
        if df.index.min() <= ts <= df.index.max():
            for ax in (ax_px, ax_sp):
                ax.axvline(ts, color="grey", ls="--", lw=1)

    fmt = "%H:%M:%S" if (df.index.max() - df.index.min()) < pd.Timedelta(minutes=30) else "%H:%M"
    ax_sp.xaxis.set_major_formatter(mdates.DateFormatter(fmt))
    ax_px.set_ylabel("price ($)"); ax_sp.set_ylabel("spread (c)")
    ax_px.set_title(f"{symbol} BBO, {DAY.date()}")
    ax_px.legend(loc="upper left")
    fig.tight_layout()
    plt.show()


if __name__ == "__main__":
    symbols = pd.read_parquet(PATH, partitioning=PART, columns=["stock"])["stock"].unique()
    for s in symbols:
        plot_bbo(PATH, s)