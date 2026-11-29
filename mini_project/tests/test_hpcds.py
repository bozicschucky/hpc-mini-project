"""Tests: the four containers must behave like ``set``; DP must match CLRS."""

from __future__ import annotations

import random
import unittest

from hpcds import dp
from hpcds.ordered_maps import CONTAINERS, RBTreeArrays


def check_tree(tree):
    """Verify BST order, no red-red parent/child pairs and equal black heights."""
    if isinstance(tree, RBTreeArrays):
        def fields(i):
            if i == 0:
                return None
            return tree.key[i], tree.color[i] == RBTreeArrays.RED, tree.left[i], tree.right[i]
    else:
        nil = tree.nil

        def fields(node):
            if node is nil:
                return None
            return node.key, node.color, node.left, node.right

    def walk(node, low, high):
        info = fields(node)
        if info is None:
            return 1
        key, red, left, right = info
        assert (low is None or low < key) and (high is None or key < high), "BST order"
        for child in (fields(left), fields(right)):
            assert child is None or not (red and child[1]), "red-red"
        left_bh, right_bh = walk(left, low, key), walk(right, key, high)
        assert left_bh == right_bh, "black height"
        return left_bh + (0 if red else 1)

    root = fields(tree.root)
    assert root is None or not root[1], "root must be black"
    walk(tree.root, None, None)


class ContainerTest(unittest.TestCase):
    def test_behaves_like_a_set(self):
        rng = random.Random(1)
        reference = set()
        containers = {name: cls() for name, cls in CONTAINERS.items()}

        for step in range(2_000):
            key = rng.randrange(300)
            if rng.random() < 0.6:
                expected = key not in reference
                reference.add(key)
                for name, container in containers.items():
                    self.assertEqual(container.insert(key), expected, f"{name} insert")
            elif rng.random() < 0.6:
                expected = key in reference
                reference.discard(key)
                for name, container in containers.items():
                    self.assertEqual(container.delete(key), expected, f"{name} delete")
            else:
                for name, container in containers.items():
                    self.assertEqual(container.contains(key), key in reference, name)

            if step % 250 == 0:
                for name, container in containers.items():
                    self.assertEqual(len(container), len(reference), name)
                    self.assertEqual(list(container.iter_sorted()), sorted(reference), name)

        for name, cls in CONTAINERS.items():
            if name.startswith("rb_"):
                check_tree(containers[name])

    def test_trees_stay_valid_through_churn(self):
        for name in ("rb_object", "rb_array"):
            tree = CONTAINERS[name]()
            for round_index in range(4):
                keys = random.Random(round_index).sample(range(5_000), 80)
                for key in keys:
                    tree.insert(key)
                check_tree(tree)
                for key in keys[::2]:
                    tree.delete(key)
                check_tree(tree)
                for key in keys[::2]:
                    tree.insert(key)
                check_tree(tree)
                self.assertEqual(list(tree.iter_sorted()), sorted(keys))
                for key in keys:
                    self.assertTrue(tree.delete(key))
                check_tree(tree)
                self.assertEqual(len(tree), 0)

    def test_array_tree_recycles_slots(self):
        tree = RBTreeArrays()
        for key in range(100):
            tree.insert(key)
        for key in range(0, 100, 2):
            tree.delete(key)
        self.assertEqual(len(tree._free), 50)
        for key in range(1_000, 1_060):
            tree.insert(key)
        self.assertEqual(len(tree._free), 0)
        self.assertEqual(len(tree), 110)
        check_tree(tree)


class RodCuttingTest(unittest.TestCase):
    CLRS_REVENUE = [0, 1, 5, 8, 10, 13, 17, 18, 22, 25, 30]

    def test_matches_clrs_table(self):
        for n, expected in enumerate(self.CLRS_REVENUE):
            for fn in (dp.rod_cut_naive, dp.rod_cut_memo, dp.rod_cut_tabulated):
                self.assertEqual(fn(dp.ROD_PRICES, n), expected, f"{fn.__name__} n={n}")

    def test_memo_cuts_redundant_visits(self):
        prices = [i + 1 for i in range(20)]
        naive, memo = [0], [0]
        dp.rod_cut_naive(prices, 15, naive)
        dp.rod_cut_memo(prices, 15, memo)
        self.assertEqual(naive[0], 2**15)
        self.assertLessEqual(memo[0], 15 * 15)


class LCSTest(unittest.TestCase):
    A, B = "ABCBDAB", "BDCABA"

    def test_clrs_example(self):
        for fn in (dp.lcs_naive, dp.lcs_memo, dp.lcs_tabulated, dp.lcs_rolling):
            self.assertEqual(fn(self.A, self.B), 4, fn.__name__)

    def test_edge_cases(self):
        for fn in (dp.lcs_naive, dp.lcs_memo, dp.lcs_tabulated, dp.lcs_rolling):
            self.assertEqual(fn("", "ABC"), 0)
            self.assertEqual(fn("ABC", ""), 0)

    def test_random_agreement(self):
        rng = random.Random(2)
        for _ in range(20):
            a = "".join(rng.choice("ACGT") for _ in range(rng.randrange(1, 30)))
            b = "".join(rng.choice("ACGT") for _ in range(rng.randrange(1, 30)))
            expected = dp.lcs_tabulated(a, b)
            self.assertEqual(dp.lcs_rolling(a, b), expected)
            self.assertEqual(dp.lcs_memo(a, b), expected)
            short_a, short_b = a[:6], b[:6]
            self.assertEqual(dp.lcs_naive(short_a, short_b), dp.lcs_tabulated(short_a, short_b))


if __name__ == "__main__":
    unittest.main()
