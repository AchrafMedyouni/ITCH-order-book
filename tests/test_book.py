"""Tests for src/book.py — OrderBook
(add / best_bid / best_ask / delete / execute / cancel / replace / depth / queue_position / _check)."""
import pytest

from itchbook.book import Order, OrderBook

# Prices are raw ITCH ints (4 implied decimals): 2781000 = $278.10
P_HI = 2781000   # 278.10
P_LO = 2780500   # 278.05
A_LO = 2781200   # 278.12
A_HI = 2781500   # 278.15


# ---------- helpers ----------

def o(ref, side, price, shares, ts=0):
    return Order(ref, side, price, shares, ts)


def queue(book, side, price):
    """Refs at a price level, in FIFO order."""
    side_map = book.bids if side == "B" else book.asks
    return list(side_map[price].orders.keys())


def snapshot(book):
    """Plain-data copy of the book, to check that a failed call changed nothing."""
    def side(m):
        return {p: (lvl.total, [(r, x.shares) for r, x in lvl.orders.items()]) for p, lvl in m.items()}
    return (
        {r: (x.side, x.price, x.shares, x.ts) for r, x in book.orders.items()},
        side(book.bids),
        side(book.asks),
    )


def check(book):
    """All books built in these tests are uncrossed, so check that too."""
    book._check(uncrossed=True)


@pytest.fixture
def book():
    """#1 B 100 @ 278.10, #2 B 50 @ 278.10, #3 B 200 @ 278.05,
       #10 S 80 @ 278.12, #11 S 300 @ 278.15"""
    b = OrderBook()
    b.add(o(1, "B", P_HI, 100, ts=1))
    b.add(o(2, "B", P_HI, 50, ts=2))
    b.add(o(3, "B", P_LO, 200, ts=3))
    b.add(o(10, "S", A_LO, 80, ts=4))
    b.add(o(11, "S", A_HI, 300, ts=5))
    check(b)
    return b


@pytest.fixture
def same_level():
    """Three bids at the same price: #1 100, #2 200, #3 300 (FIFO in that order)."""
    b = OrderBook()
    b.add(o(1, "B", P_HI, 100, ts=1))
    b.add(o(2, "B", P_HI, 200, ts=2))
    b.add(o(3, "B", P_HI, 300, ts=3))
    check(b)
    return b


# ---------- add / BBO ----------

def test_empty_book():
    b = OrderBook()
    assert b.best_bid() is None
    assert b.best_ask() is None
    check(b)


def test_three_bids_two_prices():
    b = OrderBook()
    b.add(o(1, "B", P_HI, 100))
    b.add(o(2, "B", P_HI, 50))
    b.add(o(3, "B", P_LO, 200))
    assert b.best_bid() == (P_HI, 150)
    assert b.best_ask() is None
    assert queue(b, "B", P_HI) == [1, 2]
    check(b)


def test_best_ask_is_lowest(book):
    assert book.best_ask() == (A_LO, 80)
    assert book.best_bid() == (P_HI, 150)


def test_add_duplicate_ref_raises(book):
    before = snapshot(book)
    with pytest.raises(KeyError):
        book.add(o(1, "S", A_HI, 10))
    assert snapshot(book) == before


@pytest.mark.parametrize("side, shares", [("X", 100), ("B", 0), ("B", -5)])
def test_add_invalid_raises_and_leaves_book_unchanged(side, shares):
    b = OrderBook()
    with pytest.raises(ValueError):
        b.add(o(1, side, P_HI, shares))
    assert 1 not in b.orders
    assert len(b.bids) == 0 and len(b.asks) == 0
    check(b)


# ---------- delete ----------

def test_delete_one_of_two_keeps_level(book):
    book.delete(1)
    assert book.best_bid() == (P_HI, 50)
    assert queue(book, "B", P_HI) == [2]
    assert 1 not in book.orders
    check(book)


