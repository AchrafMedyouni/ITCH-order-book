from pathlib import Path
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from itchbook.paths import RECORDINGS
# state definition
# 'T': trading, normal operation.
# 'H': halted (news, circuit breaker…).
# 'P': paused (LULD pause, a 5-minute trading pause).
# 'Q': quotation only, the period just before a halt resumes, when orders can be entered but nothing gets executed.

class Recorder:
    def __init__(self, stock:str, date:str= "0", out_dir=RECORDINGS):
        self.stock = stock
        self.date = date
        self.trade_columns = ['timestamp','date', 'state', 'stock', 'bid_px', 'bid_sz', 'ask_px', 'ask_sz']
        # Columns stored in the parquet file, with fixed types so every batch matches.
        # stock and date are not stored: they are in the folder name (stock=X/date=<date>/).
        self.schema = pa.schema([
            ("timestamp", pa.int64()),
            ("state",  pa.string()),
            ("bid_px", pa.int64()),
            ("bid_sz", pa.int64()),
            ("ask_px", pa.int64()),
            ("ask_sz", pa.int64()),
        ])
        self.raw_buffer = []
        self.last = ((None, None), (None, None), None)
        self.folder = Path(out_dir) / f"stock={stock}" / f"date={date}"
        self.path = self.folder / "part-0.parquet"
        self.writer = None       # opened on the first write, closed in finalize()
        self.finalized = False   # once True, the file is complete: no more writes

    def _write_buffer(self):
        """Append the buffered rows to this stock's parquet file, then empty the buffer."""
        if self.writer is None:
            self.folder.mkdir(parents=True, exist_ok=True)
            for old in self.folder.glob("*.parquet"):   # previous run's output
                old.unlink()
            self.writer = pq.ParquetWriter(self.path, self.schema)
        df_buffer = pd.DataFrame(self.raw_buffer, columns=self.trade_columns)
        table = pa.Table.from_pandas(df_buffer[self.schema.names], schema=self.schema, preserve_index=False)
        self.writer.write_table(table)
        self.raw_buffer.clear()

    def on_message(self, book, state, timestamp, stock):
        if self.finalized:
            raise RuntimeError(f"Recorder for {self.stock} is finalized: {self.path} is complete")
        if stock != self.stock:
            raise ValueError(f"Recorder is for stock {self.stock}, but got message for stock {stock}")
        bid_px, bid_sz = book.best_bid() if book.best_bid() is not None else (None, None)
        ask_px, ask_sz = book.best_ask() if book.best_ask() is not None else (None, None)
        buffer_line = [timestamp, self.date, state, stock, bid_px, bid_sz, ask_px, ask_sz]
        if ((bid_px, bid_sz), (ask_px, ask_sz), state) != self.last:
            self.raw_buffer.append(buffer_line)
            self.last = ((bid_px, bid_sz), (ask_px, ask_sz), state)
        if len(self.raw_buffer) >= 1_000_000:
            self._write_buffer()
            print(f"Recorded trades for {stock} saved to {self.path}")

    def finalize(self):
        """Write what is left and close the file. Calling it again does nothing."""
        if self.finalized:
            return
        self._write_buffer()
        self.writer.close()
        self.writer = None
        self.finalized = True
