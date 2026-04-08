"""指定 Gmail 検索クエリにマッチするメッセージ数を表示する(IDのみ取得)。

例:
  python count.py "after:2026/01/01"
  python count.py "from:@example.com" "from:@other.com"
"""

import argparse

from auth import get_service


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("queries", nargs="+", help="Gmail 検索クエリ (複数指定可)")
    return p.parse_args()


def count(service, query):
    n = 0
    page_token = None
    while True:
        resp = (
            service.users()
            .messages()
            .list(userId="me", q=query, maxResults=500, pageToken=page_token)
            .execute()
        )
        n += len(resp.get("messages", []))
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    return n


def main():
    args = parse_args()
    service = get_service()
    for q in args.queries:
        print(f"{count(service, q):>6}  {q}")


if __name__ == "__main__":
    main()
