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


def plan_ghosts(parent_frame, desired_frame):
    """Place each selected identity at its earliest occurrence after the previous one."""
    slots = {s: i for i, s in enumerate(parent_frame)}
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


def project_child(parent_frame, cycles, desired_frame, apply_ghosts):
    """Drop unused singlets, optionally moving the selected ones before compaction."""
    chosen = set(desired_frame)
    positions = {s: i for i, s in enumerate(parent_frame) if s in chosen}
    moves = plan_ghosts(parent_frame, desired_frame)
    if apply_ghosts:
        for move in moves:
            positions[move.singlet] = move.target
    frame = tuple(sorted(positions, key=positions.get))
    return Projection(Infon(frame, cycles), moves)