def test_delete_only_order_removes_level(book):
    book.delete(10)
    assert A_LO not in book.asks
    assert book.best_ask() == (A_HI, 300)
    check(book)


def test_delete_whole_best_level_moves_bbo(book):
    book.delete(1)
    book.delete(2)
    assert P_HI not in book.bids
    assert book.best_bid() == (P_LO, 200)
    check(book)


def test_delete_last_order_empties_side():
    b = OrderBook()
    b.add(o(1, "S", A_LO, 10))
    b.delete(1)
    assert b.best_ask() is None
    assert len(b.asks) == 0
    check(b)


def test_delete_unknown_ref_raises(book):
    before = snapshot(book)
    with pytest.raises(KeyError):
        book.delete(999)
    assert snapshot(book) == before


# ---------- execute ----------

def test_partial_execute_keeps_queue_position(book):
    book.execute(1, 30)
    assert book.orders[1].shares == 70
    assert book.best_bid() == (P_HI, 120)
    assert queue(book, "B", P_HI) == [1, 2]   # #1 still first
    check(book)


def test_full_execute_removes_order_everywhere(book):
    book.execute(1, 100)
    assert 1 not in book.orders
    assert queue(book, "B", P_HI) == [2]      # gone from the level too
    assert book.best_bid() == (P_HI, 50)
    check(book)


def test_full_execute_only_order_removes_level(book):
    book.execute(10, 80)
    assert A_LO not in book.asks
    assert book.best_ask() == (A_HI, 300)
    check(book)


def test_execute_in_steps_to_zero(book):
    book.execute(3, 50)
    check(book)
    book.execute(3, 150)
    assert 3 not in book.orders
    assert P_LO not in book.bids
    check(book)


INVALID_REDUCE = [
    (999, 10, KeyError),     # unknown ref
    (1, 101, ValueError),    # more than the order has
    (1, 0, ValueError),      # zero
    (1, -5, ValueError),     # negative
]


@pytest.mark.parametrize("ref, shares, exc", INVALID_REDUCE)
def test_execute_invalid_raises_and_leaves_book_unchanged(book, ref, shares, exc):
    before = snapshot(book)
    with pytest.raises(exc):
        book.execute(ref, shares)
    assert snapshot(book) == before


# ---------- cancel ----------

def test_partial_cancel_keeps_queue_position(book):
    book.cancel(1, 30)
    assert book.orders[1].shares == 70
    assert book.best_bid() == (P_HI, 120)
    assert queue(book, "B", P_HI) == [1, 2]   # #1 still first
    check(book)


def test_full_cancel_removes_order_and_level(book):
    book.cancel(10, 80)
    assert 10 not in book.orders
    assert A_LO not in book.asks
    assert book.best_ask() == (A_HI, 300)
    check(book)


@pytest.mark.parametrize("ref, shares, exc", INVALID_REDUCE)
def test_cancel_invalid_raises_and_leaves_book_unchanged(book, ref, shares, exc):
    before = snapshot(book)
    with pytest.raises(exc):
        book.cancel(ref, shares)
    assert snapshot(book) == before


# ---------- replace ----------

def test_replace_same_price_loses_queue_position(book):
    book.replace(1, 4, P_HI, 100, ts=99)
    assert queue(book, "B", P_HI) == [2, 4]   # #4 behind #2
    assert 1 not in book.orders
    assert book.orders[4].ts == 99            # U message's timestamp, not the old one
    assert book.best_bid() == (P_HI, 150)
    check(book)


def test_replace_inherits_side(book):
    book.replace(10, 12, A_LO, 40, ts=99)
    assert book.orders[12].side == "S"
    assert book.best_ask() == (A_LO, 40)
    check(book)


def test_replace_new_price_moves_order_and_drops_empty_level(book):
    book.replace(3, 4, P_HI, 200, ts=99)
    assert P_LO not in book.bids
    assert queue(book, "B", P_HI) == [1, 2, 4]
    assert book.best_bid() == (P_HI, 350)
    check(book)


