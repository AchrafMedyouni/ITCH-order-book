from itchbook.symbols import build_symbol_map

if __name__ == '__main__':
    from itchbook.frames import iter_frames as iterator
    from itchbook.paths import DATA_FILE
    symbols = build_symbol_map(iterator(DATA_FILE))
    print([(e,symbols[e]) for e in symbols if symbols[e] == 'AAPL'])
