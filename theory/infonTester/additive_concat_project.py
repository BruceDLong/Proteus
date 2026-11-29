"""Apply the original left-child projection to both disjoint traversal sections."""

from additive_concat_decompose import matches, splits
from prefix_sections import check_sum, project_from_parent


def decompose(parent, split, apply_ghosts):
    order = parent.traversal()
    cut = split["left"]
    return (project_from_parent(parent, order[:cut], apply_ghosts),
            project_from_parent(parent, order[cut:], apply_ghosts))