@pytest.mark.parametrize("old, new, shares, exc", [
    (999, 4, 10, KeyError),   # unknown old ref
    (1, 2, 10, KeyError),     # new ref already live
    (1, 4, 0, ValueError),    # zero shares
])
def test_replace_invalid_raises_and_leaves_book_unchanged(book, old, new, shares, exc):
    before = snapshot(book)
    with pytest.raises(exc):
        book.replace(old, new, P_HI, shares, ts=99)
    assert snapshot(book) == before


# ---------- depth ----------

def test_depth_empty_book():
    assert OrderBook().depth(5) == ([], [])


def test_depth_1_matches_bbo(book):
    bids, asks = book.depth(1)
    assert bids == [book.best_bid()]
    assert asks == [book.best_ask()]


def test_depth_2_best_first_on_both_sides(book):
    bids, asks = book.depth(2)
    assert bids == [(P_HI, 150), (P_LO, 200)]   # decreasing
    assert asks == [(A_LO, 80), (A_HI, 300)]    # increasing


def test_depth_larger_than_book_returns_everything(book):
    assert book.depth(10) == book.depth(2)


def test_depth_one_side_empty():
    b = OrderBook()
    b.add(o(1, "B", P_HI, 100))
    assert b.depth(3) == ([(P_HI, 100)], [])


def test_depth_reflects_updates(book):
    book.execute(1, 30)          # P_HI: 150 -> 120
    book.delete(10)              # A_LO level gone
    assert book.depth(2) == ([(P_HI, 120), (P_LO, 200)], [(A_HI, 300)])


@pytest.mark.parametrize("n", [0, -1])
def test_depth_non_positive_raises(book, n):
    with pytest.raises(ValueError):
        book.depth(n)


# ---------- queue_position ----------

def test_queue_position_same_level(same_level):
    assert same_level.queue_position(1) == 0
    assert same_level.queue_position(2) == 100
    assert same_level.queue_position(3) == 300


def test_queue_position_only_counts_own_level(book):
    assert book.queue_position(1) == 0
    assert book.queue_position(2) == 100
    assert book.queue_position(3) == 0     # first at P_LO, P_HI doesn't count
    assert book.queue_position(10) == 0
    assert book.queue_position(11) == 0


def test_partial_cancel_ahead_reduces_position(same_level):
    same_level.cancel(1, 50)
    assert same_level.queue_position(1) == 0
    assert same_level.queue_position(2) == 50
    assert same_level.queue_position(3) == 250
    check(same_level)


def test_full_execute_ahead_moves_up(same_level):
    same_level.execute(1, 100)
    assert same_level.queue_position(2) == 0
    assert same_level.queue_position(3) == 200
    check(same_level)


def test_replace_goes_to_back_of_queue(same_level):
    same_level.replace(1, 4, P_HI, 100, ts=99)
    assert same_level.queue_position(2) == 0
    assert same_level.queue_position(3) == 200
    assert same_level.queue_position(4) == 500
    check(same_level)


def test_queue_position_unknown_ref_raises(book):
    with pytest.raises(KeyError):
        book.queue_position(999)


# ---------- _check catches corruption ----------

def test_check_detects_bad_total(book):
    book.bids[P_HI].total += 1
    with pytest.raises(AssertionError):
        book._check()


def test_check_detects_empty_level(book):
    level = book.asks[A_LO]
    del level.orders[10]
    del book.orders[10]
    level.total = 0
    with pytest.raises(AssertionError):
        book._check()


def test_check_detects_order_missing_from_levels(book):
    book.orders[99] = o(99, "B", P_HI, 10)
    with pytest.raises(AssertionError):
        book._check()


def test_check_crossed_only_when_asked():
    b = OrderBook()
    b.add(o(1, "B", A_HI, 10))   # bid 278.15
    b.add(o(2, "S", P_LO, 10))   # ask 278.05 -> crossed
    b._check()                    # structurally fine
    with pytest.raises(AssertionError):
        b._check(uncrossed=True)