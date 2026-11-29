"""Ordered set in four implementations: same algorithm, different memory layout.

``rb_object``    CLRS ch.13 red-black tree, one Python object per node.
``rb_array``     same algorithm, nodes in parallel ``array`` buffers, links are
                 int indices (the list->vector fix from the MSR'23 study).
``sorted_array`` sorted list + ``bisect``: contiguous but O(n) insert.
``hash_set``     Python ``set``: O(1) point ops, unordered.

Protocol: ``insert(key) -> bool``, ``contains(key)``, ``delete(key) -> bool``,
``len(c)``, ``iter_sorted()``.
"""

from __future__ import annotations

from array import array
from bisect import bisect_left

RED = True
BLACK = False


class _Node:
    __slots__ = ("key", "color", "left", "right", "parent")

    def __init__(self, key=None, color=BLACK):
        self.key = key
        self.color = color
        self.left = None
        self.right = None
        self.parent = None


class RBTreeObjects:
    """CLRS red-black tree with object links."""

    def __init__(self):
        self.nil = _Node()
        self.nil.left = self.nil.right = self.nil.parent = self.nil
        self.root = self.nil
        self._size = 0

    def __len__(self):
        return self._size

    def contains(self, key):
        node, nil = self.root, self.nil
        while node is not nil:
            if key == node.key:
                return True
            node = node.left if key < node.key else node.right
        return False

    def insert(self, key):
        nil = self.nil
        parent, node = nil, self.root
        while node is not nil:
            if key == node.key:
                return False
            parent = node
            node = node.left if key < node.key else node.right

        new = _Node(key, RED)
        new.left = new.right = nil
        new.parent = parent
        if parent is nil:
            self.root = new
        elif key < parent.key:
            parent.left = new
        else:
            parent.right = new
        self._size += 1
        self._insert_fixup(new)
        return True

    def delete(self, key):
        nil = self.nil
        z = self.root
        while z is not nil:
            if key == z.key:
                break
            z = z.left if key < z.key else z.right
        if z is nil:
            return False

        y, y_color = z, z.color
        if z.left is nil:
            x = z.right
            self._transplant(z, z.right)
        elif z.right is nil:
            x = z.left
            self._transplant(z, z.left)
        else:
            y = z.right
            while y.left is not nil:
                y = y.left
            y_color = y.color
            x = y.right
            if y.parent is z:
                x.parent = y
            else:
                self._transplant(y, y.right)
                y.right = z.right
                y.right.parent = y
            self._transplant(z, y)
            y.left = z.left
            y.left.parent = y
            y.color = z.color

        self._size -= 1
        if y_color is BLACK:
            self._delete_fixup(x)
        z.left = z.right = z.parent = nil  # let the node be collected
        z.key = None
        return True

    def iter_sorted(self):
        nil, node, stack = self.nil, self.root, []
        while stack or node is not nil:
            while node is not nil:
                stack.append(node)
                node = node.left
            node = stack.pop()
            yield node.key
            node = node.right

    def _transplant(self, u, v):
        if u.parent is self.nil:
            self.root = v
        elif u is u.parent.left:
            u.parent.left = v
        else:
            u.parent.right = v
        v.parent = u.parent

    def _rotate_left(self, x):
        nil = self.nil
        y = x.right
        x.right = y.left
        if y.left is not nil:
            y.left.parent = x
        y.parent = x.parent
        if x.parent is nil:
            self.root = y
        elif x is x.parent.left:
            x.parent.left = y
        else:
            x.parent.right = y
        y.left = x
        x.parent = y

    def _rotate_right(self, x):
        nil = self.nil
        y = x.left
        x.left = y.right
        if y.right is not nil:
            y.right.parent = x
        y.parent = x.parent
        if x.parent is nil:
            self.root = y
        elif x is x.parent.right:
            x.parent.right = y
        else:
            x.parent.left = y
        y.right = x
        x.parent = y

    def _insert_fixup(self, z):
        while z.parent.color is RED:
            parent = z.parent
            grand = parent.parent
            if parent is grand.left:
                uncle = grand.right
                if uncle.color is RED:
                    parent.color = uncle.color = BLACK
                    grand.color = RED
                    z = grand
                    continue
                if z is parent.right:
                    z = parent
                    self._rotate_left(z)
                    parent = z.parent
                    grand = parent.parent
                parent.color = BLACK
                grand.color = RED
                self._rotate_right(grand)
            else:
                uncle = grand.left
                if uncle.color is RED:
                    parent.color = uncle.color = BLACK
                    grand.color = RED
                    z = grand
                    continue
                if z is parent.left:
                    z = parent
                    self._rotate_right(z)
                    parent = z.parent
                    grand = parent.parent
                parent.color = BLACK
                grand.color = RED
                self._rotate_left(grand)
        self.root.color = BLACK

    def _delete_fixup(self, x):
        nil = self.nil
        while x is not self.root and x.color is BLACK:
            parent = x.parent
            if x is parent.left:
                w = parent.right
                if w.color is RED:
                    w.color = BLACK
                    parent.color = RED
                    self._rotate_left(parent)
                    w = parent.right
                if w.left.color is BLACK and w.right.color is BLACK:
                    w.color = RED
                    x = parent
                    continue
                if w.right.color is BLACK:
                    w.left.color = BLACK
                    w.color = RED
                    self._rotate_right(w)
                    w = parent.right
                w.color = parent.color
                parent.color = BLACK
                w.right.color = BLACK
                self._rotate_left(parent)
                x = self.root
            else:
                w = parent.left
                if w.color is RED:
                    w.color = BLACK
                    parent.color = RED
                    self._rotate_right(parent)
                    w = parent.left
                if w.right.color is BLACK and w.left.color is BLACK:
                    w.color = RED
                    x = parent
                    continue
                if w.left.color is BLACK:
                    w.right.color = BLACK
                    w.color = RED
                    self._rotate_left(w)
                    w = parent.left
                w.color = parent.color
                parent.color = BLACK
                w.left.color = BLACK
                self._rotate_right(parent)
                x = self.root
        x.color = BLACK


