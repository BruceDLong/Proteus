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


def projected_slot_links(frame, successors, child_size):
    """Read one actual parent edge at each child slot, on a shared fine grid."""
    parent_size = len(frame)
    rank = {s: i for i, s in enumerate(frame)}
    links = {}
    # Split one turn into parent_size * child_size ticks. A parent slot
    # spans child_size ticks, and a child slot spans parent_size ticks.
    for slot in range(child_size):
        source, offset = divmod(slot * parent_size, child_size)
        destination = successors[frame[source]]
        landing_tick = rank[destination] * child_size + offset
        links[slot] = landing_tick // parent_size
    return links


def parent_turn(parent, origin):
    """Read one turn of the parent frame, starting at this child's origin."""
    start = parent.frame.index(origin)
    return start, parent.frame[start:] + parent.frame[:start]


def inherited_section(parent, selected):
    start, frame = parent_turn(parent, selected[0])
    return start, frame, inherited_child(parent, selected, frame)


def repair_if_invalid(parent, selected, apply_ghosts):
    """Keep a valid inherited child. Plan forward moves only for an invalid one."""
    start, frame, inherited = inherited_section(parent, selected)
    if inherited.isValid():
        return Projection(inherited, ())

    # Count wraps on the selected walk in inherited frame order, including
    # its closing edge. This rule uses only this child's selected singlets.
    rank = {s: i for i, s in enumerate(inherited.frame)}
    wraps = sum(rank[b] < rank[a] for a, b in zip(selected, selected[1:] + selected[:1]))
    plan = place_traversal(selected, rotated_slots(len(selected), wraps))
    cycles = plan.cycles if apply_ghosts else inherited.cycles
    return project_child(frame, cycles, plan.frame, apply_ghosts, start_slot=start)


def project_from_parent(parent, selected, apply_ghosts):
    """Original left-child rule. Project even when the inherited reading is valid."""
    start, frame, inherited = inherited_section(parent, selected)
    links = projected_slot_links(frame, parent.successors(), len(selected))
    plan = place_traversal(selected, links)
    cycles = plan.cycles if apply_ghosts else inherited.cycles
    return project_child(frame, cycles, plan.frame, apply_ghosts, start_slot=start)


def project_sections(parent, prefix, suffix, apply_ghosts):
    return (project_from_parent(parent, prefix, apply_ghosts),
            repair_if_invalid(parent, suffix, apply_ghosts))


def check_sum(parent, left, right):
    """Read the completed structures before testing the additive hypothesis."""
    a, b = left.getValue(), right.getValue()
    target = parent.getValue()
    status = "invalid"
    if a is not None and b is not None:
        status = "correct" if a + b == target else "incorrect"
    return {"left": a, "right": b, "parent": target, "status": status}
