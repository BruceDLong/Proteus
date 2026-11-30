# Shared addition, concatenated repetition, and residual views

**Date:** November 29, 2026  
**Audience:** Proteus contributors, Codex, and later conversations joining the investigation  
**Status:** A derivation within the finite cyclic model used by the published Infon Apps. The construction and its exact reconstruction properties have been checked against that model. This is not a derivation of the entire infon theory from identity alone. No Proteus engine change is proposed or authorized by this note.

## Contents

1. [The question and the result](#1-the-question-and-the-result)
2. [A complete twelve-state example](#2-a-complete-twelve-state-example)
3. [The model and the required assumptions](#3-the-model-and-the-required-assumptions)
4. [Extracting the two relationships from parent links](#4-extracting-the-two-relationships-from-parent-links)
5. [Selecting the repeated children and the residual](#5-selecting-the-repeated-children-and-the-residual)
6. [Why the inverse is unique and exact](#6-why-the-inverse-is-unique-and-exact)
7. [The exact connection to concatenated repetition](#7-the-exact-connection-to-concatenated-repetition)
8. [The shared residual and the multiplicative residual](#8-the-shared-residual-and-the-multiplicative-residual)
9. [Ordering, interpretation, and remaining questions](#9-ordering-interpretation-and-remaining-questions)
10. [Validation and its limits](#10-validation-and-its-limits)
11. [For Codex and later chats](#11-for-codex-and-later-chats)
12. [Reproducing the checks](#12-reproducing-the-checks)

## 1. The question and the result

The Infon Composer has two additive constructions. **Shared-0** identifies the origins of the summands and includes that singlet once in the result. **Concatenated** retains disjoint summands and includes all their singlets. Both add the child readings.

For three copies of `*4+3`, the results are:

| Construction | Distinct singlets | Result |
|---|---:|---|
| Shared-0 | `4 + 3 + 3 = 10` | `*10+9` |
| Concatenated | `4 + 4 + 4 = 12` | `*12+9` |

Bruce's proposed connection is to shared-add a three-state residual to the **shared result**:

| Shared result | Shared residual | Completed result |
|---|---|---|
| `*10+9` | `*3+0` | `*12+9` |
| `*10+9` | `*3+1` | `*12+10` |
| `*10+9` | `*3+2` | `*12+11` |

The residual contributes two additional identities because its origin is shared. It also supplies the three remainder readings. Adding it to the already concatenated `*12+9` would instead enlarge the result to size fourteen; that is a different construction.

More generally, shared repetition of an `s`-state infon with reading `v`, `n` times, has size `1+n(s−1)` and reading `nv`. Shared addition of an `n`-state residual with reading `r` then gives size `sn` and reading `nv+r`. This is the size/value relationship of the multiplicative expression `(*s+v *n+r)`. The notation here describes the theory; it does not certify a particular parser spelling or introduce a new operator.

The investigation establishes a stronger result: **given the ordered repetition-and-residual template, the parent determines the exact child identities, frames, and cycles.** Its inverse can use actual parent links through the existing multiplicative projection, without first reading the parent's scalar value and calculating quotient and remainder.

### Independent summands and equal repeated readings

Three independently varying four-state readings can sum to every integer from zero through nine. Shared addition therefore fills its ten-state output range. Concatenation has twelve identities but still cannot reach ten or eleven by those three readings alone.

Multiplicative repetition additionally constrains the three readings to be equal. Their repeated sum can then be only `0,3,6,9`. The residual fills the gaps:

| Common repeated reading | Residual 0 | Residual 1 | Residual 2 |
|---:|---:|---:|---:|
| 0 | 0 | 1 | 2 |
| 1 | 3 | 4 | 5 |
| 2 | 6 | 7 | 8 |
| 3 | 9 | 10 | 11 |

These twelve combinations give twelve different parent readings. This does not assert that a generic sum retains every independent input configuration. The equality constraint is part of the multiplicative relationship.

## 2. A complete twelve-state example

Take `*12+10` with frame:

```text
[0,1,2,3,4,5,6,7,8,9,10,11]
```

The numbers here label singlet identities. They happen to equal their parent frame positions for readability; they are not twelve separate infon readings.

The parent value cycles are:

```text
(0,10,8,6,4,2) (1,11,9,7,5,3)
```

Walking these cycles in order gives the parent traversal:

```text
[0,10,8,6,4,2,1,11,9,7,5,3]
```

The repetition-and-residual inverse selects three size-four children and one size-three residual. The structural extraction below determines their frames and cycles:

| View | Frame | Value cycles | Reading |
|---|---|---|---|
| First repeated child | `[0,6,8,10]` | `(0,10,8,6)` | `*4+3` |
| Second repeated child | `[0,1,2,4]` | `(0,4,2,1)` | `*4+3` |
| Third repeated child | `[0,7,9,11]` | `(0,11,9,7)` | `*4+3` |
| Shared residual | `[0,5,3]` | `(0,5,3)` | `*3+1` |

Each child shares singlet `0`. No other identity is shared between these four supports. Shared-joining their traversals removes only the repeated `0` and reproduces the complete parent traversal. The first three children compose to `*10+9`; the residual completes them to the exact `*12+10` parent, including the original frame and every ordered cycle.

### Where the ghost appears

The residual requires the local frame `[0,5,3]`. In the parent's ordinary frame, identity `3` occurs before `5`. The existing forward-occurrence rule realizes the required local order by using:

```text
parent occurrences: 0, 5, 15
singlet identities: 0, 5,  3
```

The move is `3 → 15`, one parent period forward. Occurrence `15` is another occurrence of the same singlet `3`; it adds no identity. This is the behavior of the existing [ghost projection code](https://infomage.com/infonApps/assets/infonTester/infon_ghosts.py).

### Why the ordinary additive cut gives a different answer

The standard shared-first 10/3 cut of this parent gives `*10+8` and `*3+2`. Those children also reconstruct the exact parent. That rule allocates parent crossings according to its selected supports; it does not impose three equal size-four readings inside the size-ten component.

Under the repetition constraint, that component's reading must belong to `0,3,6,9`. The generic result `8` does not. The new inverse solves the specified repeated construction, rather than assuming a generic additive cut already carries that additional relationship.

## 3. The model and the required assumptions

The source model is defined in [infon_model.py](https://infomage.com/infonApps/assets/infonTester/infon_model.py). A finite infon has:

- An ordered frame containing each of its distinct singlet objects once.
- Value cycles containing those same objects.
- A valid value relationship in which every successor advances by the same number of frame positions, wrapping at the end.

Zero is represented by singleton self-link cycles. A canonical traversal walks each cycle in successor order and begins each new cycle at the first unused frame slot. A singlet's printed label does not determine its identity: the Python model uses object identity.

For the result in this note, require:

1. A valid normalized finite parent with `N=sn`, where `s` and `n` are positive integers.
2. A specified ordered frame and its origin, with the canonical traversal convention above.
3. An ordered template containing `n` size-`s` children followed by one size-`n` residual.
4. One common origin for all these children, with no other intersections between their supports.
5. A common reading for the `n` repeated children; the residual has any normalized reading from zero through `n−1`.
6. Child-local frames and cycle closures may differ from unchanged restrictions of the parent frame and successor map, as the current app model permits.

The repeated children are equal in reading and framed cycle pattern. Their nonorigin singlets remain distinct. This is not identification of all their singlets with one another.

The earlier [additive-decomposition findings](https://infomage.com/infonApps/assets/infonTester/additive-decomposition-findings.md) establish the shared/concatenated cuts and their parent reconstruction. The constrained inverse and the relationships developed here are new derivations from that model, not claims quoted from the earlier note.

## 4. Extracting the two relationships from parent links

Arrange the parent frame into `s` rows of `n` columns. For the example, that is:

| Row | Column 0 | Column 1 | Column 2 |
|---:|---:|---:|---:|
| 0 | 0 | 1 | 2 |
| 1 | 3 | 4 | 5 |
| 2 | 6 | 7 | 8 |
| 3 | 9 | 10 | 11 |

Follow actual parent links from each row's column-zero singlet. Record only the destination row:

| Parent link | Induced row link |
|---|---|
| `0 → 10` | `0 → 3` |
| `3 → 1` | `1 → 0` |
| `6 → 4` | `2 → 1` |
| `9 → 7` | `3 → 2` |

This gives the four-slot relationship `(0,3,2,1)`. It supplies the same local rotation to every repeated child.

Next follow actual parent links from the first row's singlets, recording only their destination columns:

| Parent link | Induced column link |
|---|---|
| `0 → 10` | `0 → 1` |
| `1 → 11` | `1 → 2` |
| `2 → 0` | `2 → 0` |

This gives the three-slot relationship `(0,1,2)`, which supplies the residual's rotation.

These are exactly the axis-link extraction steps already used in [multiplicative_decompose.py](https://infomage.com/infonApps/assets/infonTester/multiplicative_decompose.py). The inverse uses frame grouping, successor lookup, and the landing row or column. It does not need `getValue()`, `divmod()`, or a precomputed parent reading to choose child rotations.

This is a structural extraction within the existing model. It still uses ordinary coordinate bookkeeping in its reference implementation; it is not a claim that the entire system, including input construction, is an arithmetic-free kernel.

## 5. Selecting the repeated children and the residual

Let the parent traversal be `T`, starting with origin `t0`. Each repeated child receives `t0` followed by the next `s−1` unused traversal singlets. After all `n` repeated children, the residual receives `t0` and the final `n−1` singlets.

For the twelve-state example, the selections in traversal-position notation are:

| View | Selected traversal positions |
|---|---|
| First repeated child | `t0, t1, t2, t3` |
| Second repeated child | `t0, t4, t5, t6` |
| Third repeated child | `t0, t7, t8, t9` |
| Residual | `t0, t10, t11` |

For each repeated traversal, apply the extracted row links using the existing `place_traversal` operation. Apply the column links to the residual traversal. That operation walks the linked slots in canonical cycle order and places the selected singlets into those slots. It determines both the local frame and the ordered cycles. The ghost projector can then express the required frame order through forward occurrences of the existing parent identities.

In general, using zero-based child index `i`, the repeated traversal is:

$$
A_i=(t_0)\;\Vert\;T[1+i(s-1):1+(i+1)(s-1)],
$$

and the residual traversal is:

$$
R=(t_0)\;\Vert\;T[1+n(s-1):sn].
$$

Here `||` means joining these displayed sequences; it is explanatory notation, not a proposed language operator.

## 6. Why the inverse is unique and exact

### A traversal and a rotation determine one framed infon

Fix a traversal of distinct singlets and a valid slot rotation of the same size. Walk the slot cycles from their first unused slots, placing the traversal singlets in order. Every slot receives exactly one identity, and every successor is fixed. This is the construction performed by `place_traversal`.

Consequently, two valid infons with the same singlet traversal and the same slot rotation have identical frames and ordered cycles.

### The two extracted rotations have the required relationship

For the proof, call the parent's normalized reading `w`. There is one pair satisfying:

$$
w=nv+r,\qquad 0\le v<s,\quad 0\le r<n.
$$

A row-origin successor advances `v` rows and lands in column `r`. The first-row successors advance `r` columns, including wraparound. Thus the structural projections give the repeated rotation `v` and the residual rotation `r`. The equation explains the relationship; the extraction itself follows links.

### Exact reconstruction

The selected child traversals shared-join to the original traversal `T`. The existing shared reconstruction counts backward links in the local frames, adds those counts, and rebuilds the parent from the joined traversal. A valid rotation by `v` has `v` backward links, so the combined count is `nv+r=w`.

The reconstructed parent therefore has the original traversal and original rotation. By the preceding uniqueness argument, it has the **same singlet object in every frame slot and every ordered cycle**. This uses the existing [shared reconstruction](https://infomage.com/infonApps/assets/infonTester/prefix_sections.py).

Here “exact” means equality of those structures on the same singlet objects. It does not require the same Python `Infon` wrapper object, or recover an arbitrary history of earlier ghost occurrences. The current earliest-forward ghost rule can regenerate its canonical occurrence plan.

### The reverse round trip also holds

Start instead with any valid child views satisfying the specified template. Composition preserves their joined traversal, stripping only repeated origins. The known sizes and operand order force the inverse's chunks to recover each original child traversal. The repeated-reading constraint and residual range force the original `v,r`. Each traversal and rotation then recover its original frame and cycles.

Thus both round trips are exact:

- Parent → constrained child views → same parent.
- Constrained child views → parent → same constrained child views.

This two-way result is specific to the constrained template. Generic additive composition has more freely varying child readings and need not recover an arbitrary original pair through one standard cut rule.

### Parenthesization

Shared composition preserves joined traversal order and sums backward-link counts. For children sharing only their common origin, these two results do not depend on parenthesization. Intermediate counts remain within their intermediate sizes because a size-`m` child contributes at most `m−1`. Every bracketing of the same operand order consequently gives the same complete parent frame and cycles.

## 7. The exact connection to concatenated repetition

Use the same parent traversal and the same singlet objects, but divide the traversal into `n` disjoint blocks of size `s`. Apply the extracted row links to each block. These are equal-reading concatenated children.

| View | Disjoint traversal positions, for `s=4,n=3` |
|---|---|
| First concatenated copy | `t0, t1, t2, t3` |
| Second concatenated copy | `t4, t5, t6, t7` |
| Third concatenated copy | `t8, t9, t10, t11` |

Concatenating them produces traversal `T` and reading `nv`. Shared repetition followed by the size-`n` **zero** residual also produces traversal `T` and reading `nv`.

The uniqueness result therefore identifies the exact same parent frame and cycles on the same carrier. No relabelling of parent objects is required. The connection is an explicit regrouping of which identities belong to which child views.

For a parent whose remainder is zero, this reconstructs the original parent. For nonzero remainder, it constructs a related zero-remainder parent on the same identities and traversal; its frame and links may differ. Completing the shared construction with the actual column rotation returns the original parent.

The residual's additional identities need not be the origins of the original disjoint copies. In the table they are `t10,t11`, whereas the second and third disjoint origins are `t4,t8`. The size calculation alone must not be read as a claim that particular removed origins reappear unchanged in particular child memberships.

## 8. The shared residual and the multiplicative residual

For the existing multiplicative decomposition with `left=s` and `right=n`, the implementation places:

- The row links on `T[:s]`.
- The column links on `T[::s]`.

The first shared repeated child also uses `T[:s]` and the same row links. **It is literally the same quotient/coarse factor as a view of the parent**, including its identity support, frame, and cycles.

The two residual views use different supports:

| Residual view | Identity selection |
|---|---|
| Multiplicative right factor | Every `s`th traversal singlet, starting at the origin |
| Shared completion residual | The origin and the final `n−1` traversal singlets |

For `*12+10`, the multiplicative residual has frame and cycle `[0,4,9]` / `(0,4,9)`. The shared residual has `[0,5,3]` / `(0,5,3)`. Their explicit frame-position correspondence is:

| Multiplicative residual identity | Shared residual identity |
|---:|---:|
| 0 | 0 |
| 4 | 5 |
| 9 | 3 |

This correspondence preserves their column-link relationship. It is a determined isomorphism between two framed views. It does **not** assert that singlet `4` is identical to `5`, or `9` to `3`. Ghosting `3` to occurrence `15` also makes no such identification.

For the general map from the multiplicative residual to the shared residual, fix `t0` and send `t_(js)` to `t_(N−n+j)` for `1≤j<n`, where `N=sn`. These are matching positions in the two selected traversals. Both use the same column-slot placement, so the map preserves frame rank and ordered value cycles as well as traversal position.

Deciding the theoretical status of this correspondence remains necessary: is it an equivalence of descriptions, an explicit mapping between different supports, or another relation already expressible in Proteus? The calculation establishes the mapping and its reconstruction role; it does not settle the foundational meaning of infon identity.

## 9. Ordering, interpretation, and remaining questions

The uniqueness theorem assumes a specified template. A parent alone does not choose its factor size, the order of components, or where the residual belongs. Moving the residual to another position changes which traversal identities are selected. These are different decomposition descriptions even when their sizes and readings agree.

The principal remaining questions are:

1. **Residual correspondence:** characterize the relationship between the shared tail view and the multiplicative stride view without conflating isomorphism with identity.
2. **Selection justification:** determine when the ordered repetition template is supplied by a model and whether any broader principle selects it without additional instructions.
3. **Compatibility across views:** investigate nesting, alternate factorizations, nonzero phase conventions, and changes of parent state. Exact reconstruction for each fixed template does not alone prove all such correspondences commute.
4. **Foundations:** justify the finite cyclic validity model and its permitted child reordering from the intended properties of information. This note uses that model conditionally.

Negative or unrolled readings, unknown sizes or densities, continuous/rational domains, and general temporal evolution are outside the proved scope. The singleton cases are included: if `n=1`, the residual is the zero singleton; if `s=1`, the repeated children are origin singletons and the residual carries the parent.

## 10. Validation and its limits

The investigation checked **10,096 parent/factor/value cases**: every normalized parent reading for sizes `1` through `64`, and every positive factor choice dividing each parent size.

The checks covered exact parent reconstruction; the common reading of every repeated child; residual readings; equality of the first shared child with the existing multiplicative coarse factor; correspondence of the two residual views; and the exact zero-residual bridge on the same identities. Construction and reconstruction were also guarded against calls to `Infon.getValue()`. Reading-based oracle comparisons were performed outside that guard.

These finite checks support the implementation of the argument. The general claim rests on the explicit assumptions and proof above, not on extrapolating a finite sweep. Test parents were initialized from known sizes/readings; the guard concerns extraction and reconstruction, not the absence of all numerical operations anywhere in the reference model.

The Proteus engine was not modified or executed to validate this construction. No claim is made that current language syntax already expresses every constraint or that engine integration has been tested. The engine freeze remains in force: discuss any proposed engine change with Bruce before making it.

## 11. For Codex and later chats

The canonical research note is `Docs/Design Docs/shared-addition-residual-bridge.md` in `BruceDLong/Proteus`. Read this file together with its adjacent verification script before continuing the investigation.

Preserve the distinction between the ordinary shared-first cut and the inverse of the constrained repeated construction. Preserve actual singlet identity through all comparisons; equal labels, readings, or frame shapes do not establish identity. When reporting the residual mapping, state explicitly which selected support is meant.

The source links in this note refer to the deployed [Infon Apps](https://infomage.com/infonApps/) and are mutable. The four tested model modules are preserved in the adjacent [source snapshot](shared-addition-residual-source/README.md); their SHA256 hashes are recorded in the [verification report](shared-addition-residual-verification-results.json). These are research reference files, not an engine implementation. Before using newer sources, check the validity definition, canonical traversal, axis extraction, shared reconstruction, and ghost projection against the behavior described here. Report a source mismatch instead of silently changing the theorem's assumptions or treating older test results as evidence for a changed implementation.

This document records a theory result and reproducible reference-model experiment. It does not authorize adding a built-in, changing parser syntax, changing normalization semantics, or modifying the engine. Use existing constructs where possible, and discuss any proposed engine change first.

## 12. Reproducing the checks

The adjacent [shared-addition-residual-verification.py](shared-addition-residual-verification.py) contains the reference experiment and the checks described above. The [saved report](shared-addition-residual-verification-results.json) includes the case counts, detailed twelve-state examples, residual-position variants, execution time, and source hashes.

From the repository root, reproduce the checks using the archived model without downloading anything:

```sh
cd "Docs/Design Docs"
python3 shared-addition-residual-verification.py \
  shared-addition-residual-source --max-size 64 \
  --output /tmp/shared-addition-residual-results.json
```

The script accepts another source directory for comparison with later versions. Keep the tested source snapshot and the reported scope with any reproduced results. Extraction and reconstruction run with `Infon.getValue()` forbidden; the numerical oracle checks run afterwards. The sweep checks parent-to-children-to-parent reconstruction, while the reverse round trip is established by the proof in Section 6 rather than claimed as a separate sweep of arbitrary input-child configurations.

The source behavior relevant to reproduction is documented in:

- [Shared-first and concatenated additive decomposition](https://infomage.com/infonApps/assets/infonTester/additive-decomposition-findings.md).
- [Finite infon model and traversal placement](https://infomage.com/infonApps/assets/infonTester/infon_model.py).
- [Shared and concatenated parent reconstruction](https://infomage.com/infonApps/assets/infonTester/prefix_sections.py).
- [Multiplicative axis-link extraction](https://infomage.com/infonApps/assets/infonTester/multiplicative_decompose.py).
- [Forward ghost-occurrence projection](https://infomage.com/infonApps/assets/infonTester/infon_ghosts.py).

Reproduction checks this stated finite cyclic model. It does not constitute a Proteus engine runtime test or a proof of the unaddressed foundational assumptions.
