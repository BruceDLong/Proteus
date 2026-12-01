# Proteus: Persistent field histories and temporal correspondence

**Date:** 2026-12-01  
**Audience:** Codex, developing Proteus on LightHigh  
**Purpose:** Enable ordinary models of variation, velocity, acceleration and other relationships between the fields of an evolving object.  
**Scope:** Extend and repair the existing temporal correspondence, reference, listSpec and inference machinery. Keep the current grammar. No new calculus operators, exponentiation syntax or separate mapped-list subsystem.  
**Status:** Stages 1 and 2 are implemented under D138. Section 3 records the pre-change CLIP results. The Stage 3 persistence rule in §6.1 awaits agreement.

## 1. The design decision

The preceding investigation established that a derivative can be modeled as a different description of a history, with a listSpec in the derivative representation constraining the original history. The fixed-length alternate-history experiment now works in Proteus, following the November 30 improvements to reference inference, exact linear constraints, numeric model composition and temporal correspondence.

We initially investigated a general sliding-window or mapped-list feature. There is a simpler direction for the physical models: **each persistent field of an evolving object has a T-list of its own, and the correspondence between its history and the histories of the other fields follows from the containing object's temporal structure.**

For example, a `thing` has a location and a first variation of that location. The variation is characterized by a relationship between the current and preceding locations. Once those field relationships have been established, the location and variation histories need not be generated separately and then aligned. They already have a common temporal context.

Think of a history of S-states as supplying a set of coordinated field histories:

```text
Containing history H:
                 state 0   state 1   state 2   state 3   state 4
location x:           1         3         6        10        15
variation d:          -         2         3         4         5
second variation c:   -         -         1         1         1
```

The horizontal correspondence in each row is through the same persistent field of the same evolving subject. The vertical correspondence is through the containing state and its temporal support. The `-` entries here mean that no backward difference is defined from the represented history at that boundary. They are not Proteus syntax, zeros, or independently supplied numerical values.

Each field's history should be a view of its corresponding occurrences, not a second independently populated list. Constraints on these views must be able to constrain the original occurrences.

The requested answer determines how far to evaluate. A co-temporal list that is inferable from another history may remain a symbolic relationship. Reading one location can use the differences and anchors needed to prove it without filling every other derived field. Asking for all differences demands those readings. A constraint on a derived field still applies when it bears on the answer or would contradict a supplied observation. A symbolic result must retain the relationship and its occurrence context for later demand. An unrelated open field alone does not make an established selected reading partial.

For this first increment, use ordinary discrete, ordered T-lists with a fixed, proved field layout. A field may eventually have a finer-grained T-list than its containing object; the design must not preclude that. General multiresolution alignment is outside the initial implementation.

## 2. Existing semantics to preserve

Read the current `AGENTS.md`, implementation, fixtures and decision log before editing. Particularly relevant decisions are D105 (temporal acquisition and retention), D116 (represented temporal views), D117 (part views), D128 (finite recurrence projection), D130–D134 (negation and exact coordinate operations), and the more recent November 30 inference changes. The relevant current source may have advanced since the documentation was written.

### 2.1 A state support is not a lifetime

D116 and D117 deliberately distinguish:

- The original S-state or field occurrence.
- Its represented temporal support.
- The subject's entire history or lifetime, when established.

A selected field in an S-state borrows that state's temporal support. Its `^T` currently returns a one-member T-window over that occurrence. That is correct under D117 and should not be globally redefined to mean the entire field lifetime.

For example:

```proteus
{T {x:1 d:0} {x:3 d:2} {x:6 d:3}}@[2].x^T
```

Currently returns `{T x:3}`. Preserve this behavior, including the identity of the represented field and its original support.

The new requirement is to establish the history of a persistent field from the **whole containing history and the field's proved persistence**, not from an arbitrary isolated scalar. The projected field history may have its own listSpec and can be traversed or selected like another T-list. A field-state view and a full field-history view have different extents and must remain distinguishable.

### 2.2 Persistence and identity

For the initial supported class, a field declared as a persistent part of the containing object's model establishes a corresponding field role across that object's represented S-states. A homogeneous state layout with proved correspondence may also establish such a role. Codex should investigate the existing occurrence/persistence evidence that is sufficient for this result; do not require users to manually assert an identity for every adjacent pair of a normally modeled persistent field.

Distinguish three things:

