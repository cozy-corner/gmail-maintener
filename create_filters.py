"""設定ファイルのドメインに対してブロックフィルタのみ作成する(削除はしない)。

例:
  python create_filters.py
  python create_filters.py -c custom.yaml
"""

import argparse
from pathlib import Path

from googleapiclient.errors import HttpError

from auth import get_service
from purge_and_block import (
    DEFAULT_CONFIG,
    create_block_filter,
    existing_filters,
    load_domains,
)


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-c", "--config", type=Path, default=DEFAULT_CONFIG,
                   help=f"設定ファイルパス (default: {DEFAULT_CONFIG.name})")
    return p.parse_args()


def main():
    args = parse_args()
    domains = load_domains(args.config)
    service = get_service()
    existing = {f.get("criteria", {}).get("from", "") for f in existing_filters(service)}
    for d in domains:
        if f"@{d}" in existing:
            print(f"  - {d}: already exists, skip")
            continue
        try:
            create_block_filter(service, d)
            print(f"  + {d}")
        except HttpError as e:
            print(f"  ! {d}: {e}")


if __name__ == "__main__":
    main()
