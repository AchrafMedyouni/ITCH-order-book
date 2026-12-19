from itchbook.frames import iter_frames
import time
from itchbook.book import OrderBook
from itchbook.decode import decoder
from itchbook.replay import apply
from collections import Counter
from itchbook.bbo import Recorder
from itchbook.paths import DATA_FILE, RECORDINGS, trading_date
from itchbook.symbols import build_symbol_map

def run_execution_day(stocks: set, itch_file=DATA_FILE, out_dir=RECORDINGS):
    # Fail before the 20 GB pass (and before anything is written) if a symbol is misspelled.
    found = set(build_symbol_map(iter_frames(itch_file)).values())
    if set(stocks) - found:
        raise ValueError(f"not found in {itch_file}: {sorted(set(stocks) - found)}")
    start = time.perf_counter()
    final = 0
    books = {}
    counter = Counter()
    names = {}
    recorder = {}
    state = {}                                   # stock -> current trading state ('T', 'H', 'P', 'Q'), None before its first H
    date = trading_date(itch_file)
    for stock in stocks:
        recorder[stock] =  Recorder(stock, date, out_dir)
        state[stock] = None
    try:
        for i, msg in enumerate(iter_frames(itch_file)):
            if i % 10_000_000 == 0:
                for b in books.values():
                    b._check()
                print(f"Processed {i:,} messages")
            final += 1
            if msg[0] == 0x52:
                stock = msg[11:19].decode('ascii').rstrip()
                if stock in stocks:
                    names[msg[1:3]] = stock
                    books[msg[1:3]] = OrderBook()
                    print(i, len(msg), chr(msg[0]), msg[:12].hex(" "), stock)
            book = books.get(msg[1:3])
            if book is not None:
                stock = names[msg[1:3]]
                event = decoder(msg)
                if event is None:
                    continue
                counter[(stock, msg[0:1])] += 1
                s = apply(book, event, int.from_bytes(msg[1:3], 'big'))
                if s is not None:                    # apply() only returns a state on an H message: keep the last one
                    state[stock] = s
                recorder[stock].on_message(book, state[stock], event.ts, stock)
    finally:
        # Runs even on a crash or Ctrl-C: a parquet file is unreadable until its writer is closed.
        for rec in recorder.values():
            rec.finalize()
    end = time.perf_counter()

    print(f"{final/(end - start):,.0f} messages/second, total messages scanned: {final:,}")
    for loc, stock in names.items():
        b = books[loc]
        print(f"{stock}: depth {b.depth(5)}, best bid {b.best_bid()}, best ask {b.best_ask()}")
        print(f"{stock} counts: { {k[1]: v for k, v in counter.items() if k[0] == stock} }")

if __name__ == "__main__":
    run_execution_day({'AAPL', 'MSFT', 'NVDA', 'QQQ', 'JPM'})