1. The enduring field role or subject, e.g. the location of a particular thing.
2. Each temporal occurrence of that field and its own reading.
3. An alternate view referencing those occurrences.

Successive values of a changing field are not the same S-state occurrence. Do not force their readings to be identical. Do not establish persistence merely because two fields have equal values, the same spelling, nominal type or ordinal position in unrelated histories. Distinct things may have identically named fields without sharing any field-history evidence.

Explicitly missing/optional fields, replacements of parts, heterogeneous layouts and independently rooted histories require separate correspondence evidence. Do not guess across those cases. `%?` withholds implicit predecessor-value retention; it does not by itself establish a different enduring subject or a new timeline.

### 2.3 Navigation and temporal retention

- `%prev` and `%next` remain structural neighbors; `%tprev` and `%tnext` remain temporal neighbors relative to the established temporal scope. Do not redefine them to mean a different source or destination depending on whether a mapping is being evaluated.
- A listSpec is a constraint, not an overridable default. Contextual references must be instantiated in the actual corresponding occurrence, retaining the correct definition and argument scope.
- Acquire supplied facts, definitions and required constraints before applying predecessor retention, consistently with D105. Retention must not erase, override, or conceal an explicit relationship describing change. Preserve the existing behavior for ordinary unknown/omitted parts when there is no overriding evidence of change.
- Inferred facts must reach all legitimate shared references and dependent constraints, irrespective of acquisition order. Do not overwrite known facts or publish a guessed value to make a result complete.
- An embedded `&{T ...}` is a span of the enclosing temporal history; it does not introduce a new independent temporal level. Ordinary nested T-lists retain their own level.
- Item count and represented temporal support do not supply a measured duration. Do not infer a clock, unit of time, or numerical duration from T-list membership.

## 3. Baseline evidence from CLIP

On December 1 the running service reported CodeDog WorldManager 0.8, CLIP 0.9, compiled November 30 at 14:38:53, build status `no_newer_project_sources`. The exact source revision of that binary was not returned. The following probes are standalone infons, each evaluated in a fresh CLIP request. Reproduce them against the current checkout before changing code, and record any differences from this baseline. Readings and relationships, rather than incidental display formatting or generated `infonView` names, determine success.

### 3.1 Ordered-record forward difference works

```proteus
{T
    {1 0}
    {3  **(%prev -(%tprev@[1]))}
    {6  **(%prev -(%tprev@[1]))}
    {10 **(%prev -(%tprev@[1]))}
}
```

Observed: `complete`, no diagnostics, result:

```proteus
{T {1 0} {3 2} {6 3} {10 4}}
```

The first field is the reading, the second is the backward difference at the later state. The first state's zero is a deliberately supplied boundary placeholder used for this test, not a general derivative convention.

A second difference also works when explicitly described in successive ordered records:

```proteus
{T
    {1 0 0}
    {3 2 0}
    {6  **(%prev -(%tprev@[1])) **(%prev -(%tprev@[2]))}
    {10 **(%prev -(%tprev@[1])) **(%prev -(%tprev@[2]))}
}
```

Observed: `complete`, `{T {1 0 0} {3 2 0} {6 3 1} {10 4 1}}`, no diagnostics. These are controls that must remain working.

### 3.2 Named temporal field relationships are incomplete

Use a consistent field layout to isolate the problem from the introduction of a new field:

```proteus
{
    #x=_
    #d=_
    {T
        {x:1 d:0}
        {x:3 d:**(%prev -(%tprev.x))}
        {x:6 d:**(%prev -(%tprev.x))}
    }
}
```

Observed: `unsupported`, diagnostic `Nominal expression needs type rules`. Desired readings, under the intended ordered-record context: `{T {x:1 d:0} {x:3 d:2} {x:6 d:3}}`.

A simpler temporal field selection also fails:

```proteus
{T {x:1 d:0} {x:3 d:2} {x:6 d:%tprev.d}}@[3].d
```

Observed: `unsupported`, diagnostic `This request needs semantics beyond the scalar milestone`. Desired: `d:2` (with the original qualifications retained).

Control: an ordinary named numeric model with explicitly supplied values already works:

```proteus
{#step(x,y)={location:(%x), derivative:**(%x -(%y))} step(6,3).derivative}
```

Observed: `complete`, derivative reading 3. The problem is not general inability to calculate a named result. Investigate temporal context, record field identity and nominal numeric interpretation separately. These cases may have different underlying causes.

