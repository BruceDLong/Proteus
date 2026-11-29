"""Child frames, cycle closures, and sum check for the additive prefix experiments."""

from dataclasses import dataclass

from infon_ghosts import GhostMove, Projection, project_child
from infon_model import Infon, Singlet, place_traversal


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


def backward_links(infon):
    """Keep actual value edges whose destination is earlier in this infon's frame."""
    rank = {s: i for i, s in enumerate(infon.frame)}
    return {s: t for s, t in infon.successors().items() if rank[t] < rank[s]}


def reconstruct_shared_first(left, right):
    """The shared origin appears once in the reconstructed traversal."""
    prefix, suffix = left.traversal(), right.traversal()
    if not prefix or not suffix or prefix[0] is not suffix[0] or set(prefix) & set(suffix) != {prefix[0]}:
        raise ValueError("Shared-first children must share exactly their first singlet.")
    return _rebuild_from_walk(prefix + suffix[1:], left, right)


def reconstruct_concatenated(left, right):
    """Both disjoint traversals contribute every one of their singlets."""
    prefix, suffix = left.traversal(), right.traversal()
    if not prefix or not suffix or not set(prefix).isdisjoint(suffix):
        raise ValueError("Concatenated children must have nonempty, disjoint traversals.")
    return _rebuild_from_walk(prefix + suffix, left, right)


def _rebuild_from_walk(walk, left, right):
    left_edges, right_edges = backward_links(left), backward_links(right)
    # The two local counts fix the slot rotation. Walking those slots in
    # canonical cycle order places every singlet from the joined traversal.
    links = rotated_slots(len(walk), len(left_edges) + len(right_edges))
    return place_traversal(walk, links), left_edges, right_edges


def crossing_owners(parent, right=()):
    """Assign each crossing to its source, optionally reassigning a full suffix's exit edge."""
    edges = backward_links(parent)
    # If every suffix source crosses, all noncrossing sources are on the left.
    # The left needs at least two so that accepting one more crossing fits.
    if right and all(s in edges for s in right) and len(parent.frame) - len(edges) >= 2:
        # A whole cycle cannot descend at every edge. This suffix lies in
        # one partial cycle, whose last edge returns to its start on the left.
        source = right[-1]
        target = edges[source]
        owners = tuple(target if s is source else s for s in edges)
        return owners, (source, target)
    return tuple(edges), None


@dataclass(frozen=True)
class SectionPlan:
    inherited: Infon
    planned: Infon
    moves: tuple[GhostMove, ...]
    triggered: bool
    reassigned_crossing: tuple[Singlet, Singlet] | None = None

    def result(self, apply_ghosts):
        return Projection(self.planned if apply_ghosts else self.inherited, self.moves, self.triggered,
                          self.reassigned_crossing)


def plan_section(parent, selected, closure, trigger, strategy, *, reassignment=None):
    start, turn = parent_turn(parent, selected[0])
    chosen = set(selected)
    frame = tuple(s for s in turn if s in chosen)
    inherited = inherited_child(parent, selected, frame, closure)

    # Test the inherited child before choosing any new links or frame order.
    # A wrong-sum trigger waits for the other child's plan.
    if trigger in ("never", "wrong-sum") or (trigger == "invalid" and inherited.isValid()):
        return SectionPlan(inherited, inherited, (), False)

    reassigned_edge = None
    if strategy == "parent-projection":
        links = projected_slot_links(turn, parent.successors(), len(selected))
    elif strategy in ("parent-frame-crossings", "crossing-reassignment"):
        owners, reassigned_edge = reassignment if strategy == "crossing-reassignment" else crossing_owners(parent)
        links = rotated_slots(len(selected), sum(s in chosen for s in owners))
    else:  # wrap-count
        rank = {s: i for i, s in enumerate(frame)}
        # Include the return edge from the last selected singlet to the first.
        wraps = sum(rank[b] < rank[a] for a, b in zip(selected, selected[1:] + selected[:1]))
        links = rotated_slots(len(selected), wraps)

    plan = place_traversal(selected, links)
    projection = project_child(turn, plan.cycles, plan.frame, True, start_slot=start)
    return SectionPlan(inherited, projection.infon, projection.moves_needed, True, reassigned_edge)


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


def sum_diagnosis(check, left_size, right_size):
    """Which current readings must change for any pair at these sizes to work?"""
    target = check["parent"]
    if target > (left_size - 1) + (right_size - 1):
        return "impossible"
    if check["status"] != "incorrect":
        return check["status"]  # A correct or unreadable pair supplies no retry target.

    # Keep the left reading fixed. If the right cannot supply the remainder,
    # every solution changes the LEFT. The symmetric test identifies the right.
    change_left = not 0 <= target - check["left"] < right_size
    change_right = not 0 <= target - check["right"] < left_size
    if change_left and change_right:
        return "both"
    if change_left:
        return "left"
    if change_right:
        return "right"
    return "ambiguous"
