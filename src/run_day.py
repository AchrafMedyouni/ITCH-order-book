from reader import iter_frames 
import time 
from book import OrderBook 
from messages import decoder 
from replay import apply 
from collections import Counter
def run_execution_day(Stock: str): 
    start = time.perf_counter() 
    final = 0
    book = OrderBook()
    counter = Counter()
    locate = -1
    temp = -1
    for i, msg in enumerate(iter_frames(f'data/S120825-v50.txt')[:5_000_000]):
        final += 1
        if msg[0] == 0x52 and locate == -1:
            temp = int.from_bytes(msg[1:3], 'big')
            stock = msg[11:19].decode('ascii').rstrip()
            if stock == Stock: 
                locate = temp
                print(i, len(msg), chr(msg[0]), msg[:12].hex(" "), stock)
        if int.from_bytes(msg[1:3], 'big') == locate:
            counter[msg[0:1]] += 1
            apply(book, decoder(msg), locate)
        if i % 10_000_000 == 0:
            book._check()
            print(f"Processed {i:,} messages, current book depth: {book.depth(5)}")
    end = time.perf_counter()
    print(f"Time taken to find {Stock}: {final/(end - start):.6f} messages/second, total messages scanned: {final}")
    print(f"Final book for {Stock}: {book.depth(5)}")
    print(f"Final best bid: {book.best_bid()}, Final best ask: {book.best_ask()}")
    print(f"Message counts for {Stock}: {dict(counter)}")
run_execution_day('AAPL')