from itchbook.decode import decoder

if __name__ == '__main__':
    import sys
    from collections import Counter
    from itchbook.frames import iter_frames
    from itchbook.paths import DATA_FILE

    PATH = sys.argv[1] if len(sys.argv) > 1 else DATA_FILE
    WANTED = [b'A', b'F', b'E', b'C', b'X', b'D', b'U', b'P']
    PER_TYPE = 3
    LIMIT = 20_000_000               

    def fmt_ts(ns):
        s, ns = divmod(ns, 1_000_000_000)
        h, s = divmod(s, 3600)
        m, s = divmod(s, 60)
        return f"{h:02}:{m:02}:{s:02}.{ns:09}"

    seen = Counter()
    scanned = 0
    for msg in iter_frames(PATH, LIMIT):
        scanned += 1
        t = msg[0:1]
        if t not in WANTED or seen[t] >= PER_TYPE:
            continue
        m = decoder(msg)
        seen[t] += 1
        price = getattr(m, 'price', None)
        extra = f"  ${price / 10_000:.4f}" if price is not None else ""
        print(f"{t.decode()}  {fmt_ts(m.ts)}{extra}\n   {m}")
        if all(seen[w] >= PER_TYPE for w in WANTED):
            break

    print(f"\nscanned {scanned:,} messages")
    for w in WANTED:
        flag = "" if seen[w] >= PER_TYPE else "   <- not enough found"
        print(f"  {w.decode()}: {seen[w]}{flag}")
