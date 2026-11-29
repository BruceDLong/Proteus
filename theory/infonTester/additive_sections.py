"""Shared-first and concatenated cuts, with independently configurable ghost rules."""

from dataclasses import dataclass, replace

from prefix_sections import (check_sum, crossing_owners, matches_first_return, plan_section,
                             reconstruct_concatenated, reconstruct_shared_first, sum_diagnosis)


CLOSURES = ("section", "first-return")
TRIGGERS = ("always", "invalid", "never", "wrong-sum")
STRATEGIES = ("parent-projection", "wrap-count", "parent-frame-crossings", "crossing-reassignment")


@dataclass(frozen=True)
class SectionOptions:
    closure: str = "section"
    trigger: tuple[str, str] = ("always", "invalid")  # Left, right
    strategy: tuple[str, str] = ("parent-projection", "wrap-count")
    on_wrong_sum: str | None = None  # Optional follow-up to the regular child rules.

    def record(self):
        options = {"closure": self.closure, "trigger": list(self.trigger), "strategy": list(self.strategy)}
        if self.on_wrong_sum:
            options["on_wrong_sum"] = self.on_wrong_sum
        return options


def shared_first_preset(left, right, *, right_trigger="always", closure="section"):
    return SectionOptions(closure=closure, trigger=("always", right_trigger), strategy=(left, right))


# The left always projects parent links or counts parent-frame crossings.
# With first-return closure the right must always count crossings as well.
SHARED_FIRST_PRESETS = {
    "mixed": SectionOptions(),
    "section-project-repair-crossings": shared_first_preset("parent-projection", "parent-frame-crossings", right_trigger="invalid"),
    "section-crossings-repair-wraps": shared_first_preset("parent-frame-crossings", "wrap-count", right_trigger="invalid"),
    "section-crossings-repair-crossings": shared_first_preset("parent-frame-crossings", "parent-frame-crossings", right_trigger="invalid"),
    "section-project-crossings": shared_first_preset("parent-projection", "parent-frame-crossings"),
    "section-crossings-both": shared_first_preset("parent-frame-crossings", "parent-frame-crossings"),
    "first-return-project-crossings": shared_first_preset("parent-projection", "parent-frame-crossings", closure="first-return"),
    "first-return-crossings-both": shared_first_preset("parent-frame-crossings", "parent-frame-crossings", closure="first-return"),
}

def concatenated_presets():
    presets = {}
    for closure in CLOSURES:
        both = SectionOptions(closure, ("always", "always"), ("crossing-reassignment", "crossing-reassignment"))
        name = "crossing-reassignment" if closure == "section" else "first-return-reassignment"
        presets[name] = both
        # With reassignment on the right, either of these left rules can
        # recover every representable sum by retrying the required child.
        for left in ("parent-projection", "parent-frame-crossings"):
            presets[f"{closure}-{left}-retry-reassignment"] = replace(
                both, strategy=(left, "crossing-reassignment"), on_wrong_sum="crossing-reassignment")
        # Both children already reassign crossings. These retry settings
        # qualify too, although none fires in the size 1–24 sweep.
        for retry in STRATEGIES:
            presets[f"{name}-retry-{retry}"] = replace(both, on_wrong_sum=retry)
    return presets


CONCAT_PRESETS = concatenated_presets()


def side_choices(values, allowed, name):
    """One choice applies to both children. Two choices are ordered left, right."""
    if isinstance(values, str):
        values = (values,)
    if not isinstance(values, (tuple, list)) or len(values) not in (1, 2) or any(v not in allowed for v in values):
        raise ValueError(f"Choose one or two {name} values from {', '.join(allowed)}.")
    return (values[0], values[-1])


def section_options(default, *, closure=None, trigger=None, strategy=None, on_wrong_sum=None):
    closure = default.closure if closure is None else closure
    if closure not in CLOSURES:
        raise ValueError("Unknown inherited closure.")
    if on_wrong_sum is not None and on_wrong_sum not in STRATEGIES:
        raise ValueError("Unknown strategy for a required sum change.")
    return SectionOptions(closure,
                          default.trigger if trigger is None else side_choices(trigger, TRIGGERS, "trigger"),
                          default.strategy if strategy is None else side_choices(strategy, STRATEGIES, "strategy"),
                          default.on_wrong_sum if on_wrong_sum is None else on_wrong_sum)


@dataclass(frozen=True)
class SectionDecomposition:
    shared_first: bool
    options: SectionOptions
    check_sum = staticmethod(check_sum)

    def __post_init__(self):
        if self.shared_first and "crossing-reassignment" in (*self.options.strategy, self.options.on_wrong_sum):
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
        children, _ = self.decompose_with_trace(parent, split, apply_ghosts)
        return children

    def reconstruct(self, left, right):
        if self.shared_first:
            return reconstruct_shared_first(left, right)
        return reconstruct_concatenated(left, right)

    def decompose_with_trace(self, parent, split, apply_ghosts):
        sections = self.sections(parent, split)
        options = self.options
        reassignment = None
        if "crossing-reassignment" in (*options.strategy, options.on_wrong_sum):
            reassignment = crossing_owners(parent, right=sections[1])
        plans = [plan_section(parent, selected, options.closure, trigger, strategy, reassignment=reassignment)
                 for selected, trigger, strategy in zip(sections, options.trigger, options.strategy)]
        trace = None
        if options.on_wrong_sum or "wrong-sum" in options.trigger:
            # Diagnose one snapshot before replacing either plan. Each strategy
            # still receives only its own singlets and the original parent.
            before = check_sum(parent, plans[0].planned, plans[1].planned)
            diagnosis = sum_diagnosis(before, len(sections[0]), len(sections[1]))
            retried = []
            for i, side in enumerate(("left", "right")):
                strategy = options.strategy[i] if options.trigger[i] == "wrong-sum" else options.on_wrong_sum
                if strategy and diagnosis in (side, "both"):
                    plans[i] = plan_section(parent, sections[i], options.closure, "always", strategy,
                                            reassignment=reassignment)
                    retried.append(side)
            trace = {"before": before, "diagnosis": diagnosis, "retried": retried}
        return tuple(plan.result(apply_ghosts) for plan in plans), trace

    def matches(self, parent, split, side, child, *, strategy_applied=False):
        left, right = self.sections(parent, split)
        if child.traversal() != (left if side == "left" else right):
            return False
        if self.options.closure == "first-return" and not strategy_applied:
            return matches_first_return(parent, child)
        return True
