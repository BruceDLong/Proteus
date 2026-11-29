"""Concatenated summands using the inherited-frame validity test on both sides."""

from additive_concat_decompose import matches, splits
from prefix_sections import check_sum, repair_if_invalid


def decompose(parent, split, apply_ghosts):
    order = parent.traversal()
    cut = split["left"]
    return (repair_if_invalid(parent, order[:cut], apply_ghosts),
            repair_if_invalid(parent, order[cut:], apply_ghosts))
