"""Glue between decoded ITCH messages and OrderBook.

book.py stays ITCH-agnostic; this module is the only place that knows
which message type maps to which book operation.
"""
from book import Order, OrderBook
from messages import (
    AddOrder,                 # A / F
    OrderExecuted,            # E
    OrderExecutedWithPrice,   # C
    OrderCancel,              # X
    OrderDelete,              # D
    OrderReplace,             # U
    StockTradingAction,       # H
)


def _add(book, m):
    book.add(Order(m.ref, m.side, m.price, m.shares, m.ts))


def _execute(book, m):
    book.execute(m.ref, m.shares)


def _execute_with_price(book, m):
    # Execution price may differ from the resting price; the book only needs shares.
    book.execute(m.ref, m.shares)


def _cancel(book, m):
    book.cancel(m.ref, m.shares)


def _delete(book, m):
    book.delete(m.ref)


def _replace(book, m):
    book.replace(m.ref, m.new_ref, m.price, m.shares, m.ts)


HANDLERS = {
    AddOrder: _add,
    OrderExecuted: _execute,
    OrderExecutedWithPrice: _execute_with_price,
    OrderCancel: _cancel,
    OrderDelete: _delete,
    OrderReplace: _replace,
}


def apply(book: OrderBook, msg, locate: int):
    """Apply one decoded message to the book of stock `locate`.

    - Messages for other locates, unhandled types (S, R, P, Q, B...) and None are ignored.
    - Returns the new trading state ('H', 'P', 'Q', 'T') if msg is an H for this locate,
      otherwise None. The caller keeps the current state.
    """
    if msg is None or msg.locate != locate:
        return None
    if type(msg) is StockTradingAction:
        return msg.trading_state
    handler = HANDLERS.get(type(msg))
    if handler is not None:
        handler(book, msg)
    return None