class RBTreeArrays:
    """Same red-black tree, nodes in parallel ``array`` buffers, index links.

    Index 0 is the NIL sentinel; freed slots are recycled through a free list.
    """

    NIL = 0
    RED = 1
    BLACK = 0

    def __init__(self):
        self.key = array("q", [0])
        self.left = array("i", [0])
        self.right = array("i", [0])
        self.parent = array("i", [0])
        self.color = bytearray([self.BLACK])
        self.root = self.NIL
        self._size = 0
        self._free = []

    def __len__(self):
        return self._size

    def contains(self, key):
        keys, left, right = self.key, self.left, self.right
        node = self.root
        while node != 0:
            if key == keys[node]:
                return True
            node = left[node] if key < keys[node] else right[node]
        return False

    def insert(self, key):
        keys, left, right, parent = self.key, self.left, self.right, self.parent
        par, node = 0, self.root
        while node != 0:
            if key == keys[node]:
                return False
            par = node
            node = left[node] if key < keys[node] else right[node]

        idx = self._alloc()
        keys[idx] = key
        left[idx] = right[idx] = 0
        parent[idx] = par
        self.color[idx] = self.RED
        if par == 0:
            self.root = idx
        elif key < keys[par]:
            left[par] = idx
        else:
            right[par] = idx
        self._size += 1
        self._insert_fixup(idx)
        return True

    def delete(self, key):
        keys, left, right, parent = self.key, self.left, self.right, self.parent
        z = self.root
        while z != 0:
            if key == keys[z]:
                break
            z = left[z] if key < keys[z] else right[z]
        if z == 0:
            return False

        y, y_color = z, self.color[z]
        if left[z] == 0:
            x = right[z]
            self._transplant(z, right[z])
        elif right[z] == 0:
            x = left[z]
            self._transplant(z, left[z])
        else:
            y = right[z]
            while left[y] != 0:
                y = left[y]
            y_color = self.color[y]
            x = right[y]
            if parent[y] == z:
                parent[x] = y
            else:
                self._transplant(y, right[y])
                right[y] = right[z]
                parent[right[y]] = y
            self._transplant(z, y)
            left[y] = left[z]
            parent[left[y]] = y
            self.color[y] = self.color[z]

        self._size -= 1
        if y_color == self.BLACK:
            self._delete_fixup(x)
        self._free.append(z)
        return True

    def iter_sorted(self):
        keys, left, right = self.key, self.left, self.right
        node, stack = self.root, []
        while stack or node != 0:
            while node != 0:
                stack.append(node)
                node = left[node]
            node = stack.pop()
            yield keys[node]
            node = right[node]

    def _alloc(self):
        if self._free:
            return self._free.pop()
        self.key.append(0)
        self.left.append(0)
        self.right.append(0)
        self.parent.append(0)
        self.color.append(self.BLACK)
        return len(self.key) - 1

    def _transplant(self, u, v):
        left, right, parent = self.left, self.right, self.parent
        if parent[u] == 0:
            self.root = v
        elif u == left[parent[u]]:
            left[parent[u]] = v
        else:
            right[parent[u]] = v
        parent[v] = parent[u]

    def _rotate_left(self, x):
        left, right, parent = self.left, self.right, self.parent
        y = right[x]
        right[x] = left[y]
        if left[y] != 0:
            parent[left[y]] = x
        parent[y] = parent[x]
        if parent[x] == 0:
            self.root = y
        elif x == left[parent[x]]:
            left[parent[x]] = y
        else:
            right[parent[x]] = y
        left[y] = x
        parent[x] = y

    def _rotate_right(self, x):
        left, right, parent = self.left, self.right, self.parent
        y = left[x]
        left[x] = right[y]
        if right[y] != 0:
            parent[right[y]] = x
        parent[y] = parent[x]
        if parent[x] == 0:
            self.root = y
        elif x == right[parent[x]]:
            right[parent[x]] = y
        else:
            left[parent[x]] = y
        right[y] = x
        parent[x] = y

    def _insert_fixup(self, z):
        left, right, parent, color = self.left, self.right, self.parent, self.color
        RED, BLACK = self.RED, self.BLACK
        while color[parent[z]] == RED:
            par = parent[z]
            grand = parent[par]
            if par == left[grand]:
                uncle = right[grand]
                if color[uncle] == RED:
                    color[par] = color[uncle] = BLACK
                    color[grand] = RED
                    z = grand
                    continue
                if z == right[par]:
                    z = par
                    self._rotate_left(z)
                    par = parent[z]
                    grand = parent[par]
                color[par] = BLACK
                color[grand] = RED
                self._rotate_right(grand)
            else:
                uncle = left[grand]
                if color[uncle] == RED:
                    color[par] = color[uncle] = BLACK
                    color[grand] = RED
                    z = grand
                    continue
                if z == left[par]:
                    z = par
                    self._rotate_right(z)
                    par = parent[z]
                    grand = parent[par]
                color[par] = BLACK
                color[grand] = RED
                self._rotate_left(grand)
        color[self.root] = BLACK

    def _delete_fixup(self, x):
        left, right, parent, color = self.left, self.right, self.parent, self.color
        RED, BLACK = self.RED, self.BLACK
        while x != self.root and color[x] == BLACK:
            par = parent[x]
            if x == left[par]:
                w = right[par]
                if color[w] == RED:
                    color[w] = BLACK
                    color[par] = RED
                    self._rotate_left(par)
                    w = right[par]
                if color[left[w]] == BLACK and color[right[w]] == BLACK:
                    color[w] = RED
                    x = par
                    continue
                if color[right[w]] == BLACK:
                    color[left[w]] = BLACK
                    color[w] = RED
                    self._rotate_right(w)
                    w = right[par]
                color[w] = color[par]
                color[par] = BLACK
                color[right[w]] = BLACK
                self._rotate_left(par)
                x = self.root
            else:
                w = left[par]
                if color[w] == RED:
                    color[w] = BLACK
                    color[par] = RED
                    self._rotate_right(par)
                    w = left[par]
                if color[right[w]] == BLACK and color[left[w]] == BLACK:
                    color[w] = RED
                    x = par
                    continue
                if color[left[w]] == BLACK:
                    color[right[w]] = BLACK
                    color[w] = RED
                    self._rotate_left(w)
                    w = left[par]
                color[w] = color[par]
                color[par] = BLACK
                color[left[w]] = BLACK
                self._rotate_right(par)
                x = self.root
        if x != 0:
            color[x] = BLACK


