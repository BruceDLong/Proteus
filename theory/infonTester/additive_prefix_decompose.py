"""Shared-first additive experiment. Both children start at the same parent singlet."""

from infon_ghosts import project_child
from infon_model import Infon, place_traversal


def splits(parent):
    size = len(parent.frame)
    for k in range(1, size + 1):
        yield {"left": k, "right": 1 + size - k}


def rotated_slots(size, advance):
    slots = tuple(range(size))
    return dict(zip(slots, slots[advance:] + slots[:advance]))


def inherited_child(parent, selected):
    chosen = set(selected)
    frame = tuple(s for s in parent.frame if s in chosen)
    # A singleton or a zero parent supplies explicit self-links. Otherwise
    # the second selected singlet is the only possible first successor.
    # It determines the candidate cycle lengths. Keep the inherited frame
    # so getValue() can reject later links that disagree with it.
    first_target = selected[0] if len(selected) == 1 or len(parent.cycles[0]) == 1 else selected[1]
    links = rotated_slots(len(selected), frame.index(first_target))
    return Infon(frame, place_traversal(selected, links).cycles)


def prefix_slot_links(parent, child_size):
    """Read one actual parent edge at each prefix slot, on a shared fine grid."""
    parent_size = len(parent.frame)
    rank = {s: i for i, s in enumerate(parent.frame)}
    successors = parent.successors()
    links = {}
    # Split one turn into parent_size * child_size ticks. A parent slot
    # spans child_size ticks, and a child slot spans parent_size ticks.
    for slot in range(child_size):
        source, offset = divmod(slot * parent_size, child_size)
        destination = successors[parent.frame[source]]
        landing_tick = rank[destination] * child_size + offset
        links[slot] = landing_tick // parent_size
    return links


def decompose(parent, split, apply_ghosts):
    order = parent.traversal()
    cut = split["left"]
    prefix, suffix = order[:cut], order[:1] + order[cut:]
    left = inherited_child(parent, prefix)
    right = inherited_child(parent, suffix)

    # The earlier experiment projects the prefix even when its inherited
    # reading is valid. This can change its closures without moving a singlet.
    left_plan = place_traversal(prefix, prefix_slot_links(parent, cut))
    right_plan = right
    if not right.isValid():
        # Count frame wraps on the selected walk, including its closing edge.
        rank = {s: i for i, s in enumerate(right.frame)}
        wraps = sum(rank[b] < rank[a] for a, b in zip(suffix, suffix[1:] + suffix[:1]))
        right_plan = place_traversal(suffix, rotated_slots(len(suffix), wraps))

    def project(raw, plan):
        cycles = plan.cycles if apply_ghosts else raw.cycles
        return project_child(parent.frame, cycles, plan.frame, apply_ghosts)

    return project(left, left_plan), project(right, right_plan)


def matches(parent, split, side, child):
    order = parent.traversal()
    cut = split["left"]
    expected = order[:cut] if side == "left" else order[:1] + order[cut:]
    return child.traversal() == expected


def check_sum(parent, left, right):
    """Read the completed structures before testing the additive hypothesis."""
    a, b = left.getValue(), right.getValue()
    target = parent.getValue()
    status = "invalid"
    if a is not None and b is not None:
        status = "correct" if a + b == target else "incorrect"
    return {"left": a, "right": b, "parent": target, "status": status}