### 3.3 Repeated listSpec has an incorrect or unresolved result

```proteus
{T {1 0} &{T {%? **(%prev -(%tprev@[1]))}| {3 _} {6 _} {10 _}}}
```

Observed on December 1: `complete`, no diagnostics, exact reported result:

```text
{T {1 0} &{T {%? = 3 0} = {%? **(%prev -(%tprev@[1]))} {%? = 6 0} = infonView21 {%? = 10 0} = infonView21}}
```

The visible second readings are zeros, not the intended 2, 3, 4. The explicit-record control in §3.1 does calculate those values. The engine must either enforce the intended per-occurrence listSpec relationship or identify why this expression does not express it under existing semantics. A successful status with incompatible inferred readings must not be accepted as a passing test.

A related known contradictory observation probe:

```proteus
{T {1 0} &{T {%? **(%prev -(%tprev@[1]))}| {3 0} {6 0} {10 0}}}
```

Observed: `partial`, diagnostic `Checked value has unresolved representation requirements`. Under the intended relationship it must reject, since the first difference from 1 to 3 is 2, not 0.

Do not assume these findings prove that predecessor retention is the cause. They could involve listSpec instantiation context, wrong occurrence binding, ordering of acquisition, a shared template result, or retained linear constraints. Diagnose the first failing relationship before choosing a fix. If the current documented semantics give these expressions a different legitimate meaning, explain that and supply an equivalent valid formulation using existing grammar. The model-level acceptance requirement remains the same.

### 3.4 Inverse inference through successive records is incomplete

```proteus
{T
    {1 0}
    {%? (**(%prev -(%tprev@[1])) = 2)}
    {%? (**(%prev -(%tprev@[1])) = 3)}
}
```

Observed: `partial`, diagnostic `Linear reading constraints retain free operands`:

```text
{T {1 0} {%? = 3 2} {%? (**(%prev -(%tprev@[1])) = 3)}}
```

Desired: both later locations determined, yielding readings `{T {1 0} {3 2} {6 3}}`. The first later location is already inferred; the second should follow from it. Investigate whether the existing dependency/resumption and temporal acquisition frontier actually receive the newly solved fact. No new arithmetic primitive is necessary.

### 3.5 Full field history access has not been established

```proteus
{T {x:1 d:0} {x:3 d:2} {x:6 d:3}}@[2].x^T
```

Observed: `complete`, `{T x:3}`, no diagnostics. This is the expected D117 state-support view, not an incorrect result.

The attempt to address the field on the whole history directly:

```proteus
{T {x:1} {x:3} {x:6}}.x^T
```

Observed: `partial`, diagnostic `Correspondence predicate comparison`. Do not infer a new meaning for `.x` from this failure alone. The missing operation is selection of a **proved persistent field's history**, not automatically collecting every same-named descendant of an arbitrary list.

## 4. Stage 1 — Named field navigation and numeric composition

**Objective:** Ordinary model definitions can express relationships involving named fields of the current and neighboring S-states.

- Resolve temporal references through the intended containing state and subsequent field selection, preserving the original occurrence, nominal qualifications, and argument scope.
- Support arithmetic on a selected field when the field's model and checked facts establish a numeric interpretation. Retain the field's applicable requirements; do not generally strip names or types or permit arbitrary incompatible nominal values to be combined.
- Ensure a model can select a current-state field as well as the matching field in `%tprev` or `%tnext`. Verify the existing meaning of `%self` and the correct context of a field's listSpec; do not introduce new self or neighbor semantics just to make one example work.
- Test both full-record normalization and a demand for a single derived field. A selected field must not accidentally lose its application scope or receive the context of a temporary expression wrapper.

**Acceptance:** §3.2's cases, or a valid equivalent after documented diagnosis, return the required values. Add named-field backward and forward neighbor tests, a nested S-part case, an ordinary arithmetic control, and conflict tests. Confirm that equal values in different parts do not imply identity, and that unrelated objects cannot share temporal navigation.

Run the same `d:%tprev.d` model both as a whole record history and with `@[3].d`. On the November 30 build the former already yields 2 and the latter is unsupported. Isolate the selected acquisition from numeric composition.

## 5. Stage 2 — ListSpec context, temporal retention and inverse propagation

