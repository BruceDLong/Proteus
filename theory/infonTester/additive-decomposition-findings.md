# Shared-first and concatenated additive decomposition

With ghosts on, **shared-first cuts can represent every parent step**. **Concatenated cuts can represent every step except the largest**, and crossing reassignment recovers every cut within that bound. In both constructions, the two ordered child structures contain enough information to rebuild the original parent frame and value cycles exactly. For concatenated cuts, uniqueness is among representable parents.

## What the two cuts do

A finite infon `*N+d` has an ordered frame of `N` distinct singlets. Its value cycles link those same objects. In a valid infon, every link advances `d` positions around the frame. The **parent traversal** lists each cycle in successor order, starting each new cycle at the first unused frame slot. The cut is made in this traversal. [Singlet model](infon_model.py)

| Rule | Left child | Right child | Child sizes | Cuts per parent |
| --- | --- | --- | --- | ---: |
| Shared-first | First `k` singlets | The same origin, then the remaining suffix | `k` and `N−k+1` | `N` |
| Concatenated | First `k` singlets | The remaining suffix | `k` and `N−k` | `N−1` |

Both children are nonempty. A child of size `m` can read from zero through `m−1`. The maximum combined reading is therefore `N−1` for shared-first and `N−2` for concatenated cuts. Shared-first includes both singleton endpoints. A size-one parent has one shared-first cut and no concatenated cut. [Cut definitions and presets](additive_sections.py)

## Results through size 24

The sweep used every parent step at every size from 1 through 24, with ghosts on. Each row gives counts **per preset**. All eight retained shared-first presets agreed on the child frames, cycles and ghost moves in every case. The two retained concatenated presets also agreed with each other. Every child in these runs was valid.

| Cut and case selection | Cases | Correct sums | Exact parents | Cases needing ghost moves | Individual moves |
| --- | ---: | ---: | ---: | ---: | ---: |
| Shared-first, all | 4,900 | 4,900 | 4,900 | 3,325 | 37,171 |
| Shared-first, excluding either child `*1+0` | 4,301 | 4,301 | 4,301 | 3,325 | 37,171 |
| Concatenated, all | 4,600 | 4,324 | 4,324 | 3,285 | 39,730 |
| Concatenated, excluding either child `*1+0` | 4,004 | 3,773 | 3,773 | 2,876 | 34,161 |

The concatenated presets reconstructed **4,324 of 4,324 representable cuts**, or **3,773 of 3,773** after the singleton exclusion. All 276 mismatches had parent step `N−1`. The tester checks each child’s structure, then reads both values from their links to check the sum. Exact reconstruction also requires the same singlet identities in every frame slot and every ordered cycle. A case counts once under “cases needing ghost moves,” even when several singlets move on both sides. [Tester and statistics](infTester.py)

## Why the parent can be recovered at any size

A **crossing** is an actual value link whose destination is earlier than its source in the same frame. Include the closing link of every cycle. A self-link contributes zero. For a valid rotation by `d`, exactly the last `d` frame slots have links that cross the boundary. This gives a structural way to recover the step. The following argument uses direct parent-frame crossing counts for shared-first and direct crossing reassignment for concatenated cuts.

- **Shared-first.** Count parent crossings by source in each child. The only shared source is the frame origin, whose outgoing link cannot land earlier. Every crossing is therefore counted exactly once across the pair. Each child contains that noncrossing origin, so its count fits in its own frame. Rotating each child by its count produces exactly that many local crossings.
- **Concatenated.** The disjoint children partition all sources, and the left contains the noncrossing origin. If every right source crosses, the right count would rotate its frame a full turn and read zero. A whole cycle cannot descend on every edge, so an all-crossing suffix is a proper tail of the last parent cycle. Its last edge returns to that cycle’s start on the left. Assign this one crossing to its left target. A representable parent has at least two noncrossing sources, both on the left in this case. The left has room for the extra crossing, the right retains one fewer, and the total is preserved. [Crossing rules](prefix_sections.py)

**To rebuild the parent from the children alone**, join their traversals, skipping the repeated origin on the right only for shared-first. Count backward links in each child’s own frame. Their combined count fixes the parent slot rotation by the argument above. Walk those slot cycles from the first unused slot and place the singlets from the joined traversal in order. This forces every frame position and every successor. The decoder needs neither a saved parent step nor a ghost log. The equality of the readings follows from counting the links. [Reconstruction code](prefix_sections.py)

The representability qualification matters. With frame `[A,B]`, concatenated parents `*2+0` and `*2+1` both give the singleton children `[A]` and `[B]`. Only the first parent is representable. Likewise, shared-first reconstruction relies on the freedom to close cycles and place singlets in child-local frames. The earlier impossibility result assumed that proper homogeneous children inherited every relative displacement unchanged. Under that premise each proper child occupies at most half the parent, so two that overlap cannot cover it. Here the shared origin keeps its identity and can have a different successor in each child.

## One parent, two decompositions

Take `*6+4` with frame `[0,1,2,3,4,5]` and cycles `(0,4,2) (1,5,3)`. Cut the traversal after `[0,4,2,1]`. Parent crossings are `4→2`, `2→0`, `5→3`, and `3→1`. Each parenthesized child cycle below closes to its first singlet.

| Rule | Left frame and cycles | Right frame and cycles | Readings |
| --- | --- | --- | --- |
| Shared-first, count crossings on both sides | `[0,2,4,1]` · `(0,4) (2,1)` | `[0,3,5]` · `(0,5,3)` | `*4+2` and `*3+2` |
| Concatenated, reassign crossings on both sides | `[0,1,2,4]` · `(0,4,2,1)` | `[5,3]` · `(5,3)` | `*4+3` and `*2+1` |

The shared-first children each carry two crossings. In the concatenated cut both right sources cross, so the closing edge `3→1` is counted on the left. Both pairs recover the same parent walk and four backward links in total.

## What the ghost experiments established

Ghost placement is deterministic. Given the child slot order, each singlet takes its earliest available forward occurrence in the repeated parent frame. A strategy can change a cycle closure with zero recorded moves, as the concatenated example above shows. Turning ghosts off exposes the inherited frames and closures. For example, in the shared-first `mixed` preset only 1,322 of 4,900 inherited pairs gave the correct sum. [Ghost placement](infon_ghosts.py)

The shared-first presets either project parent links or count crossings on the left. On the right they count parent crossings, or keep a valid inherited section and count crossings or traversal wraps when it is invalid.

For concatenated cuts, counting raw parent crossings on both sides gave 3,780 correct sums. Reassignment recovered the other 544 representable cuts. The two retained presets start with different closures, **section traversal** and **first return**. Their inherited children can differ with ghosts off. Sum-triggered retries were retired after all 12 retry variants reproduced the direct rule’s final child structures and moves through size 24. [Experiment history](../../Docs/Design%20Docs/normalization-design-decisions.md#retire-sum-directed-retries-from-the-singlet-tester)

To reproduce the two direct rules, run these commands from the repository root. The summaries include both case selections. The explorer’s **Compare all presets** button runs all ten with the selected size range and ghost setting.

```sh
python3 theory/infonTester/infTester.py additivePrefixDecompose --end-size 24 --ghosts --preset section-crossings-both --summary-only
python3 theory/infonTester/infTester.py additiveConcatDecompose --end-size 24 --ghosts --preset crossing-reassignment --summary-only
```
