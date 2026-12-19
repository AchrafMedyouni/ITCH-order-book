from itchbook.frames import count_messages

if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2:
        sys.exit("usage: python scripts/count_messages.py <itch_file> [limit, default 10]")
    limit = sys.argv[2] if len(sys.argv) > 2 else 10
    filename = sys.argv[1]
    # Testing the iterframes
    # for i , msg in enumerate(iter_frames(sys.argv[1], int(limit))):
    #     print(i, len(msg), chr(msg[0]), msg[:12].hex(" "))
    count = count_messages(filename, int(limit))
    print({chr(e): count[e] for e in count})
