from typing import NamedTuple

from itchbook.messages import (
    AddOrder, SystemEvent, StockDirectory, OrderExecuted, StockTradingAction,
    OrderExecutedWithPrice, OrderCancel, OrderDelete, OrderReplace, Trade,
)


def decode_header_helper(msg) -> tuple: 

    return (int.from_bytes(msg[1:3], 'big'), int.from_bytes(msg[5:11], 'big'))
# decoding functions 
def decode_system_event(msg): 
    locate, ts= decode_header_helper(msg)
    return SystemEvent(ts, locate, chr(msg[11]))

def decode_add_order(msg): 
    locate, ts = decode_header_helper(msg)
    ref = int.from_bytes(msg[11:19], 'big')
    side  = chr(msg[19])
    shares = int.from_bytes(msg[20:24], 'big')
    price = int.from_bytes(msg[32:36], 'big')
    return AddOrder(ts, locate, ref, side, shares, price)

def decode_trade(msg): 
    locate, ts = decode_header_helper(msg)
    side = chr(msg[19])
    shares = int.from_bytes(msg[20:24], 'big')
    price = int.from_bytes(msg[32:36], 'big')
    match_number = int.from_bytes(msg[36:44], 'big')
    return Trade(ts, locate, shares, price, match_number, side)

def decode_order_executed(msg): 
    locate, ts = decode_header_helper(msg)
    ref = int.from_bytes(msg[11:19], 'big')
    shares = int.from_bytes(msg[19:23], 'big')
    match_number = int.from_bytes(msg[23:31], 'big')
    return OrderExecuted(ts, locate, ref, shares, match_number)

def decode_order_executed_with_price(msg): 
    locate, ts = decode_header_helper(msg)
    ref = int.from_bytes(msg[11:19], 'big')
    shares = int.from_bytes(msg[19:23], 'big')
    match_number = int.from_bytes(msg[23:31], 'big')
    printable = chr(msg[31])
    price = int.from_bytes(msg[32:36], 'big')
    return OrderExecutedWithPrice(ts, locate, ref, shares, match_number, price, printable)

def decode_order_cancel(msg): 
    locate, ts = decode_header_helper(msg)
    ref = int.from_bytes(msg[11:19], 'big')
    shares = int.from_bytes(msg[19:], 'big')
    return OrderCancel(ts, locate, ref, shares)

def decode_order_replace(msg): 
    locate,ts = decode_header_helper(msg)
    ref = int.from_bytes(msg[11:19], 'big')
    new_ref = int.from_bytes(msg[19:27], 'big')
    shares = int.from_bytes(msg[27:31], 'big')
    price = int.from_bytes(msg[31:], 'big')
    return OrderReplace(ts, locate, ref,new_ref, shares, price)

def decode_stock_trading_action(msg): 
    locate, ts = decode_header_helper(msg)
    trading_state = chr(msg[19])
    reserved = chr(msg[20])
    reason = msg[21:25].decode('ascii').rstrip()
    return StockTradingAction(ts, locate, trading_state, reserved, reason)

def decode_order_delete(msg): 
    locate, ts = decode_header_helper(msg)
    ref = int.from_bytes(msg[11:19], 'big')
    return OrderDelete(ts,locate,ref)

def decode_stock_directory(msg):
    locate, ts = decode_header_helper(msg)
    market_category = chr(msg[19])
    round_lot_size = int.from_bytes(msg[21:25], 'big')
    authenticity = chr(msg[29])
    issue_classification = chr(msg[26])
    stock = msg[11:19].decode('ascii').rstrip()
    return StockDirectory(ts, locate, market_category, round_lot_size, authenticity, issue_classification, stock)

def decode_add_order_mpid(msg): 
    locate, ts = decode_header_helper(msg)
    ref = int.from_bytes(msg[11:19], 'big')
    side  = chr(msg[19])
    shares = int.from_bytes(msg[20:24], 'big')
    price = int.from_bytes(msg[32:36], 'big')
    attr = msg[36:40].decode('ascii').rstrip()
    return AddOrder(ts, locate, ref, side, shares, price, attr)    

TYPE_MAP = {
    b'A': decode_add_order,
    b'S': decode_system_event,
    b'R': decode_stock_directory,
    b'E': decode_order_executed,
    b'H': decode_stock_trading_action,
    b'C': decode_order_executed_with_price,
    b'X': decode_order_cancel,
    b'D': decode_order_delete,
    b'U': decode_order_replace,
    b'P': decode_trade,
    b'F': decode_add_order_mpid
}
def decoder(msg: bytes) -> NamedTuple: 
    """ Decodes a message and returns a representation as  a NamedTuple. """
    if msg[0:1] in TYPE_MAP: 
        return TYPE_MAP[msg[0:1]](msg)
    else: return None
