from reader import iter_frames 
import time 
from book import OrderBook 
from messages import decoder 
from replay import apply 
from collections import Counter
from recorder import Recorder 

def run_execution_day(stocks: set): 
    start = time.perf_counter() 
    final = 0
    books = {}                                   # CHANGED: one book per locate (key = raw 2 bytes msg[1:3])
    counter = Counter()                          # CHANGED: keys are now (stock, type)
    names = {}                                   # CHANGED: locate bytes -> symbol
    recorder = {}
    for stock in stocks: 
        recorder[stock] =  Recorder(stock)
    for i, msg in enumerate(iter_frames(f'data/S120825-v50.txt')):
        final += 1
        if msg[0] == 0x52:                       # CHANGED: no more "locate == -1", read every R
            stock = msg[11:19].decode('ascii').rstrip()
            if stock in stocks: 
                names[msg[1:3]] = stock          # CHANGED: register this locate
                books[msg[1:3]] = OrderBook()    # CHANGED
                print(i, len(msg), chr(msg[0]), msg[:12].hex(" "), stock)
        book = books.get(msg[1:3])               # CHANGED: bytes lookup, no int conversion per message
        if book is not None:
            stock = names[msg[1:3]]              # CHANGED
            event = decoder(msg)
            if event is None: 
                continue
            counter[(stock, msg[0:1])] += 1      # CHANGED
            s = apply(book, event, int.from_bytes(msg[1:3], 'big'))   # CHANGED: locate as int, as before
            recorder[stock].on_message(book, s, event.ts, stock)      # CHANGED: was recorder[] / Stock
        if i % 10_000_000 == 0:
            for b in books.values():             # CHANGED: check every book
                b._check()
            print(f"Processed {i:,} messages")   # CHANGED: depth printed at the end, per stock
    assert set(names.values()) == set(stocks), f"not found: {set(stocks) - set(names.values())}"   # CHANGED: catch typos
    for rec in recorder.values():                # CHANGED: finalize each recorder, after the loop
        rec.finalize()
    end = time.perf_counter()

    print(f"{final/(end - start):,.0f} messages/second, total messages scanned: {final:,}")   # CHANGED: no Stock
    for loc, stock in names.items():             # CHANGED: final summary per stock
        b = books[loc]
        print(f"{stock}: depth {b.depth(5)}, best bid {b.best_bid()}, best ask {b.best_ask()}")
        print(f"{stock} counts: { {k[1]: v for k, v in counter.items() if k[0] == stock} }")

run_execution_day({'AAPL', 'MSFT', 'NVDA', 'QQQ', 'JPM'})