"""設定ファイルのドメイン群を完全削除＋ブロックフィルタ作成する。

例:
  python purge_and_block.py                       # dry-run
  python purge_and_block.py --execute             # 実行
  python purge_and_block.py -c custom.yaml        # 別の設定ファイル
"""

import argparse
import sys
import time
from pathlib import Path

import yaml
from googleapiclient.errors import HttpError

from auth import get_service

DEFAULT_CONFIG = Path(__file__).parent / "config.yaml"
DELETE_CHUNK = 1000  # Gmail batchDelete limit


def load_domains(path):
    with open(path) as f:
        cfg = yaml.safe_load(f) or {}
    domains = cfg.get("block_domains") or []
    if not isinstance(domains, list):
        raise ValueError(f"{path}: block_domains must be a list")
    return [d.strip() for d in domains if d and isinstance(d, str)]


def build_query(domains):
    return "(" + " OR ".join(f"from:@{d}" for d in domains) + ")"


def list_ids(service, query):
    ids = []
    page_token = None
    while True:
        resp = (
            service.users()
            .messages()
            .list(userId="me", q=query, maxResults=500, pageToken=page_token)
            .execute()
        )
        ids.extend(m["id"] for m in resp.get("messages", []))
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
        if len(ids) % 5000 < 500:
            print(f"  listed {len(ids)}", file=sys.stderr)
    return ids


def _delete_chunk(service, chunk):
    """Delete a chunk; on failedPrecondition, recursively bisect."""
    try:
        service.users().messages().batchDelete(
            userId="me", body={"ids": chunk}
        ).execute()
        return len(chunk)
    except HttpError as e:
        status = e.resp.status
        if status in (429, 503):
            time.sleep(2)
            return _delete_chunk(service, chunk)
        if status == 400 and len(chunk) > 1:
            # bisect to isolate bad id
            mid = len(chunk) // 2
            return _delete_chunk(service, chunk[:mid]) + _delete_chunk(
                service, chunk[mid:]
            )
        if status == 400 and len(chunk) == 1:
            print(f"  skip bad id {chunk[0]}", file=sys.stderr)
            return 0
        raise


def batch_delete(service, ids):
    n = len(ids)
    done = 0
    for i in range(0, n, DELETE_CHUNK):
        chunk = ids[i : i + DELETE_CHUNK]
        done += _delete_chunk(service, chunk)
        print(f"  deleted {done}/{n}", file=sys.stderr)


def existing_filters(service):
    resp = service.users().settings().filters().list(userId="me").execute()
    return resp.get("filter", [])


def create_block_filter(service, domain):
    # SPAM はフィルタから付けられないので TRASH 行きにする
    # (ゴミ箱直行 -> 30日で自動完全削除)
    body = {
        "criteria": {"from": f"@{domain}"},
        "action": {
            "addLabelIds": ["TRASH"],
            "removeLabelIds": ["INBOX"],
        },
    }
    return (
        service.users().settings().filters().create(userId="me", body=body).execute()
    )


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-c", "--config", type=Path, default=DEFAULT_CONFIG,
                   help=f"設定ファイルパス (default: {DEFAULT_CONFIG.name})")
    p.add_argument("--execute", action="store_true",
                   help="実際に削除＋フィルタ作成を行う (デフォルトは dry-run)")
    return p.parse_args()


def main():
    args = parse_args()
    domains = load_domains(args.config)
    service = get_service()

    query = build_query(domains)
    print(f"Config: {args.config}")
    print(f"Query: {query}\n")

    print("Listing matching message IDs...")
    ids = list_ids(service, query)
    print(f"\n=> {len(ids)} messages match {len(domains)} domains\n")

    print("Existing filters check:")
    existing = existing_filters(service)
    existing_from = {f.get("criteria", {}).get("from", "") for f in existing}
    to_create = []
    for d in domains:
        key = f"@{d}"
        if key in existing_from:
            print(f"  - {d}: already has filter, skip")
        else:
            print(f"  + {d}: will create filter")
            to_create.append(d)
    print()

    if not args.execute:
        print("DRY RUN. Re-run with --execute to actually delete and create filters.")
        return

    print(f"!!! EXECUTING: permanently deleting {len(ids)} messages !!!")
    if ids:
        batch_delete(service, ids)
        print("Delete done.\n")

    print(f"Creating {len(to_create)} block filters...")
    for d in to_create:
        try:
            create_block_filter(service, d)
            print(f"  + {d}")
        except HttpError as e:
            print(f"  ! {d}: {e}")
    print("Filter creation done.")


if __name__ == "__main__":
    main()
