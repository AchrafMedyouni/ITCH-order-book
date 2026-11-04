import pandas as pd 

# state definition 
# 'T': trading, normal operation.
# 'H': halted (news, circuit breaker…).
# 'P': paused (LULD pause, a 5-minute trading pause).
# 'Q': quotation only, the period just before a halt resumes, when orders can be entered but nothing gets executed.

class Recorder: 
    def __init__(self, stock:str): 
        self.stock = stock
        self.trade_columns = ['timestamp','date', 'state', 'stock', 'bid_px', 'bid_sz', 'ask_px', 'ask_sz']
        self.df_trades = pd.DataFrame(columns= self.trade_columns)
        self.raw_buffer = []
        self.last = ((None, None), (None, None), None)
    def on_message(self, book, state, timestamp, stock):
        if stock != self.stock:
            raise ValueError(f"Recorder is for stock {self.stock}, but got message for stock {stock}")
        
        bid_px, bid_sz = book.best_bid() if book.best_bid() is not None else (None, None)
        ask_px, ask_sz = book.best_ask() if book.best_ask() is not None else (None, None)
        buffer_line = [timestamp, 0, state, stock, bid_px, bid_sz, ask_px, ask_sz]
        if ((bid_px, bid_sz), (ask_px, ask_sz), state) != self.last:
            self.raw_buffer.append(buffer_line)
            self.last = ((bid_px, bid_sz), (ask_px, ask_sz), state)
        if len(self.raw_buffer) >= 1_000_000:
            df_buffer = pd.DataFrame(self.raw_buffer, columns=self.trade_columns)
            df_buffer.astype({'timestamp': 'Int64', 'date': 'Int64', 'state': 'string', 'stock': 'string', 'bid_px': 'Int64', 'bid_sz': 'Int64', 'ask_px': 'Int64', 'ask_sz': 'Int64'})
            filename = f"recordings/recorded_trades.parquet"
            df_buffer.to_parquet(filename, engine='pyarrow', index=False, existing_data_behavior="delete_matching", partition_cols=['stock', 'date'])
            self.raw_buffer.clear()
            print(f"Recorded trades for {stock} saved to {filename}")
        return 1
    def finalize(self): 
        df_buffer = pd.DataFrame(self.raw_buffer, columns=self.trade_columns)
        df_buffer = df_buffer.astype({'timestamp': 'Int64', 'date': 'Int64', 'state': 'string', 'stock': 'string', 'bid_px': 'Int64', 'bid_sz': 'Int64', 'ask_px': 'Int64', 'ask_sz': 'Int64'})
        filename = f"recordings/recorded_trades.parquet"
        df_buffer.to_parquet(filename, engine='pyarrow', index=False, existing_data_behavior="delete_matching", partition_cols=['stock', 'date'])
        self.raw_buffer.clear()
        return 1 
        