**Objective:** A field relationship described once by a repeated listSpec holds at every covered temporal occurrence, and facts established through it propagate to the appropriate earlier and later states.

- Trace the failing probes in §3.3–3.4 through listSpec instantiation, scoped occurrence references, temporal acquisition, retained constraints and linear-reading publication. Check which actual member is read by `%prev` and `%tprev@[1]` for each repetition, and whether the inferred facts are associated with that member.
- Ensure a repeated spec is instantiated at each actual temporal occurrence. The template must not alias unrelated occurrences or become fixed to the first computed answer.
- Apply required constraints before implicit value retention. Explicitly specified changing relationships cannot silently collapse to zero or repeat a previous answer. Preserve correct retention for unrelated unchanged fields.
- Reuse the exact rational linear inference and dependency machinery added on November 30. When new evidence determines an operand, resume the affected field relationships and relevant temporal frontier until the supported constraint component is settled. Do not solve an independent copy of the operand.
- Preserve `%?`, known extent/range restrictions, and current nonnegative-size/whole-reading requirements. Do not assign values to unconstrained operands or classify unsupported work as a proof of contradiction.
- Do not install a separate derivative solver, global normalization restart, or general nonlinear solver.

**Acceptance:**

1. The repeated first-difference relationship in §3.3 yields 2, 3, 4; the contradictory observations reject. If a revised expression is needed to express the existing intended context, record the original failure separately and use the equivalent valid expression for the acceptance model.
2. The successive inverse case in §3.4 yields 3 and 6, including a demand for the last location.
3. The result is independent of which appropriate observation is encountered first. Verify an anchor in the middle of the history and inference in both directions.
4. A non-unit rational difference stays exact. An underdetermined relationship stays partial, and an inconsistent relationship rejects without leaking partial edits to an unrelated request.
5. Compare full-history and targeted-field requests. Repeated selection of the same checked occurrence retains its facts and identity.
6. Keep existing temporal retention, explicit independence, conflict rejection, and fixed-length alternate-history tests working.
7. Request one answer with an unrelated co-history left symbolic. Check that later explicit demand obtains the missing readings. Include a conflicting observation on a relationship required for the first answer. Check actual source writes and allocations as well as the answer.
8. Measure a connected chain of unit differences at 16, 32, 64 and 128 readings, with its rows in both orders and with an interior anchor. Check the answers, row eliminations and coefficient visits. At local revision `fff52579` a chain anchored at its start took 69, 218, 966 and 3,992 eliminations in one order and 15, 31, 63 and 127 in the other. The existing independent-call test exercises a different shape. Bound the work on this fixed-width family and retain exact rational and domain checks. Avoid rerunning settlement over the whole request after each deduction.

## 6. Stage 3 — Project histories of persistent fields

**Objective:** Obtain a field's own T-list as an ordinary constrained history of the corresponding occurrences in the containing object's history. No generic map operator is required.

### 6.1 Resolve the access route before committing syntax

Use existing grammar and occurrence navigation wherever possible. The design goal is to be able to refer to a persistent field of a thing and request its history, or request that field's history from the containing lifetime.

A desirable model-level spelling might look like `thing.location^T` when `thing.location` denotes the *enduring field*, not a particular field-state, or an ordinary named projection such as `location-history(history)` where the definition can express the proved correspondence. These are illustrative API goals, not verified runtime spellings. Existing `^T` on a selected S-state or field-state must continue to mean its represented support, and existing `.word` descriptive selection must retain its established behavior. An external-property path (`^word`) may be useful as a model-defined name for a history, but must not become an implicit magic mapping or equate the property with its bearer.

Codex should inspect the existing providers and terminology, choose a route already supported or naturally expressible under the agreed semantics, and document it with examples. If there is no coherent existing route to name the persistent field or expose its lifetime, propose the smallest alternatives for discussion before changing grammar, established navigation semantics, or adding reserved words. The first two stages need not wait for that decision. No new punctuation is authorized by this document.

Pause before implementing Stage 3. Agree with Bruce on one executable positive model proving persistence and a negative model with identical observed readings that lacks that evidence. Decide how a source-record relationship and a projected-history listSpec bind their respective neighbors, which model occurrence owns a projected constraint after the creating request is released, and how a later conflicting source write is checked. Test that conflict in a fresh request and verify zero publications. Treat sparse reads and sparse writes as separate cases.

