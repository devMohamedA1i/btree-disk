import json

from db_btree_disk import BTree
from db_btree_disk.cli import main


def test_insert_search_delete_range():
    tree = BTree(degree=3)
    for i in range(30):
        tree.insert(i, f"v{i}")
    assert tree.search(17) == "v17"
    assert tree.search(999) is None
    scanned = tree.range_scan(10, 15)
    assert [k for k, _ in scanned] == list(range(10, 16))
    assert tree.delete(17) is True
    assert tree.search(17) is None
    assert tree.keys() == sorted(set(range(30)) - {17})


def test_overwrite_and_persistence(tmp_path):
    path = tmp_path / "btree.json"
    tree = BTree(degree=4, path=path)
    tree.insert(1, "one")
    tree.insert(1, "uno")
    assert tree.search(1) == "uno"
    loaded = BTree.load(path, degree=4)
    assert loaded.search(1) == "uno"


def test_cli(tmp_path, capsys):
    db = str(tmp_path / "cli.json")
    assert main(["--db", db, "insert", "5", "five", "--json"]) == 0
    capsys.readouterr()
    assert main(["--db", db, "search", "5", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["value"] == "five"
