"""Disjoint additive decomposition by allocation of complete parent value cycles."""

from itertools import combinations

from infon_ghosts import project_child
from prefix_sections import check_sum


def splits(parent):
    # Both children must be nonempty. Swapping their roles is another test.
    indices = range(len(parent.cycles))
    for count in range(1, len(indices)):
        for left in combinations(indices, count):
            chosen = set(left)
            yield {"left": left, "right": tuple(i for i in indices if i not in chosen)}


def decompose(parent, split, apply_ghosts):
    def child(indices):
        # Keep every edge and closure inside each assigned coset. Compress only
        # the gaps in the frame, preserving singlet identity and relative order.
        cycles = tuple(parent.cycles[i] for i in indices)
        selected = {s for cycle in cycles for s in cycle}
        frame = tuple(s for s in parent.frame if s in selected)
        return project_child(parent.frame, cycles, frame, apply_ghosts)

    return child(split["left"]), child(split["right"])


def matches(parent, split, side, child):
    """Check the assignment and each inherited edge, including cycle closures."""
    parent_links = parent.successors()
    assigned = {s for i in split[side] for s in parent.cycles[i]}
    if child.frame != tuple(s for s in parent.frame if s in assigned):
        return False
    return child.successors() == {s: parent_links[s] for s in assigned}
