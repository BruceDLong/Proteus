"""Cut the parent value traversal into two consecutive, nonempty summands."""

from prefix_sections import check_sum, project_sections


def splits(parent):
    size = len(parent.frame)
    for cut in range(1, size):
        yield {"left": cut, "right": size - cut}


def decompose(parent, split, apply_ghosts):
    order = parent.traversal()
    cut = split["left"]
    return project_sections(parent, order[:cut], order[cut:], apply_ghosts)


def matches(parent, split, side, child):
    order = parent.traversal()
    cut = split["left"]
    expected = order[:cut] if side == "left" else order[cut:]
    return child.traversal() == expected
