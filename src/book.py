from dataclasses import dataclass 
from sortedcontainers import SortedDict
from collections import OrderedDict
from itertools import islice 
@dataclass
class Order: 
    ref: int 
    side: str
    price: int 
    shares: int 
    ts: int

@dataclass 
class Level: 
    price: int 
    orders: OrderedDict[int, Order]  # ref -> Order 
    total : int = 0

class OrderBook: 
    def __init__(self): 
        self.orders = {}
        self.bids = SortedDict() # price -> Level
        self.asks = SortedDict()

    def add(self, order: Order): 
        if order.ref in self.orders: 
            raise KeyError(f"reference {order.ref} already in order book")
        if order.side not in ('B', 'S'):
            raise ValueError(f"side must be 'B' or 'S'; got {order.side}")
        if order.shares <= 0:
            raise ValueError(f"shares must be > 0; got {order.shares}")
        else: 
            self.orders[order.ref] = order
        if order.side == 'B':
            if order.price in self.bids:
                self.bids[order.price].orders[order.ref] = order
            else:
                self.bids[order.price] = Level(order.price, OrderedDict([(order.ref, order)])) # -> order ref, order
            self.bids[order.price].total += order.shares
        elif order.side == 'S':
            if order.price in self.asks:
                self.asks[order.price].orders[order.ref] = order
            else:
                self.asks[order.price] = Level(order.price, OrderedDict([(order.ref, order)]))
            self.asks[order.price].total += order.shares
    def best_bid(self): 
        if len(self.bids) == 0: 
            return None
        else: 
            return (self.bids.peekitem(-1)[0], self.bids.peekitem(-1)[1].total)
    def best_ask(self): 
        if len(self.asks) == 0: 
            return None
        else: 
            return (self.asks.peekitem(0)[0], self.asks.peekitem(0)[1].total)
    def delete(self, ref: int):
        if ref not in self.orders: 
            raise KeyError(f'reference {ref} not in orderbook')
        order = self.orders[ref]
        side = order.side
        shares = order.shares
        price = order.price
        del self.orders[ref]
        if side == 'B':
            level = self.bids[price]
            level.total -= shares 
            del level.orders[ref]   
            if not level.orders:
                del self.bids[price]
        if side == 'S':
            level = self.asks[price]
            level.total -= shares
            del level.orders[ref]
            if not level.orders:
                del self.asks[price]
    def execute(self, ref: int, shares: int):
        self._reduce(ref, shares)
        

    def replace(self, ref1: int, ref2: int, price: int, shares: int, ts):
        if ref1 not in self.orders: 
            raise KeyError(f'reference {ref1} not in orderbook')
        if ref2 in self.orders: 
            raise KeyError(f"reference {ref2} already in order book")
        if shares <= 0: 
            raise ValueError('Shares must be positive')
        old_order = self.orders[ref1]
        side = old_order.side
        self.delete(old_order.ref)
        self.add(Order(ref2, side, price, shares, ts))

    def cancel(self, ref:int, shares:int):
        self._reduce(ref, shares)

    def _reduce(self, ref:int, shares: int): 
        if ref not in self.orders: 
            raise KeyError(f'reference {ref} not in orderbook')
        if shares <= 0: 
            raise ValueError('Shares must be positive')
        order = self.orders[ref]
        if shares > order.shares: 
            raise ValueError(f'shares superior to shares in the order ({shares} > {order.shares})')
        side = order.side
        side_map = self.bids if side == 'B' else self.asks
        level = side_map[order.price]
        level.total -= shares 
        order.shares -= shares 
        if order.shares == 0: 
            self.delete(ref)

    def depth(self, n:int): 
        if n <= 0: 
            raise ValueError('n must be positive')
        bids = [(price, level.total) for price, level in islice(reversed(self.bids.items()), n)]
        asks = [(price, level.total) for price, level in islice(self.asks.items(), n)]
        return (bids, asks)

    def queue_position(self, ref:int): 
        if ref not in self.orders: 
            raise KeyError('reference not in order book')
        order = self.orders[ref]
        side = order.side
        level = self.bids[order.price] if side == 'B' else self.asks[order.price]
        shares_before = 0
        for order in level.orders.values():
            if order.ref == ref:
                break 
            shares_before += order.shares
        return shares_before

    
    def _check(self, uncrossed: bool = False):
        """Verify internal invariants. Raises AssertionError on violation."""
        seen = 0
        for side, book in (('B', self.bids), ('S', self.asks)):
            for price, level in book.items():
                assert level.price == price, f"level key {price} != level.price {level.price}"
                assert level.orders, f"empty level left at {side} {price}"
                total = 0
                for r, o in level.orders.items():
                    assert r == o.ref, f"key {r} != order.ref {o.ref}"
                    assert o.side == side, f"order {r} side {o.side} in {side} book"
                    assert o.price == price, f"order {r} price {o.price} in level {price}"
                    assert o.shares > 0, f"order {r} has {o.shares} shares"
                    assert self.orders.get(r) is o, f"order {r} in level but not in self.orders"
                    total += o.shares
                    seen += 1
                assert level.total == total, f"level {side} {price}: total {level.total} != sum {total}"
        assert seen == len(self.orders), f"{len(self.orders)} orders in map, {seen} in levels"
        if uncrossed and self.bids and self.asks:
            bb, ba = self.bids.peekitem(-1)[0], self.asks.peekitem(0)[0]
            assert bb < ba, f"crossed book: bid {bb} >= ask {ba}"
            
            



