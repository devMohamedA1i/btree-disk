"""CLI for db-btree-disk."""

from __future__ import annotations

import argparse
import json

from . import __version__
from .core import BTree


def build_parser():
    p = argparse.ArgumentParser(prog="db-btree-disk", description="B-Tree index operations.")
    p.add_argument("--db", required=True)
    sub = p.add_subparsers(dest="command", required=True)
    ins = sub.add_parser("insert")
    ins.add_argument("key", type=int)
    ins.add_argument("value")
    srch = sub.add_parser("search")
    srch.add_argument("key", type=int)
    dele = sub.add_parser("delete")
    dele.add_argument("key", type=int)
    rng = sub.add_parser("range")
    rng.add_argument("low", type=int)
    rng.add_argument("high", type=int)
    for cmd in (ins, srch, dele, rng):
        cmd.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    tree = BTree.load(args.db)
    if args.command == "insert":
        tree.insert(args.key, args.value)
        result = {"key": args.key, "value": args.value}
    elif args.command == "search":
        result = {"key": args.key, "value": tree.search(args.key)}
    elif args.command == "delete":
        result = {"key": args.key, "deleted": tree.delete(args.key)}
    else:
        result = {"results": tree.range_scan(args.low, args.high)}
    print(json.dumps(result, indent=2) if getattr(args, "json", False) else result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
