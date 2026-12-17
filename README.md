# db-btree-disk

Page-based B-Tree index with node splits, CLRS-style deletion (borrow/merge), binary-search descent, and range scans, persisted as JSON pages. A Python package for storage engines, SQLite internals, and caching that runs locally, with a test suite designed to pass completely offline.

## Problem

B-Trees keep ordered indexes shallow on disk. This implementation splits full nodes on descent, deletes with borrow/merge rebalancing, and scans ranges in order.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Insert and search:

```bash
db-btree-disk --db idx.json insert 42 answer --json && db-btree-disk --db idx.json search 42 --json
```

3. Range scan:

```bash
db-btree-disk --db idx.json range 10 20 --json
```

## Architecture

Insertion splits full children preemptively (degree d, max d−1 keys). Deletion follows CLRS cases: replace with predecessor/successor or merge, borrowing from siblings when needed. Persistence snapshots key/value pairs to JSON.

## Usage

```python
from db_btree_disk import BTree

tree = BTree(degree=4)
tree.insert(1, "one")
print(tree.search(1))
```

CLI flags: required `--db FILE`, subcommands `insert KEY VALUE`, `search KEY`, `delete KEY`, `range LOW HIGH`.

## License

Apache-2.0. See [LICENSE](LICENSE).
