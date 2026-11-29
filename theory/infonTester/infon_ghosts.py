"""Project a child frame with optional forward occurrences of parent singlets."""

from dataclasses import dataclass

from infon_model import Infon, Singlet


@dataclass(frozen=True)
class GhostMove:
    singlet: Singlet
    source: int
    target: int


@dataclass(frozen=True)
class Projection:
    infon: Infon
    moves_needed: tuple[GhostMove, ...]
    strategy_triggered: bool | None = None  # Section experiments also report plans with zero moves.
    reassigned_crossing: tuple[Singlet, Singlet] | None = None


def plan_ghosts(parent_frame, desired_frame, *, start_slot=0):
    """Plan forward lifts from one turn of the parent, numbered from start_slot."""
    slots = {s: i for i, s in enumerate(parent_frame, start_slot)}
    moves = []
    previous = -1
    for singlet in desired_frame:
        source = target = slots[singlet]
        while target <= previous:
            target += len(parent_frame)
        if target != source:
            moves.append(GhostMove(singlet, source, target))
        previous = target
    return tuple(moves)


def project_child(parent_frame, cycles, desired_frame, apply_ghosts, *, start_slot=0):
    """Project one turn. For a rotated parent_frame, start_slot is its original offset."""
    chosen = set(desired_frame)
    positions = {s: i for i, s in enumerate(parent_frame, start_slot) if s in chosen}
    moves = plan_ghosts(parent_frame, desired_frame, start_slot=start_slot)
    if apply_ghosts:
        for move in moves:
            positions[move.singlet] = move.target
    frame = tuple(sorted(positions, key=positions.get))
    return Projection(Infon(frame, cycles), moves)
