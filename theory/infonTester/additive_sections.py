"""Shared-first and concatenated cuts, with independently configurable ghost rules."""

from dataclasses import dataclass

from prefix_sections import (check_sum, crossing_owners, matches_first_return, project_section,
                             reconstruct_concatenated, reconstruct_shared_first)


CLOSURES = ("section", "first-return")
TRIGGERS = ("always", "invalid", "never")
STRATEGIES = ("parent-projection", "wrap-count", "parent-frame-crossings", "crossing-reassignment")


@dataclass(frozen=True)
class SectionOptions:
    closure: str = "section"
    trigger: tuple[str, str] = ("always", "invalid")  # Left, right
    strategy: tuple[str, str] = ("parent-projection", "wrap-count")

    def record(self):
        return {"closure": self.closure, "trigger": list(self.trigger), "strategy": list(self.strategy)}


def section_preset(left, right, *, right_trigger="always", closure="section"):
    return SectionOptions(closure=closure, trigger=("always", right_trigger), strategy=(left, right))


# The left always projects parent links or counts parent-frame crossings.
# With first-return closure the right must always count crossings as well.
SHARED_FIRST_PRESETS = {
    "mixed": SectionOptions(),
    "section-project-repair-crossings": section_preset("parent-projection", "parent-frame-crossings", right_trigger="invalid"),
    "section-crossings-repair-wraps": section_preset("parent-frame-crossings", "wrap-count", right_trigger="invalid"),
    "section-crossings-repair-crossings": section_preset("parent-frame-crossings", "parent-frame-crossings", right_trigger="invalid"),
    "section-project-crossings": section_preset("parent-projection", "parent-frame-crossings"),
    "section-crossings-both": section_preset("parent-frame-crossings", "parent-frame-crossings"),
    "first-return-project-crossings": section_preset("parent-projection", "parent-frame-crossings", closure="first-return"),
    "first-return-crossings-both": section_preset("parent-frame-crossings", "parent-frame-crossings", closure="first-return"),
}


CONCAT_PRESETS = {
    "crossing-reassignment": section_preset("crossing-reassignment", "crossing-reassignment"),
    "first-return-reassignment": section_preset("crossing-reassignment", "crossing-reassignment", closure="first-return"),
}


def side_choices(values, allowed, name):
    """One choice applies to both children. Two choices are ordered left, right."""
    if isinstance(values, str):
        values = (values,)
    if not isinstance(values, (tuple, list)) or len(values) not in (1, 2) or any(v not in allowed for v in values):
        raise ValueError(f"Choose one or two {name} values from {', '.join(allowed)}.")
    return (values[0], values[-1])


def section_options(default, *, closure=None, trigger=None, strategy=None):
    closure = default.closure if closure is None else closure
    if closure not in CLOSURES:
        raise ValueError("Unknown inherited closure.")
    return SectionOptions(closure,
                          default.trigger if trigger is None else side_choices(trigger, TRIGGERS, "trigger"),
                          default.strategy if strategy is None else side_choices(strategy, STRATEGIES, "strategy"))


@dataclass(frozen=True)
class SectionDecomposition:
    shared_first: bool
    options: SectionOptions
    check_sum = staticmethod(check_sum)

    def __post_init__(self):
        if self.shared_first and "crossing-reassignment" in self.options.strategy:
            raise ValueError("Crossing reassignment requires disjoint concatenated summands.")

    def splits(self, parent):
        # A shared origin contributes one slot to each child.
        total_slots = len(parent.frame) + (1 if self.shared_first else 0)
        for cut in range(1, total_slots):
            yield {"left": cut, "right": total_slots - cut}

    def sections(self, parent, split):
        order = parent.traversal()
        cut = split["left"]
        suffix = order[cut:]
        if self.shared_first:
            suffix = order[:1] + suffix
        return order[:cut], suffix

    def decompose(self, parent, split, apply_ghosts):
        left, right = self.sections(parent, split)
        options = self.options
        reassignment = None
        if "crossing-reassignment" in options.strategy:
            reassignment = crossing_owners(parent, right=right)
        return tuple(project_section(parent, selected, options.closure, trigger, strategy,
                                     apply_ghosts, reassignment=reassignment)
                     for selected, trigger, strategy in zip((left, right), options.trigger, options.strategy))

    def reconstruct(self, left, right):
        if self.shared_first:
            return reconstruct_shared_first(left, right)
        return reconstruct_concatenated(left, right)

    def matches(self, parent, split, side, child, *, strategy_applied=False):
        left, right = self.sections(parent, split)
        if child.traversal() != (left if side == "left" else right):
            return False
        if self.options.closure == "first-return" and not strategy_applied:
            return matches_first_return(parent, child)
        return True
