#!/usr/bin/env python3
"""Verify the shared-repetition/residual view against the published infon model.

Usage:
    python3 shared-addition-residual-verification.py /path/to/infonTester \
        --max-size 64 --output shared-addition-residual-results.json

The positional directory must contain the four published Python modules listed
in SOURCE_FILES. The script neither downloads them nor edits them. It writes no
bytecode and creates a report only when --output is supplied.

Extraction uses parent successor links, frame row/column projections, traversal
placement, and the existing ghost projection/reconstruction functions. It does
not call getValue(), divmod(), or calculate a scalar quotient/remainder. Scalar
arithmetic is used afterwards by the independent finite checks.

This is finite verification within the supplied constant-step rotation model.
It is not a proof for all sizes, a derivation of that model from bare identity,
or verification of the Proteus engine. The accompanying explanatory note gives
the separate conditional argument for the construction.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import importlib
import json
from pathlib import Path
import sys
from typing import Any


SOURCE_FILES = (
    "infon_model.py",
    "prefix_sections.py",
    "multiplicative_decompose.py",
    "infon_ghosts.py",
)

CHECK_DESCRIPTIONS = {
    "exact_parent_reconstruction": "The original frame and ordered cycles are recovered exactly.",
    "equal_repeated_readings": "Every repeated child has size s and reading w // n.",
    "residual_reading": "The residual has size n and reading w % n.",
    "shared_origin_and_union": "Every child pair shares exactly the origin; their union is the parent support.",
    "native_quotient_match": "The first repeated child equals the native left product factor in frame and cycles.",
    "residual_isomorphism": "Traversal-position correspondence sends residual frame/cycles to the native right factor.",
    "zero_residual_regrouping": "Disjoint size-s traversal blocks reproduce the shared construction with zero residual.",
    "zero_residual_reading": "The regrouped concatenation reads n * (w // n).",
}


class VerificationFailure(RuntimeError):
    """A finite check failed; report its case without continuing the sweep."""


@dataclass(frozen=True)
class Model:
    Infon: Any
    make_frame: Any
    place_traversal: Any
    project_child: Any
    shared_join: Any
    concat_join: Any
    product_decompose: Any


@dataclass(frozen=True)
class Recovery:
    repeated: tuple[Any, ...]
    residual: Any
    children: tuple[Any, ...]
    row_links: dict[int, int]
    column_links: dict[int, int]


def require(condition: bool, message: str) -> None:
    # Do not use assert: checks must remain active under python -O.
    if not condition:
        raise VerificationFailure(message)


def same(left: Any, right: Any) -> bool:
    return left.frame == right.frame and left.cycles == right.cycles


@contextmanager
def forbid_value_reads(model: Model):
    """Guard construction only; always restore the model's original reader."""
    original = model.Infon.getValue

    def blocked_value_read(_self):
        raise VerificationFailure("Construction attempted to call Infon.getValue().")

    model.Infon.getValue = blocked_value_read
    try:
        yield
    finally:
        model.Infon.getValue = original


def recover(
    parent: Any,
    s: int,
    n: int,
    model: Model,
    residual_position: int | None = None,
) -> Recovery:
    """Extract n equal size-s shared views and one size-n residual view.

    The default ordered expression puts the residual last. Selecting another
    residual position changes that expression and therefore its singlet cuts.
    Parent validity is a precondition: axis validity alone is insufficient.
    """
    if s < 1 or n < 1 or len(parent.frame) != s * n:
        raise ValueError("Require positive s and n with parent size == s * n.")
    if residual_position is None:
        residual_position = n
    if not 0 <= residual_position <= n:
        raise ValueError("The residual position must be between 0 and n inclusive.")

    rows = tuple(
        parent.frame[start:start + n]
        for start in range(0, len(parent.frame), n)
    )
    coordinates = {
        item: (row_index, column_index)
        for row_index, row in enumerate(rows)
        for column_index, item in enumerate(row)
    }
    successors = parent.successors()
    row_links = {
        row_index: coordinates[successors[row[0]]][0]
        for row_index, row in enumerate(rows)
    }
    column_links = {
        column_index: coordinates[successors[item]][1]
        for column_index, item in enumerate(rows[0])
    }

    traversal = parent.traversal()
    origin = traversal[:1]
    cursor = 1
    children = []
    repeated = []
    residual = None
    for position in range(n + 1):
        is_residual = position == residual_position
        child_size = n if is_residual else s
        selected = origin + traversal[cursor:cursor + child_size - 1]
        cursor += child_size - 1
        slot_links = column_links if is_residual else row_links
        plan = model.place_traversal(selected, slot_links)
        projection = model.project_child(
            parent.frame, plan.cycles, plan.frame, True
        )
        require(same(projection.infon, plan), "Ghost projection changed the planned child view.")
        child = projection.infon
        children.append(child)
        if is_residual:
            residual = child
        else:
            repeated.append(child)

    require(cursor == len(traversal), "Traversal cuts did not consume the parent exactly.")
    require(residual is not None, "No residual was selected.")
    return Recovery(
        tuple(repeated), residual, tuple(children), row_links, column_links
    )