Candidate for that decision: within one represented subject history, a required, unique scalar slot in an explicit state listSpec could establish the same *role* at successive supports. The following two inputs already normalize to the same readings. Only the first supplies the proposed evidence.

```proteus
{T {x:_ d:_}| {x:1 d:0} {x:3 d:2}}
{T {x:1 d:0} {x:3 d:2}}
```

Each line is a separate model. CLIP prints the same closed history for both. Stage 3 would have to retain or recover the first model’s checked role obligation after normalization and request release. Reparsing the plain printed observations alone supplies no such evidence. A named state shape also works in the current normalizer: define `#sample={x:_ d:_}` and use `{T sample| {x:1 d:0} {x:3 d:2}}`. The related open outer model `#track={T {x:_ d:_}| ...}` applied to a closed literal currently needs an occurrence-width proof. Use the inline or named state shape as the positive test. Even if this rule is adopted, the enduring role “current driver” would not establish that the same person fills it at different times. Optional slots, replacements, ambiguous matches and independently rooted field histories need further evidence. This candidate awaits a decision.

### 6.2 Representation and requirements

For the first supported case, take a known containing history with persistent single-valued fields present at one represented support per state. Model-established corresponding fields are aligned by that support. This gives a deterministic correspondence without independently guessing a match by time or index.

- A projected field history is a distinct view container, not a clone of the field values and not a second evolution process. Its represented members refer to the exact original field occurrences with their retained qualifications, constraints and source contexts.
- Retain the containing history, field role/persistence evidence, and the correspondence needed to translate a projected member demand to its source occurrence. There is no requirement to allocate a copy of every state or a parallel identity graph.
- For a field present in all L represented states with one corresponding occurrence per state, the projected history has L members. Empty and singleton histories have zero and one member respectively. A known count may establish a sparse layout; do not materialize the whole history just to project its count or a selected member.
- If the containing endpoint is not established, retain an open field history unless other valid evidence establishes its endpoint. No invented continuation, timestamp, or state merely because a field view was requested.
- Different fields of the same state share support, not state identity. Source-field identity and persistence must survive repeated access, aliases, slices and normalization; a projected member selected through two routes refers to the same original occurrence when the correspondence proves it.
- If persistence, layout or temporal alignment is ambiguous, keep the result partial or explicitly unsupported as appropriate. Do not silently align unrelated histories by equal length, matching spelling, equal readings or equal numeric index.
- Preserve ordinary nested temporal histories and finer-grained field histories. Do not flatten a field's own independently represented T-level or equate it with the containing state's support without evidence. General time-rooting, retiming and many-to-one cross-level alignment remain deferred.

### 6.3 Acceptance tests

Use the final documented access form, not an invented parser spelling. These are **proposed semantic tests**, not previous CLIP results.

Given one modeled persistent object with the three S-states:

```proteus
{T {x:1 d:0} {x:3 d:2} {x:6 d:3}}
```

with proved corresponding field roles, projecting the whole x history establishes readings `{T 1 3 6}` and projecting the d history establishes `{T 0 2 3}`. Preserve the one-member view `{T x:3}` for the selected x field-state from §3.5. These have different scopes.

Test also:

- Select the second x-history member and the x part of the original second S-state; check original occurrence identity/provenance and shared constraints, not just matching output strings.
- Constrain an unknown projected x member to 3 and observe the same original field become 3. Supply a conflict through another view and reject it. Use a known source with distinct occurrences that happen to have equal values to test that no alias was fabricated.
- Read a pair of corresponding x and d occurrences and verify their shared containing temporal support but distinct field identities. Check begin/end witnesses as appropriate; printed `NULL:` alone does not prove identical boundaries.
- Two independent things with equal histories and identical field names have distinct field histories. Constraints applied to one do not alter the other.
- A missing/optional role, uncertain persistence, a nested independent T-list, a same-named unrelated part and an incomplete/open source must not cause speculative alignment.
- Embedded spans, full requests and selected-member requests must use the same correspondence evidence. Test bounded sparse history access and demand the selected field without gratuitously normalizing unrelated fields or the entire suffix.
- For a whole projection retain the source cursor across members. On the same baseline, selecting each index afresh took 152, 560, 2,144 and 8,384 position visits at lengths 16, 32, 64 and 128. Check linear visits at fixed record width and nesting depth, then vary record width separately. Measure count-only, single-member and whole-history demand separately, including wrappers allocated, positions inspected and any genuine predecessor dependencies. A count-only request with an established extent needs no member wrappers.

