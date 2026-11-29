"""Child frames, cycle closures, and sum check for the additive prefix experiments."""

from infon_ghosts import Projection, project_child
from infon_model import Infon, place_traversal


def rotated_slots(size, advance):
    slots = tuple(range(size))
    return dict(zip(slots, slots[advance:] + slots[:advance]))


def inherited_child(parent, selected, frame, closure):
    if closure == "first-return":
        # In each parent cycle, skipping unselected singlets gives the next return.
        chosen = set(selected)
        cycles = []
        for cycle in parent.cycles:
            kept = tuple(s for s in cycle if s in chosen)
            if kept:
                cycles.append(kept)
        return Infon(frame, tuple(cycles))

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


def project_section(parent, selected, closure, trigger, strategy, apply_ghosts):
    start, turn = parent_turn(parent, selected[0])
    chosen = set(selected)
    frame = tuple(s for s in turn if s in chosen)
    inherited = inherited_child(parent, selected, frame, closure)

    # Test the inherited child before choosing any new links or frame order.
    if trigger == "never" or (trigger == "invalid" and inherited.isValid()):
        return Projection(inherited, (), strategy_triggered=False)

    if strategy == "parent-projection":
        links = projected_slot_links(turn, parent.successors(), len(selected))
    else:  # wrap-count
        rank = {s: i for i, s in enumerate(frame)}
        # Include the return edge from the last selected singlet to the first.
        wraps = sum(rank[b] < rank[a] for a, b in zip(selected, selected[1:] + selected[:1]))
        links = rotated_slots(len(selected), wraps)

    plan = place_traversal(selected, links)
    cycles = plan.cycles if apply_ghosts else inherited.cycles
    projection = project_child(turn, cycles, plan.frame, apply_ghosts, start_slot=start)
    return Projection(projection.infon, projection.moves_needed, strategy_triggered=True)


def matches_first_return(parent, child):
    chosen = set(child.traversal())
    _, turn = parent_turn(parent, child.traversal()[0])
    if child.frame != tuple(s for s in turn if s in chosen):
        return False
    # Independently check each retained edge by walking the actual parent links.
    parent_links = parent.successors()
    for source, target in child.successors().items():
        item = parent_links[source]
        while item not in chosen:
            item = parent_links[item]
        if item is not target:
            return False
    return True


def check_sum(parent, left, right):
    """Read the completed structures before testing the additive hypothesis."""
    a, b = left.getValue(), right.getValue()
    target = parent.getValue()
    status = "invalid"
    if a is not None and b is not None:
        status = "correct" if a + b == target else "incorrect"
    return {"left": a, "right": b, "parent": target, "status": status}
