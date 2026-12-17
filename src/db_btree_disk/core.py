"""Page-based B-Tree index with node splits and range scans (in-memory pages persisted to file)."""

from __future__ import annotations

import bisect
import json
from pathlib import Path


class _Node:
    __slots__ = ("keys", "values", "children", "leaf")

    def __init__(self, leaf=True):
        self.keys = []
        self.values = []
        self.children = []
        self.leaf = leaf


class BTree:
    def __init__(self, degree=3, path=None):
        if degree < 3:
            raise ValueError("degree must be at least 3")
        self.degree = int(degree)
        self.path = Path(path) if path else None
        self.root = _Node(leaf=True)

    def _split_child(self, parent, index):
        degree = self.degree
        child = parent.children[index]
        sibling = _Node(leaf=child.leaf)
        mid = degree // 2
        sibling.keys = child.keys[mid + 1 :]
        sibling.values = child.values[mid + 1 :]
        if not child.leaf:
            sibling.children = child.children[mid + 1 :]
            child.children = child.children[: mid + 1]
        median_key = child.keys[mid]
        median_value = child.values[mid]
        child.keys = child.keys[:mid]
        child.values = child.values[:mid]
        parent.keys.insert(index, median_key)
        parent.values.insert(index, median_value)
        parent.children.insert(index + 1, sibling)

    def _fill(self, node, index):
        degree = self.degree
        child = node.children[index]
        if index > 0 and len(node.children[index - 1].keys) >= degree // 2:
            sibling = node.children[index - 1]
            child.keys.insert(0, node.keys[index - 1])
            child.values.insert(0, node.values[index - 1])
            if not child.leaf:
                child.children.insert(0, sibling.children.pop())
            node.keys[index - 1] = sibling.keys.pop()
            node.values[index - 1] = sibling.values.pop()
        elif index < len(node.keys) and len(node.children[index + 1].keys) >= degree // 2:
            sibling = node.children[index + 1]
            child.keys.append(node.keys[index])
            child.values.append(node.values[index])
            if not child.leaf:
                child.children.append(sibling.children.pop(0))
            node.keys[index] = sibling.keys.pop(0)
            node.values[index] = sibling.values.pop(0)
        else:
            if index < len(node.keys):
                self._merge(node, index)
            else:
                self._merge(node, index - 1)

    def _merge(self, node, index):
        child = node.children[index]
        sibling = node.children[index + 1]
        child.keys.append(node.keys.pop(index))
        child.values.append(node.values.pop(index))
        child.keys.extend(sibling.keys)
        child.values.extend(sibling.values)
        if not child.leaf:
            child.children.extend(sibling.children)
        node.children.pop(index + 1)

    def insert(self, key, value):
        root = self.root
        if len(root.keys) == self.degree - 1:
            new_root = _Node(leaf=False)
            new_root.children.append(root)
            self.root = new_root
            self._split_child(new_root, 0)
        self._insert_nonfull(self.root, key, value)
        self._save()

    def _insert_nonfull(self, node, key, value):
        idx = bisect.bisect_left(node.keys, key)
        if idx < len(node.keys) and node.keys[idx] == key:
            node.values[idx] = value
            return
        if node.leaf:
            node.keys.insert(idx, key)
            node.values.insert(idx, value)
            return
        if len(node.children[idx].keys) == self.degree - 1:
            self._split_child(node, idx)
            if key > node.keys[idx]:
                idx += 1
            elif key == node.keys[idx]:
                node.values[idx] = value
                return
        self._insert_nonfull(node.children[idx], key, value)

    def search(self, key):
        node = self.root
        while node is not None:
            idx = bisect.bisect_left(node.keys, key)
            if idx < len(node.keys) and node.keys[idx] == key:
                return node.values[idx]
            if node.leaf:
                return None
            node = node.children[idx]
        return None

    def delete(self, key):
        found = self._delete(self.root, key)
        if self.root is not None and not self.root.leaf and len(self.root.keys) == 0:
            self.root = self.root.children[0] if self.root.children else _Node(leaf=True)
        if found:
            self._save()
        return found

    def _min_key(self, node):
        while not node.leaf:
            node = node.children[0]
        return node.keys[0] if node.keys else None

    def _max_key(self, node):
        while not node.leaf:
            node = node.children[-1]
        return node.keys[-1] if node.keys else None

    def _delete(self, node, key):
        idx = bisect.bisect_left(node.keys, key)
        if idx < len(node.keys) and node.keys[idx] == key:
            if node.leaf:
                node.keys.pop(idx)
                node.values.pop(idx)
                return True
            left, right = node.children[idx], node.children[idx + 1]
            if len(left.keys) >= self.degree // 2:
                pred = self._max_key(left)
                # find predecessor value via search
                node.keys[idx] = pred
                node.values[idx] = self.search(pred)
                return self._delete(left, pred)
            if len(right.keys) >= self.degree // 2:
                succ = self._min_key(right)
                node.keys[idx] = succ
                node.values[idx] = self.search(succ)
                return self._delete(right, succ)
            self._merge(node, idx)
            return self._delete(node.children[idx], key)
        if node.leaf:
            return False
        if len(node.children[idx].keys) < self.degree // 2:
            self._fill(node, idx)
            # after fill, key may have moved right if merge happened
            if idx > len(node.keys):
                idx = len(node.keys)
        return self._delete(node.children[idx], key)

    def range_scan(self, low, high):
        out = []

        def visit(node):
            for i, key in enumerate(node.keys):
                if low <= key <= high:
                    out.append((key, node.values[i]))
                if not node.leaf and i < len(node.children):
                    visit(node.children[i])
            if not node.leaf and node.children:
                visit(node.children[-1])

        visit(self.root)
        return sorted(set(out))

    def keys(self):
        return [k for k, _v in self.range_scan(-(10**18), 10**18)]

    def _save(self):
        if not self.path:
            return
        data = {}

        def collect(node):
            for key, value in zip(node.keys, node.values, strict=True):
                data[str(key)] = value
            for child in node.children:
                collect(child)

        collect(self.root)
        self.path.write_text(json.dumps(data), encoding="utf-8")

    @classmethod
    def load(cls, path, degree=3):
        tree = cls(degree=degree, path=path)
        if Path(path).exists():
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            for key, value in data.items():
                try:
                    int_key = int(key)
                except ValueError:
                    int_key = key
                tree.insert(int_key, value)
        return tree
