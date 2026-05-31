"""Merkle Tree utility — build, proof, verification for dividend distribution."""

from __future__ import annotations

import hashlib
from typing import Any, Dict, List, Optional, Tuple


def hash_leaf(data: str) -> str:
    """Hash a leaf value using SHA-256.

    Args:
        data: The leaf data string (e.g. "user_id:amount").

    Returns:
        Hex-encoded SHA-256 hash.
    """
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def hash_pair(left: str, right: str) -> str:
    """Hash a pair of child nodes (sorted for determinism).

    Args:
        left: Left child hash.
        right: Right child hash.

    Returns:
        Hex-encoded hash of left||right.
    """
    if left <= right:
        combined = left + right
    else:
        combined = right + left
    return hashlib.sha256(combined.encode("utf-8")).hexdigest()


def build_tree(leaves: List[str]) -> Tuple[List[List[str]], str]:
    """Build a Merkle Tree from a list of leaf hashes.

    Args:
        leaves: List of hex-encoded leaf hashes (must be > 0).

    Returns:
        Tuple of (tree_levels, merkle_root).
        tree_levels[0] = leaves, tree_levels[-1] = [root].
    """
    if not leaves:
        return [], ""

    if len(leaves) == 1:
        return [leaves], leaves[0]

    tree = [leaves]
    current_level = leaves

    while len(current_level) > 1:
        next_level = []
        for i in range(0, len(current_level), 2):
            left = current_level[i]
            if i + 1 < len(current_level):
                right = current_level[i + 1]
                next_level.append(hash_pair(left, right))
            else:
                # Odd number — duplicate the last element
                next_level.append(hash_pair(left, left))
        tree.append(next_level)
        current_level = next_level

    return tree, tree[-1][0]


def get_proof(tree: List[List[str]], leaf_index: int) -> List[Dict[str, Any]]:
    """Get the Merkle proof for a leaf at the given index.

    Args:
        tree: The full tree levels from build_tree().
        leaf_index: Zero-based index of the leaf.

    Returns:
        List of proof items: [{"position": "left"|"right", "hash": "..."}, ...]
    """
    if not tree or leaf_index < 0 or leaf_index >= len(tree[0]):
        return []

    proof = []
    idx = leaf_index

    for level in tree[:-1]:  # Exclude root level
        sibling_idx = idx ^ 1  # XOR to get sibling index

        if sibling_idx < len(level):
            sibling = level[sibling_idx]
            if idx % 2 == 0:
                proof.append({"position": "right", "hash": sibling})
            else:
                proof.append({"position": "left", "hash": sibling})

        idx //= 2

    return proof


def verify_proof(
    leaf_hash: str, proof: List[Dict[str, Any]], merkle_root: str
) -> bool:
    """Verify a Merkle proof against a known root.

    Args:
        leaf_hash: The hash of the leaf to verify.
        proof: The proof path from get_proof().
        merkle_root: The known Merkle root hash.

    Returns:
        True if the proof is valid.
    """
    current = leaf_hash

    for item in proof:
        sibling = item["hash"]
        if item["position"] == "left":
            current = hash_pair(sibling, current)
        else:
            current = hash_pair(current, sibling)

    return current == merkle_root