## 7. Stage 4 — ListSpecs on alternate field histories and coupled inference

**Objective:** A listSpec on one field's history constrains the containing object and other persistent fields through ordinary model relationships. This is the reason for Stages 1–3.

### 7.1 Test model, mathematically specified

For a one-dimensional history sampled at uniform unit intervals, define a backward first variation and a backward second variation:

```text
For i = 1 .. L-1:   d[i] = x[i] - x[i-1]
For i = 2 .. L-1:   c[i] = d[i] - d[i-1]
```

Here the indices are zero-based mathematical coordinates, not Proteus item indices. The implementation should use existing arithmetic, model definitions, and temporal/structural correspondence. There is no need for a built-in derivative or variable-length mapping function.

The two relationships are constraints, not one-directional assignments. Observations can be supplied through any of the field histories. In particular, a constant listSpec on the applicable second-variation span should constrain the location field without a separately authored location recurrence.

**Boundary convention for this test:** The backward variation is associated with the later state of its source neighborhood. It is a discrete difference, not an assertion of an instantaneous physical derivative. Do not require d[0] or c[0], c[1] to have numeric values from nonexistent predecessors. Preserve the original containing history and exclude the inapplicable prefix from the respective difference-domain constraints, using existing span/model scope. It is permissible to use a separately marked boundary placeholder in an explicit test fixture, but never infer zero by default or let the placeholder participate in an invalid second-difference relationship. If earlier states actually exist in a wider history, a scoped view may acquire them; distinguish absence from unknown availability. For a physical rate, time separation must be supplied separately and be nonzero (positive in the forward-time test).

### 7.2 Main acceptance case

Supply a containing five-state history with three persistent fields (`x`, `d`, `c`), two location anchors at states 1 and 3, and a listSpec of constant 1 on the valid second-variation field-history span. All other relevant readings begin independently unknown. Use `%?` where required by the current retention semantics.

```text
                  state 0   state 1   state 2   state 3   state 4
Given x:             ?         3         ?        10         ?
Given d:             -         ?         ?         ?         ?
Given c:             -         -         1         1         1
```

Required result, by exact inference:

```text
x:                   1         3         6        10        15
d:                   -         2         3         4         5
c:                   -         -         1         1         1
```

The x and d fields should remain inspectable in the original S-states as well as through their projected histories. The valid d and c spans, when viewed separately, have the readings `{T 2 3 4 5}` and `{T 1 1 1}`. Their corresponding positions and supports must still be tied to the containing history. A shortened valid-difference view need not be equated with the whole field lifetime.

The table gives answers to explicit demands. Separately request a single location and verify that the engine can preserve the remaining co-histories symbolically. Then request a valid difference span and check its readings and provenance. The table does not require eager publication of every inferred field.

Do not implement this as an explicit five-element arithmetic special case or supply the answer through a separately authored recurrence. Use the same repeated field relationship for all applicable states; the second-variation listSpec and supplied anchors are the independent information.

### 7.3 Additional end-to-end acceptance cases

| Case | Given | Required outcome |
|---|---|---|
| Forward variation | All x values 1, 3, 6, 10, 15 | Infer all valid d and c values. |
| Integration | Complete valid d history 2, 3, 4, 5; x[2]=6 | Infer x and c, including earlier and later locations. |
| Two initial anchors | x[0]=1, x[1]=3; constant c=1 | Same complete trajectory. |
| Two interior anchors | x[1]=3, x[3]=10; constant c=1 | Same complete trajectory. |
| Insufficient information | x[0]=1; constant c=1 | Partial, with the first variation still free. No guessed trajectory. |
| Contradictory information | x[1]=3, x[3]=10, x[4]=16; constant c=1 | Rejected. |
| Fractional trajectory | x[0]=1/4, x[1]=3/4; constant c=1/2 | x = 1/4, 3/4, 7/4, 13/4, 21/4; valid d = 1/2, 1, 3/2, 2. |
| Negative variation | x = 7, 4, 0, -5 | Valid d = -3, -4, -5; valid c = -1, -1. Signed linear quantities must not wrap inadvertently. |
| Different lengths | At least L=0,1,2,3 and a longer finite list | Respect boundary applicability and actual extent; no fabricated neighbors or special fixed-length implementation. |
| Isolation | Two independent modeled objects with the same initial values | Inference on one does not bind the other. |