def fold(children: tuple[Any, ...] | list[Any], join: Any) -> Any:
    if not children:
        raise ValueError("A join requires at least one child.")
    result = children[0]
    for child in children[1:]:
        result = join(result, child)[0]
    return result


def describe(infon: Any) -> dict[str, Any]:
    """For reporting after the construction guard has been restored."""
    value = infon.getValue()
    return {
        "infon": f"*{len(infon.frame)}+{value}",
        "size": len(infon.frame),
        "value": value,
        "frame": [item.label for item in infon.frame],
        "cycles": [[item.label for item in cycle] for cycle in infon.cycles],
        "traversal": [item.label for item in infon.traversal()],
    }


def check_case(parent: Any, s: int, n: int, w: int, model: Model):
    """Reproduce the original probe's checks for one parent/factorization."""
    # Only extraction and reconstruction execute under the value-read guard.
    with forbid_value_reads(model):
        result = recover(parent, s, n, model)
        rebuilt = fold(result.children, model.shared_join)

        traversal = parent.traversal()
        disjoint = [
            model.place_traversal(
                traversal[index * s:(index + 1) * s], result.row_links
            )
            for index in range(n)
        ]
        concatenated = fold(disjoint, model.concat_join)
        zero_links = {index: index for index in range(n)}
        zero_residual = model.place_traversal(
            result.residual.traversal(), zero_links
        )
        completed_zero = fold(
            list(result.repeated) + [zero_residual], model.shared_join
        )

    require(same(parent, rebuilt), "Exact parent reconstruction failed.")
    require(
        all(len(child.frame) == s and child.getValue() == w // n
            for child in result.repeated),
        "Repeated child sizes/readings differ from the independently expected quotient.",
    )
    require(
        len(result.residual.frame) == n and result.residual.getValue() == w % n,
        "Residual size/reading differs from the independently expected remainder.",
    )

    origin = {parent.frame[0]}
    supports = [set(child.frame) for child in result.children]
    for index, support in enumerate(supports):
        for other in supports[index + 1:]:
            require(support & other == origin, "Children do not share exactly the origin.")
    require(set().union(*supports) == set(parent.frame), "Children do not cover the parent support.")

    quotient, native_residual = model.product_decompose(
        parent, {"left": s, "right": n}, True
    )
    require(
        same(result.repeated[0], quotient.infon),
        "The first repeated view differs from the native product quotient.",
    )
    correspondence = dict(zip(
        result.residual.traversal(), native_residual.infon.traversal()
    ))
    require(
        tuple(correspondence[item] for item in result.residual.frame)
        == native_residual.infon.frame,
        "Residual correspondence does not preserve the native factor frame.",
    )
    require(
        tuple(tuple(correspondence[item] for item in cycle)
              for cycle in result.residual.cycles)
        == native_residual.infon.cycles,
        "Residual correspondence does not preserve the native factor cycles.",
    )
    require(
        same(concatenated, completed_zero),
        "Zero-residual shared completion differs from disjoint regrouping.",
    )
    require(
        concatenated.getValue() == n * (w // n),
        "The zero-residual concatenation has an unexpected reading.",
    )
    return result, quotient.infon, native_residual.infon, concatenated


def ordering_examples(model: Model) -> list[dict[str, Any]]:
    parent = model.Infon.from_size_value(12, 10, model.make_frame(12))
    examples = []
    for position in range(4):
        with forbid_value_reads(model):
            result = recover(parent, 4, 3, model, residual_position=position)
            rebuilt = fold(result.children, model.shared_join)
        require(same(parent, rebuilt), "Changing residual position did not reconstruct the parent.")
        examples.append({
            "residual_position_zero_based": position,
            "ordered_child_readings": [child.getValue() for child in result.children],
            "ordered_child_sizes": [len(child.frame) for child in result.children],
            "residual": describe(result.residual),
            "parent_reconstructed_exactly": True,
        })
    return examples


def run_verification(model: Model, max_size: int) -> dict[str, Any]:
    cases = 0
    examples = []
    for size in range(1, max_size + 1):
        for n in range(1, size + 1):
            if size % n:
                continue
            s = size // n
            for w in range(size):
                parent = model.Infon.from_size_value(size, w, model.make_frame(size))
                try:
                    result, quotient, native_residual, concatenated = check_case(
                        parent, s, n, w, model
                    )
                except Exception as exc:
                    raise VerificationFailure(
                        f"N={size}, w={w}, s={s}, n={n}: {exc}"
                    ) from exc
                cases += 1
                if size == 12 and n == 3 and w in (9, 10, 11):
                    examples.append({
                        "parent": describe(parent),
                        "repeated_size_s": s,
                        "repeat_count_n": n,
                        "row_links": result.row_links,
                        "column_links": result.column_links,
                        "repeated_children": [describe(child) for child in result.repeated],
                        "shared_residual": describe(result.residual),
                        "native_product_quotient": describe(quotient),
                        "native_product_residual": describe(native_residual),
                        "zero_residual_concatenation": describe(concatenated),
                        "all_checks_passed": True,
                    })

    order_variants = ordering_examples(model) if max_size >= 12 else []
    return {
        "status": "passed",
        "max_parent_size": max_size,
        "parent_value_factorization_cases": cases,
        "checks": {
            name: {"passed_cases": cases, "description": description}
            for name, description in CHECK_DESCRIPTIONS.items()
        },
        "construction_guard": {
            "getValue_calls_forbidden_during_extraction_and_rebuild": True,
            "reader_restored_in_finally": True,
            "guarded_parent_cases": cases,
        },
        "examples": examples,
        "ordering_ambiguity": {
            "parent": "*12+10",
            "repeated_size_s": 4,
            "repeat_count_n": 3,
            "checked_positions": len(order_variants),
            "examples": order_variants,
            "skipped_reason": None if max_size >= 12 else "--max-size is below 12",
            "interpretation": (
                "The residual position is part of the ordered expression. "
                "Different positions select different residual identities while "
                "reconstructing the same parent."
            ),
        },
    }


def load_model(source_directory: Path) -> Model:
    # Imported reference modules must not create __pycache__ beside their sources.
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(source_directory))
    modules = {}
    try:
        for filename in SOURCE_FILES:
            name = filename[:-3]
            module = importlib.import_module(name)
            if Path(module.__file__).resolve() != source_directory / filename:
                raise ValueError(f"{name} was imported from an unexpected directory.")
            modules[name] = module
    finally:
        sys.path.pop(0)

    infon_model = modules["infon_model"]
    prefix = modules["prefix_sections"]
    return Model(
        infon_model.Infon,
        infon_model.make_frame,
        infon_model.place_traversal,
        modules["infon_ghosts"].project_child,
        prefix.reconstruct_shared_first,
        prefix.reconstruct_concatenated,
        modules["multiplicative_decompose"].decompose,
    )


