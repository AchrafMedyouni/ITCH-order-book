from reader import iter_frames 
import time 
from book import OrderBook 
from messages import decoder 
from replay import apply 
from collections import Counter
from recorder import Recorder 
def run_execution_day(Stock: str): 
    start = time.perf_counter() 
    final = 0
    book = OrderBook()
    counter = Counter()
    locate = -1
    temp = -1
    recorder = Recorder(Stock)
    for i, msg in enumerate(iter_frames(f'data/S120825-v50.txt')):
        final += 1
        if msg[0] == 0x52 and locate == -1:
            temp = int.from_bytes(msg[1:3], 'big')
            stock = msg[11:19].decode('ascii').rstrip()
            if stock == Stock: 
                locate = temp
                print(i, len(msg), chr(msg[0]), msg[:12].hex(" "), stock)
        if locate != -1 and msg[1:3] == locate.to_bytes(2, 'big'):
            event = decoder(msg)
            if event is None: 
                continue
            counter[msg[0:1]] += 1
            s = apply(book, event, locate)
            recorder.on_message(book, s, event.ts, Stock)
        if i % 10_000_000 == 0:
            book._check()
            print(f"Processed {i:,} messages, current book depth: {book.depth(5)}")
        if final >= 100_000_000:
            recorder.finalize()
            break 
    end = time.perf_counter()


    print(f"Time taken to find {Stock}: {final/(end - start):.6f} messages/second, total messages scanned: {final}")
    print(f"Final book for {Stock}: {book.depth(5)}")
    print(f"Final best bid: {book.best_bid()}, Final best ask: {book.best_ask()}")
    print(f"Message counts for {Stock}: {dict(counter)}")

run_execution_day('AAPL')