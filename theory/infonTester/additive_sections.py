"""Shared-first and concatenated cuts, with independently configurable ghost rules."""

from dataclasses import dataclass

from prefix_sections import check_sum, matches_first_return, project_section


CLOSURES = ("section", "first-return")
TRIGGERS = ("always", "invalid", "never")
STRATEGIES = ("parent-projection", "wrap-count")


@dataclass(frozen=True)
class SectionOptions:
    closure: str = "section"
    trigger: tuple[str, str] = ("always", "invalid")  # Left, right
    strategy: tuple[str, str] = ("parent-projection", "wrap-count")

    def record(self):
        return {"closure": self.closure, "trigger": list(self.trigger), "strategy": list(self.strategy)}


PRESETS = {
    "mixed": SectionOptions(),
    "repair-invalid": SectionOptions(trigger=("invalid", "invalid"), strategy=("wrap-count", "wrap-count")),
    "project-both": SectionOptions(trigger=("always", "always"), strategy=("parent-projection", "parent-projection")),
    "first-return": SectionOptions(closure="first-return", trigger=("never", "never")),
}


def side_choices(values, allowed, name):
    """One choice applies to both children. Two choices are ordered left, right."""
    if isinstance(values, str):
        values = (values,)
    if not isinstance(values, (tuple, list)) or len(values) not in (1, 2) or any(v not in allowed for v in values):
        raise ValueError(f"Choose one or two {name} values from {', '.join(allowed)}.")
    return (values[0], values[-1])


def section_options(preset, *, closure=None, trigger=None, strategy=None):
    if preset not in PRESETS:
        raise ValueError("Unknown section preset.")
    default = PRESETS[preset]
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
        return (project_section(parent, left, options.closure, options.trigger[0], options.strategy[0], apply_ghosts),
                project_section(parent, right, options.closure, options.trigger[1], options.strategy[1], apply_ghosts))

    def matches(self, parent, split, side, child, *, strategy_applied=False):
        left, right = self.sections(parent, split)
        if child.traversal() != (left if side == "left" else right):
            return False
        if self.options.closure == "first-return" and not strategy_applied:
            return matches_first_return(parent, child)
        return True
