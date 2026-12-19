
from typing import NamedTuple

"""
Message Types definitions for the NASDAQ TotalView-ITCH 5.0 protocol.
"""
# A
class AddOrder(NamedTuple): 
    ts: int
    locate: int 
    ref: int 
    side: str
    shares: int 
    price: int 
    attr: str | None = None 
# S
class SystemEvent(NamedTuple): 
     ts: int 
     locate: int
     event_code: str 
# R
class StockDirectory(NamedTuple): 
    ts: int 
    locate: int 
    market_category: str 
    round_lot_size: int
    authenticity: str 
    issue_classification: str 
    stock: str
# E 
class OrderExecuted(NamedTuple): 
    ts: int 
    locate: int 
    ref: int 
    shares: int
    match_number: int
# H 
class StockTradingAction(NamedTuple): 
    ts: int 
    locate: int 
    trading_state: str 
    reserved: str 
    reason: str
# C
class OrderExecutedWithPrice(NamedTuple): 
    ts: int 
    locate: int 
    ref: int 
    shares: int 
    match_number: int 
    price: int 
    printable: str 
# X 
class OrderCancel(NamedTuple): 
    ts: int 
    locate: int 
    ref: int 
    shares: int
# D 
class OrderDelete(NamedTuple): 
    ts: int 
    locate: int 
    ref: int 
# U
class OrderReplace(NamedTuple): 
    ts: int 
    locate: int 
    ref: int 
    new_ref: int 
    shares: int 
    price: int 

# P 
class Trade(NamedTuple): 
    ts: int 
    locate: int 
    shares: int 
    price: int 
    match_number: int
    side : str = "B"