def source_manifest(source_directory: Path) -> list[dict[str, Any]]:
    manifest = []
    for filename in SOURCE_FILES:
        contents = (source_directory / filename).read_bytes()
        manifest.append({
            "filename": filename,
            "size_bytes": len(contents),
            "sha256": hashlib.sha256(contents).hexdigest(),
        })
    return manifest


def positive_int(text: str) -> int:
    try:
        value = int(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Expected a positive integer.") from exc
    if value < 1:
        raise argparse.ArgumentTypeError("Expected a positive integer.")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("infon_tester_directory", type=Path, help="Directory containing the published infonTester modules.")
    parser.add_argument("--max-size", type=positive_int, default=64, help="Largest parent size to check (default: 64).")
    parser.add_argument("--output", type=Path, help="Write the complete verification report as JSON at this path.")
    args = parser.parse_args()

    source_directory = args.infon_tester_directory.expanduser().resolve()
    if not source_directory.is_dir():
        parser.error(f"Source directory does not exist: {source_directory}")
    missing = [name for name in SOURCE_FILES if not (source_directory / name).is_file()]
    if missing:
        parser.error("Missing required source files: " + ", ".join(missing))
    output = args.output.expanduser().resolve() if args.output else None
    if output is not None:
        if not output.parent.is_dir():
            parser.error(f"The output directory does not exist: {output.parent}")
        protected = {source_directory / name for name in SOURCE_FILES} | {Path(__file__).resolve()}
        if output in protected or output.is_dir():
            parser.error("The output must be a report file, not a source file or directory.")

    try:
        manifest = source_manifest(source_directory)
        model = load_model(source_directory)
        result = run_verification(model, args.max_size)
        report = {
            "schema_version": 1,
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "scope": {
                "model": "Published finite constant-step infon rotation model",
                "factorization": "All positive n dividing N; s=N/n; all readings 0 through N-1",
                "expression": "n equal size-s shared children, then one size-n shared residual",
                "verification_is_finite": True,
                "proof_is_separate": True,
                "does_not_establish": [
                    "A theorem for all sizes from finite testing alone",
                    "Derivation of the cyclic model from bare singlet identity",
                    "Unique factor n or ordered expression without those inputs",
                    "Preservation of arbitrary extra ghost history",
                    "Proteus engine implementation or runtime behavior",
                ],
            },
            "source_directory_name": source_directory.name,
            "source_manifest": manifest,
            **result,
        }
        if output is not None:
            output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except (OSError, ImportError, ValueError, VerificationFailure) as exc:
        print(f"Verification failed: {exc}", file=sys.stderr)
        return 1

    print(f"PASS: {result['parent_value_factorization_cases']:,} parent/value/factorization cases; N=1..{args.max_size}.")
    print("Exact parent, equal repeated readings, residual, identity support, native-factor correspondence, and zero-residual regrouping checks passed.")
    print("Construction/rebuild completed with getValue() forbidden; the reader was restored in finally.")
    if result["examples"]:
        print("Examples: *12+9, *12+10, *12+11 recover three *4+3 views and residuals *3+0, *3+1, *3+2.")
        print("Ordering: all four residual positions reconstruct *12+10; selected residual identities depend on the position.")
    else:
        print("Size-12 examples skipped because --max-size is below 12.")
    print("Scope: finite verification within the supplied model; the general conditional proof is separate.")
    if output is not None:
        print(f"JSON report: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
