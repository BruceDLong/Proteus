"""Child frames, cycle closures, and sum check for the additive prefix experiments."""

from infon_ghosts import Projection, project_child
from infon_model import Infon, place_traversal


def rotated_slots(size, advance):
    slots = tuple(range(size))
    return dict(zip(slots, slots[advance:] + slots[:advance]))


def inherited_child(parent, selected, parent_frame):
    chosen = set(selected)
    frame = tuple(s for s in parent_frame if s in chosen)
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


def repair_if_invalid(parent, selected, apply_ghosts):
    """Keep a valid inherited child. Plan forward moves only for an invalid one."""
    # One inherited turn starts at this child's first selected singlet.
    start = parent.frame.index(selected[0])
    frame = parent.frame[start:] + parent.frame[:start]
    inherited = inherited_child(parent, selected, frame)
    if inherited.isValid():
        return Projection(inherited, ())

    # Count wraps on the selected walk in inherited frame order, including
    # its closing edge. This rule uses only this child's selected singlets.
    rank = {s: i for i, s in enumerate(inherited.frame)}
    wraps = sum(rank[b] < rank[a] for a, b in zip(selected, selected[1:] + selected[:1]))
    plan = place_traversal(selected, rotated_slots(len(selected), wraps))
    cycles = plan.cycles if apply_ghosts else inherited.cycles
    return project_child(frame, cycles, plan.frame, apply_ghosts, start_slot=start)


def project_sections(parent, prefix, suffix, apply_ghosts):
    # The earlier experiment projects the prefix even when its inherited
    # reading is valid. This can change its closures without moving a singlet.
    left = inherited_child(parent, prefix, parent.frame)
    left_plan = place_traversal(prefix, prefix_slot_links(parent, len(prefix)))
    cycles = left_plan.cycles if apply_ghosts else left.cycles
    return (project_child(parent.frame, cycles, left_plan.frame, apply_ghosts),
            repair_if_invalid(parent, suffix, apply_ghosts))


def check_sum(parent, left, right):
    """Read the completed structures before testing the additive hypothesis."""
    a, b = left.getValue(), right.getValue()
    target = parent.getValue()
    status = "invalid"
    if a is not None and b is not None:
        status = "correct" if a + b == target else "incorrect"
    return {"left": a, "right": b, "parent": target, "status": status}
