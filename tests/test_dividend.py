"""Tests for Merkle tree utility and dividend module."""

from __future__ import annotations

from app.utils.merkle_tree import build_tree, get_proof, hash_leaf, hash_pair, verify_proof


def test_hash_leaf():
    h = hash_leaf("1:10.5")
    assert len(h) == 64  # SHA-256 hex
    assert h == hash_leaf("1:10.5")  # Deterministic


def test_hash_pair_deterministic():
    a = hash_leaf("a")
    b = hash_leaf("b")
    assert hash_pair(a, b) == hash_pair(b, a)  # Order-independent


def test_build_tree_single_leaf():
    leaf = hash_leaf("1:100")
    tree, root = build_tree([leaf])
    assert len(tree) == 1
    assert root == leaf


def test_build_tree_multi_leaf():
    leaves = [hash_leaf(f"{i}:{i*10}") for i in range(1, 5)]
    tree, root = build_tree(leaves)
    assert len(tree) == 3  # 4→2→1 levels
    assert len(root) == 64
    assert root == tree[-1][0]


def test_verify_proof_valid():
    entries = [
        {"user_id": 1, "amount": "10.0"},
        {"user_id": 2, "amount": "20.0"},
        {"user_id": 3, "amount": "30.0"},
    ]
    leaves = [hash_leaf(f"{e['user_id']}:{e['amount']}") for e in entries]
    tree, root = build_tree(leaves)

    for i, entry in enumerate(entries):
        leaf = leaves[i]
        proof = get_proof(tree, i)
        assert verify_proof(leaf, proof, root)


def test_verify_proof_invalid():
    entries = [hash_leaf(f"{i}:{i*10}") for i in range(1, 5)]
    tree, root = build_tree(entries)
    fake_leaf = hash_leaf("999:999")
    proof = get_proof(tree, 0)
    assert not verify_proof(fake_leaf, proof, root)
