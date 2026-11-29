"""Cut the parent traversal and inherit first-return links on both sides."""

from additive_concat_decompose import matches as matches_section, splits
from infon_ghosts import project_child
from prefix_sections import check_sum, parent_turn


def first_return_child(parent, selected, apply_ghosts):
    chosen = set(selected)
    cycles = []
    for parent_cycle in parent.cycles:
        # Skipping the other child's singlets leaves the next return in this
        # same cycle. A lone retained singlet therefore links back to itself.
        kept = tuple(s for s in parent_cycle if s in chosen)
        if kept:
            cycles.append(kept)

    start, turn = parent_turn(parent, selected[0])
    frame = tuple(s for s in turn if s in chosen)
    # The frame already fits in this one turn, even if its links are unreadable.
    return project_child(turn, tuple(cycles), frame, apply_ghosts, start_slot=start)


def decompose(parent, split, apply_ghosts):
    order = parent.traversal()
    cut = split["left"]
    return (first_return_child(parent, order[:cut], apply_ghosts),
            first_return_child(parent, order[cut:], apply_ghosts))


def matches(parent, split, side, child):
    if not matches_section(parent, split, side, child):
        return False
    selected = child.traversal()
    chosen = set(selected)
    _, turn = parent_turn(parent, selected[0])
    if child.frame != tuple(s for s in turn if s in chosen):
        return False

    # Independently check each child edge by following actual parent links.
    parent_links = parent.successors()
    for source, target in child.successors().items():
        item = parent_links[source]
        while item not in chosen:
            item = parent_links[item]
        if item is not target:
            return False
    return True