class SortedArrayList:
    """Contiguous sorted list: fast reads, O(n) insert and delete."""

    def __init__(self):
        self._keys = []

    def __len__(self):
        return len(self._keys)

    def contains(self, key):
        keys = self._keys
        i = bisect_left(keys, key)
        return i < len(keys) and keys[i] == key

    def insert(self, key):
        keys = self._keys
        i = bisect_left(keys, key)
        if i < len(keys) and keys[i] == key:
            return False
        keys.insert(i, key)
        return True

    def delete(self, key):
        keys = self._keys
        i = bisect_left(keys, key)
        if i < len(keys) and keys[i] == key:
            del keys[i]
            return True
        return False

    def iter_sorted(self):
        return iter(self._keys)


class HashSet:
    """Python ``set``: point operations only, no ordering."""

    def __init__(self):
        self._keys = set()

    def __len__(self):
        return len(self._keys)

    def contains(self, key):
        return key in self._keys

    def insert(self, key):
        if key in self._keys:
            return False
        self._keys.add(key)
        return True

    def delete(self, key):
        if key in self._keys:
            self._keys.discard(key)
            return True
        return False

    def iter_sorted(self):
        return iter(sorted(self._keys))


CONTAINERS = {
    "rb_object": RBTreeObjects,
    "rb_array": RBTreeArrays,
    "sorted_array": SortedArrayList,
    "hash_set": HashSet,
}
