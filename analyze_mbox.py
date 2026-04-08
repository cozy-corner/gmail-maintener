r"""Google Takeout の mbox を解析して送信者ランキングを出す。

使い方:
    python analyze_mbox.py "path/to/All mail Including Spam and Trash.mbox"
    python analyze_mbox.py path/to/file.mbox --since 2025-01-01
    python analyze_mbox.py path/to/file.mbox --top 100
"""

import argparse
import mailbox
import sys
from collections import Counter
from datetime import datetime
from email.utils import parseaddr, parsedate_to_datetime


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("mbox", help="Path to .mbox file from Google Takeout")
    p.add_argument("--since", help="YYYY-MM-DD only count mail on/after this date")
    p.add_argument("--until", help="YYYY-MM-DD only count mail before this date")
    p.add_argument("--top", type=int, default=50, help="Show top N (default 50)")
    return p.parse_args()


def parse_date(s):
    return datetime.strptime(s, "%Y-%m-%d") if s else None


def main():
    args = parse_args()
    since = parse_date(args.since)
    until = parse_date(args.until)

    by_addr = Counter()
    by_domain = Counter()
    total = 0
    skipped = 0

    print(f"Reading {args.mbox}...", file=sys.stderr)
    box = mailbox.mbox(args.mbox)

    for i, msg in enumerate(box, 1):
        if i % 5000 == 0:
            print(f"  processed {i}", file=sys.stderr)

        # Date filter
        if since or until:
            date_hdr = msg.get("Date")
            if not date_hdr:
                skipped += 1
                continue
            try:
                d = parsedate_to_datetime(date_hdr).replace(tzinfo=None)
            except Exception:
                skipped += 1
                continue
            if since and d < since:
                continue
            if until and d >= until:
                continue

        from_hdr = msg.get("From", "")
        _, addr = parseaddr(from_hdr)
        if not addr:
            skipped += 1
            continue
        addr = addr.lower()
        by_addr[addr] += 1
        if "@" in addr:
            by_domain[addr.split("@", 1)[1]] += 1
        total += 1

    print(f"\nProcessed: {total} messages  (skipped: {skipped})")
    print(f"Unique senders: {len(by_addr)}  /  Unique domains: {len(by_domain)}")

    print(f"\n--- Top {args.top} domains ---")
    print(f"{'count':>6}  domain")
    for dom, n in by_domain.most_common(args.top):
        print(f"{n:>6}  {dom}")

    print(f"\n--- Top {args.top} sender addresses ---")
    print(f"{'count':>6}  address")
    for addr, n in by_addr.most_common(args.top):
        print(f"{n:>6}  {addr}")


if __name__ == "__main__":
    main()
