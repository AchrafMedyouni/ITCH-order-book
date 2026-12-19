"""End-to-end: NamedTuples -> write_itch_file -> iter_frames -> decoder -> apply -> OrderBook."""
from itertools import count

import pytest

from itchbook.book import OrderBook
from itchbook.decode import decoder
from itchbook.encode import write_itch_file
from itchbook.messages import (
    AddOrder, OrderCancel, OrderDelete, OrderExecuted, OrderExecutedWithPrice,
    OrderReplace, StockDirectory, StockTradingAction, SystemEvent, Trade,
)
from itchbook.frames import iter_frames
from itchbook.replay import apply

LOC = 24      # "AAPL" for this synthetic day
OTHER = 7     # another stock in the same file

# raw ITCH prices (4 implied decimals)
P_HI = 2781000   # 278.10
P_LO = 2780500   # 278.05
A_LO = 2781200   # 278.12
A_HI = 2781500   # 278.15
O_BID = 2790000  # 279.00  other stock: would be AAPL's best bid AND cross its asks if it leaked
O_ASK = 2770000  # 277.00  other stock: would cross AAPL's bids if it leaked


def build_messages():
    t = count(34_200_000_000_000, 1_000)   # 09:30:00, +1 µs per message
    return [
        SystemEvent(next(t), 0, "O"),
        StockDirectory(next(t), LOC, "Q", 100, "P", "C", "AAPL"),
        StockDirectory(next(t), OTHER, "Q", 100, "P", "C", "MSFT"),
        StockTradingAction(next(t), LOC, "T", " ", ""),
        StockTradingAction(next(t), OTHER, "T", " ", ""),

        # AAPL book
        AddOrder(next(t), LOC, 1, "B", 100, P_HI),
        AddOrder(next(t), LOC, 2, "B", 50, P_HI, "GSCO"),          # F (with MPID)
        AddOrder(next(t), LOC, 3, "B", 200, P_LO),
        AddOrder(next(t), LOC, 10, "S", 80, A_LO),
        AddOrder(next(t), LOC, 11, "S", 300, A_HI),

        # other stock, interleaved
        AddOrder(next(t), OTHER, 500, "B", 999, O_BID),
        AddOrder(next(t), OTHER, 501, "S", 5, O_ASK),

        # AAPL updates
        OrderExecuted(next(t), LOC, 1, 30, 1001),                  # #1: 100 -> 70, keeps priority
        OrderExecutedWithPrice(next(t), LOC, 10, 80, 1002, A_LO + 100, "Y"),  # #10 gone, A_LO level gone
        OrderCancel(next(t), LOC, 3, 50),                          # #3: 200 -> 150
        OrderReplace(next(t), LOC, 2, 4, 60, P_HI),                # #2 -> #4, back of P_HI queue
        Trade(next(t), LOC, 500, A_HI, 1003),                      # P: no effect on the book
        AddOrder(next(t), LOC, 12, "S", 40, A_HI),
        OrderDelete(next(t), LOC, 11),                             # #11 gone, #12 alone at A_HI

        # other stock updates (must not touch AAPL)
        OrderExecuted(next(t), OTHER, 500, 100, 2001),
        StockTradingAction(next(t), OTHER, "H", " ", "T1"),        # halt on OTHER only
    ]


def replay(path, locate, uncrossed_check=True):
    book, state = OrderBook(), None
    for frame in iter_frames(path):
        s = apply(book, decoder(frame), locate)
        if s is not None:
            state = s
        book._check(uncrossed=uncrossed_check and state == "T")
    return book, state


@pytest.fixture
def itch_file(tmp_path):
    path = tmp_path / "synthetic.itch"
    write_itch_file(build_messages(), path)
    return path


def test_file_has_every_message(itch_file):
    frames = list(iter_frames(itch_file))
    assert len(frames) == len(build_messages())
    assert all(decoder(f) is not None for f in frames)


def test_replay_aapl_final_book(itch_file):
    book, state = replay(itch_file, LOC)

    assert state == "T"                                 # OTHER's halt did not leak
    assert set(book.orders) == {1, 3, 4, 12}            # nothing from OTHER
    assert book.depth(5) == (
        [(P_HI, 130), (P_LO, 150)],                     # #1 70 + #4 60 ; #3 150
        [(A_HI, 40)],                                   # A_LO emptied by C, #11 deleted
    )
    assert book.best_bid() == (P_HI, 130)
    assert book.best_ask() == (A_HI, 40)


def test_replay_aapl_queue_priority(itch_file):
    book, _ = replay(itch_file, LOC)
    assert list(book.bids[P_HI].orders) == [1, 4]       # E kept #1 first, U sent #4 to the back
    assert book.queue_position(1) == 0
    assert book.queue_position(4) == 70
    assert book.orders[1].shares == 70
    assert book.orders[3].shares == 150


def test_replay_other_locate_is_independent(itch_file):
    # Same file, other stock: only its own orders. Its book is crossed by construction,
    # so skip the uncrossed check here.
    book, state = replay(itch_file, OTHER, uncrossed_check=False)
    assert state == "H"
    assert set(book.orders) == {500, 501}
    assert book.depth(5) == ([(O_BID, 899)], [(O_ASK, 5)])


def test_unknown_locate_gives_empty_book(itch_file):
    book, state = replay(itch_file, 9999)
    assert state is None
    assert book.depth(5) == ([], [])


def test_apply_ignores_none():
    book = OrderBook()
    assert apply(book, None, LOC) is None
    assert book.depth(1) == ([], [])