For insufficient information, it is acceptable for unrelated known facts to remain known in a partial result. For a contradiction, do not overwrite supplied observations. Test source-first, derived-first and demand-first orders, including applying an observation through a projected field-history member rather than through its original S-state.

## 8. Regression and implementation guidance

The earlier November 30 work passed 22 CLIP probes, including fixed-length alternate histories, rational inference, shared-reference inference, contradictions and numeric-model composition. Do not trade that general capability for a new specialized pathway. See `Proteus-alternate-history-inference.md` if available; the key reproductions and goals are repeated here so this plan can stand on its own.

Retain at least these controls:

```proteus
{#f(x)={%x %x=3} f(_)}
{#f(x,y)={%x %y **(%x +(%y))=7 **(%y -(%x))=1} f(_,_)}
{#inc(x)=**(%x +1) inc(inc(3))}
{#f(x,y)={(%y = {T %x})} f(2,{T 2})}
```

Each line is an independent request, not one multi-infon CLIP input. Required outcomes: `{3 3}`, `{3 4 7 1}`, 5, and compatible temporal parameter correspondence respectively.

Fixed-length alternate history control (previously executed successfully):

```proteus
{
    #difference(a,b)=**(%b -(%a))
    #differences-five(x)={T
        difference(%x@[1],%x@[2])
        difference(%x@[2],%x@[3])
        difference(%x@[3],%x@[4])
        difference(%x@[4],%x@[5])
    }
    #differences-four(d)={T
        difference(%d@[1],%d@[2])
        difference(%d@[2],%d@[3])
        difference(%d@[3],%d@[4])
    }
    #coupled-five(x,d,c)={
        (%x)
        (%d = differences-five(%x))
        (%c = differences-four(%d))
    }
    coupled-five({T %? 3 %? 10 %?},
                 {T %? %? %? %?},
                 {T 1 | _ _ _})
}
```

Required: complete histories with readings 1,3,6,10,15 / 2,3,4,5 / 1,1,1. This demonstrates already-working value inference with explicit list correspondence. It does not establish the new persistent-field-history projection.

### Suggested source and test entry points

Inspect these in the current checkout rather than assuming line numbers or class internals have remained unchanged:

- `WorldManager.dog`: scalar/numeric composition, linear-reading witnesses, record and list correspondence, selection, constraint publication/resumption, listSpec coverage and acquisition integration.
- `WorldTemporalAcquisition.dog`: acquisition of temporal member requirements and retention.
- `WorldTemporalViews.dog`: represented supports, `^T`/`^S` conversion, boundaries and temporal-parent providers.
- `WorldTemporalProduction.dog`: counted/open history generation, demand and predecessor acquisition.
- `WorldRecurrenceProjection.dog`: existing specialized projection route; preserve its scope and avoid using it as an artificial general field-history implementation.
- `infonList.dog`, `Proteus.Lib.dog`: POV/view maps, reference aliases, occurrence/identity registry, repetition and temporal support records.
- `Tests/temporalViewTests.tst`, `Tests/embeddedNeighbourTests.tst`, `Tests/wordArgumentTests.tst`, `Tests/linearReadingTests.tst`, `Tests/orderedJoinTests.tst`, `Tests/rationalScaleTests.tst`, and existing compiled CodeDog tests of temporal records and retention and recently added inference regressions.

Design references:

