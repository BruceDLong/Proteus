"""Finite infons with a frame and a value view of the same singlet objects."""

from dataclasses import dataclass


@dataclass(frozen=True, eq=False)
class Singlet:
    label: int  # For printing. Identity is the object itself.


def make_frame(size):
    if size < 1:
        raise ValueError("a frame needs at least one singlet")
    return tuple(Singlet(i) for i in range(size))


def walk_cycles(frame, successors):
    """Follow actual links, starting each new cycle at its first unused frame slot."""
    cycles = []
    visited = set()
    for start in frame:
        if start in visited:
            continue
        cycle = []
        item = start
        while item not in visited:
            visited.add(item)
            cycle.append(item)
            item = successors[item]
        if item != start:
            raise ValueError("a successor path entered a different cycle")
        cycles.append(tuple(cycle))
    return tuple(cycles)


def place_traversal(selected, slot_links):
    """Fill a walk of linked frame slots with the selected parent singlets."""
    frame = [None] * len(selected)
    cycles = []
    items = iter(selected)
    for slot_cycle in walk_cycles(range(len(frame)), slot_links):
        cycle = []
        for slot in slot_cycle:
            singlet = next(items)
            frame[slot] = singlet
            cycle.append(singlet)
        cycles.append(tuple(cycle))
    return Infon(tuple(frame), tuple(cycles))


@dataclass(frozen=True)
class Infon:
    frame: tuple[Singlet, ...]
    cycles: tuple[tuple[Singlet, ...], ...]

    @classmethod
    def from_size_value(cls, size, value, frame):
        """Only the input constructor takes a numeric value."""
        frame = tuple(frame)
        if len(frame) != size or not 0 <= value < size:
            raise ValueError("require len(frame) == size and 0 <= value < size")
        if len(set(frame)) != size or not all(isinstance(s, Singlet) for s in frame):
            raise ValueError("a frame must contain distinct singlets")
        destinations = frame[value:] + frame[:value]
        return cls(frame, walk_cycles(frame, dict(zip(frame, destinations))))

    def traversal(self):
        return tuple(s for cycle in self.cycles for s in cycle)

    def successors(self):
        """Include the return edge of each cycle, even a singleton's self-link."""
        return {s: t for cycle in self.cycles
                for s, t in zip(cycle, cycle[1:] + cycle[:1])}

    def getValue(self):
        """Read the origin's edge in frame units, or return None for an invalid view."""
        size = len(self.frame)
        identities = set(self.frame)
        if not size or len(identities) != size or not all(isinstance(s, Singlet) for s in identities):
            return None
        order = self.traversal()
        if not all(self.cycles) or len(order) != size or set(order) != identities:
            return None

        # Singleton cycles have self-links, so zero remains distinct from one.
        links = self.successors()
        step = self.frame.index(links[self.frame[0]])
        for slot, singlet in enumerate(self.frame):
            if links[singlet] is not self.frame[(slot + step) % size]:
                return None
        # In the displayed walk, each cycle starts at the first unused frame slot.
        if walk_cycles(self.frame, links) != self.cycles:
            return None
        return step

    def isValid(self):
        return self.getValue() is not None

    def stringify(self):
        value = self.getValue()
        return f"*{len(self.frame)}+{value if value is not None else 'INVALID'}"
