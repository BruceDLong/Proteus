"""Phase-zero product sections, with the divisor on the left as in infonExper.dog."""

from infon_ghosts import project_child
from infon_model import place_traversal


def splits(parent):
    size = len(parent.frame)
    for left in range(1, size + 1):
        if size % left == 0:
            yield {"left": left, "right": size // left}


def section(parent, selected, slot_links, apply_ghosts):
    placed = place_traversal(selected, slot_links)
    return project_child(parent.frame, placed.cycles, placed.frame, apply_ghosts)


def decompose(parent, split, apply_ghosts):
    left, right = split["left"], split["right"]
    # Lay the FRAME out as left rows of right slots. Follow one actual value
    # edge from each row origin and each column origin. Its landing row or
    # column supplies a link in that axis, including self-links for zero.
    rows = [parent.frame[i:i + right] for i in range(0, len(parent.frame), right)]
    coordinates = {s: (r, c) for r, row in enumerate(rows) for c, s in enumerate(row)}
    links = parent.successors()
    row_links = {r: coordinates[links[row[0]]][0] for r, row in enumerate(rows)}
    col_links = {c: coordinates[links[s]][1] for c, s in enumerate(rows[0])}

    # Select from the VALUE walk. The divisor takes its first block, the
    # quotient the first singlet of every block, just as in the CodeDog trial.
    order = parent.traversal()
    return (section(parent, order[:left], row_links, apply_ghosts),
            section(parent, order[::left], col_links, apply_ghosts))


def matches(parent, split, side, child):
    """Check selected identities and the reading against the parent origin's edge."""
    left, right = split["left"], split["right"]
    order = parent.traversal()
    landing = parent.successors()[parent.frame[0]]
    reading = child.getValue()
    if side == "left":
        # The left reading names the row containing the landing singlet.
        row_start = reading * right
        return (child.traversal() == order[:left]
                and landing in parent.frame[row_start:row_start + right])
    # The right reading names its column.
    return child.traversal() == order[::left] and landing in parent.frame[reading::right]


def check_result(parent, left, right):
    """Rejoin the two completed children. The right frame supplies the radix."""
    a, b = left.getValue(), right.getValue()
    target = parent.getValue()
    radix = len(right.frame)
    size = len(left.frame) * radix
    value = None
    status = "invalid"
    if a is not None and b is not None and target is not None:
        value = a * radix + b
        status = "correct" if size == len(parent.frame) and value == target else "incorrect"
    return {"left": a, "right": b, "radix": radix, "size": size,
            "value": value, "parent": target, "status": status}
