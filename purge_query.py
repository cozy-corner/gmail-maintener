"""任意の Gmail 検索クエリにマッチするメールを完全削除する。

例:
  python purge_query.py "from:notifications@github.com before:2025/01/01"
  python purge_query.py "from:@example.com" --execute
"""

import argparse

from auth import get_service
from purge_and_block import batch_delete, list_ids


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("query", help="Gmail 検索クエリ")
    p.add_argument("--execute", action="store_true",
                   help="実際に削除する (デフォルトは dry-run)")
    return p.parse_args()


def main():
    args = parse_args()
    service = get_service()

    print(f"Query: {args.query}\n")
    print("Listing matching message IDs...")
    ids = list_ids(service, args.query)
    print(f"\n=> {len(ids)} messages match\n")

    if not args.execute:
        print("DRY RUN. Re-run with --execute to actually delete.")
        return

    if not ids:
        print("nothing to delete.")
        return

    print(f"!!! Permanently deleting {len(ids)} messages !!!")
    batch_delete(service, ids)
    print("Done.")


if __name__ == "__main__":
    main()