- [Proteus language reference R06–R10](https://github.com/BruceDLong/Proteus/blob/main/Docs/Proteus-Language-Reference.md#r06).
- [Normalization decision log, D116 and D117](https://github.com/BruceDLong/Proteus/blob/main/Docs/Design%20Docs/normalization-design-decisions.md#d117-part-views-within-represented-temporal-states).
- [Temporal semantics working document](https://github.com/BruceDLong/Proteus/blob/main/Docs/Design%20Docs/Proteus_Temporal_Semantics.md). Earlier design examples may contain obsolete spellings or proposals; prioritize current decisions and verified behavior.

### Implementation priorities and non-goals

Use the existing occurrence, view, correspondence and dependency machinery. Keep evidence for why a field persists and why its projected position corresponds to a particular source occurrence. Do not add a new independent graph of copied field values. The details of the algorithm are left to Codex.

Preserve lazy selection, existing streaming/waiting/cancellation behavior and transactional publication. Use ordinary CodeDog assertions and work counters to check identity, support, binding environment and dependency behavior beyond CLIP's textual output.

A known fixed layout should permit targeted projection with work related to the demanded members and the proof of their correspondence, not automatically to the entire logical history. For large or open histories, do not promise direct evaluation when the source's own model needs preceding evidence. General closed-form recurrence acceleration and efficient global linear solving on arbitrarily large histories are separate optimization tasks. Avoid introducing quadratic rescans when an existing sparse or incremental mechanism suffices; report measured costs rather than claiming unverified asymptotic improvements.

**Explicitly excluded:** new grammar or changed operator meanings, built-in derivatives/integrals, exponent-based list syntax, a separate general map language, changes to singlet decomposition, general nonlinear solving, automatic alignment of independent histories, and general multiresolution physical time. Do not replace the existing numeric evaluator with a singlet evaluator. If a substantial change to semantics or syntax is truly needed, document the smallest concrete blocker and proposed decision for discussion first.

## 9. Implementation order and completion report

Proceed in separable increments:

1. Reproduce the baseline; repair named temporal field navigation and arithmetic.
2. Repair listSpec instantiation/acquisition and inverse propagation through successive fields.
3. Agree on the positive and negative persistence cases in §6.1 before implementing field-history projection. Then establish the correspondence and document its access route.
4. Demonstrate listSpecs on field histories constraining the original model in both directions, with the acceptance cases above.

A successful implementation should let the physical modeling work continue without having to design exponential lists or a new mapped-list syntax first. These other ideas remain available for later singlet-theory work.

For each increment, report the exact revision, source and fixture changes, the original and new CLIP results/diagnostics, compiled CodeDog checks of occurrence identity and support, relevant regression outcomes, and remaining partial/unsupported cases. Record any new design decisions and reconcile the language reference with the verified behavior. Preserve unrelated work and pre-existing failures rather than silently rewriting old expectations. Regenerate/build and restart CLIP only through the normal approved development workflow after the checks succeed. Provide a small executable Proteus demonstration using the final field-history access form so we can reproduce the end-to-end experiment from ChatGPT.

### Stages 1 and 2 verification

The [field-history fixtures](../../Tests/fieldHistoryTests.tst) exercise whole and selected reads, forward and backward navigation, the repeated listSpec, exact fractional inverse inference, free operands and conflicting observations. The compiled `unit/fieldHistory` cases check source occurrences across successive requests and count work. The 29 fixtures, three compiled field-history checks and 38 existing alternate-history cases passed. The complete suite reported one failure in 1,144 tests, the existing `merge/dots/align4b` open-span alignment case.

| Represented readings | 16 | 32 | 64 | 128 |
| --- | ---: | ---: | ---: | ---: |
| Connected chain, interior anchor, eliminations in either row order | 15 | 31 | 63 | 127 |
| Same chain, coefficient visits in either order | 202 | 410 | 826 | 1,658 |
| Selected inverse, observed repeated recipe, witness comparisons before indexing | 240 | 992 | 4,032 | 16,256 |
| Same request, witness comparisons with the ordinary parent occurrence indexed | 31 | 63 | 127 | 255 |
| Whole two-field repeated listSpec, correspondence positions | 62 | 126 | 254 | 510 |
| Last repeated field alone, correspondence positions | 40 | 56 | 88 | 152 |
| Last repeated field alone, frames | 19 | 19 | 19 | 19 |

On this fixed-width family the last selection still walks to the requested record by ordinal. The number of evaluation frames stays constant. Repeating that ordinal walk separately for every field-history member would sum the prefixes and turn quadratic. Section 6.3 requires a retained cursor and a separate scaling test for Stage 3. Arbitrary affine systems can still create dense rows during elimination. These counts measure work on the specified families and exclude the bit cost of exact rational arithmetic.

The rebuilt CLIP service (WorldManager 0.8, CLIP 0.9, December 1 at 14:48:57) returned the expected outcomes on 14 standalone probes. The named backward difference produced 2 and 3, and the selected named predecessor returned `d:2`. The repeated listSpec produced 2, 3 and 4, and a conflicting zero rejected with `Incompatible scalar values`. Both explicit and repeated observed differences determined the requested last location as 6. The earlier location selected before its anchor returned 1. A free requested location remained partial, whereas a known location with feasible free siblings returned 3. The D117 control still returned `{T x:3}`.
