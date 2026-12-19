def build_symbol_map(iterator):
    """Map stock locate -> symbol from the stock directory (R) messages at the start of the day.

    Stops at the System Event 'S' (start of system hours, 04:00): NASDAQ sends the directory
    before it (in S120825: all 12,102 R messages, the first add order comes right after).
    A symbol listed later in the day, e.g. an IPO, is not in the map.
    """
    symbols = {}
    for msg in iterator:
        if msg[0] == 0x52:
            locate = int.from_bytes(msg[1:3], 'big')
            symbols[locate] = msg[11:19].decode('ascii').rstrip()
        elif msg[0] == 0x53 and msg[11] == 0x53:   # System Event, code 'S'
            break
    return symbols
