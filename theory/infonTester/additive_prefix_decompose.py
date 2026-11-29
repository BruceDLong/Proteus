"""Shared-first additive experiment. Both children start at the same parent singlet."""

from prefix_sections import check_sum, project_sections


def splits(parent):
    size = len(parent.frame)
    for k in range(1, size + 1):
        yield {"left": k, "right": 1 + size - k}


def decompose(parent, split, apply_ghosts):
    order = parent.traversal()
    cut = split["left"]
    return project_sections(parent, order[:cut], order[:1] + order[cut:], apply_ghosts)


def matches(parent, split, side, child):
    order = parent.traversal()
    cut = split["left"]
    expected = order[:cut] if side == "left" else order[:1] + order[cut:]
    return child.traversal() == expected
