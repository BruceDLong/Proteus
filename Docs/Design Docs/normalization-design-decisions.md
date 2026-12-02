# Proteus4 normalization issues and design decisions

The design discussion proceeds from the meaning of normalize and its solving loop through lists, intersections, definitions, and rules. Each choice must explain its streaming behavior, computational cost, alternatives, and justification. Semantics should be expressed through graph relationships, with optimizations justified by theorems.

This is the issue agenda and decision history. The companion [consolidated design](normalization-design.md) contains the resulting contract. The framework audit (`Historical/normalization-framework-audit.md` in Git history) supplies implementation evidence and proposals; its recommendations are not automatically accepted decisions.

Created 2026-10-10; updated 2026-10-11. Current issue: **D04, intersections and finite alternative domains**. D02 establishes directed acquisition, completion, and continuation without restart. Exact leaf and list interfaces remain under discussion, followed by intersections and definitions. D01 planning design is deferred until intersections and definitions have been considered. Develop the request contract alongside those examples. “T-rules” covers both theorem/transformation rules and temporal/T-list rules, as clarified in this discussion.

## Discussion order

| Issue | Question to resolve | Concrete result of the discussion |
| --- | --- | --- |
| D02 | What is one step of the solving loop, including leaf wrkList relationships? | Execution unit, dependency and publication rules, and a worked scalar trace. |
| D03 | How do lists, listSpecs, and sparse lists participate? | Shared list relationships, correspondence rules, and expansion limits. |
| D04 | How do intersections compose with leaf and list solving? | Pattern/input/result relationships and an account of alternatives and partial results. |
| D05 | How do definitions participate in all the above? | Declaration binding, instantiation, correspondence, and proof reuse. |
| D01 | After intersections and definitions, when is planning useful and where should it occur? | Counterexamples to the obvious strategies, request contract, and a justified planning boundary. |
| D06 | How are rules and temporal situations represented in normal form? | A matrix of situations and a rule representation with explicit premises and conclusions. |
| D07 | How are rules found, matched, and applied? | Search, indexing, direction, guard, cycle, and cost policies. |
| D08 | Do %rules, concatenation, and other constructs follow from the design? | Composition examples and a list of any genuinely missing primitives. |
| D09 | What counts as a justified optimization? | Equivalence obligations and a graph-only extension exercise. |
| D10 | Does the complete design work, and what old machinery can be removed? | End-to-end traces, complexity checks, and a replacement/deletion sequence. |

Issue IDs remain stable even though the discussion order has changed. Streaming and Big-O are part of every issue, not topics deferred until D10. During D02–D05, collect cases where the obvious strategy is inapplicable, fails to make progress, or does unnecessary work. Those cases are the input to D01; they do not require designing a planner in advance. A later example may expose a gap in an earlier choice; record the revision rather than introducing an undocumented exception.

## How each decision is recorded

An issue is **open** until a choice is made. A **deferred** issue is open but waits for specified prerequisite discussions or evidence. A **proposed** choice has an argument but is not settled. An **accepted** choice states the contract and its reason. A **superseded** choice retains its history and points to its replacement. Implementation and validation status are separate from decision status.

Each completed entry records:

- The question, chosen behavior, date, and the discussion or evidence that settled it.
- The graph representation and one worked solve, including the normal form before and after.
- The reason for the choice, alternatives considered, and why they were rejected or deferred.
- Streaming behavior: partial input, relevant late information, closure, invalidation, and result delivery.
- Complexity: workload variables, assumptions, worst-case and incremental work, memory, and unavoidable output cost.
- Justification: semantic premises, proof argument or counterexample, and tests or measurements. A passing example is not a proof of general equivalence or complexity.
- Consequences for the consolidated specification, existing behavior, and code that becomes unnecessary.

When a decision changes, update the specification and this history together. Distinguish a changed semantic choice from an implementation that has not yet met the choice. Existing unresolved topics in [open-questions.md](open-questions.md) remain open unless explicitly resolved here; do not create contradictory resolutions in the two documents.

## Common evaluation questions

For every issue, establish what is known, unknown, contradicted, provisional, or waiting for relevant input. Distinguish an unfinished parser input, explicit open syntax, implicit open membership, and a closed structure with unknown values. They need not have the same completion or absence rules.

Ask what can proceed before the rest of a stream arrives and which link or newly available edge continues a blocked deduction. Ordinary normalization learns more about mathematically immutable infons; it does not treat each publication as a mutation requiring a restarted goal. Exceptional semantic changes trigger a new goal explicitly. Specify those triggers where relevant, including what consumers observe. Do not make a global stream-end wait the default answer to a local question.

Use these complexity variables where applicable:

| Variable | Meaning |
| --- | --- |
| N, E | Materialized nodes and relevant relationships inspected for the request. |
| L | Logical list extent, potentially enormous or unknown. |
| S, A | Compressed spans/templates inspected and distinct occurrences demanded. |
| C | Candidate matches considered. |
| F, P | Rule firings and queued operations, including repeated or stale work. |
| U, K | Input publications and dependencies/support records affected by a publication. |
| O | Output facts or occurrences that must actually be produced. |

State additional parameters for branching, recursive rules, and numeric bit length when they matter. Separate the cost of finding a route from matching, applying it, repairing support, and proving completion. A priority queue may add logarithmic queue cost; a fast queue does not remove repeated semantic work. State worst-case bounds separately from amortized claims, and justify the latter over a specified sequence of updates.

Compare finite fixed-schema records, overlapping requests, repeated unchanged requests, sparse spans, growing streams, ambiguous matches, and recursive rules. A scan over finite records may be linear under explicit assumptions; that does not establish linear complexity for arbitrary inference. Materializing O output items necessarily costs at least proportional to that output. Merely asking about a sparse list header should not incur work proportional to L.

## D01 Normalize contract and planning

**Status: planning design deferred until D04 and D05 have been considered, by user decision on 2026-10-10.** The earlier agenda put this first; this decision supersedes that order. Develop the meaning of normal form and request scope alongside the solving examples, without requiring an advance planning architecture.

**Reason:** many tasks have an obvious strategy. For `_ = 5`, copy the supplied value into the unknown and update the required flags. For ordinary compatible list merges, propagating through both or all lists from start to end is the baseline strategy to examine. These examples motivate a cheap common path; they do not prove that every list operation should scan all members.

Before choosing a planner, record concrete definition and intersection cases in which the baseline strategy fails or is suboptimal. For each case state the input and requested result, what the baseline does, why it is insufficient or expensive, the alternative, and whether the need for that alternative is detectable cheaply before starting. Distinguish a contradiction, a wait for relevant streaming input, a lack of an applicable strategy, and excessive work.

**Options reserved for that discussion:** planning at the start of normalize; planning when a subgoal is initialized; or planning after the obvious strategy fails or proves inadequate. Reusable compilation and local preparation of an atomic write are separate mechanisms whose costs also need accounting. No location, trigger, or planner representation is chosen now.

**Reference implementation observation (before the replacement):** `GraphNormalizer.normalize` binds the target and submits a root goal. The runtime calls `beginSearch`, creates a session, and the worker enters `advance`/`follow`; there is no separate complete-request planning pass. Definition application can prepare a local `ProteusDefinitionPlan` within solving. Sources: [entry points](/home/bruce/devl/Proteus4/GraphFoundation.Lib.dog:103), [runtime submission](/home/bruce/devl/Proteus4/graph/GraphSearch.h:927), [search initialization](/home/bruce/devl/Proteus4/graph/ProteusGraph.h:985), and [definition plans](/home/bruce/devl/Proteus4/graph/DefinitionApplications.h:788). This observation does not choose the replacement design.

**Streaming and cost:** a complete advance plan must define its boundary on open input. Compare the cost of detecting an exceptional case and planning against the work saved, including work already spent on a failed baseline strategy. Charge revisions and discarded plans. Compare first-result latency, repeated or overlapping requests, and updates to premises. A streaming wait alone is not evidence that a different reasoning strategy is needed.

**Worked cases:** a literal; a fully expressed state; the same state obtained from a definition; a single requested field; whole state; an unfinished stream; and the counterexamples collected during D02–D05. Show when each returns useful information and what it still owes.

## D02 Solving loop and leaf work

**Status: partly accepted, 2026-10-10; numeric completion clarified 2026-10-11.** The decisions below settle progress, default stopping, subscriptions, and the role of the virtual graph. Exact interface operations, the complete matching rules, and list/intersection composition remain to be specified. Planning remains deferred under D01.

### D02A Acquire the requested facts without mandatory intermediate copies

**Accepted.** The goal identifies the facts needed by its target. For a scalar or string, these can include a value compatible with its requested size and type. The solver may follow virtual relationships to obtain those facts without filling every intermediate infon. It need not solve every unknown reachable from the target.

For `_ = 5`, direct transfer remains the obvious operation. For a chain such as `_ = (*10+_ = 5)`, examine the actual relationships and qualifications: do not require a publication at every intermediate node merely to advance the traversal. Preserve the intermediate size and any restrictions that govern what can reach the outer target. This is not a declaration that every chain can be flattened.

**Reason and alternatives:** filling each intermediate infon retains partial results directly in the model, but can repeat definition evaluation and clutter sparse spans. Always filling every stage is not the default. Always discarding intermediate results is also not required: useful partial answers such as oneOfs, ranges, or lists of ranges can remain in the model. Decide which facts must be published from the requested result and semantic relationships, not from a requirement to store the traversal cursor in infons.

### D02B Finish the goal when its requested facts are established

**Accepted.** In the default mode, once A has the requested compatible value and other facts needed for that goal, stop searching for A and cancel its remaining routes and subscriptions. A completed result is not reopened merely to explore additional possible proofs or to check global coherence. Completion of A does not cancel work still required by other goals.

An asserted identity supplies a route; it need not be converted into an exhaustive test of all alternative sources. Compatibility and prerequisites required to use the selected relationship still matter, and an encountered contradiction is not a valid result. A separate coherence/debug mode may try multiple strategies and compare their results. Its extra work is explicitly requested, not part of every ordinary normalization.

A completed infon can retain `isNormed` to make repeated normalization return without creating goals. The parser may establish this for an already complete literal with given type, size, and value; known size is sufficient in this example, not universally necessary. D02F specifies numeric completion when size remains unknown. The precise flag test must reflect the requested completion scope and the parsed relationship structure; a token's known payload alone must not accidentally certify an enclosing unfinished expression. Work out the exact flags with the leaf cases rather than inventing them here.

**Reason:** a known answer to the requested question does not benefit from restarting or repeatedly searching for the same answer. This narrows the earlier agenda's broad completion discussion: default acquisition and exhaustive coherence checking are distinct operations.

### D02C Continue at the waiting link and never reset a live goal

**Accepted.** Infons are mathematically immutable. Parsing and normalization reveal information about them. If a promising link cannot yet supply what is needed, subscribe at that link and retain the local continuation. Other useful work or semantically permitted alternative routes may proceed. An arrival resumes that continuation or exposes a new edge; it does not clear visited work, conclusions, or the goal's strategy and begin again.

The graph manager has no semantic operation for clearing and restarting a goal. Renaming a whole-goal replay to “continue” would not meet this decision. A goal may finish, reject a route, wait, continue, or be cancelled. Exceptional changes of meaning or state are handled by an explicit semantic trigger creating a new goal, not by resetting the old one. The precise event and ownership API remains open.

**Reason and alternatives:** retain the benefit of monotonic progress without forcing every search step to become a model copy. Restarting passes or whole goals after ordinary publications are rejected for the replacement design. This differs from the current `resetTask` path in [GraphSearch.h](/home/bruce/devl/Proteus4/graph/GraphSearch.h:520); it is not an assertion that the implementation already satisfies the decision.

### D02D Preserve relationship structure and prune completed work

**Accepted.** The POV interface exposes the semantic virtual graph and controls removal of fully merged RHS work. In the user's flat asserted `A=B=C` case, if B supplies everything A needs and the interface establishes that the remaining RHSs add nothing useful to A, A can complete and those redundant work entries can be removed. No intermediate copy is required just to justify taking the route.

**Clarified 2026-10-11:** parentheses usually do not change the result of ordinary `A=B=C` versus `A=(B=C)`. Do not impose a separate solving strategy merely because the parser represents a group. The important distinction is a type-changing relationship such as `A==(B=C)`: C may have a different type from A, so its type cannot be applied directly to A by flattening the chain. Preserve the qualifications and prerequisites that govern the transformation. The existing `unit/graphText/identityInSource` case in [ProteusTests.dog](../../ProteusTests.dog) exercises `{*3+$ *4+$} == ($ = 'CatDogs')`, expecting `{'Cat' 'Dogs'}`. It currently uses the checkpoint engine and must be ported with the real tests; it is not evidence that the scalar replacement already supports this case.

Stopping A's search and proving a work entry removable are distinct decisions. A completed scalar goal does not by itself erase a nested or qualified relationship that still carries meaning. The interface may discard fully represented pending work while retaining any identity or context still needed by other uses. Removal from one wrkList is not deletion of a source infon used elsewhere. Exact consolidation criteria for each relationship belong with the leaf, list, intersection, and definition rules. Current RHS consolidation (`Historical/rhs-consolidation-results.md` in Git history) is implementation evidence, not the chosen limit of the new design.

### D02E Partial answers and print reload

**Accepted scope clarification, 2026-10-10.** Print/reload resumption is not a requirement. A live goal may keep its traversal and subscription state in memory; no serialized continuation or infon at every intermediate step is required. Useful partial answers may still be represented by infons, including oneOfs and ranges. Semantic output and transient execution state have different purposes.

### D02F Numeric completion with unknown size

**Accepted, 2026-10-11, from the user's clarification.** For ordinary numeric normalization, once the value is established and the given idents are exhausted, the infon can be marked `isNormed` even though its size remains unknown. Applicable type constraints and the prerequisites of the used relationships still govern acceptance. Explicit unknown size does not create an obligation to discover a size. Named range types such as `rot` illustrate this rule; the implementation must not special-case that name.

Exhaustion is established by retained source cursors and attempt outcomes, not by rescanning the wrkList. A required ident still being parsed or normalized is pending, not exhausted; retain its local continuation. Relationships already fully accounted for need no further search. This does not require an exhaustive coherence pass or exploration of every reachable definition. Do not create a subscription merely because the size slot is unknown.

Keep any known size or range constraints. Do not fabricate a size or equate range bounds with infon size. An operation that explicitly needs size has a stronger obligation: ordinary numeric `isNormed` alone cannot satisfy it. This decision does not certify an unfinished list or containing expression.

**Reason and alternative:** low-level numeric infons often have no discoverable size, and some intentionally leave it unknown. Requiring both size and value would prevent normal completion and invite useless search. Completion describes the settled work for the request, not full knowledge of every attribute.

**Effect on earlier guidance:** this explicit decision supersedes the instruction in [AGENTS.md](/home/bruce/devl/Proteus4/AGENTS.md:178) not to relax `isNormed` for unknown sizes, for the numeric case specified here. The engine has not been changed by this design decision.

### D02G Exhaust parsed work and continue requested links

**Accepted, 2026-10-11, from the user's clarification.** Once parsing of the relevant infon is done and every current wrkList member has been tried, the given work is exhausted. The list need not be empty: meaningful or unresolved relationships may remain stored. Further items in ordinary normalization come from requests for other graph links. Track those requests and their pending continuations; a required pending result is not exhausted just because the current wrkList cursor has reached its end.

Do not subscribe to unspecified future additions after parsed work is exhausted. A requested link delivering facts or another relationship continues the affected attempt, without resetting the goal or rescanning the tried prefix. An unknown result with no pending requested links can be reported as partial; a required requested result still in flight is waiting. Ordinary numeric completion still follows D02F.

**Reason and cost:** parser completion, retained traversal position and the outstanding link requests supply the needed evidence. An empty global queue or an empty wrkList does not. Maintain these records as work proceeds so checking exhaustion does not introduce another traversal. Charge arrival work to the affected continuations and newly exposed relationships.

### D02H Return a handle and defer sharing across sessions

**Accepted direction, 2026-10-11.** Normalize continues to return a handle. The caller can inspect its status or mode and its result without depending on solver frames. The replacement returns `WorldRequest`, with `status()`, `complete()` and `result()`; runnable work drains synchronously and parser completion can continue a waiting request. Status distinguishes completion, partial information, waiting, rejection, unsupported work, cancellation and errors. This does not freeze the present field names or prescribe a new status layer.

Agent retains session ownership under G07. Sharing deductions among sessions is deferred until a demonstrated need arises; it is not a prerequisite for streaming or the engine cutover. Within a session, cancellation must still respect other callers that use shared work. Closing one session must not close another.

**Reason:** the handle already provides the caller's point of access to a normalization request. Local continuation can develop behind that boundary without adding cross-session ownership and context machinery now.

### D02I Recover the detailed scalar contract from fixtures and reference code

**Implementation clarification, 2026-10-11, following the user's instruction.** This architecture document is not a complete language-semantics specification. Preserve established fixture expectations and consult the reference implementations for details. Their execution architecture, caches and restart protocols are not requirements on the replacement.

For the admitted closed, context-free positive scalar fragment, all of a leaf RHS's type/size/value facts can be checked and represented without keeping that work entry. An unknown value supplies no extra value constraint. This is why `10 = _`, `_ = _`, and `? = $` print as `10`, `_`, and `$`; the last two still have unknown values and stay partial. A successful qualified scalar match likewise discharges the test without asserting identity to its source. Retain nested expressions/constraints until their own consolidation conditions are established. Pending parser input, nominal/contextual facts and temporal declarations must not be mistaken for empty scalar evidence.

The reference evidence is Proteus3 [planConsolidation](/home/bruce/devl/Proteus/Reasoner.dog:973), particularly `dcScalarUnknownWithoutConstraints` and `dcLiteralAlreadyConstrainsUnknown`, plus the unchanged `merge/directUnknown`, `merge/num`, `merge/str`, and `tUnknown` fixtures. The initial replacement harness's assertion that every unknown RHS must remain stored was an implementation restriction inconsistent with these fixture expectations; its replacement still asserts partial status and absence of `isNormed`.

Value acquisition also carries representation information. Proteus3 [DO_COPY](/home/bruce/devl/Proteus/WorldManager.dog:1420) copies the value's size mode; Proteus4 [scalar copy publication](/home/bruce/devl/Proteus4/GraphFoundation.Lib.dog:1090) preserves separately known numeric size, and [qualified scalar matching](/home/bruce/devl/Proteus4/graph/ScalarPredicate.h:97) uses the matched candidate's representation. Strict string acquisition copies counted/given form. Qualified numeric matching can print `3` after matching `*4+_ == 3` while retaining checked size 4. This is not permission to erase the size itself. Strict numeric value copying preserves given-size evidence from either operand, including an explicitly unknown source size. Learning size must also preserve the given form of an already known literal. A positive bounded unknown numeric RHS can supply size to an unknown target under `==`; it does not supply a value or make the result complete. The unresolved any view must remain any until type evidence is acquired; normalization alone must not turn `?` into an empty overlay. Likewise, keep an unresolved parenthesized expression as the partial result. Direct probes confirmed that the reference preserves `(_)` and `($)`; the replacement had incorrectly reinterpreted their bodies as `0` and an empty string. Type evidence alone is not a scalar value.

**Reference differences:** a 196-case positive scalar matrix is an audit, not an oracle for reproducing old defects. Proteus4 leaves equal numeric literal `==` tests pending; Proteus3 resolves `9 == 9`, consistent with the replacement's checked-match completion. The replacement also retains an explicitly learned width when printing an unknown string, where older code can print bare `$` despite having size evidence. These are representation/completion differences; no protected fixture expectation was changed.

**Reason and cost:** the first scalar implementation retained too much leaf work and copied too little representation information. Correct these at virtual POV access using already checked prerequisite facts. Do not add printer suppression, old representation receipts, intermediate writes or rescans to make text expectations pass. Source-preservation and internal-size assertions supplement the historical output fixtures. The [scalar follow-up](normalization-design.md#scalar-compatibility-follow-up-2026-10-11) records validation and limitations.

### D02J Separate scalar prefix evidence and exclusion proofs

**Implementation clarification, 2026-10-11.** A colon relates available prefixes; it does not equate endpoints. Preserve the target's known size and never acquire its missing size from the colon RHS. For strings, an unknown target with known integer width takes exactly that many available bytes. Insufficient text, fractional widths and negative widths remain partial without a write. With unknown target width, available text can be acquired but its endpoint remains explicitly unknown. Existing literal prefixes are compatible when their common prefix agrees, without truncating either literal. Whole qualified string matching still requires the whole available text, so it cannot silently truncate an unknown-end source.

Reference evidence: Proteus3 `mergeLooseStrings`, `looseStringPrefixesAreCompatible` and `shouldCopySize` in [Reasoner.dog](/home/bruce/devl/Proteus/Reasoner.dog:815); Proteus4 [matchText and matchNumeric](/home/bruce/devl/Proteus4/graph/ScalarPredicate.h:52); and its `graphQualifiedText` and `graphNumericRange/endModes` behavioral tests. The latter tests' old identity registry, subscription and cache assertions are not the new contract. The port preserves result, endpoint and source assertions; proved qualified mismatches use the replacement's existing `worldRejected` status, while missing proof remains `worldPartial`. A checked leaf can be discharged without asserting identity.

Strict scalar `!` constraints complement only proved comparisons. Distinct known type, size or value facts can prove a mismatch; missing required facts yield an unresolved comparison. A matching positive candidate is excluded; a proven nonmatch accepts the constraint without copying the candidate into the negative template. Equivalent negative templates are redundant. Non-equivalent exclusions remain conjoined; neither supplies a positive value. This follows Proteus4 [scalarConstraint](/home/bruce/devl/Proteus4/graph/ScalarPredicate.h:21) and the unchanged `merge/directAtomic` fixtures, with Proteus3's direct consolidation cases as a second reference. Numeric signed displacement comparison uses local extent evidence without writing either operand.

A negative template's literal describes what it excludes, not an acquired positive value. The current value-oriented completion request therefore remains partial for a negative target, even after an exclusion has been proved and redundant leaf work discharged. Qualified negative matching, negative expression templates and conjunction reasoning beyond equivalent direct exclusions remain later work. No claim is made that strict `!` proves all template or range semantics.

**Reason and cost:** express these finite relations at the virtual scalar access boundary. String frames carry a source reference and represented length, allocating a substring only at target publication. Prefix comparison costs the common length; whole comparison first checks lengths. Exclusion comparison is constant graph work plus scalar comparison cost. All new cases reuse the existing frame cursor and parser subscription; no additional solver, copied graph, cache, restart or intermediate publication is introduced. The [prefix and exclusion follow-up](normalization-design.md#scalar-prefix-and-exclusion-follow-up-2026-10-11) records validation.

### D02K Fold numeric expression operands through the retained frame

**Implementation clarification, 2026-10-11.** Numeric expressions use the same request stack and attempts table as supplied scalar relationships. The virtual graph exposes the expression's existing first/next operands before its wrkList. A frame holds the next operand and accumulated facts. Once an operand's prerequisites have been checked, its facts contribute to the expression; they are not copied back into that operand. Parser completion resumes at the pending operand with the prefix intact. Operand link consistency is checked locally, so a malformed cycle cannot make the scan run forever. Contextual aliases are checked before reusing an attempted view; the current item-keyed facts cache is valid only for admitted context-free scalar views.

Two finite arithmetic rules are recovered from Proteus4 [planConcat](/home/bruce/devl/Proteus4/GraphFoundation.Lib.dog:1338). A subsequent numeric operand with `fromContext` adds its value. Otherwise its known nonnegative size is the radix: `value = value * radix + nextValue`; known sizes multiply. Thus `(*8+4 *4+3)` gives `*32+19`. Missing operand values or radices stay partial, and mixed/string/list concatenation remains outside this slice. A conflicting outer size rejects the publication. Existing scalar displacement rules still distinguish an expression with an inferred known extent from one that learns its extent from an outer header; do not add unconditional modulo reduction.

Numeric value bounds are exact half-open intervals, with a point distinct from an empty interval and an unconstrained value distinct from either. A finite unknown numeric input followed by known additive offsets yields an interval. Interval width is not the expression's outer size: `*10+(*3+_ +2)` has size 10 and possible values in `[2,5)`. The outer size does not itself clip this explicit interval. Strict supplied constraints narrow by intersection; a qualified match of an explicit range requires containment, with partial overlap left unresolved. Missing RHS values are not fabricated from their sizes. Prefix relationships keep their independent endpoints as in D02J. Evidence comes from Proteus4 [NumericRangeAccess](/home/bruce/devl/Proteus4/graph/NumericRangeAccess.h:15), [NumericRange](/home/bruce/devl/Proteus4/graph/NumericRange.h:8), [matchNumeric](/home/bruce/devl/Proteus4/graph/ScalarPredicate.h:97), Proteus3 [evalForRange and mergeANDRanges](/home/bruce/devl/Proteus/Reasoner.dog:724), and retained language fixtures.

A narrowed partial range is published as the existing two-term Proteus expression `(*width+_ +offset)` with the target's independently known size. Sources and their operands stay unchanged. Fully checked numeric expression RHSs can be removed once their result is represented. The partial expression itself stores the remaining knowledge; no old valueExpression provenance or representation-receipt cache is needed for this monotonic slice. A body that already expresses the same interval and endpoint is kept intact, including grouped partial expressions. Repeated normalization may inspect a partial body in a new request, but it does not replace it with an equivalent allocation. Live requests still never restart.

**Reason and cost:** operand folding and exact interval arithmetic supply the required semantics without a recursive secondary normalizer or a planning phase. Each admitted operand/relationship is inspected once per request; each distinct scalar view gets at most one facts frame, after occurrence validation. Cost is O(V + E) graph work plus rational arithmetic/comparison cost. Only a changed requested interval needs two new model operands. Already represented partial ranges need no publication except discharging redundant work. Pending input preserves the fold and resumes locally. This is not a claim of linear general inference, inverse arithmetic, arbitrary numeric set operations or general intersection/list support.

See the [numeric expression follow-up](normalization-design.md#numeric-expression-and-range-follow-up-2026-10-11) for validation and remaining limits.

### D02L Borrow text pieces while folding string expressions

**Implementation clarification, 2026-10-11.** Closed positive string expressions use the operand frames from D02K. Each operand supplies its checked represented text, including a prefix obtained through `=:` or `==:`. Concatenation joins those texts in order. The expression counts the resulting bytes independently of the operands' declared or unknown sizes; a contradictory outer size rejects the target publication. Even a one-operand string expression can establish this counted size. Unknown text stays partial, unfinished parsing waits at the existing operand, and mixed or negative operand expressions remain unsupported.

This follows the string branch of Proteus4 [planConcat](/home/bruce/devl/Proteus4/GraphFoundation.Lib.dog:1362), its `graphFoundation/expressions/strings` and `rhs` cases, its qualified `graphText/concatScalarSource` case, and the unchanged `concat/simpleStr` and `concat/strCat` language fixtures. Reference probes also establish empty text, explicitly unknown operand sizes, declared operand widths that differ from their available payload, nested prefix operands, and the counted single-operand expression. String indexing remains the existing byte indexing; this work does not redefine Unicode width. For deeply nested parser-to-solver tests, use a leading `|` at each nested list/expression to specify an empty listSpec (`(| first second)`). This avoids repeatedly trying the first nested member as a listSpec candidate and lets the stress fixture exercise the real parser without changing its grammar.

A facts frame refers to borrowed text through a small shared tree. A leaf retains its source state; a concatenation retains its two source references and the represented length of its left branch. The containing facts retain total represented length, so a prefix is a bounded view without copying text. An iterative cursor visits the pieces in order for comparison or final publication, including prefixes ending inside a nested branch. Empty branches are skipped. No intermediate infon or growing string payload is written. Fully checked string-expression RHSs can be discharged when their text and endpoint are represented in the requested target, using the same consolidation rule as numeric expressions.

**Reason and cost:** repeatedly copying an accumulated string or flattening nested operand vectors would make simple nested concatenation quadratic. Each operand join instead allocates one small descriptor and reuses its children; scalar-fact copies share that descriptor. Each distinct admitted scalar view still uses one facts frame. Final assembly is linear in the represented tree occurrences visited plus output bytes, with amortized string append cost. Comparison visits only the required common prefix and can reject unequal whole lengths first. Shared text used twice must appear twice in the output. Exact length addition is checked before a join: a small shared graph can describe more output bytes than the length type can represent, which reports an error before publication rather than wrapping. This is not a global linear bound on arbitrarily many comparisons. The final-publication counters distinguish visited text descriptors and emitted bytes; streaming tests verify zero emitted bytes while waiting and unchanged operand/frame counts on continuation.

The engine retains no additional scheduler, planner, global text cache or restart path. Computed size expressions, list concatenation, text/list matching and general requested-link arrivals remain separate work. See the [string expression follow-up](normalization-design.md#string-expression-follow-up-2026-10-11) for validation.

### D02M Evaluate a supplied size expression through the same operand cursor

**Implementation clarification, 2026-10-11.** A scalar's computed size is a prerequisite on its endpoint. The virtual graph visits its existing size operands before its value operands and supplied identities. The frame records which slot it is visiting and retains the same operand cursor, accumulated facts, attempts table and parser wait. A slot transition is forward progress to a different stored expression; it never repeats a visited prefix. No synthetic infon, recursive normalize call or second evaluator is needed.

The checked **value** of the size expression supplies the owner's endpoint; the operand's own size, type and range width do not transfer to the owner's value. `*(10)+5` gives `*10+5`, and `*(*8+4 *4+3)+5` gives `*19+5` because the computed value is 19 although that operand expression has size 32. The established numeric operations and nested supplied constraints apply unchanged. The endpoint is available before signed displacement, value-expression size checking and outer relationships. Conflicts publish nothing.

For this slice, only nonnegative whole numeric results collapse to a size literal. Unknown, negative, fractional or nonnumeric size results remain expressed and partial, following Proteus4 [planConcat slot 1](/home/bruce/devl/Proteus4/GraphFoundation.Lib.dog:1379), `graphFoundation/expressions/computedSize` and `negativeSize`, and unchanged `merge/calcSize` / `merge/calcNegativeSize` fixtures. This does not impose a new rule on direct literal sizes or reinterpret negative sizes used by later selection semantics. An explicit unresolved size expression remains an obligation, unlike the bare unknown size allowed by D02F. Inverse solving from an owner endpoint back into its size expression is not implemented.

Publication replaces only the requested target's size state with a fresh numeric literal, removing its former operand links from that new state. Borrowed size states and operands stay unchanged. A computed endpoint can also be published with a partial value range, even when the value body already expresses the range. No old sizeExpression provenance cache or intermediate publication is restored. General link-arrival subscriptions, including the original computedSubscription test's later addRHS event, remain unported; parser completion uses the already supported continuation path.

**Reason and cost:** the existing fold already computes the required scalar value, so sharing it avoids duplicated semantics and traversal machinery. For the admitted acyclic context-free fragment, graph work remains O(V + E), including both slots and supplied relationships, plus exact arithmetic and text costs. Each distinct admitted view gets one facts frame, even when both slots refer to it; occurrence checks still precede reuse. A parser wait resumes at that operand with all earlier facts and cursors retained. Only the requested target is published, once after all its required work succeeds. See the [computed size follow-up](normalization-design.md#computed-size-follow-up-2026-10-11) for validation.

### D02N Retain undecided scalar comparisons while acquiring later facts

**Implementation clarification, 2026-10-11.** An undecided comparison is an obligation on the target, not an instruction to terminate its remaining supplied work. A positive target may retain a strict scalar exclusion awaiting type, size or value; a signed numeric equality may retain its comparison awaiting an extent. `_ = !5 = 7` resolves to `7`, while `_ = !5 = 5` rejects. `9 = -1 = *10+_` resolves to `*10+9`. This uses the existing exclusion and extent semantics, including negative targets remaining negative; it does not turn a negative literal into positive evidence.

The merge reports that more evidence is needed. Its caller keeps the checked source frame and original qualified edge in the existing persistent requirement structure, with the target's accepted facts unchanged. Later supplied relationships and member requirements continue normally. A transition from unknown to known type, size or value revisits pending comparisons using the same merge. Successful checks disappear from the pending chain; contradictory checks reject before publication. Relationships that supply no new fact cause no revisit. A derived member inherits pending checks by reference, so `{7| &{!5| ...}} = {_}` can resolve to `{&{7}}` without repeating ancestor propagation.

**Publication and boundaries:** a scalar with unresolved comparisons remains partial and keeps its original body and relationships; newly materialized members must have representable checked facts. Existing containing lists keep the relevant listSpecs and unresolved correspondence work. Other independent members may publish their results through the existing staged publication. A complete value does not override an unresolved supplied obligation. Grouped RHS work and expression operands must still settle before supplying their facts to a consumer; this increment does not distribute a consumer's facts into an unresolved RHS, solve inverse expressions, compare negative ranges, or align ambiguous lists. Ordinary unknown-size numeric completion is unchanged when there is no pending size-dependent comparison.

**Reason and alternatives:** immediately stopping at a partial comparison made later evidence unreachable. Ignoring that comparison would lose a semantic constraint. Restarting a frame or rescanning all its relationships would repeat completed work. Retaining only the undecided relationship allows directed continuation through the existing virtual graph, with no additional evaluator, planning phase or path costs. The reference engine's retained negative-template obligations in [planConsolidation](/home/bruce/devl/Proteus/Reasoner.dog:1079) confirm the need to preserve unresolved checks; its later-pass scheduling is not copied.

**Streaming and cost:** parser waits retain the same request, relationship cursor and pending checks; arrival resumes that source, and cancellation discards transient work without publishing. General later-link delivery remains deferred. For one occurrence in this monotone scalar fragment each of the three fact-presence fields changes at most once, so C retained comparisons cause at most 3C resumptions, plus their initial applications, requirement-node visits and payload comparison costs. Unrelated unknown edges add no resumptions. Persistent joins add constant storage per newly pending relationship and share checked sources across occurrence frames; only a fact arrival walks/rebuilds the pending chain. Separate occurrences pay for their own checks even when the source frame is shared. This bound does not claim linearity for arbitrary inference, changing ranges or backtracking.

### Streaming and complexity checks

For a simple acyclic chain of k constant-cost compatible links, locating a value available only at the far end requires O(k) link inspection. It need not require k target publications: the requested A may need only one, plus any semantic publication actually required by a relationship. If B already supplies the answer and no further premise is needed, inspect that route and stop without scanning the rest of the chain. Account separately for payload-copy cost and type/size compatibility; these are not always constant.

For incremental input, measure newly exposed work and the continuations actually woken. Reject an implementation that revisits the entire goal after each publication. This is a workload bound and a design requirement, not a proof that arbitrary matching or inference is linear. Include pending subscription storage, sparse occurrence allocation, and the extra cost of coherence mode.

Validate direct copying; a longer chain with only its end known; a flat versus nested RHS; a rejected B that blocks its route to C; a qualified relation requiring B to resolve first; an arrival at one pending link while another route proceeds; completed A creating no goals on another normalize; no sparse intermediate clutter; and useful partial oneOf/range results. Include parser completion metadata for literals versus unfinished containing expressions. Check a numeric value with unknown size and exhausted idents completing without size search; a named range type doing the same; a required pending ident continuing locally; and a stronger size request remaining unsatisfied by numeric `isNormed` alone. Preserve and enforce supplied constraints. With maintained cursor/status bookkeeping, checking numeric completion must not require another ident traversal. Print/reload checkpoint tests are out of scope.

### Remaining D02 questions

Specify exact goal requirements and `isNormed` scope within D02F's numeric completion rule, how the interface reports a usable or fully merged edge, and how local subscriptions retain and deliver their continuation without missed arrivals. Establish ownership when goals share useful deductions within a session; sharing among sessions is deferred under D02H. Define the coherence mode's comparison and reporting behavior, without making it a new default validation pass. Carry special meaning-change triggers into D05 and D07. None of these questions reopens the no-restart decision.

## D03 Lists and listSpecs

**Status: partly accepted, 2026-10-11, from the user's list discussion.** Identity sources, main-level scope, reuse during co-propagation, and deduplication of matching attempts are the design direction below. The proposed graph operations and chart layout remain to be reviewed. Planning remains deferred under D01.

### D02O Both absent overlay markers contribute no type constraint

**Compatibility correction, 2026-10-11.** `tUnset` and `tUnknown` both mean that a nonliteral payload has no known interpretation. Virtual POV access maps either marker to absent type evidence. The ordinary merge can then acquire numeric, string or list facts; neither marker may contradict an otherwise compatible known type merely because its enum value differs. A payload marked literal without a known interpretation remains unsupported.

**Reason and evidence:** the original overlay contract and retained `overlay/unsetOverlay` test explicitly cover both markers. A small client linked to the generated replacement shared library reproduces a mismatch: the same unknown target with a numeric RHS completes with `tUnknown` but rejects with `tUnset`. The reader had excluded only the former enum value when reporting known type evidence. Extending that one condition repairs the representation boundary; merge, comparison, publication and scheduling stay unchanged. No speculative type inference or new semantic rule is introduced.

**Streaming and cost:** parser readiness is checked before facts are read, so neither marker bypasses a parser wait. The existing pending comparison and publication rules still apply. Classification is constant work and does not add a traversal, cache, subscription or restart. Original tests requiring general link subscriptions, registry inference or mutation of intermediate sources remain pending; only assertions supported by the current contract are ported.

### D03A Sources of member relationships

**Accepted.** A member can acquire applicable relationships from its own wrkList; correspondence through an ident of its parent or a higher ancestor; its type; and its parent's listSpec or an applicable ancestor listSpec. Ancestor projection is central to intersections as well as to locating a given member in a corresponding list.

Keep the originating relationship, interpretation context, and correspondence. An ancestor listSpec is applied through its proper projection into the member; it is not automatically a direct constraint on every descendant. Already applied information is reused when following another route to the same member. Distinct templates, contexts, or relationships can still add information.

**Reason:** these sources contribute through the same virtual graph rather than requiring independent recursive normalization algorithms. A member's graph is richer than its short explicit wrkList chain.

### D03B Main-level scope for an unordered target

**Accepted.** Normalizing an unordered list fills its main level as far as reasonably possible: resolve its members, without automatically expanding all their contained levels down to materials or atoms. This does not prevent dependency search from reaching deeper information needed for a member's requested result.

The member obligations must inherit the parent's expansion scope. Calling ordinary normalize recursively on each member as a fresh top-level request would renew that scope at every level and defeat the decision. Sparse tails and unspecified open membership remain symbolic rather than being enumerated. The exact policy for what is reasonably available remains to be stated using examples; this decision does not invent a time or member-count cutoff.

### D03C Targeted access and shared span propagation

**Accepted.** When only a particular member matters, use its enclosing correspondence to find the matching member. Skip an embedded span when its extent and interpretation justify the skip; use an existing index when appropriate. A navigation shortcut locates a candidate and must not skip semantic conditions required to accept it. Unordered matching still follows nominal or explicit correspondence, not ordinal equality.

For a whole list or a requested span, co-propagate the corresponding spans and carry the resulting member relationships forward. Do not repeat a parent-to-member lookup from the beginning for every member. When propagation has already accounted for a parent ident or applied a listSpec, do not seek or apply that same contribution again in the same context.

**Reason and alternatives:** repeated targeted lookup can multiply traversal cost; eager flattening destroys sparse representation. Use targeted access for a target and sequential shared propagation for a span. Preserve which semantic contribution was covered, rather than attaching a context-blind “parent handled” or “listSpec handled” flag to a node.

### D03D Streaming correspondence and alternatives

**Accepted direction.** Use a streaming Earley-like correspondence process as the general way to align two or more list starts when unknowns and member extents permit several matches. Register each distinct semantic connection attempt once. A pending attempt is retained with its missing premises; later information continues it under D02C. “Already tried” must not mean “permanently failed because input was absent.”

A wrkList provides an AND representation for simultaneous constraints; a oneOf provides an OR representation for alternative correspondences. Keep each alternative's bindings and simultaneous constraints together. Do not combine a field from one possible correspondence with a field from another or publish an unproved branch's identities as unconditional facts. The execution index for finding existing attempts is separate from what the AND/OR structure means.

The default acquisition goal still stops once its semantic request is satisfied. A matcher must represent the alternatives required by that request; it need not perform additional coherence checking after completion. The exact relationship to first-complete grammar correspondence and unordered alternative selection belongs in D04.

### D03E Reuse the frame traversal for closed ordered members

**Implementation increment, 2026-10-11.** Ordinary closed ordered lists without listSpecs, sparse/embedded members, temporal markers or contextual/nominal semantics expose their existing first/next members through the operand cursor. Nested ordered lists use the same frame stack. A containment edge records the checked child frame instead of combining its value arithmetically. Expressions, size operands and supplied identities retain their existing roles. Each requested physical list keeps its original value state and member POVs, including their order, parent links and infonView identities.

List shape/size and member completion are separate. A list completes only when all requested members complete and its known extent agrees with the immediate physical count. Counting may fill an absent count-derived size, but never an explicitly unknown size. A supplied size mismatch stays partial and preserves that size while members can still normalize. This follows the retained `graphFoundation/closedList`, `givenUnknownSize`, `givenSizeMismatch` and `innerOuterSize` cases; inspect their size-state assertions, since the ordinary printer hides some supplied sizes on closed lists. A nested list counts as one immediate member. This increment does not implement embedded-span counting, and does not generalize ordered recursion to unordered descriptions; D03B's main-level scope remains unchanged.

An exhausted partial prerequisite returns its status through the existing pending frames. A required scalar relationship/expression stays partial; an independent list member can stay expressed while its siblings continue. A partial frame's unchecked facts are not published. Required parser waits keep the current cursor and accumulated member frames; cancellation and actual contradictions/errors retain their existing request-wide handling. No goal is cleared or restarted, and unknown values do not create speculative subscriptions.

After checking the request, publication follows only containment edges from its target, using the existing scalar publication routine for each requested member. RHSs, size operands and value-expression operands remain read-only. Repeated references to one admitted context-free infonView are checked and published once without combining their distinct POV positions. The model lock covers publication of the requested tree; a failed or unsupported route publishes none of it. The ordinary completed-list marker permits subsequent unchanged normalization to create no frames. No new scheduler, recursive normalize call, copied graph or reconstructed list body is introduced.

**Reason and cost:** list traversal and expression folding share structural enumeration, prerequisites and local continuation, while their edge meaning determines how results are used. For the admitted acyclic context-free physical graph, work and temporary frame/member storage are O(V + E), plus scalar arithmetic, comparison and output costs. Publication visits only the distinct views within the requested containment scope, not all prerequisite frames. The scope explicitly excludes correspondence, concatenation, unordered descriptions, listSpecs, sparse spans, contextual projection and general link arrivals; those need their own justified operations. See the [closed ordered-list follow-up](normalization-design.md#closed-ordered-list-follow-up-2026-10-11) for validation.

### D03F Closed list composition shares checked member sequences

**Implementation increment, 2026-10-11.** Closed ordered concatenation, adoption and strict positional correspondence use the same member-sequence description. A literal contributes its checked immediate member frames. A concatenation joins sequence descriptions without copying the represented members; a nested ordinary list remains one member. Equal closed shapes expose paired member relationships through two retained cursors. Each derived pair uses the existing scalar merge or, for nested lists, the same correspondence operation. Multiple supplied lists combine into successive checked results without rereading previously inspected member work.

**Reason and alternatives:** copying every intermediate concatenation would repeat growing prefixes. Looking up each corresponding member from its parent's beginning would repeat list traversal. Mutating a cached source frame would mix different target occurrences and make sibling projections interfere. Instead, read frames remain reusable source evidence; derived pair frames hold the target's combined facts and do not reread its wrkList. This is an explicit operation over proved placement, not a claim that parent/next navigation is itself identity. No planner, second evaluator or persistent copied adjacency graph is introduced.

The shape premise is limited to ordinary closed ordered lists without sparse/embedded members, listSpecs, nominal/contextual interpretation, temporal structure or qualified list matching. Supplied endpoint or physical-length mismatches remain partial before any member write, preserving the retained correspondence tests. A scalar disagreement at an established corresponding position rejects the request. Unknown numeric size still permits a known numeric member to complete under D02F. A parent endpoint can be supplied by a matching source; merely adopting an explicitly unknown endpoint does not manufacture one. Member completion is independent of the list header: `*1+(*_+{1})` completes using the target endpoint while its source remains explicitly unsized. A conflicting operand endpoint still blocks concatenation; it cannot disappear when another operand has unknown size. General sparse alignment and `==`, `=:`, `==:` list semantics remain separate operations.

Publication first prepares destination occurrences and checks the complete write scope. Existing literal target lists retain their value state, member POVs and links. Concatenation and adoption allocate independent destination members, including nested members, then use the common scalar/list publication routine. Source expressions, source lists and transitive prerequisites stay unchanged. Exhausted checked facts can replace the supplied constraint; unresolved source/member work remains expressed. An unresolved member expression is not materialized into a blank adopted result. Two different correspondence results targeting the same shared infonView need a joint-constraint operation; this increment reports that case unsupported before any writes instead of arbitrarily choosing one result. Repeated context-free reads and independent outputs from a shared source remain supported.

**Continuation and cost:** pending parser input retains the source cursor and earlier checked frames. Arrival resumes that exact frame, then enables the remaining pairs; cancellation publishes nothing. General subsequent edge arrivals and open-list prefix publication remain unfinished. For admitted input views V, inspected structural/supplied edges E, positional pairs P, materialized output occurrences O and copied retained-constraint entries R, processing/storage are O(V + E + P + O + R), apart from scalar arithmetic and payload costs and assuming the existing hash indexes have expected constant-time access. R is zero for the ordinary exhausted-leaf cases measured here; a pair currently copies its left member's retained-work vector when one remains. Sharing that residual storage is a possible later optimization. A concat join is constant work; traversing its result costs its sequence-description nodes plus emitted members, without recopying prefixes. Pairing two closed spans is linear in their represented members; nested members introduce only their own required pairs. Bounds do not extend to ambiguous sparse, unordered or nominal matching.

See the [list composition follow-up](normalization-design.md#list-composition-follow-up-2026-10-11) for retained semantic tests, scope and measured work.

### D03G Finite listSpecs derive ordinary member relationships

**Implementation increment, 2026-10-11.** A context-free listSpec on a closed ordered literal list supplies a strict requirement to each physical immediate member. The retained structural cursor exposes the template once before those members. Its checked facts are shared read-only; each member gets its own derived relationship through the same operation used for list correspondence. Numeric, string, range, exclusion and nested closed-list requirements use the existing merge operations. Later parent correspondence consumes the already constrained member facts without applying the template again. Ordinary nested lists remain single members; ancestor templates across embedded spans are not part of this increment.

**Reason and alternatives:** copying a template and normalizing the copy per member repeats template evaluation and creates model work solely to record progress. A request-local checked template plus occurrence-specific derived facts avoids both, without changing source facts or adding another evaluator. Speculative pair results are not stored in the context-free source cache. A closed empty list needs no template evaluation: there are no members to constrain.

Publication preserves existing member POVs and links. A finite listSpec is discharged only when its contribution is representable in the checked members and the known list endpoint equals their count. Explicit unknown or mismatching endpoints keep their template. An unresolved member/template retains its actual expression or requirement; rejection and unsupported required work publish nothing. No new global applied-template flags, planner or path costs are introduced.

**Continuation and cost:** the template and members use the existing prerequisite stack and parser wait registration. A template wait resumes that template; a later member wait retains the earlier projections. Cancellation publishes nothing. For context-free source views V, relationships E, template/member applications A, correspondence pairs P, output O and retained-constraint copies R, work and storage are O(V + E + A + P + O + R), apart from scalar/payload work and under expected constant-time source lookup. Applying a structured template still charges its required member pairs per occurrence; sharing its evaluation does not eliminate those semantic checks. Sparse/open or embedded spans, expression-level listSpecs, nominal/contextual meaning, qualified list matching and general later-link arrivals remain outside this slice.

### D03H Closed embedded spans preserve occurrence structure

**Implementation increment, 2026-10-11.** A finite `&{...}` contributes its logical members to its enclosing ordered list; an ordinary nested `{...}` contributes one member. Checked sequences retain both the physical member frame and the occurrence's embedding flag. The flag cannot live on the cached frame: one infonView may occur both as a span and as an ordinary member. Counted length sums embedded lengths, with exact overflow checks before materialization. Unknown or mismatching embedded endpoints remain partial; open/sparse and non-list embeddings remain outside this increment.

For correspondence, the left cursor retains physical wrappers and the right cursor emits logical members. A left embedded wrapper gets a projected frame whose children continue the same right cursor. Completion returns that wrapper to its parent's sequence. Empty wrappers consume no right member. The logical source cursor skips a checked zero-length sequence as a unit, including shared trees of empty wrappers; physical target traversal still retains those wrappers. This uses the existing ready stack and merge operation; ordinary nested lists create their own correspondence as before. Parent listSpecs use the same traversal, with one checked template in place of the consuming right cursor. A wrapper's own requirements have already been checked before an ancestor template is projected through it. Repeated parent correspondence does not reapply either template.

**Reason and alternatives:** flattening both sides would lose target occurrence structure and require another mapping pass to recover it. Materializing a slice for each embedded wrapper would copy deep prefixes repeatedly. Retaining physical left structure and sharing the right continuation requires neither. Publication keeps the existing target wrappers, POVs, views and links. Adopted/concatenated results receive independent physical occurrences using the same sequence representation; their source frames remain immutable. This is a finite deterministic placement rule, not a planner or a rule for ambiguous spans.

**Continuation and cost:** parser waits retain the same structural and template frames; cancellation publishes nothing. For the prior D03G quantities, add C embedded wrapper projections and S visited sequence-description nodes: work/storage remain O(V + E + A + P + C + S + O + R), excluding scalar/payload costs and assuming expected constant-time source lookup. A deep span does not multiply right-side scans by depth. Each applicable ancestor template still incurs its actual logical-member applications and wrapper visits; distinct constraints are not silently skipped. General sparse alignment, later requested-link arrivals, progressive prefix publication and shared target constraint unification remain later work.

### D03I Finite endpoint evidence closes a trailing open span

**Implementation increment, 2026-10-11.** An ordered literal with one implicit trailing open span exposes only its existing physical prefix. Its checked facts keep an explicit open-tail bit separate from value, size, represented prefix length and member completion. No absent count-derived size is inferred from an open prefix. Existing members can normalize while the containing list remains partial, without inventing a future-link subscription. A given endpoint equal to the checked prefix length proves the tail empty; this also permits an explicitly zero-size empty list without evaluating an unused template.

A strict correspondence from such a target to a closed source with a known consistent endpoint has a unique trailing alignment. First apply the existing positional pairs; after the left cursor ends, continue the same right cursor through the remaining actual members. Those checked members supply independent destination occurrences. Apply the target's checked listSpec to each new member through the ordinary derived relationship; the prefix's prior applications are reused. Empty remainders, closed embedded prefixes/sources, nested ordinary target lists, computed members and multiple constraints all use the same operations. A mismatching endpoint or overlong target prefix stays partial before correspondence writes. An explicitly unsized source remains partial for this operation rather than treating its physical prefix length as supplied endpoint evidence.

**Reason and alternatives:** the right endpoint and fixed prefix remove alignment ambiguity, so this is a deterministic extension of the existing cursor, not a new planner or an alternative-matching engine. Enumerating a declared extent would create speculative members and make large virtual spans expensive. Tail members are visited only when the finite source provides them. A known finite size without a source does not request expansion. Middle/embedded open spans and open-source correspondence still require the later chart/alternative design; their unsupported boundary is explicit. Open concatenation and copying an unresolved open list also remain unsupported rather than losing future member requirements.

Publication prepares new suffix POVs in a detached list, checks the entire destination scope, and only then attaches them. Existing prefix bodies, POVs and views are retained; the previous last member gains its new next link at commit. Failed or unsupported requests and unrepresentable new members attach nothing, including when a different target child fails a late shared-view check. Source/template infons remain unchanged. A closed result can discharge a fully represented template; an open tail retains it for unmaterialized members.

**Required parser correction:** the old end-of-list cleanup treated any final unsized embedded open list as if it were the bare `...` token. Both the preserved engine and the first replacement build parse `{&{9 ...}}` and `{&{5| ...}}` as `{ ... }`, losing the prefix or template before reasoning. The parser now returns whether the actual member token was ellipsis and folds only that token. Explicit embedded wrappers and their work remain in the model; unsupported embedded alignment cannot silently become an unconstrained successful tail match. This is token provenance local to parsing, not a new persistent solver flag. Marked-selector behavior and bare ellipsis folding retain their existing conditions.

**Continuation and cost:** the existing parser-completion wait retains template and source-member frames; no prefix or goal restarts. General later link arrivals and progressive stream-prefix publication are not implemented here. Add T checked source members used to extend tails to D03H's work quantities; each is consumed once per correspondence, plus its necessary template applications and output allocation. No term depends on a numeric declared extent alone. The `tailMembers` counter measures supplied member operations, not path prices. Finite ordered alignment remains linear in inspected structure and produced output, apart from scalar/payload costs and copied residual constraints. Ambiguous sparse alignment has no such general bound.

### D03J Extent equations bound uniquely determined embedded correspondence

**Implementation increment, 2026-10-11.** The D03I trailing remainder becomes a bounded operation usable inside embedded spans. A checked sequence retains its represented member count separately from its minimum required width, whether it contains unresolved spans, and a count of free widths saturated at two. An ordinary member contributes one. An embedded list with a supplied endpoint contributes that exact width; without one it contributes its checked minimum and free widths. An implicit tail contributes one free nonnegative width. These summaries compose as members and concatenation branches are already visited; there is no extra planning traversal or path pricing.

For a supplied finite source endpoint N and target minimum M, the remainder is N - M. With no free widths it must be zero. One free width takes the remainder. Several free widths are uniquely determined only when the remainder is zero, making each zero. Negative remainders or inconsistent given endpoints stay partial before writes. Otherwise multiple partitions remain partial with their original constraints intact. Known embedded endpoints bound their own internal equations: a containing width can be unique while that child's internal division remains unresolved. The enclosing correspondence then stops at that child, because subsequent source positions have not been consumed. Value-based disambiguation and correlated OR alternatives remain the later chart stage.

Each derived embedded frame uses the same source cursor, its proven width and its remainder; it does not construct a source slice or search from the beginning. Existing members consume their positions, and the D03I tail operation consumes only its assigned remainder, stopping before the following sibling. Nested embedded frames preserve their wrappers and occurrence identities. Local listSpecs apply to newly supplied members through the existing derived relationship. A source with an explicitly unknown endpoint still cannot close a sparse target. Unresolved source layouts, ancestor templates across unresolved embedded spans, open concatenation and copying unresolved layouts remain explicitly unsupported; those constraints cannot be silently discarded.

**Reason and alternatives:** nonnegative extent addition proves these correspondences without choosing among alternatives. This is an admission premise for the same propagation operation, not a replacement for the agreed Earley-like general alignment process. Trying partitions here would require branch-correlated scalar facts and publication; selecting the first successful partition or treating equal node pairs as equivalent would be unsound. A full copied layout/plan and repeated equation scans are unnecessary for this fragment. A numeric endpoint by itself never materializes members, including exact extents larger than signed 64-bit counts.

**Continuation and cost:** parser waits retain checked frames, summaries and relationship cursors; arrival continues locally and cancellation publishes nothing. Existing detached suffix preparation validates all destinations before writes. With the D03H/D03I work quantities, each inspected sequence contribution updates a constant-size summary and each projected wrapper adds constant scheduling work. Overall structural work stays linear in inspected descriptions, projections and supplied output, plus exact-number bit costs, scalar/payload work and retained constraint copies. No bound depends on a declared sparse width alone; ambiguous matching has no claimed linear bound. This increment does not implement progressive stream-prefix publication, later requested-link arrivals or anchored partial publication around an ambiguous gap.

### D03K Open spans retain each scoped member requirement

**Implementation increment, 2026-10-11.** An implicit open tail keeps a request-local persistent chain of checked listSpec requirements. Each link carries its originating edge and checked template frame, plus a reference to the earlier chain. A local listSpec contributes one link; each applicable ancestor projection appends its own link in constant time. Sharing a template value does not erase distinct scoped contributions. These are continuation records over the virtual model, not copied templates, new model occurrences, or a second adjacency graph.

Projecting an ancestor template through an embedded list uses the existing member traversal. Existing logical members receive that new contribution once; already checked local requirements are not replayed. On reaching an open tail, the projection retains the requirement without creating members. When a finite source later supplies a member during the same request, a small cursor visits the retained chain in its original local-to-ancestor order and derives one ordinary member relationship per requirement. Each derived relationship uses the existing merge, prerequisite stack, nested correspondence, and failure behavior. The shared source cursor still stops at the span's proved width. Ordinary nested lists remain one member; their structured requirements are merged at that level.

**Reason and alternatives:** replacing a span's local listSpec with an ancestor listSpec loses constraints. Eagerly merging templates with each other can also reject a valid empty span: `{5| &{6| ...}} = {}` has no member required to equal both values. Separate retained requirements let zero-member spans close without such a comparison. Copying all accumulated requirements at every embedded wrapper is unnecessary; persistent links share the prior chain. An already projected prefix keeps its checked facts when parent correspondence proceeds, so the chain is traversed only for newly supplied tail members.

Open results keep the original listSpecs in their original model scopes; they are discharged only when their finite member contributions are represented. Partial publication can therefore preserve useful prefix facts and future requirements. Unrepresentable new member work, a rejected requirement, or unsupported required semantics cannot leak prepared suffix nodes. A parser wait retains the checked template/prefix frames; arrival continues that request and cancellation publishes nothing. A separate caller-requested normalization after adding finite evidence is a new request and does not reset an old handle.

**Limits and cost:** this does not add a general conjunction solver. For example, an exclusion applied to an unknown member can remain partial before a later positive requirement is tried; all original constraints remain, and no result is invented. Open-source correspondence, ambiguous extent alternatives, contextual/nominal templates, and general later-link delivery remain unfinished. Let Q count visits to retained requirement links and A count actual derived member applications; both are measured separately. Extend the prior structural accounting by Q and the constant-sized retained links. A single ancestor across deep wrappers remains linear in visited wrappers and output. The inherited projection traversal still visits intermediate wrappers for each applicable ancestor; many nested ancestors can therefore require quadratic wrapper work even when few members are supplied. Persistent requirement sharing removes chain copying, not this pre-existing traversal cost. Optimizing that propagation is a separate justified follow-up; no general linear bound or path-cost planning is claimed.

### D03L Batch ancestor projections before their facts are consumed

**Implementation increment, 2026-10-11.** A structural embedded-list occurrence can carry pending listSpec projections instead of executing a separate descendant walk for every ancestor. Checked template frames and their originating edges remain ordered requirements. A persistent binary join combines earlier local requirements with later ancestor requirements in constant time; a retained cursor visits the joins and leaves when a real member needs them. This replaces the D03K backward chain and per-member reversal, and serves both represented members and future tail members.

An occurrence-specific projected frame records unapplied requirements, and a sequence summary reports whether any contained frame has runnable pending requirements. Structural containment transports those records. Before the list's own wrkList, an ordinary nested member, a source relationship, a template, an expression operand, or the requested result consumes their facts, the normal correspondence stack settles the pending projections in one walk. A current list frame continues that walk directly; a borrowed source gets a derived frame. A source cache entry with pending requirements is structural evidence, not proof that those requirements are satisfied. Pending work cannot be used to declare completion or bypass publication checks.

**Reason and alternatives:** D03K shared accumulated requirements but still traversed intermediate wrappers for every ancestor. Carrying requirements through structural containment removes that repeated traversal. Pushing all outer constraints into a child before its own identities would change the established operation order; the boundary before each list's wrkList preserves that order. Copying accumulated requirement vectors at each wrapper would replace traversal with another quadratic operation. Joining immutable requirement references avoids both, and deferring projections does not add a second evaluator or search strategy. Local leaf merging, correspondence, failure handling and publication remain shared.

Within each member the existing local-to-ancestor order remains. Requirements do not flow into sibling scopes or get merged with one another in place of checking actual members. Empty spans therefore keep their existing semantics. A partial member retains its original constraints and is not repeatedly rescheduled; this increment does not solve the partial-conjunction limitation. A parser wait retains the pending projections and read cursors, and cancellation publishes nothing. Source and template frames are never specialized for one consuming occurrence.

**Cost and limits:** for one batch, structural work is O(W + A), with W the inspected sequence/wrapper descriptions and A the required member applications, plus actual nested correspondence, payload work and retained-constraint copies. Joining scopes adds constant work per projection. The requirement cursor charges every join and leaf visit to `requirementVisits`, including applications to an existing prefix; the earlier counter only charged the tail chain. Empty or huge symbolic tails create no members. Explicit intervening identities remain separate semantic operations; the bound does not erase their required checks or claim global linearity for arbitrary inference, multiple source uses, or ambiguity. Planning and path costs remain deferred.

### D03M Discharge represented list facts without demanding final member values

**Implementation clarification, 2026-10-11.** A checked closed list source can be fully represented in the target even when some source member values are unknown. After strict identity adoption or correspondence, the source's known shape, types, sizes, values and represented constraints have already contributed to the target. Completion of every source member is not an additional requirement for removing that relationship. For example, `{7 8} = ({_} {_})` becomes `{7 8}`, and `{_ _} = ({_} {2})` becomes `{_ 2}` while remaining partial.

Use the existing representability summary, together with a supplied value, known endpoint and closed layout. The list merge already validates the endpoint. If member correspondence cannot represent all obligations in the target, its existing completion path retains the RHS; the staged publisher likewise refuses unresolved adoption. Pending comparisons, unresolved expressions and unsupported qualifications cannot be discarded by this rule. Explicit unknown sizes and open sources remain outside this discharge extension. Source expressions and members stay unchanged. A corresponding list records whether its source has other retained meaning, then makes exactly one retention decision after member work returns. It does not append the same source both before and after correspondence.

**Reason and alternatives:** the previous test used semantic completion of the source, so it unnecessarily retained expression syntax containing ordinary unknowns, numeric ranges or negative scalar members even after all their facts had been accounted for. A second descendant scan or a printer exception would duplicate reasoning. Reusing the existing summary removes the redundant edge with no new traversal, evaluator, cache or planning machinery. Unknown information remains in the target as unknown information; it is not upgraded to a completed value.

**Streaming and cost:** no relation is published away until the current required source and member work have settled. Parser arrival resumes the existing source frame and cancellation keeps the relationship. A partial repeated request still examines its stored members, but no longer rereads and remerges a discharged expression source. First-pass correspondence retains its existing linear bound in represented members and sequence nodes, plus payload and applicable template work.

### D03N Adopt open structure without inventing correspondence

**Implemented increment, 2026-10-11.** A strict identity may copy a representable open list into a target that has neither a value nor a size. This copies the actual finite member structure, any known total extent, local listSpecs and symbolic tails. The result remains partial while its layout or member facts remain incomplete. An existing valued list or size-constrained target still requires alignment against an open source and stays outside this increment.

**Reason and alternatives:** an unconstrained destination has no competing shape to align. Requiring a closed source unnecessarily blocks a direct structural copy; expanding an unknown or enormous tail would invent work and members. Reuse the existing adoption and detached publication operations, retaining the source's checked facts and future-member requirements. No special-case enumerator, second solver or planner is needed.

**Representation and continuation:** the adopted frame carries the checked local listSpec and retained tail requirements so later finite identities in the same request use the existing correspondence path. New list bodies retain their applicable listSpec, including nested scopes, so a fresh later request has the same obligations after transient frames are released. Single-operand list expressions use the same metadata transfer. Proven discharged listSpecs stay discharged. Represented adoption with no outstanding source work can discharge the source edge even with an open or explicitly unknown endpoint, because the target now retains that endpoint and its requirements. Each destination has independent member POVs and list bodies; immutable template payloads may be shared. Source bodies and parent links remain unchanged. Parser waits continue at the pending source frame, and cancellation publishes nothing.

**Cost and boundary:** adoption traverses represented prefixes and wrappers, plus the existing cost of their constraints; it does not depend on the number of unrepresented future members. Given symbolic extents use the existing arbitrary-precision number representation. Existing ordered, context-free, strict-identity limits remain. Multiple open-source alignment, open concatenation, inverse member expressions, nominal definitions and general later-link subscriptions are not introduced. A later explicit target request is a new goal, not a reset of its previous partial handle.

### D03O A closed target bounds a strict open source

**Implemented increment, 2026-10-11.** When a target is a represented closed ordered list with a known endpoint equal to its logical member count, that endpoint also bounds a strict identity source. Project the open source against a checked snapshot of the target using the existing correspondence operation. Then merge that checked projection back into the target's original structure. The source's templates, prefix facts and uniquely determined span widths participate through the same existing operations. Both the source and target evidence are checked without changing borrowed source POVs or replaying their wrkLists.

**Reason and alternatives:** strict list identity is symmetric, while publication remains directed to the requested target. The already supported finite-endpoint rule can therefore check the reverse premise without adding a second matcher, copying source slices or introducing path planning. Distinct endpoint bindings get independent derived frames; the source cache retains only its original facts. A target with an open layout, explicitly unknown endpoint or inconsistent represented count supplies no such proof. Qualified relationships keep their existing unsupported boundary.

**Partial results and limits:** an overlong prefix, inconsistent supplied endpoint or ambiguous positive split stays partial. Existing source-comparison and inverse-expression barriers still apply; no unchecked member value is published through them. Existing target occurrences are retained, including embedded wrappers, and compatible independent member facts can still publish. Applicable future templates on new ordinary open members survive in the model for a later request. The printer retains its existing generated-label notation for repeated shared template views; model-level tests check those templates and their later finite closure. General two-open-list alignment, alternative bindings and planning remain deferred. The old `spans/reverseTail` registration also asserts mutation of the source itself and therefore stays pending with that assertion intact.

**Empty-source theorem and measured motivation:** a checked zero endpoint and the existing nonnegative-width extent test prove that every participating span has width zero. Use the checked empty target facts as the source's projected contribution, rather than unfold its possible occurrence paths. The initial projection otherwise created 38/136/522/2060 frames for shared source depths 4/6/8/10. This shortcut uses cached extent and representability evidence; it cannot hide an existing member, nonzero given endpoint, malformed embedded extent or unfinished source prerequisite. It introduces no cost estimate or planner.

**Streaming and cost:** input waits remain at the exact source prerequisite; cancellation and contradiction publish no target values. Ordinary projection adds at most another traversal of the involved represented sequences and derived member constraints, plus their scalar/template work. Count source and target wrapper projections explicitly; no general linear bound is claimed for arbitrary ambiguous inference. For a shared source constrained empty, source reading follows its stored views/edges and the extent proof does not unfold the exponential paths. The bounded-source regressions measure wide lists, deep wrappers, independent endpoint bindings and this shared empty graph.

**Validation:** both CodeDog targets regenerate successfully. All 20 WorldManager suites pass, including 508 bounded-source assertions; the full retained run adds no failures (1582/1882). The 378-case capture corpus changes only 38 previously unsupported results. The implementation adds 23 production lines. Detailed counts, historical-test boundaries and evidence locations are recorded in the consolidated design.

### D03P Single-gap open lists use anchored correspondence

**Implemented increment, 2026-10-11.** For two checked ordered lists with one unbounded gap apiece, expose the represented prefix and suffix around each gap. The starts align with each other, as do the ends. The longest prefix and longest suffix describe a common symbolic remainder only if every shorter overlap is impossible. Try those finite overlaps through the ordinary strict member merge; only a proved contradiction rules out an overlap. If a shorter overlap remains possible or undecided, keep the unsupported boundary rather than select a branch. This is a correspondence premise, not path-cost planning.

The layout scan borrows checked member frames, skips proved empty source spans and keeps signed anchor counts. Once the premise holds, the existing correspondence continuation visits the target's physical members and wrappers. Established prefix/suffix pairs use the same derived relationships as closed lists. Incoming represented members enter the target's existing gap; an incoming suffix can move its symbolic tail into a new embedded remainder. Its width stays unknown. The operation never enumerates an extent or fills an intermediate source infon. Different occurrences have independent anchor positions while sharing source facts.

**Requirements and partial publication:** both inputs' pending ancestor requirements must be settled before their facts can justify alignment. Existing member requirements remain checked once. Newly supplied target members receive the target gap's requirements; existing target members covered by the source gap receive that gap's requirements. Requirements on future members remain on the continuation. If source requirements cannot yet be represented in the stored target alone, keep the original relationship and mark that contribution unrepresented, so containing correspondence retains it too. A later finite identity uses the existing closure operation and checks those requirements. A fresh request can likewise close the stored partial result without restarting the old handle. Contradictions and unsupported alignments publish nothing; target member/parent/sibling identities and source contents are preserved.

**Why this rule:** `{1 ... 5} = {_ 2 ... 4 _}` has no prefix/suffix overlap ambiguity; the middle can receive `2 ... 4`. In `{1 ... 6} = {... 4 5 6}`, the shorter three-member placement would equate `1` and `4`, which the existing scalar merge rejects. The surviving family has a symbolic middle ending in `4 5`. No alternative matcher or scalar comparison implementation is added.

**Ambiguous fixture:** the preserved `merge/dots/align4b` input `{1 4 ... 5 _} = {... 4 5 6}` admits both `{1 4 5 6}` and `{1 4 4 5 6}`. The first needs an empty target gap; the second needs a one-member gap. Its historical expected `{1 4 &{4 5 6 ... } 5 6}` excludes these valid models. The old Proteus4 executable also fails that expectation, returning `{1 4 ... 5 6} = {... 4 5 6}`. The user subsequently confirmed that the historical expected result was incorrect. The fixture now expects `{1 4 ... 5 6} = {... 4 5 6}`: the final member is necessarily `6`, while the retained RHS preserves the unresolved alignment constraint. The fixture input and registration are unchanged, and the correction is recorded alongside the updated fixture hash. The current engine still reports unsupported, so this remains a failing functionality test. The user then proposed an explicit alternative form such as `{1 *_+[4 &{4 ... 4}] 5 6}`, and chose to postpone this case because other representations are possible. The intended alternatives are a single shared `4`, or distinct boundary `4`s with a symbolic span between them. No canonical representation or algorithm is chosen. The retained-RHS expectation currently in the fixture is a provisional partial result, not the settled normalization contract. Keep the test registered and failing, and revisit its expectation with the general ambiguous-correspondence/alternative design.

**Streaming and cost:** parser waits remain on the exact source member or template, before checked alignment. Arrival resumes the saved cursor, and cancellation publishes nothing. This supports normalization of a parsed finite prefix with an open symbolic remainder; it does not implement progressive publication from an unfinished parser stream. Work is O(V + E + S + P + C + O + R), plus actual member/requirement payload work: source views/edges V/E, inspected sequence nodes S, derived member pairs P, shorter-overlap comparisons C, output O and retained constraints R. Each compared pair of anchored positions is visited at most once in one overlap check operation; C can be quadratic in the represented boundary lengths. With no overlapping anchors, correspondence is linear in represented members and wrappers. The unrepresented gap width contributes no enumeration. Several gaps, given endpoints on an open layout, a viable shorter overlap, unresolved source work, and qualified list matching retain explicit boundaries.

**Validation:** the regenerated engine passes all 21 WorldManager suites, including 226/226 new behavioral checks. An independent finite-word recognizer checks 512 input-pattern pairs against all binary words through length six: 331 accepted, 117 rejected, 64 explicitly unsupported, and 56,896 comparisons with no counterexample. Five of the six original fixtures at this boundary now pass unchanged; `align4b` remains unsupported for the reason above. The full run has no new failures or changed remaining failure text. With 32/64/128 members on each side, alignment uses 76/140/268 frames and six sequence-node visits; 32/64/128 nested source wrappers use 43/75/139 frames and 37/69/133 visits. These measurements support the stated unambiguous bounds, not a general linear ambiguity claim. Evidence is in `/tmp/proteus-open-source-alignment/`.

### D03Q A member goal requests RHSs through enclosing correspondence

**Accepted requirement and first implemented slice, 2026-10-11.** The user clarified the next primitive: given a list relationship `A R B`, where `R` is `=`, `==`, `=:` or `==:`, a normalization goal on an occurrence `A.m` can request the corresponding part of B as an RHS for that member. The goal need not first normalize all of A or B. An ancestor relationship projects through the intervening occurrences in the same way. This makes D03A/C directly usable from a member goal and supplies the common mechanism needed by intersections.

**Correspondence has its own completion condition.** The user distinguished this from the old engine, which would completely normalize `A=B`. The enclosing relationship is an input to finding the corresponding occurrence, not a request to finish normalizing that relationship. Establish only the layout, values and matching premises needed for the requested correspondence, then return it. A correspondence can be established while A, B and their enclosing relationship remain partially normalized. The member goal separately requests whatever facts it needs from the projected RHS. Do not use whole-list completion or fully normalized source frames as a blanket prerequisite, mark the parent relationship complete, or discharge unrelated parent work merely because the member's correspondence is known. Verification should include a fresh member with no cached correspondence, a member satisfied by its own work without a parent lookup, and a settled member correspondence alongside unresolved unrelated members, with no normalization or publication of those unrelated members.

**Normal entry is a request for more RHSs.** The member first tries its available wrkList contributions using its retained cursor and attempt outcomes. If those supply the requested facts, it finishes without looking for an enclosing correspondence. Otherwise, after trying the current supplied work, it asks the virtual graph for additional RHSs. One such source is the parent: inspect its list relationships, find a corresponding list, and establish the correspondence needed for this member. Exhaustion means each current contribution has been tried, not that the stored wrkList is empty; meaningful unresolved entries and required waits remain tracked.

Expect this lookup usually to start without any previously found correspondence. Reusing a correspondence from whole-list/span propagation is an optional optimization, not a prerequisite or the primary entry path. The user emphasized that tracking how far the parent has merged must not cost more than the work it saves. Start without a separate persistent parent-progress map: use an already available propagation cursor or derived relationship when cheap, otherwise find the requested correspondence. Add broader reuse bookkeeping only when measured repeated work justifies its lookup, maintenance and memory costs; correctness must not depend on that cache. Retain the cursors and outcomes needed by an active RHS discovery or correspondence attempt, so a newly derived RHS continues the same member frame without replaying its supplied work. This local continuation state is distinct from an optional history of parent merges. If the parent itself needs an ancestor route to discover a corresponding list, discover that route without turning it into a whole-parent normalization request. This fixes the ordering of supplied work versus additional-RHS discovery without selecting a global priority among the other type/listSpec/navigation sources.

When asked for more RHSs, the virtual graph discovers the applicable enclosing relationship and advances a targeted correspondence attempt using required layout and matching evidence. A result identifies the source POV or span, occurrence context, the applicable derived member relationship, and the premises that justify it. Preserve the enclosing relation's qualifications and direction; projection must apply their semantics rather than silently turn every result into strict equality or blindly copy the operator to the child. Qualified or type-changing relationships can require different member interpretations.

Feed justified projected RHSs into the existing member-solving path, alongside the member's own supplied work, type and applicable listSpecs. Requests remain scoped: inspect siblings or source structure when needed to establish placement or validate the route, without publishing or normalizing unrelated members merely because they belong to the same list. Retain which parent relation and scoped template contributions were used, so co-propagation and targeted lookup do not apply them twice. Source views remain immutable and writes belong to the requested occurrence.

A correspondence can yield a proved member/span, correlated alternatives, a local wait, or exhausted/no correspondence. An unresolved placement is not a proved mismatch. Preserve tentative bindings until their required matching conditions hold; an intersection result must not be accepted from a branch whose necessary pattern constraints remain unchecked. Parser or alignment evidence resumes the saved attempt at its missing premise. No recursive whole-parent normalize, fresh scan on each wakeup, or whole-goal restart is introduced.

**Intersection composition:** the intersection exposes its selected body occurrence (last, marked, indexed or otherwise specified) as a target with its containing list relationship. That member requests the projected RHS through the same correspondence operation and ordinary solver. Selection and matching qualifications still supply their own premises; this decision does not declare the remaining D04 semantics implemented. It establishes the operation on which the `defaultTests.tst` list/intersection cases should build, rather than independent implementations for each selection spelling.

**Pre-implementation evidence:** `WorldManager.dog` already used `derivePair` during whole-list correspondence and listSpec application, but `read` rejected contextual targets and qualified list relationships had a separate unsupported boundary. Whole-list normalization therefore demonstrated only one direction of access. The chosen increment was direct finite member projection through the same solving primitives, using the `getLastItem` and related primary fixtures to drive it. All four parent operators retain their projection premises; unsupported qualification semantics stay explicit. `align4b`'s alternative output representation remains deferred.

**Primary acceptance through intersections.** The user directed testing this capability with the existing intersection cases in `defaultTests.tst`. Use those language fixtures as the acceptance tests; additional internal assertions are for work scope, source immutability and continuation, not a substitute for language behavior. `getLastItem/simple`, `embedded` and `list` establish selection of the right occurrence; the six `getLastItem/*ID*` cases exercise constraints on the selected result. `query/first` and `query/getNth` cover position selection. `query/firstStrB` and `query/firstStrC` exercise the key enclosing-correspondence route: their selected `$` has no own wrkList contributions and obtains `'Cat'` through its containing pattern's input. The latter also distinguishes a nested ordinary list from an embedded span. Marked/lookahead cases later check that required matching premises are respected without normalizing unrelated members.

**Baseline before implementation, 2026-10-11:** all nine `getLastItem` cases and both `query/firstStrB/C` cases failed at the unsupported intersection reader check; the reference engine passes both `firstStr` fixtures unchanged. A read-only generated-library client confirms the parsed intersection has an outer selection wrapper, a literal `innr` body, the `<~` input in that body's `funcArgs`, and no supplied RHS on the selected `$`. Stored raw members do not themselves have parent POV pointers; the virtual access path must preserve the enclosing occurrence context when exposing the target. The full replacement baseline remains 1574 failures / 1883 tests. No engine or fixture changes accompany this test-selection audit. Evidence is in `/tmp/proteus-intersection-projection/`.

**Cost:** a single-member request may inspect the represented route to that member and its required matching premises. Known extents permit justified span skips; existing indexes may be used with their construction cost accounted for. Whole-list or span goals share propagation and do not launch a new full lookup for every member. Measure inspected positions, pair attempts, requirement applications, publications and local resumptions. Unknown virtual extent is not an instruction to enumerate it; arbitrary alignment has no assumed linear bound. Strategic planning remains deferred.

**Implemented boundary.** `WorldPosition` is a borrowed occurrence path and `WorldWalk` is a request-local cursor over represented positions. Ordinary sublists occupy one position; embedded lists contribute their members; an open tail is one symbolic event. This access path differs from the existing cursor over already-solved member frames precisely so that it does not require those frames first. The final projected RHS returns through the existing scalar/list merge and publication path. Neither path constructs another model graph or stores persistent parent progress.

After its own work, a member applies its immediate/scoped embedded-ancestor listSpecs once, then requests a parent relationship only if the demanded facts remain missing. An explicit size demand is preserved; the ordinary known numeric value still needs no size. Parent endpoints must permit the requested identity/prefix correspondence. Derived member edges remove the parent's top-only `:` qualification and inherit its deeper loose mode, following the reference relationship semantics. Direct finite parent projection covers all four operators for the supported scalar member semantics. Crossing ordinary ancestor-list boundaries or projecting a contextual RHS still needs further occurrence projection; whole-list qualified matching is not thereby implemented.

An intersection exposes its last, marked, first or positive-indexed represented occurrence. Its `<~` input becomes a virtual parent prefix relation. This relation is a required matching premise even when the selected member itself is known; needed suffix predicates must hold before publication. Simple scalar predicates reuse the existing merge/comparison logic. Repeated prefixes require a scalar predicate proved disjoint from the following predicate. Each consumed candidate must then satisfy the existing scalar comparator; a merely compatible merge cannot choose a repetition count. Type evidence can accept/reject an ordinary nested list without normalizing its contents. If a computed candidate has no directly available type, request its existing normalization path. Overlapping alternatives, repeated range predicates and structured list predicates remain unsupported rather than treating compatible headers as a match.

The selected body's result is published only when complete and represented. Its wrapper removal survives the existing listSpec and correspondence projections. Borrowed bodies, inputs and intermediate predicates are untouched. Parser waits retain the current parent/header/candidate and both structural cursors; arrival continues after already tried member work. Cancellation publishes nothing. Active-context and active-layout sets prevent circular proofs, and are discarded with the request; they are not cross-request correspondence caches.

For a finite represented route with bounded-cost scalar checks, structural traversal is linear in the positions actually visited, with active path storage proportional to nesting. A deterministic repeated scalar prefix takes one initial disjointness check and a constant number of comparisons per candidate. The new counters distinguish structural visits, correspondence checks and parent requests. No known-extent index/skip optimization or arbitrary-alignment complexity guarantee is claimed. Planning and `align4b`'s ambiguous representation remain deferred.

### D03R Overlapping scalar patterns retain a streaming correspondence chart

**Implemented increment, 2026-10-11.** Replace D03Q's disjoint-exit restriction with one matcher for fixed predicates, repeated scalar predicates and their overlapping exits. A repeat exposes both a zero-width exit and a consuming transition. Rejection of a pair comparison eliminates that path, not other viable correspondences. `marked/lookahead` therefore keeps each numeric candidate until the following string establishes `11`. The existing scalar merge/comparator still decides each match; consuming a repetition still requires proof, not merely a compatible substitution. No new scalar semantics or path costs are introduced.

**Attempt identity and packing.** A request-local column contains one state per pattern position at the current source position. Its capture identifies the selected source occurrence and retains any already-normalized facts. Captures made in the same source column share an evidence cell, so later work needed by a competing predicate is reusable by the eventual winner. States reaching the same remaining predicates share their future tests: merge their captures, recording whether distinct selected occurrences remain possible. A fixed selected position is visited at most once along a path, and the supported predicates have no bindings to an earlier capture. Under those premises, an ambiguity bit plus a representative capture is sufficient to prevent guessing; this is not the general binding/oneOf representation. Different source occurrences remain ambiguous even when their printed values happen to agree.

The frontier is sorted by pattern position. Transitions stay at a repeat or advance one position, so equal destinations are adjacent and can be combined without a search/index. Before reading the current source, take all zero-width exits and combine their destinations. Only then compare the consuming states. Each pattern/source pair is evaluated once, and a rejected suffix never rescans an earlier prefix. Patterns and ordinary source values are borrowed; only the requested result is published. The existing direct asserted correspondence continues to use positional traversal and shares final RHS delivery.

**Completion is about the requested occurrence.** A complete pattern match proves its capture. If every still-live path has already captured that same occurrence, none can produce a different answer: finish without consuming optional suffixes. Thus `[<1> &{_|...}]<~{1 rot}` returns `1` without evaluating `rot`, and a trailing symbolic source tail need not be traversed for the same reason. Distinct accepted captures remain partial with the original expression intact. Missing evidence for a needed comparison, or an unresolved source span with a potentially different capture, also retains a partial result. Complete exhaustion after contradictions rejects; exhausting represented input before a required match retains the existing partial-input behavior. No canonical alternative output is chosen.

**Streaming and cost.** The live column, closure/consumption phase, exact predicate/candidate and next-source cursor survive parser waits. Arrival resumes the blocked pair; previous pair checks are not repeated. Cancellation publishes nothing. With P represented pattern positions, N visited source positions and C live consuming pairs, chart work is O(P + N + C), plus actual predicate, value and occurrence-context work. C is at most O(PN); fixed patterns are linear in visited input, while fixed layouts without repetition have only one path. The chart and capture references use O(P) auxiliary live storage plus structural cursor depth; separately retained normalized facts retain their ordinary solver costs. Consecutive repetitions do not enumerate combinations of repetition lengths. This does not promise linear arbitrary inference or cross-request reuse.

**Limits and alternatives.** Greedy or backtracking selection could publish the wrong occurrence or replay prefixes; this chart avoids both. It also replaces the earlier disjoint-only matcher rather than adding a parallel special case. General structured/range repetition, dependent bindings, qualified whole-list lookahead (`merge/lookahead`), arbitrary open-source alignment and `align4b`'s alternative representation remain separate work. An unresolved needed comparison currently stops with its explicit partial/unsupported boundary; continuing all other branches around such a non-parser uncertainty needs later obligation handling. Planning remains deferred.

**Validation:** `marked/lookahead` passes with its original expected `11`. All 23 WorldManager suites pass; the new suite has 9,556 assertions, including 4,732 exhaustive pattern/input cases and parser-continuation/cancellation checks. An independent generated-library client passes 13 checks. For 32/64/128 numeric inputs, a fixed three-position pattern uses 43/75/139 structural visits, 98/194/386 comparisons and six value frames. The full retained run improves from 1557/1884 to 1556/1885, with one old failure resolved and no remaining failure text changed. Protected fixtures and prior registrations are intact. Full evidence and the explicit remaining boundaries are recorded in the consolidated design's implementation status and `/tmp/proteus-overlapping-patterns/`.

### D03S Whole-list prefix matching retains member and span assignments

**Implemented increment, 2026-10-11.** Reuse D03R's chart for represented ordered-list `=:` relationships. Compile the target's already-checked member frames and tail requirements into its predicates. Each successful transition retains the source occurrence/evidence cell and the pattern slot it supplies, with a shared predecessor. Combining paths at the same remaining predicates retains a choice between their mappings. This adds no second matcher, path-cost policy or new scalar comparison semantics.

**What constitutes a unique result.** A member lookup can finish when all successful paths select the same occurrence, even if other span assignments differ. A whole-list goal needs every member/span assignment to be unique, including the matched prefix endpoint. Consequently `{&{_|...} &{_|...} _ $} =: {1 2 'x'}` remains partial even though its corresponding member selection returns `2`. Distinct mappings stay correlated in shared choice records while the request is live; an ambiguous completed search retains the original expression and publishes nothing. This is not yet a canonical oneOf output representation, and does not decide `align4b`.

**Apply proved bounds through existing operations.** For a unique mapping, count contributions to each repeated tail and calculate enclosing extents from the innermost projected wrapper outward. Each physical embedded occurrence has its own derived frame. Materialize only the matched source members, reusing facts already requested by the chart. Feed this bounded target and source prefix to ordinary list correspondence, derived member merges, scoped listSpec application and staged publication. The existing target POVs are preserved and the borrowed source stays unchanged. The outer top-only prefix qualification is discharged by the proved mapping; derived members use the existing member-relationship qualification rule. `==`, `==:` and forced replacement are not silently converted to this case.

Incoming represented positions are walked once. The source cursor carries the tightest enclosing known endpoint in flattened coordinates, so an embedded source cannot supply a member beyond a declared size or silently shift its following siblings across a missing extent. This check concerns only demanded traversal; a proved prefix does not require evaluating the rest of the source. A source with additional unresolved layout relationships remains unsupported, and a given extent constraining an open target pattern remains deferred. Ordinary closed target wrappers and given source bounds are supported. Symbolic source tails stay partial without invented positions. Required source/listSpec evidence is checked; general structured predicates and non-parser comparison obligations remain the existing boundaries.

**Continuation and cost.** The same chart phase, predicate/candidate and records survive parser waits. Source-layout prerequisites are inspected after its header is ready, including relationships supplied by the arriving parse; checking its earlier empty wrkList is not evidence of completed input. Materialization retains its remaining accepted records if a value read waits. Cancellation publishes nothing. No prefix is matched again on arrival. Whole-list bindings require more information than a selected occurrence: with P pattern positions/wrappers, N source positions, and C successful/live pairs, shared mapping storage is O(P + N + C), rather than copying each complete path or enumerating alternatives. Chart work is O(P + N + C) plus scalar/context semantics; checking R inherited requirements adds their actual comparison work. Applying one accepted mapping is O(P + M), where M is its prefix length, plus existing value/merge/publication work. C can be O(PN), while fixed-pattern input growth remains linear. No persistent parent-progress map or planning stage is introduced.

**Validation contract.** `defaultTests.tst:merge/lookahead` must produce its unchanged `{&{33 22} 11 'hi'}`. The new mapping suite independently enumerates complete assignments, checks source immutability, inherited requirements, zero-width repeats, distinct span alternatives, parser arrivals/cancellation, known source endpoints and work counts. Two native assertions that explicitly described the former unsupported boundary are updated: `{_} =: {1}` now completes as `{1}`, and `{_ _} =: {5| ...}` stops partial at an unrepresented source span. All protected language fixtures and registrations remain intact. Final measurements are recorded in the consolidated design and `/tmp/proteus-whole-list-lookahead/`.

### D03 next evidence: partial correspondence

**Investigation at D03O, 2026-10-11; no planning decision.** This snapshot identified three separate problems. D03P above now handles the parsed incoming-prefix example in item 2; the other examples remain pending:

1. `{*10+_ ... ... *10+_} = {*10+1 *10+2 *10+3 *10+4}` returns partial with zero publications. `fitExtent` detects multiple positive width assignments before correspondence starts, so even the forced endpoint members remain unknown. The retained `spans/ambiguousGaps` test requires those endpoint values while preserving both symbolic gaps. Its zero-remainder counterpart already completes through the existing extent proof. The next candidate is retaining unresolved alignment while propagating only bindings that are forced independently of that ambiguity; choosing one gap split is not justified.
2. `*4+{*10+_ ... *10+_} = {*10+1 ... *10+4}` and `{...} = {*10+1 *10+2 ...}` still report unsupported. The first has a known outer endpoint but two open layouts; the second has a finite incoming prefix without an endpoint. These need separate premises from a represented closed target. Knowing a total size must not enumerate missing members, and knowing a prefix must not close a tail.
3. `{_ _} = {!5| ...} = {7 8}` stays partial, whereas supplying `{7 8}` first completes. The projected negative source waits on member facts; `consumePrerequisite` then stops at that unresolved source. A future continuation must retain that local obligation and expose later useful evidence without treating its unchecked facts as accepted or reconstructing the original source walk. This is not solved by changing parenthesis syntax or adding a global restart.

The shared-library probes are in `/tmp/proteus-retained-boundaries/next-probe.log`. They establish current behavior and the next examples, not a claim that the missing chart, link-arrival or partial-publication contracts are settled. Strategic planning and path costs remain deferred until definitions and intersections.

### D03 proposal for the virtual graph

**Proposed, not a final interface.** Expose navigation, assertions, specifications, and transformations through a common operation protocol. A parameterized operation can require several premises and can return facts, a derived relationship, alternatives, or a wait. It need not allocate a persistent edge merely to make it traversable.

| Relationship or operation | What it contributes |
| --- | --- |
| `=`, `==`, `=:`, `==:` | An asserted relationship with its existing matching and qualification semantics. |
| `parent`, `firstChild`, `prevItem`, `nextItem` | Structural navigation; these links do not themselves assert identity. |
| `memberAt(position)` or `spanAt(start, extent)` | Targeted navigation using layout, known extents, or an index, with subscriptions when placement is unknown. |
| `projectMember(correspondence, position)` | A qualified member relationship derived from an enclosing correspondence and established placement or nominal matching. |
| `meaning(type)` and `projectListSpec(scope, member)` | Applicable interpretation/template requirements with their original context and projection. |
| `correspondingMemberInTPrev(member)` | A temporal correspondence route retaining occurrence boundaries and preservation guards, not whole-occurrence identity. |
| Joins, numeric forming, and other transforms | Operations with explicit inputs, prerequisites, and results; potentially several premises rather than a single unrestricted identity edge. |

For example, `a --parent--> A`, an asserted relationship between A and B, and proved correspondence of the positions or nominal roles of a and b can establish `a --derived correspondence--> b`. The direct derived route can then be reused. Parent navigation alone cannot establish it. Get/set permissions follow the resulting semantic relationship, not the mere existence of a navigable path.

A proposed propagation record carries the correspondence, active positions or residual spans, context/bindings, and references to the parent/template contributions already covered. Member work reuses that record. This is operational progress over the existing virtual model, not a second stored adjacency graph.

For a chart, the proposed identity of an attempt includes the operation/rule, participating occurrence positions and offsets, relation qualifications, context, and binding/remaining-constraint state. Two equal node pointers are insufficient when different offsets or bindings can yield different results. Equivalent recognition states can share work while retaining separate derivations. The precise equivalence and indexes still need examples and proof.

### D03 Streaming and complexity checks

For finite fixed-width, unambiguous alignment with constant-cost member checks, shared propagation should be proportional to the total inspected members/spans plus produced output. Repeatedly searching a source of m members for each of n target members can instead take O(n*m). Charge index construction and maintenance when comparing indexed access; do not assume an index is free.

Sparse work should depend on inspected compressed spans and demanded occurrences, not logical extent, unless the requested output requires that extent to be materialized. A known length permits a positional skip only when the relevant layout, units, and relationship semantics support it. Unknown extents can introduce matching alternatives or local waits.

Trying each attempt once does not imply linear matching. Different positions, residual widths, bindings, and alternative combinations can create many distinct attempts. Measure unique states, emitted transitions/alternatives, local wakeups, matching cost, queue/index overhead, and output. Pending input advances the existing chart; it does not rebuild previously processed prefixes. New edge or premise arrivals must join relevant existing states in either arrival order.

Inspecting the LHS template first may exclude impossible alignments cheaply. Record this as a candidate pruning or planning opportunity for D01 after intersections and definitions have been considered; do not select a general planning phase yet.

### D03 cases still to work through

Use an unordered target with useful immediate members and deep internal structure; one member selected through an ancestor ident; a whole span using that same ident; a parent listSpec already applied during propagation; distinct contexts sharing a template; an embedded span skipped by known length; unknown span extents; a late prefix; two different bindings for the same node pair; and three simultaneously constrained lists. Verify partial results preserve correlated alternatives, and that unrelated publications do not repeat completed matching attempts.

Specify how the cheap deterministic case uses the shared correspondence machinery, how attempts and AND/OR records are indexed without duplicating semantic storage, and when a derived edge can be retained or consolidated. These are open implementation choices, not reasons to restore goal restart.

## D04 Intersections

**Basis accepted: D03Q; remaining design open.** An intersection requests its selected body member through enclosing list correspondence. Specify the remaining relationships among the body/pattern, inputs, chosen or alternative matches, result, and constraints on that result. Explain how leaf tests, list traversal, listSpecs, sparse spans, and partial matching compose. Keep source occurrences and their evaluation contexts identifiable.

**Alternatives:** destructive rewriting; retained selection relationships; indexed matching; backtracking; shared matching subproblems. Decide where each is legitimate and how alternatives retain correlated facts rather than mixing facts from different matches.

**Streaming and cost:** state when a prefix or alternative may publish, when exhaustion is proved, and what happens if an earlier ordered candidate is unresolved. Charge candidate search, branching and repeated correspondence explicitly. Include a scalar predicate, list pattern with a selected member, repeated output, negative or end-relative position, and a constraint arriving on an already selected result.

For D01, retain a concrete case if the ordinary forward strategy fails or does avoidable search. Explain the failed assumption and a possible better strategy without choosing a planner yet.

### D04A Finite scalar alternatives reuse ordinary relationship solving

**Implemented 2026-10-11; broader intersection design remains open.** The primary fixtures `merge/num/literalSelect`, `merge/str/literalSelect`, `merge/intersect/onRHS`, `altSelect/simple` and `innr/oneOf` describe a scalar alternative domain, `*_+[...]`. Enumerate a finite domain with the existing borrowed-position cursor. Each candidate uses the ordinary scalar frame, including its own conjunctive work and enclosing listSpec. An unconstrained open body supplied by `<~` takes its alternatives from the finite input domain. Patterned input domains require a separate correlation proof and remain unsupported.

Keep an OR record of checked branch frames in the request facts. Distribute each relationship over those branches using `derivePair`, the same operation used by list correspondence. An RHS OR supplies candidate values under the original relationship; constraints on a target OR descend through the existing member-relationship qualification. Thus `3 = *_+[2 3 4]` leaves `3`, while `*_+[...] <~ {'ARON' 'AARON' 'ERIN'} == 'AARONDacs'` applies the inherited string comparison to each target candidate and leaves `'AARON'`. Two ORs retain each viable conjunction, never independent mixtures of facts from separate matches. Later relationships filter the survivors, without revisiting eliminated branches.

A proved rejection returns to the dependent frame. Required dependencies propagate it; the OR collector alone discards a rejected candidate. Unknown values, pending comparisons, parser waits and unsupported operations are not rejection proofs. A finite domain with no survivors rejects atomically. One survivor supplies its facts. Several provably equal complete scalar results may also collapse, using symmetric comparison and equal size knowledge; distinct or unresolved results stay as alternatives. This equality rule concerns scalar answers, not D03R's occurrence-specific capture identity.

Publication uses the existing staged graph boundary and new destination occurrences. A partial OR is stored with an `emIntersection` outer value and a literal, unknown-size, `fromGiven` inner list. Borrowed candidate/source objects remain unchanged. A representable unknown or numeric range remains a possible answer. Pending checks that cannot yet be represented prevent publication rather than being discarded. A fully determined scalar answer uses ordinary completion, including D02F's unknown numeric size; repeated normalization creates no goals. Direct graph comparisons that cannot distribute an OR report their boundary instead of treating an OR as an unconstrained unknown.

**Streaming:** wait before classifying a domain whose header is still being parsed. Retain the exact structural cursor, candidate frame, source-work index and pair indices. Arrival continues there; it does not clear the goal or reread earlier candidates. A symbolic open domain is not a finite parser wait and does not justify publishing its represented prefix as the entire answer. The shared cursor also checks declared endpoints, including embedded spans: reaching the end of represented members does not prove exhaustion if a given extent disagrees. Arriving layout relationships remain required even if none existed when the wait began. Cancellation publishes nothing.

**Cost:** for N finite scalar candidates and a single scalar constraint, candidate visits and relationship pairs are O(N), plus the ordinary work within each candidate and comparisons of its payload. Two domains of N and M candidates may require O(NM) pairs and surviving conjunction records. Further constraints operate on the survivors. Equality consolidation compares each result with the first once, avoiding a quadratic duplicate search. Nested OR flattening is charged for each copied branch reference; this milestone makes no global linear bound for nested/branching expressions. Model allocation occurs only for the represented output; request frames are not intermediate model copies.

**Alternatives and limits:** merely removing the selection guard would select the last member and lose the other possible answers. Destructively copying outer constraints into every model candidate would mutate shared sources and duplicate intermediate model state. The chosen path retains request-local facts and reuses existing merging/publication. This initial finite-domain path evaluates candidate frames before applying an external constraint; pushing target demand into enumeration, early existential success, and sharing more nested OR structure remain optimization opportunities, not a new planner or path-cost policy. Structured alternatives, OR distribution inside expressions/listSpecs/chart predicates, arbitrary input patterns, unresolved layout relationships and general symbolic tails remain explicit boundaries. `align4b` is still deferred; this scalar OR representation does not decide its ambiguous span representation.

**Validation:** the five original fixtures pass unchanged. The new suite and a separately linked shared-library client both pass 672 assertions, including a 225-case finite-set oracle and exact continuation/work counts. All 25 WorldManager suites pass; the full run is 1550 failures / 1887 tests, with no new failures or changed remaining failure text. Protected fixtures and all previous registrations are preserved. The consolidated design records the complete results; evidence is in `/tmp/proteus-oneof/`.

### D04B Open return facts and fixed-width selected correspondence

**Implemented increment, 2026-10-11.** Seven primary fixtures stopped at “Selected position needs open-span selection.” Six supply a string or list to an unrestricted `[...]`; the seventh, `slice/select`, marks an embedded four-member span after a three-member prefix. These need distinct proofs, followed by the existing merge/publication operations.

**Open result:** a plain, unknown-extent open body with no members, listSpec, input or body work imposes no facts on its result. Initialize neutral facts and consume the outer relationships normally. Do not create a speculative member in the body. Preserve operator qualification: an unconstrained target can adopt a list under `==`, while `=:`/`==:` do not infer its size. Known contents with unknown size can publish as a representable partial result. No supplied value means no selection publication. Bodies with other information remain on their existing semantic path, including D04A's one-of classification.

**Bounded span:** the virtual cursor exposes a requested embedded wrapper rather than flattening away its identity. A span request obtains its known-width source window as one list RHS. Request-local cursors traverse the pattern/source once, and source members use ordinary contextual frames. Final span filling reuses list correspondence, requirements and atomic publication. No intermediate source model copies, whole-parent normalization or lookup from the start for each selected member are needed.

An asserted parent relationship needs coordinates, not sibling values. An input pattern also needs acceptance. This deterministic path can skip an empty unconstrained open span of known width; it must not skip a constrained pattern as if its predicates had passed. Required suffixes are visited before publication. More complex bounded pattern predicates are reported as a boundary until integrated with the existing chart; they are not handled by a second predicate evaluator. Enclosing target listSpec projection is also explicit remaining work. The selected span's own requirements and source ancestor listSpecs already use normal merging.

A counted source wrapper, or an empty given open wrapper, can prove a skip width. Apply inherited endpoint limits even when skipping, retain exact occurrence paths and reject cyclic layouts. An unresolved source layout relationship is not proof of its coordinates. Read source headers after parser completion before deciding this, so an arriving relationship cannot be silently dropped.

**Verification findings:** a direct span behind one ordinary member exposed the native `FlexNum(int)` constructor, which sets decimal formatting rather than numeric value. Unit-width progress now uses the existing arithmetic increment operation, and direct asserted spans plus neutral input-prefix/suffix cases cover it. The older internal `? == {1 ...}` unsupported-boundary assertion now expects the supported partial adoption; protected language fixtures are unchanged.

**Alternatives and justification:** merely deleting the open-tail guard would choose the preceding represented member, and continuing to flatten a marked span loses the requested object. Expanding every virtual position, or normalizing the entire parent, creates work unrelated to the goal. The selected operation instead uses a structural width proof and produces the same kind of RHS the ordinary solver already consumes. Supporting all constrained bounded patterns would require integrating widths/captures with the chart; that is a larger subsequent increment, not a reason to special-case this fixture's numbers.

**Streaming and cost:** both structural cursors, the outstanding width and the selected candidate survive local waits. Cancellation publishes nothing. For fixed depth, traversal is O(V + K), with V represented layout inspected and K selected member evaluation, plus merge/payload/output work. Nested occurrence comparisons add depth-dependent costs. No cost depends solely on the numeric extent of a skipped span. The 10-position and billion-position prefix cases each use five frames and eleven layout visits. Planning, path costs and `align4b` remain deferred.

**Validation:** all seven original fixtures pass unchanged. The new suite and separately linked shared-library client both pass 425 assertions, including 70 offset/length oracle cases. All 26 WorldManager suites pass. The full retained run improves from 1550 failures / 1887 tests to 1543 / 1888, with no new failures or changed remaining failure messages. All protected fixture hashes and previous registrations are preserved. Evidence is in `/tmp/proteus-open-selection/`.

## D05 Definitions and composition

**Status: open.** Specify declaration lookup, meaning, contextual binding, nominal identity, instance constraints, and copying/materialization. Distinguish compiling a declaration from proving that an instance satisfies it. Explain how a definition contributes ordinary wrkList/list/intersection obligations and how those constructs can in turn supply its missing premises.

**Alternatives:** copy a body on every use; share immutable compiled meaning with instance-specific relationships; expose virtual definition routes as demanded. Decide where actual instance data must be allocated and when a proved correspondence can be reused or applied in a batch.

**Streaming and cost:** cover absent and late declarations, partially supplied bodies, recursive definitions, aliases, and ambiguous meanings. Separate one-time declaration processing from per-instance work and changed-binding validation. Work through a direct record and an equivalent typed record, partial typed descriptions, shared definitions with distinct instance contexts, and an intersection inside a definition. Use solved state1 as the larger composition case.

Reconcile late declaration/context events with D02C: an unchanged completed infon does not create goals on ordinary normalize; a semantic change must explicitly request a new goal. Specify which definition events constitute such a trigger instead of relying on blanket revalidation at every submission.

For D01, record where definition expansion or its interaction with intersections makes the obvious strategy inadequate. Separate work required by the requested output from work caused by a poor strategy.

### D05A Named meanings and nominal query predicates

**Increment, 2026-10-11.** Register parsed declarations in a WorldManager-owned catalogue. The catalogue indexes shared `WordDefn`/body references; it is not a second model graph or a restored legacy normalizer. The Agent supplies the request's locale. Reuse the existing word normalization and language-compatibility rules. An explicit model ID filters candidates; otherwise a fresh use needs exactly one applicable declaration. Keep overload/context/morphology selection unsupported rather than choosing the first meaning.

A declaration does not normalize its body. It is staged in its request, visible to subsequent work there, and committed only after publication preparation succeeds. Failed and cancelled requests leave the catalogue unchanged. Repeated requests recognize the same declaration identity. The catalogue belongs to one WorldManager and is shared by its Agent's sessions; cross-Agent knowledge/deduction sharing is not introduced. Existing bound uses retain their declaration pointer when further declarations appear. Later declaration delivery, automatic rebinding, and semantic-change triggers remain open.

A demanded named value requests its meaning once, after the supplied relationships, as a borrowed `trueByDefinition` RHS. Existing expression, scalar, intersection and list operations process that RHS. No intermediate definition instance is copied into the stored graph. Publication copies only the requested result and records its binding and applied meaning. Per-request source-frame reuse evaluates a shared context-free body once while keeping each occurrence's constraints separate. A declaration is an operation, not a value that can be copied by list adoption or selection.

Nominal predicates compare bound declaration identities; equality of scalar payloads or list structure cannot establish a named type. Explicit undeclared labels remain usable on supplied literal values, but a missing named value has no invented meaning. Bound/unbound uncertainty is not proof of mismatch. A pure type predicate can use an already supplied type header, just as the existing numeric/string predicates do. A differing name proves rejection only when both meanings are plain untyped scalar leaves with no other routes that could supply nominal inheritance. An alias or complex meaning remains unresolved until its type relationship is proved; the shortcut must not skip a possible subtype. Ordered search still stops at its first proved matching position, and an unresolved earlier candidate is not treated as a rejection. A selected value then follows ordinary normalization to obtain its needed content. Definition-dependent record correspondence, nominal inheritance/conversions and arithmetic with nominal operands remain explicit boundaries.

For a bare, unconstrained named list in a positional query, the virtual structural cursor borrows its meaning's list layout. It preserves the occurrence path, stops at the requested position, and checks only the demanded member. It does not normalize unused prefix/suffix values or allocate a copied list instance. Layout recursion uses the existing active-path check, with named wrappers removed when their level finishes; a later occurrence is not a cycle. Constraints on a named layout still require a separate correspondence proof and are not bypassed by this shortcut.

**Why this choice:** both routes expose the same declaration meaning. Whole-value normalization needs its requested contents; positional selection needs a represented layout and one member. Reusing ordinary relationships and the existing structural walk avoids a dedicated named-list solver or a copied definition on every query. Registering during parsing or directly while solving would leak declarations from abandoned requests; staging uses the existing publication boundary.

**Streaming and cost:** pending meaning bodies and selected layout members use the existing local input continuation. Prior frames and cursors remain intact; there is no reset. Catalogue lookup costs the applicable word's bucket, with expected constant-time index access; overload buckets are not assumed constant-sized. Bare layout queries cost visited wrappers and positions, plus the selected member's reasoning, without evaluating skipped member values. Reusing a body removes its repeated evaluation, not the per-occurrence merge or requested output cost. Pure nominal search performs one header proof per tested pattern/source pair; the existing chart's ambiguity bounds still apply. Planning and path costs remain deferred.

**Validation:** the original `query/getNthSub`, `query/firstType`, `word/deref` and `word/useTags` fixtures now pass. The new named-query suite passes 299 checks through both generated targets; all 27 WorldManager suites pass. The full retained run is 1539 failures / 1889 tests, with four resolved old failures and no newly failing names. One existing failure, `lang/splitText`, now reaches an unported intrinsic transformation and reports an output mismatch rather than generic unsupported status. This remains a compatibility gap with its original expectation intact. The consolidated status records that distinction, work measurements, protected-file checks and the next dot/record-query boundary.

## D06 Rule representation and normal forms

**Status: open.** Specify both theorem/transformation rules and temporal rules. For a general rule, identify premises, conclusions, bindings, direction, side conditions, and any justified equivalence or inverse. Decide what a rule's normal form exposes to the searcher and which representations may remain virtual. Define how rule declarations themselves enter the graph.

For temporal situations, build a matrix covering an unchanged value, explicit change, unknown later value, `%?`, indirect/model-implied change, nested parts, membership change, an interior cut, a sparse history, and pending input. For each, show source notation, graph relationships, normal form, permitted deductions, and unresolved premises. Distinguish temporal occurrence, value, support, lifetime, structural position, and coordinate.

**Alternatives:** desugar into a small common relation vocabulary; retain higher-level conditional relations; canonicalize equivalent descriptions; preserve several proved-equivalent views. Determine what information canonicalization must retain. A representation choice must not equate successive occurrences merely because their values agree.

**Streaming and cost:** define useful partial normal forms. Charge rule expansion and representation growth; avoid Cartesian expansion of alternatives or enumeration of sparse histories. Compare the graph needed to express a relationship with the additional graph demanded by a particular query.

## D07 Rule search and application

**Status: open.** Given D06, explain how the solver discovers applicable rules and relevant situations. Specify forward, backward, inverse, and equality routes; candidate indexing; unification or correspondence; guards; cycle control; and how proofs remain searchable. Define the relationship between semantic precedence and route cost.

**Alternatives:** scan all rules; index by conclusion/relation/type; goal-directed search; change-driven propagation; a composition of these. Compare completeness for the supported fragment, latency, fairness, and memory. Define whether termination is guaranteed for a fragment or controlled through a resource policy.

**Streaming and cost:** late premises continue affected applications at their waiting links, without clearing their goals. Exceptional semantic changes require explicitly new goals under D02C. A temporal default needs evidence that applicable supplied constraints are settled; queue emptiness alone is not that evidence. Resolve how later contradictory information interacts with committed values. Charge matching, affected dependency closure, and rule firings, including nontermination risks.

**Worked cases:** state2 with one missing zloc; `%?`; an indirect cause of change; an unresolved containing constraint; competing derivations; a conditional shortcut awaiting a premise and a distinct semantic change that triggers a new goal; and a cyclic rule set. Show why irrelevant state1 color work does or does not enter the zloc proof.

## D08 Other constructs as composition checks

**Status: open, after D01–D07.** Inventory the intended `%rules`, including relative/contextual references and any distinct rule forms that need coverage. Cover concatenation, arithmetic, functions, source injection, selectors, and reply/effect boundaries as relevant to the agreed core.

For each, express the graph contribution and execute it with the common loop. A new primitive needs a semantic reason; a difficult fixture alone is not a reason for another scheduler. Concatenation must account for units, widths, embeddings, sparse segments, and open ends. Relative references must preserve the correct occurrence and owner context.

**Streaming and cost:** ask when a completed concatenated prefix or function result is available, which later inputs affect it, and whether work is proportional to inspected spans and produced output. Include an unfinished concatenated operand, a relative reference inside a copied definition, and a streamed reply. Compare lowering to existing relations with retaining a specialized relation and shared leaf algorithm.

## D09 Optimization justification

**Status: open within the accepted D02 lifecycle.** Establish what a theorem must prove to justify skipping, batching, reordering, caching, or indexing work. Keep semantic equivalence separate from an implementation cost model. Preserve contextual bindings, alternatives, qualified relationships, contradictions, and observable effects.

Use the audit's proposed shortcuts as candidates: reuse a proved fact, reuse a common obligation across callers, retain a count after a payload change, transfer corresponding parts in a batch, skip currently represented RHS work, and publish a locally ready guarded result.

**Streaming and cost:** each shortcut states the knowledge required to use it, its maintenance overhead, and any semantic change that must request a new goal. Ordinary arrival of more information resumes local work under D02C. An optimization can be worse on small inputs or frequent updates; compare those workloads too. Demonstrate one new semantic rule and one justified shortcut by changing the graph while leaving the generic solving loop unchanged. This is the test of the intended architecture, not merely of code organization.

## D10 Integrated design and retirement

**Status: open.** Trace fully expressed state1, definition-derived state1, and state2 with one missing value through the selected design. Add ordinary, whole, overlapping, cancelled, and streaming requests. State all remaining obligations at each stop; measure first useful result as well as final completion.

Compare against the audit's reproducible examples and cube baseline. Count helper work, queue churn, subscriptions, support repair, completion checks, allocations, and memory, not only visible trace events. Test scaling over finite fixed-schema records, large sparse spans, and relevant versus unrelated updates.

Validate that a differently implemented `WorldManager.dog` can satisfy the reasoning interface without changing its callers. For experiments made in unpacked generated C++, validate the accepted behavior again after it is ported back to CodeDog and regenerated. Record build-time measurements separately from normalization measurements.

Map every proposed runtime responsibility to the current code it replaces. A staged implementation must name retirement gates and obsolete code; retaining two permanent ways to solve the same obligations requires an explicit decision and justification. The current audit is the candidate deletion map, not an already chosen implementation plan.

## P01 Implementation sequence

**Status: working implementation sequence, accepted to begin on 2026-10-11.** The [implementation roadmap](normalization-design.md#proposed-implementation-roadmap) proposes small working increments behind WorldManager. It leaves D04–D09 choices open and does not authorize an unreviewed semantic resolution merely because a stage needs it.

**Order (updated by P02):** preserve the reference/tests (done); establish the interface and replacement test target; implement scalar acquisition; cut over the normal Proteus Engine/test path and retire its obsolete dependencies; prove local streaming continuation and ownership within sessions; add deterministic then general list correspondence; specify and implement intersections, then definitions; reconsider planning; add theorem/temporal rules; complete composition and the graph-only extension exercise; integrate the application and remove obsolete runtime code. Streaming and cost checks accompany each stage, rather than being postponed to integration.

**Reason:** the first executable scalar request tests the claimed boundary and lifecycle with little machinery. Lists then exercise shared traversal, contribution tracking and alternatives before intersections and definitions compose them. Their actual difficult cases supply the evidence for planning. State2's single missing value follows a working definition-derived state1 and explicit temporal guard semantics. This makes both semantic progress and code retirement reviewable.

**Current source evidence:** Agent owns and exposes GraphNormalizer in `Proteus.Lib.dog`; ThreadedNormalizer uses its input lifecycle; `infonIO.dog` uses GraphPublication/InputPause; GraphFoundation binds the old native runtime; and Slipstream calls graph read/update and known-type operations. Consequently, a replaceable WorldManager needs to own publication and safe access as well as normalize. These are boundary responsibilities, not a requirement to preserve the old method names or status representation.

**Alternatives considered:** designing the whole language engine before running a scalar would delay evidence that the framework is sufficient. Building a wrapper that delegates unfinished cases to the old solver would conceal unsupported features and retain duplicate ownership. Repairing each existing cache or restart mechanism conflicts with the fresh replacement decision. A separate reference executable and explicit replacement coverage permit incremental work without any of these dependencies.

**Test policy:** the previous pruning run exercised the checkpoint engine, not the replacement. Preserve language fixtures and port behavioral assertions through WorldManager as their constructs arrive. Old pass counts and internal API expectations do not settle semantics. D02F/D03 changes, other intentional differences, known failures and unresolved expectations must be distinguished explicitly.

**Retirement and cost:** each increment identifies which old responsibility has moved; delete its obsolete implementation once no retained caller uses it. The historical audit is a candidate map, not a mandate to restore its proof/epoch architecture. Measure actual work and net production-source changes. Local continuation, finite fixed-width list scaling and bounded sparse demand are early acceptance properties; arbitrary ambiguity and inference have no general linear bound.

**First proposed implementation milestone:** stages 1–2, giving a CodeDog WorldManager, a clearly identified replacement test path and verified scalar acquisition/completion. Follow with local streaming before adding complex constructs. The first scalar/session implementation and its validation are now recorded in the consolidated design; this plan entry does not settle the remaining semantics.

## P02 Move the replacement into the Proteus Engine early

**Accepted direction, 2026-10-11, from the user's clarification.** Make the normal Proteus Engine and TestProteus use WorldManager soon, rather than waiting for the remaining language milestones. The existing Proteus3 and original Proteus4 checkouts provide historical behavior; retaining their execution machinery in the replacement is not necessary for comparison.

**Implementation milestone (now implemented for the scalar and parser-completion slice):** migrate Agent's public normalization handle and convenience methods, engine initialization, and the normal language-test path to WorldManager. Move the parser publication and stream lifetime dependencies behind that boundary, with local continuation as those paths become active. Preserve the `.tst` inputs and expected outputs. Port useful compiled behavior tests away from direct GraphNormalizer calls, including the qualified nested-source case in D02D. Report unsupported semantics explicitly even if their unchanged printed form happens to match an expected result. Do not make the real test path fall back to the old solver.

Delete obsolete runtime code and temporary test scaffolding when their callers are migrated. Do not keep the old solver linked solely to compile tests that call its internals; preserve their useful behavioral assertions through the new interface. The separate scalar harness is an initial validation tool, not a second permanent engine test path. More language coverage follows on the normal test path; full language support and Slipstream integration are not prerequisites for the engine cutover.

**Reason and alternative:** staying in a separate scalar harness until the whole replacement is implemented would delay feedback from the actual language tests and prolong duplicate machinery. An early cutover makes unsupported features visible while the reference folders remain available for comparison.

**Validation and cost:** build TestProteus from CodeDog, identify the replacement engine, run the supported historical scalar cases and report a language-suite baseline with unsupported features separate from semantic regressions. Verify that no old solver runs. Exercise input arrival and cancellation when the stream path migrates. Report removed dependencies and production source as well as added code; cutover must not introduce a second traversal or scheduler.

### P02 implementation evidence, 2026-10-11

The normal Agent/ProteusCore/TestProteus path now uses the CodeDog WorldManager. The initial 335 scalar/session checks have moved into TestProteus, with 14 local input-lifecycle checks and an incomplete-RHS parser regression. GraphFoundation and 44 native graph runtime headers have been removed. Unsupported language features never call the reference engine. All protected language fixtures are unchanged; compiled assertions awaiting a port remain named `NOT_PORTED` failures with exact recovery locations in the migration inventory.

Parser readiness and wait registration use the same model lock. Potentially blocking parser reads release it, and completion resumes only the keyed infon's existing waiting frames. This supplies the minimal active stream contract without introducing another queue or restarting a goal. Native C++ is restricted here to thread/lock bindings and the exception-safe parser lock guard; reasoning remains in CodeDog. Full requested-edge continuation and shared deductions are still pending stage 3.

The old printer consulted solver-specific representation receipts. Removing that dependency makes retained constraints visible; the real language tests expose the remaining consolidation/canonical-printing gaps. Preserve those expectations rather than restoring old receipts or silently accepting the new output. The [implementation status](normalization-design.md#implementation-status-proteus-engine-cutover) records the exact baseline, costs, removed source and unsupported boundaries.

### P02 Retained physical-list and signed-number assertions

**Validation increment, 2026-10-11.** Restore the ten original registrations for nested/embedded lists, inferred nested/embedded counts, lazy billion-member lists, conflicting children, list templates, empty lists, signed parsing, signed replay/copy and expression size modes. Independent clients linked to the generated library first verify that these behaviors already work. The ports retain the original value, size, flag, partial-result and source-preservation assertions; no solver behavior changes.

The obsolete count-Set trace is replaced by checking the inferred literal size after removing the parser's original count evidence. A completed-replay work revision is replaced by zero frames/publications and unchanged payload pointers. The lazy-span work bound counts replacement frames, while still requiring zero materialized members. These checks preserve the observable purpose without recreating old scheduler APIs. General subscriptions, definition-dependent signed values and tests requiring mutation of borrowed sources remain pending rather than weakening their assertions. This applies P02's existing test policy; it introduces no normalization semantic or planning decision.

### P02 Retained string and extent-boundary assertions

**Validation increment, 2026-10-11.** Restore the original `graphFoundation/string`, `copyPrefix` and `fractionalSpanExtent` registrations. The first checks string acquisition and inferred size, the second directly checks the existing storage helper's prefix and metadata preservation, and the third preserves an unknown parent size when its embedded child supplies a fractional extent. A generated shared-library client confirms all three original assertions before porting. Status checks replace only the old handle API; there are no production changes.

The sibling `invertedSpanExtent` case still reports unsupported where its original test requires partial information, so its assertions remain pending. The seven existing reference-registry failures were also traced to unsupported selection requests, each stopping at the virtual graph reader with one frame, no publication and no recorded selection reference. Their failure counts and original assertions are unchanged. This distinguishes missing semantics from a newly introduced list or registry regression.

## Settled direction and retained constraints

### G01 Graph semantics and justified optimizations

**Accepted design objective, reaffirmed 2026-10-10.** New semantics should be represented through changes to the graph, and semantic shortcuts should have theorem-based justification. The reason is composability: new constructs should use the common reasoning system, while skipping work preserves meaning. The precise rule representation, proof mechanism, native primitive boundary, and solver architecture remain open in D02, D06, D07, and D09.

### G02 Decision history and consolidated specification

**Accepted process, 2026-10-10.** Maintain this decision history with reasons and alternatives, and maintain a separate consolidated design. Evaluate streaming, Big-O, and competing designs at every stage. The reason is to make both the current design and the rationale for it reviewable without treating tentative suggestions as settled behavior.

### G03 Replaceable WorldManager reasoning interface

**Accepted architecture boundary, 2026-10-10, from the user's clarification.** Factor the complete reasoning interface through the `WorldManager` class in `WorldManager.dog`, following the replaceability described for Proteus3. A different reasoning implementation can be selected by substituting a differently implemented `WorldManager.dog`; reasoning callers depend on that contract rather than implementation-specific scheduler or graph classes.

**Reason:** preserve the ability to replace the reasoning system as a unit. The internal solving architecture can change without forcing reasoning clients to change with it. This chooses the interface boundary, not the previous engine's algorithms or an exact new method list.

**Alternatives:** exposing the present C++ graph implementation directly to callers is not the intended architecture. Internal helpers remain possible behind WorldManager. The request, publication, result, subscription, and cancellation operations needed by the eventual solver must be expressible through its contract; their exact signatures are still to be specified.

**Streaming and cost:** replacing the reasoner must preserve the chosen stream/request lifecycle at this boundary. Measure any dispatch, conversion, or data-copying overhead; the boundary itself is not a reason to duplicate the model or traverse it again. This is a design decision, not a claim that current code already satisfies the replacement test.

### G04 CodeDog source and temporary C++ experiments

**Accepted implementation policy, 2026-10-10, from the user's clarification.** CodeDog remains the maintained source for the reasoning implementation. Faster iteration or runtime optimization in C++ does not by itself justify maintaining a separate C++ reasoning system and losing CodeDog's other benefits.

Two development options remain available: improve CodeDog or its build workflow when build time is the problem; or unpack generated C++ and work there temporarily until a concrete problem is solved. Bring the accepted solution back into CodeDog source, including generator changes when needed. Regenerate and verify the solved behavior before treating the experiment as integrated.

**Reason and alternatives:** this retains CodeDog's benefits while allowing focused experiments at generated-code speed. Permanently maintaining the solution only in C++ is not the chosen outcome. Which build optimization or experiment layout to use remains a practical decision based on a concrete problem.

**Streaming and cost:** the generated-code experiment must exercise the same relevant streaming behavior as the maintained implementation. Distinguish generator/build time from execution time and memory; a faster build does not establish a faster normalization strategy. This policy does not initiate a source migration or CodeDog optimization during the design discussion.

### G05 Virtual graph between POVs and the solver

**Accepted architecture boundary, reaffirmed 2026-10-10.** The solver reads and writes POVs through an interface presenting a virtual graph. WorldManager remains the complete external reasoning interface (G03); this is the semantic access boundary inside the implementation. Reads expose usable relationships and pending links; writes apply semantic results and consolidate fully merged RHS work. A second materialized copy of the model graph is not required.

**Reason:** separate the storage representation from reasoning routes, permit useful intermediates to be skipped, and support directions beyond hard-coded forward copying. Nesting, qualification, and context remain properties of the exposed relationships. Exact operations are still to be specified; accepting the boundary does not claim every edge is an unqualified identity or every write is a scalar copy.

### G06 Separate branch and worktree for the replacement

**Accepted, 2026-10-11.** Develop the replacement on `codex/normalizer-redesign` in `/home/bruce/devl/Proteus4-redesign`, within the existing Proteus4 repository. Keep the project named Proteus4. Checkpoint `b52322a867d2be2c1fda186929b05dc0c70e8be4` on `codex/proteus4` preserves the prior working state, including source changes, regression tests, this design discussion, and diagnostic evidence. The original checkout remains at `/home/bruce/devl/Proteus4`.

**Reason and alternatives:** a separate worktree keeps the reference implementation available for comparisons while the branch permits replacing the solver and retiring superseded code. A separate repository fork is unnecessary for this continuing project and would complicate shared history and comparisons. Preserve parser, POV storage, printing, and tests where their contracts fit; do not adopt existing solver machinery merely because it is present in the starting checkout.

**Implementation boundary:** the new solver follows G03–G05: the complete reasoning interface is WorldManager, CodeDog is maintained source, and POV access presents a virtual graph. Branch creation does not itself replace the runtime. Exact interfaces and the unresolved semantic cases remain on the existing agenda. The initial branch setup changes only development guidance and design documents; no replacement solver is implemented by it.

**Validation and cost:** both checkouts were verified against a manifest of the checkpoint's file contents, modes, symlinks, and deletions. Saved diagnostic logs are included. Generated builds stay in the original checkout; the replacement uses separate build output and the same external public-world resource link. No normalization complexity or performance change is claimed from repository isolation.

### G07 Agent owns sessions

**Accepted, 2026-10-11, from the user's clarification during implementation.** Agent continues to own and track sessions. WorldManager handles reasoning for the requests belonging to those sessions. A session can contain multiple requests; ending one session releases or cancels its unfinished work without ending another session. Agent shutdown closes its sessions.

**Reason:** replacing the reasoning implementation must not remove the Agent's role in managing interactions and their lifetime. The complete reasoning interface remains WorldManager (G03); session ownership belongs to the caller side of that boundary. The initial implementation puts session registration, ownership checks and closure in Agent, while WorldManager contains the scalar solving loop and per-request cleanup.

**Implementation and limits:** Agent now routes both its ordinary normalization entry point and explicit sessions through WorldManager. TestProteus exercises this normal engine path. Runnable solving is synchronous; parser completion continues waiting requests under the model lock. Requests and cancellations remain separate even when they await the same input. Sharing in-progress deductions remains later work. See the [implementation status](normalization-design.md#implementation-status-proteus-engine-cutover).

### B01 Existing semantic constraints

**Retained baseline, not newly decided by this agenda.** Current [AGENTS.md](/home/bruce/devl/Proteus4/AGENTS.md) and the recorded clarifications in [open-questions.md](open-questions.md) constrain the starting examples. They include nominal typed fields, distinct occurrences and contexts, sparse/open safety, partial definitions, selection precedence, and guarded temporal preservation with `%?`.

The consolidated design records these constraints and their sources. The later D02 decisions govern default stopping and the lifecycle of ordinary information arrival; older descriptions of automatic goal restart do not carry forward. Other baseline constraints can be reconsidered explicitly during design; an architectural convenience or existing implementation gap does not silently change them. Current source is evidence of what the engine does, not by itself a justification of what it should do.

### D03S Shared correspondence requests and consumers

**Accepted direction, 2026-10-12.** The user approved the four implementation steps and cross-route validation proposed in the review. Whole-list normalization, member correspondence, intersection captures, and read/write search must request relationships through one correspondence contract. Multiple algorithms remain appropriate when their premises establish the same semantics.

**Evidence and reason:** the review reproduced a whole-list prefix merge that found a member while normalizing only that member failed; concatenated and named sources worked through some routes but not others; symbolic billion-item skipping worked for a one-item span but not a scalar member. These differences arose at layout and dispatch boundaries, not in the shared scalar merge. The initial request/result separation preserves the existing algorithms so subsequent changes have a clear regression boundary.

**Contract:** preserve relation qualifiers, occurrence ancestry, requested coverage, correlated bindings, and local wait progress. Distinguish acquiring asserted facts from proving a query predicate. Reads project checked facts; writes constrain the proved source occurrence and retain atomic publication. Selection does not establish full normalization of the source. Definitions and listSpecs contribute relationships rather than alternate search implementations.

**Validation:** retain every protected fixture and expectation. Compare whole-list/member/span requests; literal/embedded/concatenated/named layouts; constrained/unconstrained prefixes and suffixes; direct selectors/path syntax; and read/write source identities. Include rejection, unknown evidence, parser continuation, cancellation, replay, and work proportional to visited structure and output. General ambiguity has no assumed linear bound; known-width skips must not enumerate sparse counts. No planning or path costs are introduced.

**D03S implementation evidence: logical layouts and captures.** Member capture is a width-one instance of the existing finite-span traversal. Explicit prefix/suffix constraints use the same predicate check as the chart. A variable-width event transfers the unconsumed cursors and established capture into that chart; the old overlap oracle caught a dropped-capture bug in this transfer, fixed before acceptance. The shared header-entry operation also prevents empty patterns from accepting a source whose list type has not been established. Borrowed definitions and concatenations are exposed structurally rather than normalized wholesale. The original 27 suites plus the new 86-check suite pass; the full retained failure set is unchanged. No costs or speculative planning were added.


**D03S implementation: consumers and publication.** Lower dot/index paths into existing selectors rather than introducing separate read and write searches. A dot predicate is the existing negative-repeat/positive-capture pattern. Position and span syntax use the existing positional proof. Whole-list finite pairing now carries the common correspondence request; the duplicated member-coordinate walker was removed. The algorithms remain distinct only where the available evidence justifies different work.

Source occurrence identity is part of a successful result, not recoverable from equal payloads. In particular, later list refinement must not replace the original capture mapping. Span updates apply the same checked occurrence update as scalar writes. Stage updates in the request and let later steps read them; prepare every publication destination before mutating the model. This supports atomic multi-field/span updates and cancellation without a separate write matcher. Borrowed definition bodies remain read-only. Returning the parent after an edit requests that parent's normal obligations; silently omitting unexpanded definition fields is not an accepted shortcut.

Reference-only intermediate steps avoid evaluating unused record fields. Final acquisition and parent normalization are separate demands. Path-valued layouts expose the selected occurrence to the existing structural cursor and continue at that link. Finite structured predicates use recursive ordinary fact comparison; negative templates invert only proved comparisons, and nominal identity remains independent of structural equality. Unordered/open structures and bounded repeated templates still need additional semantics. A zero-width match must have evidence of the source list type; an expression container alone is not that evidence.


Cross-route validation reproduced two scope/proof gaps. A direct indexed list ignored an unused contradictory suffix, but a path-valued layout evaluated that suffix. Propagating the existing reference-only demand through the path removes that extra normalization; tests vary the unused suffix from 8 to 512 members. Indexed source traversal also lacked the known-width skip used for captures. Both now use the same list-width proof. The width must belong to a proved list layout, not a scalar such as a three-character string; pending prefix/suffix predicates prohibit skipping their comparisons. These are shared proof conditions, not syntax-specific answers.


The full protected suite caught an incorrect one-based assumption in the newly added slice probes. The existing `slice/sugar` fixture and Proteus3 `buildIndexIntersection` agree: items use one-based indices, while a slice index is the number of members before its selected span. Correct the lowering and only the new probes; protected expectations stay unchanged. End-relative coordinates preserve this distinction, including boundary zero. The existing `temporal/sBeginField` fixture also prevents dot lookup from treating `.begin` as an ordinary named field; boundary providers remain unsupported. Scalar slice specifications remain an explicit boundary rather than being treated as embedded lists. A plain untyped list definition has no outer inheritance edge, so the existing nominal-exclusion proof applies to it without equating structurally similar named records.


Navigation keywords also need their semantic premise: the predicate must be bare. Cross-checks reproduced `.first:8` returning the first value 7 and `.last:7` returning the last value 8. A shared `pathOperator` classification now distinguishes bare navigation words from ordinary predicates carrying values or shapes. Such constrained predicates go through the same matcher as every other field; boundary/temporal providers remain explicit unsupported operations. The keyword spelling alone is not a valid optimization theorem.


**D03S acceptance evidence.** The four consolidation steps are implemented and validated in the replacement engine. All 29 WorldManager suites pass; the two new suites' 250 checks also pass in an independent shared-library client. The final generated targets have identical bodies for all 103 graph/manager/request/Agent-entry methods. The full retained inventory recovers 20 original default failures, adds two passing suite registrations, and introduces no newly failing names. All protected fixtures, historical registrations and reference assertions remain unchanged. The consolidated specification records the remaining unsupported semantics and the two default output mismatches; successful compilation or a smaller failure count is not treated as proof that those features are complete.

### D03T Structured span correspondence for type-changing list patterns

**Implemented direction, 2026-10-12.** The eight failing `defaultTests.tst:parse/` fixtures describe one operation: a target member consumes a source span. A string terminal consumes its established byte width; a nested list consumes the spans of its members; a listSpec repeats that same operation; a finite OR supplies alternative templates. Keep these under `WorldCorrespondence` and reuse ordinary scalar matching, projected frames, scoped requirements, logical source layouts and atomic publication. Do not add separate handlers for the named fixtures or a second language parser.

**Qualification and proof.** `==` requires an accepted mapping to end at the source endpoint. `==:` admits prefix mappings. A given list size constrains the number of resulting members, independently of the number of source bytes or members consumed. Ordinary nesting remains in the result; embedded occurrences contribute their member count to their parent. Unbounded repetition that can consume zero input remains partial because it admits arbitrarily many outputs; a given finite count can bound such a repetition. Multiple accepted mappings also remain partial, with no arbitrary branch publication.

**Continuation and alternatives.** Memoize each checked template at each requested input boundary. A list state records its member slot, source boundary, accumulated sequence and proof; its key additionally includes member count only when that count constrains future work. Equivalent continuations share a proof node. A later alternative marks that proof ambiguous, which propagates through accepted parent proofs without replaying transitions. Lists and strings use the same goal composition. This chart handles variable-length nested spans; the existing deterministic correspondence and regular member chart remain useful under their narrower premises.

**Definitions.** A type-changing test of a named unknown must first acquire the available meaning that supplies its template. This is a dependency ordering rule, not strategy planning. An unconstrained named OR domain denotes its alternatives, preserving their own nominal types (`Sat`, `Fri`, `Sun` in `parse/lang`); it does not require each alternative to inherit the domain's name. General nominal inheritance remains unsupported. A listSpec may retain an OR frame, and the span matcher uses the existing alternative members. Ancestor requirements are combined through ordinary derived relationships, sequentially before their result is used.

**Storage and cost.** Source lists use the existing logical cursor, caching only demanded occurrences and their acquired facts. Header inspection determines whether a concatenation supplies lists or text without normalizing unused list suffixes. Text expressions supply borrowed leaves. The first experiment repeatedly sought string windows through an unbalanced rope: 100/200/400 fragments visited 5,249/20,499/80,999 text nodes during publication. A lazy leaf index and direct leaf windows reduce these counts to 100/200/400. Sequential windows retain the current leaf; discontinuous branch access uses binary lookup. No substring copies are needed before publication.

Deterministic fixed-width repetition has linear numbers of input visits, chart states, terminal checks and output nodes; ordered map operations add their lookup costs. General ambiguous nested patterns can have polynomially many boundary combinations and outputs; no general linear bound is asserted. Given extents do not enumerate missing source data. Parser waits preserve the exact source/template dependency and chart, and cancellation publishes nothing.

**Scope and validation.** This increment covers whole-list type-changing correspondence with finite available list/text input. Type-changing member-only selection, recursive grammars, general open-source spans, unknown-width string terminals, negative structured patterns and unresolved template relationships remain explicit boundaries. In particular, normalizing just the first member of `{*3+$ *4+$} == 'CatDogs'` still needs extension of the parent correspondence route; passing the whole-list fixtures does not establish that route. `align4b`, planning and path costs remain deferred. Protected fixture expectations and historical assertions stay unchanged. Three replacement-engine unsupported guards become `{1}` success checks; an unknown qualified source becomes a partial comparison while retaining its no-publication assertion.

**Acceptance:** all 19 parse cases, 30 WorldManager suites and 350 new assertions pass; the independent shared-library client passes the same 350 assertions. The full inventory recovers nine existing failures without adding any or changing remaining diagnostics. The consolidated design records build, integrity and cost evidence. Both targets regenerate from CodeDog and have identical reasoning/text-cursor method bodies.


## D03U Selected structured correspondence (2026-10-12)

**Decision.** A member request against text uses the existing structured span chart and returns its captured frame. Literal template layouts are borrowed; predecessor widths or predicates are demanded as needed. An asserted, uniquely determined capture can finish without requesting its suffix. Patterned intersection input still checks the required predicates and preserves ambiguity. Neither the containing list nor its unrequested siblings is published.

List sources retain the existing positional/pattern correspondence path. Source classification borrows named meanings and concatenation headers rather than value-normalizing a named record merely to discover its layout. Target layout traversal may expose members whose parent has relationships; those relationships remain available to the selected member. Source and alternative-domain traversal still require closed layout relationships.

**Reason.** A list member count and a string byte length are different coordinates; comparing those headers cannot establish a token mapping. Reusing the span chart preserves the same widths, grouping, overlap proofs and local parser continuation used by whole-list parsing. Copying or normalizing the parent would lose the demand boundary and occurrence provenance needed by subsequent path steps.

Selected string projections supply facts, not an editable source occurrence. Text-window writes and chained navigation through synthesized grouped output need an additional projection interface. General selected list regrouping, explicit prefix members with a shared structured listSpec, recursive grammars and unknown-width text terminals remain deferred. Planning and path costs are unchanged.


## D05B Nominal record field correspondence (2026-10-12)

**Decision.** A plain field-valued definition supplies nominal field constraints and omitted immediate fields. Index its unique nominal members, then align each supplied occurrence with its corresponding declaration field. Verify nominal identity with the existing comparator and combine facts with the existing derived-pair merge. Preserve supplied field order; insert omitted declaration fields before the next matching supplied field and append remaining omissions. Given total extents remain constraints. Unmatched fields are admissible only through an open declaration remainder.

The index is a candidate lookup, not an inheritance theorem. Duplicate fields or unproved inherited identity remain unsupported. Counted/listSpec definitions continue through list correspondence; field alignment must not erase their extent or repeated constraints. Unrepresented relationships stop publication rather than being discharged with the meaning.

**Demand scope.** Explicit normalization of a supplied named record requests its immediate omitted fields. Its supplied list-valued children are acquired without recursively requesting their omitted fields. Thus returning `spoke` adds `color`, while returning `wheel` leaves its supplied `spoke:{length:123}` intact. A primitive type explicitly supplied in `left:_` or `color:$` is valid partial information even without a separate definition of that field name; a bare unknown name still needs available meaning.

**Publication.** Prepare field order and new occurrences before any mutation, then relink original supplied POVs at publication. Matching payloads do not authorize replacing those occurrences. Borrowed declarations stay unchanged, parser waits retain the current dependency, and rejected/cancelled requests publish neither edits nor new fields.

**Cost and alternatives.** Ordered indexing and two forward passes cost O((N+D) log(N+D)) key work for N supplied and D declaration fields, plus ordinary field reasoning and output. A nested search for every field would add O(ND) comparisons; positional pairing would conflate different nominal fields. No cost planner or new goal restart is introduced. General inheritance, overloaded/duplicate field resolution, unordered records and definition-instance writes remain separate work.


## D03V Known-endpoint selection and occurrence context (2026-10-12)

**Decision.** Evaluate a computed selector coordinate through an ordinary scalar frame. Keep the literal fast path, require a known nonzero integer, and retain the coordinate frame across waits. For a negative intersection coordinate and a proved source endpoint E, lower E+coordinate to an unconstrained prefix span followed by the original borrowed pattern. The shared `offsetDomain` construction also serves zero-based path slices. Item indexing stays one-based; slice boundaries stay zero-based. Unknown or insufficient endpoints remain partial.

**Reason.** The original negative fixtures encode `(-2)` as a concatenation expression, so reading the size slot's numeric field is not a proof of the coordinate. Reusing scalar evaluation covers that syntax without a minus/parentheses special case. Lowering to ordinary prefix/span correspondence reuses symbolic skipping, nested traversal, predicate checks and capture publication rather than adding a reverse traversal solver.

**Occurrence context.** A generated input POV is a relationship adapter, not a new model occurrence. Correspondence retains an existing `inputContext` when available, including ancestry and whether the source is a borrowed definition. The previous adapter discarded this information for spans: `borrowedNested.part@[-2:*2+{...}]={7 8};` could mutate the shared definition of `borrowedNested`. The corrected common source-domain selection prevents both positive and negative span writes through borrowed definition occurrences. Definition-instance writes remain unsupported.

**Streaming and cost.** Coordinate and endpoint waits continue at their exact dependencies. The offset lowering adds constant structure; traversal costs the visited represented spans and selected output, not the magnitude of a symbolic prefix. Cancellation, unknown endpoints and failed ownership checks publish nothing. No backwards scan, planner, path cost, persistent parent-progress cache or goal restart is introduced.

**Layout precondition.** A supplied representation of a named list is not proof of its declared logical member layout. For example, selecting the second minute from an hour stored as seconds must not return the second stored second. If the named meaning supplies an unapplied listSpec, traversal reports that template correspondence is still required; an unfinished meaning waits at that meaning. This guard applies to positive and negative coordinates and spans. It neither converts units nor matches particular type names.


## D03W Numeric domains as correspondence predicates (2026-10-12)

**Decision.** Evaluate a scalar expression through its ordinary frame, then apply its outer predicate negation. Numeric predicate comparison asks whether the supplied value domain is contained, disjoint or unresolved relative to the required domain. Domain membership does not equate representation endpoints; strict identity retains its separate endpoint checks. Complement only a proved match or nonmatch. A partial overlap never permits skipping an earlier candidate.

**Selection.** A proved negative predicate supplies the selected candidate, not the exclusion itself. Positive range selection keeps the checked target endpoint and the candidate's displayed form; it does not mutate or identify the source occurrence. Dot paths and intersections obtain these facts at the same correspondence boundary. The existing matcher, scalar queue and interval arithmetic supply the operation; no range-specific search loop is added.

**Cost and streaming.** A simple first-match search inspects each visited candidate once and retains its predicate/candidate frames on parser waits. The finite search oracle, rational endpoints, source occurrence identity, cancellation and 16/64/256-member work checks validate that path. General ambiguous patterns and later semantic link arrival remain separate contracts.


## D03X Projected patterns and supplied output prefixes (2026-10-12)

**Decision.** A non-OR intersection in a pattern consumes a matched body span and returns its selected member or marked span. Compose this projection as another goal in the existing hierarchical correspondence chart. The consumed source boundary and returned output are distinct. Prepare and retain the projection body once; memoize its matches at requested source boundaries. Last, first, marked and positive literal indexed selection use the proved body result. A pure repeated indexed body requests only its required prefix; an explicit body keeps its own layout and suffix predicates independently of the return index.

A literal list's `<~` input supplies the chart's source relationship. Atomic predicates inside these projections use the common membership comparator. The resulting list supplies ordinary outer relationships and meanings through the existing frame. There is no separate range-filter loop, recursive normalize call, cost planner or restart mechanism.

**Supplied outputs.** A projected listSpec generates output members. Existing members in that list constrain those outputs; they do not consume raw source positions. Evaluate each supplied output constraint once, retain its current chart state across waits, and compare it through the common matcher. This also makes a published partial projected result usable on another normalization request. Its retained `==` input relationship expresses the remaining obligation without a private parser-only representation.

**Partial results.** If an unbounded projected repetition cannot finish its next match against an available finite source, retain the longest unambiguous proved output prefix, the original template and the original input relationship. `range/select1` therefore remains open after `2 3 4 5` when the trailing source is `6 7`. A given output extent is never dropped to enable that publication. Unresolved predicate overlap, ambiguous mappings, zero-width unbounded repetition and required parser waits publish nothing speculative.

**Symbolic candidates.** Containment proves membership, disjointness proves exclusion, and partial overlap proves neither. Selection preserves the candidate's explicit interval and independently checked output endpoint. The `range/select3` output member of size 4 remains distinct from its source member of size 3. New explicit constraints on an output cannot mutate that source. General semantic link-arrival propagation across requests remains deferred; these checks do not claim automatic updates from later source mutations.

**Ownership and continuation.** Output occurrences are independently published; source values and shared templates remain borrowed. A marked span returns the span itself before traversing its contents. Header-only predicate proofs acquire the selected value through its ordinary frame before publication. Projection-body readiness is checked at the original parser-owned infon before constructing a coordinate-adjusted view. Source, body, predicate-operand and supplied-output waits keep the exact current dependency and prior chart work; cancellation publishes nothing.

**Cost and boundaries.** Simple disjoint-prefix filtering uses one source cursor and linear numbers of frames, checked template/boundary pairs and output nodes. Ordered memo tables add lookup costs. Evaluating supplied output-prefix constraints adds one pass; their comparisons are charged to chart states. General overlapping nested patterns retain the chart's ambiguity and potentially polynomial boundary combinations; no general linear bound is claimed. Computed/negative projection coordinates, projection-local extra obligations, recursive grammars and general unresolved source spans remain explicit boundaries. The previously supported standalone negative selectors are unchanged.

**Acceptance.** All six default range fixtures, all 20 focused numeric-range fixtures and all 36 WorldManager suites pass. The three range suites pass 560 checks in both the regenerated executable and an independent regenerated-library client. Simple filters over 17, 65 and 257 source members use 78/270/1038 frames and 67/235/907 correspondence checks. The full inventory recovers six original failures across D03W and D03X, including both every-other-member fixtures, with no new failing names or changed remaining diagnostics.

## D03Y Environment roots compose with ordinary correspondence (2026-10-12)

**Decision.** Agent supplies its current world view when creating a normalization request. The request retains that root, including across parser waits. `%W` exposes that borrowed occurrence to the existing path selector; it does not normalize the whole world before a field can be read. A correspondence source that is itself a path resolves its occurrence once before inspecting its layout. Its original relation qualification is retained. Declaration entries are not matching value candidates; a field search can pass them without treating an absent value as uncertain evidence.

**Reason and ownership.** World access was previously rejected at the generic scalar boundary. Exposing an environment root and resolving a source reference are graph operations, so field reads, selected intersections and writes should reuse the same occurrence selection and staged publication. A read does not identify the result container with the world or copy into shared source definitions. A conflicting write remains atomic. Unavailable world context stays partial.

**Streaming and cost.** Retain the selected root and the exact candidate wait. Replacing the Agent's world while a request waits does not silently rebind it. An unused unfinished suffix is not a dependency. Root acquisition costs constant graph work; lookup and correspondence retain their established traversal costs. No world cache, whole-world prerequisite or goal restart is introduced. Other environment and temporal cursor providers remain separate work.

## D03Z Literal ordering and named record values (2026-10-12)

**Decision.** Ordered/unordered layout and T-list status are facts carried through ordinary literal reads, list identity, definition application and publication. T-list status propagates through a list identity; this does not by itself implement temporal preservation. An unordered description has an implicit remainder: physical member count does not establish its total size. An explicit total smaller than its known members is a contradiction.

Named record meanings use the existing nominal field correspondence. It matches each supplied field, inserts omitted definition fields, retains supplied order, and carries the definition's unordered layout even when the instance initially contains only one field. An unordered meaning without an explicit total permits additional supplied fields. A closed ordered meaning retains its previous boundary checks. Bare named fields inside a described list can remain partial if no definition is available; a standalone unresolved named-value request keeps its explicit unsupported boundary.

**Named values and limits.** A definition whose body is itself named can supply its checked value to the declared name. Preserve that outer name and the body's layout. This is ordinary meaning application, not a proof that arbitrary differently named predicates are interchangeable. Nominal inheritance comparisons still require additional evidence; sibling types with equal structure remain distinct. General unordered alternative search is separate from this unique-field correspondence.

**Streaming, ownership and cost.** Record members and meanings retain ordinary frames and exact input waits; rejected or cancelled requests publish nothing. Shared meanings remain borrowed. A record index avoids permutation search; field work is linear plus ordered-map lookup and the work of each required value. Implicit unknown membership stays partial without fabricating a total size. No planner, new search loop or restart is introduced.

## D040 Homogeneous definitions supply unit coordinates (2026-10-12)

**Decision.** A finite ordered definition consisting only of a positive integral count and one repeated named unit proves a multiplicative coordinate conversion. A chain ends at an unconstrained numeric base definition. Reject this route for cycles, value restrictions, heterogeneous layouts or incompatible base identities. Unit names are ordinary definitions; no time-specific names occur in the solver. The source representation determines the addressed extent, independently of the outer declared count.

A path or finite homogeneous intersection requests a window in these coordinates. Both use the same retained structural cursor, measured segments and projection. Ordinary nested lists are entered only with unit evidence. A sparse gap contributes its arithmetic width; walking past a billion represented members does not create them. Project only the requested composite view, borrowing the checked source leaf information. A containing world's ordinary named-field lookup remains field lookup: unit conversion requires a homogeneous source representation.

**Writes and ownership.** Each temporary projected leaf retains its original occurrence; each projected composite retains its children. Staging a write follows those origins after ordinary scalar/list comparisons have succeeded. Grouping does not equate differently sized containers or rewrite the physical source layout. Conflicts and cancellation publish nothing. Unit-definition T metadata carries into a demanded composite. Sparse positions inside a gap still require a demanded occurrence/split operation; this increment can skip gaps but does not implement those writes.

**Streaming and cost.** Retain each structural cursor and its pending member across an input wait. Positive windows stop when their required suffix is established; negative windows require a known endpoint. Definitions are inspected structurally and the active definition set is shared along a chain. For S stored positions, definition depth D and O demanded output, work is O(SD + O), apart from existing value normalization; depth does not multiply the traversal of source positions. Storage covers the visited segment evidence, active ancestry and demanded view. No persistent parent-progress cache, planner, legacy solver fallback or restart is added. More general pattern/unit alignment remains with the existing correspondence engine until its premises are proved.

## D041 Inherited type evidence is not a primary name (2026-10-12)

**Decision.** Applying a type-only listSpec qualifies a member without replacing its written primary name. If that member has no primary name, retain the checked nominal evidence in the model's existing `addedTypes` storage. Read that evidence into the same scalar facts for later type selection, comparison, unit measurement and writes. An explicit named RHS or a value-producing template keeps the existing primary-name behavior. No printer exception is introduced, and the evidence survives template discharge and later requests.

The current facts representation supports one proved inherited nominal when there is no primary type; broader nominal conjunction and inheritance proofs retain their existing boundary. This change does not declare differently named types identical. Direct and batched ancestor listSpec application mark their contribution as inherited; ordinary relationship qualification is unchanged. Projected unit leaves retain their proved unit type through the same additional-type representation.

**Reason and cost.** The previous merge promoted a qualifier into a primary name, turning every supplied `1` into `second:1` and obscuring the distinction between given members and newly represented named values. Dropping the type on discharge would lose facts. Keeping it in existing model storage preserves both semantics and written names with constant metadata per member and no extra source traversal. Parser waits, atomic publication, source ownership and numeric completion without size remain unchanged. Print/reload is not a requirement.

**D040–D041 acceptance.** Regenerated library and executable agree across all 148 WorldManager-related method bodies. All 40 WorldManager suites pass; independent library clients pass 89 unit-window and 44 inherited-type checks. Default failures fall from 98 to 67 (332 fixtures); the full inventory falls from 1490/1900 to 1459/1902 with no new failing names. All 15 protected fixture hashes, historical registrations and archived assertions are unchanged. The unit-view scale checks visit 33/65/129 structural positions for 32/64/128 leaves. Sparse materialization remains the next increment.

## D042 Demanded sparse occurrences and atomic span edits (2026-10-12)

**Decision.** A proved homogeneous window can expose a base-unit position inside a known sparse extent. Pure numeric pattern members share the pattern's proved numeric base unit; fixed typed prefixes and suffixes contribute arithmetic widths. Other predicates remain with ordinary correspondence. Sparse recipe reads stay partial, and positional acquisition may return the bare named recipe. Unknown output never becomes a numeric zero merely because its old container was an intersection or a path.

A wholly unknown requested window remains a counted listSpec, including a billion-position request. Retain its original source and coordinate offset so subsequent projection composes back to the same source. Checked values supplied to a span retain inherited unit qualifications and their written names. Copy the ordinary list requirements when returning a unit or path result; partial values must not lose their templates.

**Publication.** Stage all demanded sparse writes after ordinary value comparisons. Coalesce writes to the same source position through the scalar merger, sort each source's demanded positions in descending order, then reuse the model's existing sparse prefix split and head exposure. An implicit whole-list tail acquires one compressed remainder at publication. Validate the source and model integer bounds before publishing anything. Rejection, cancellation and waits produce no source split. A changed source extent cannot receive stale coordinates after a wait.

The virtual graph supplies the parent and occurrence to the model edits. This avoids relying on legacy `pParent` population, storing temporary parent links, or repeatedly searching the parent's prefix. Existing model callers retain their original defaults. Existing repetition-family remapping preserves a retained occurrence's identity when it materializes. Open typed descriptions use the existing morphological collection-name operation; opaque named listSpec recipes remain contextual rather than failing as unresolved standalone names.

**Cost and limits.** Structural traversal follows the established unit-window bound and never counts through a represented gap. A wholly unknown window has compressed storage. For K exposed values, staging uses O(K) storage and the publication ordering uses O(K log K) work; splitting receives the already proved source occurrence. Concrete output and constraint evaluation retain their ordinary costs. General ambiguous sparse patterns, native composite-gap materialization and unresolved endpoints remain separate boundaries. No planner, path cost, whole-world prerequisite or goal restart is introduced.

**D042 acceptance.** The regenerated executable and library agree across 152 solver/entry/model-edit method bodies. All 41 WorldManager suites pass; the independent sparse client passes 145 checks. Sparse batches of 32/64/128 writes use 102/198/390 frames and three structural visits. The default suite recovers 22 cases, moving from 67 to 45 failures out of 332; the full retained inventory is 1437/1903 with no new failing names. All protected fixture hashes and prior registrations remain unchanged. Five early WorldManager assertions that expected opaque named listSpecs to be unsupported now check the supported complete/partial results; new checks verify their retained qualifiers. A containing type-only template discharges only when its remaining sparse obligations are already represented by its children; unknown parent extents and uncovered tails retain the requirement.

## D043 Boundary arguments supply ordinary list identities (2026-10-13)

**Decision.** First-item arguments (`<:` and `:>`) expose an ordinary virtual RHS `{argument ...}`. Last-item arguments (`<!` and `!>`) expose `{&{...} argument}`. A known parent extent bounds the prefix. Whole-list requests and selected-member discovery use existing correspondence, requirements, conflict checks and atomic publication. Named targets establish their declared layout before this relationship. A retained source offset lets fixed-coordinate correspondence consume a proved sparse prefix over several smaller target positions without unfolding it.

The RHS borrows the argument; successful publication discharges the applied argument syntax, preserving original member occurrences. A known selected value does not demand an irrelevant argument. Pending argument input resumes at its original parser-owned infon, and cancellation publishes nothing. Non-list arguments and unproved endpoints retain explicit boundaries. Work is linear in visited fixed-width list positions plus ordinary constraint evaluation; no separate matcher, planning cost or restart is added.

**D043 acceptance.** Both regular CodeDog targets regenerate successfully and agree across 153 solver-related method bodies. All 42 WorldManager suites pass. The argument client passes 58 checks; argument, path and end-relative checks together pass 1,106 assertions. Fixed-width lists of 32/64/128 members use 72/136/264 frames. Default failures drop from 45 to 40 out of 332; the full inventory is 1432/1904, with no new failing names. Protected fixtures, archived assertions and prior registrations remain unchanged. Validation caught and corrected partial skipping of represented lists: only empty unconstrained spans admit a retained arithmetic offset; represented lists use structural traversal.

## D044 Finite temporal navigation retains occurrence context (2026-10-13)

**Decision.** `.begin` and `.end` request an identified null occurrence through the virtual graph. Reuse the Agent's existing identity registry and stage new boundary incidence until successful publication. A boundary exists independently of the source's value or available definition. A bare boundary operator takes precedence over a same-named field; a supplied value still denotes an ordinary field predicate. Boundary results use the existing path continuation and may themselves be followed by another boundary request.

`%tprev` and `%tnext` follow adjacent represented occurrences under an ordered T-list, crossing the beginning/end of nested closed T-spans. Ordinary S-lists do not supply temporal adjacency. An absent side of a proved finite layout yields `UNDEFINED`; an open or unrepresented required side stays partial. Named T-spans borrow the existing named-layout cursor. These are finite occurrence-navigation rules, not general temporal preservation, interior cuts, symbolic sparse adjacency or T-rule inference.

**Context and cost.** Carry a borrowed navigation path separately from the frame's demand for parent identities. Ordinary co-propagation already owns those identities and must not request them again. Context-free facts retain the existing shared cache. Context-dependent results are reusable only at the same occurrence path; a completed occurrence can supply a later temporal neighbour. Definition bodies retain their instance's occurrence and remain unchanged. A predecessor chain visits each solved occurrence once, with ancestry comparison proportional to nesting depth, rather than normalizing each earlier prefix again. Mutual unresolved temporal dependencies retain an explicit joint-proof boundary.

**Streaming and publication.** Keep the cursor, named-layout walk and exact parser-owned input across waits. No boundary identity is allocated before publication, and cancellation creates no boundary incidence. Terminal null/undefined values have explicit facts and publication; qualified terminal predicates and new occurrence-identity assertions remain unsupported. Parser/identity allocation adapters are model bindings; all navigation and continuation logic remains in WorldManager.

**D044 acceptance.** All 43 WorldManager suites pass in the regular executable. The independent regenerated-library client passes 29,807 native checks, including the 75 temporal assertions. Predecessor chains of 32/64/128 members use 33/65/129 frames. All 155 relevant generated methods agree between the two regular targets. Default failures drop from 40 to 31 out of 332; the full inventory is 1423/1905, with exactly the nine temporal fixtures recovered and no new failing names. Protected language expectations, historical registrations and archived assertions remain unchanged. Two earlier internal assertions that expected bare boundary access to be unsupported now check canonical identified nulls.

## D045 Checked nominal evidence survives meaning application (2026-10-13)

**Decision.** A successfully applied positive meaning supplies its primary nominal and checked additional qualifications. Retain that evidence in scalar facts and publish it through the model's existing `addedTypes` storage. Keep the destination's primary name. A later request can use the same bound declaration evidence without repeating an ancestry search. Type predicates remain directional; an asserted identity can use a proved subtype relationship in either direction. Equal primitive values or a common parent do not identify sibling declarations. Unprocessed general nominal conjunctions, overloaded meanings and ambiguous inherited field correspondence remain explicit boundaries.

An unresolved nominal identity can use the existing pending-comparison continuation while the target's own meaning is applied. Resume that comparison when nominal evidence arrives. Known leaf mismatches reject immediately. Positive ancestry is not copied out of a negative predicate or combined across alternatives.

**Records and demand.** Unique exact primary field identities can align even when their types inherit another type. The existing field index and ordinary member merger still prove each pair. Unmatched inherited names require additional correspondence evidence. Unordered record predicates compare corresponding named fields independently of storage order; missing or duplicated keys stay unresolved. An omitted field needed as a value continues a copy of its saved predicate frame with the stronger demand, preserving its expression and work-list cursors. Exhausted unknown-valued meanings are partial results, not a reason to requeue them.

**Representation and lifecycle.** An explicit unknown numeric size remains explicit when supplied by a strict meaning. This does not invent size knowledge. Checked additional types remain available after publication, and shared definition bodies remain unchanged. Boundary-source parser errors propagate before any identity is allocated. Reusing a completed occurrence must also satisfy an explicitly requested size demand.

**Cost.** This adds no speculative ancestry walk, planner or restart. Only requested ordinary meanings produce qualifications. For Q retained nominal qualifications, straightforward deduplication/combination is O(Q squared) in the worst case; exact field indexing remains O((N+D) log(N+D)), plus ordinary value work. A larger type hierarchy may justify a shared proof representation later, based on measured need.

**D045 acceptance.** Both regular CodeDog builds succeed and agree across 160 relevant generated methods. All 44 WorldManager suites pass; the independent library client passes 29,865 checks, including 58 new nominal-evidence assertions. Default failures fall from 31 to 30 out of 332; the full inventory is 1422/1906 with no new failing names. `word/setColor` is recovered. Adjective search now selects the correct record but its expanded representation differs from the protected expected string. All protected fixtures, archived assertions and prior registrations remain unchanged. Validation caught an exhausted-meaning requeue loop and a string-format regression; both are fixed and covered by the final runs.

## D046 Selection requests reuse occurrence and boundary proofs (2026-10-13)

**Decision.** A closed anonymous numeric or string literal does not supply an unbound field name. Reject that nominal candidate without evaluating unrelated values; an unknown predecessor still prevents a proved match. A positive type-selection predicate preserves an existing primary name, just as the existing range and exclusion branches return the selected value. For an anonymously qualified member, the explicit descriptor still names the requested view. Copy future list requirements and nominal qualifications along with the facts.

A bracketed literal scalar specification requests ordinary predicate search from its boundary. Lower the boundary through `offsetDomain` and use the same correspondence chart as a dot search. Literal list specifications retain span-window behavior. Negative boundaries require an established endpoint. Dynamically resolved list/expression specifications retain their existing boundary rather than inventing a different span interpretation.

**Occurrence context.** `%` requests the containing definition instance through the retained navigation path. Its owner supplies a given physical layout or a borrowed named layout. Ordinary RHSs and scalar-expression operands retain their caller's occurrence context; this also makes temporal RHSs such as `_ = %tprev` refer to the containing position. Record merges propagate contextual dependence to their consumers, preventing reuse at a different occurrence. A recursively named constructor whose own body is already given does not apply itself again; a value-free alias cycle still needs a joint proof. Reading values represented only in an unfinished enclosing merge remains a separate virtual-layout boundary.

A path forwards an explicit size demand to its selected-member request. Value-only completion cannot satisfy that stronger demand. Publishing a selected result replaces the old containing expression's size, including when the result size is unknown; it must not fabricate an endpoint from the old wrapper. Parser waits retain the selected candidate and consumed prefix; no goal is cleared or restarted.

**Cost.** Boundary search reuses the existing span and predicate scan. Closed unrelated primitive headers require no definition goals; visited source work remains linear for the fixed-width cases tested. Self lookup follows the retained enclosing occurrence path, with cost proportional to its depth. No path costs, planner or separate search engine are introduced.

**D046 acceptance.** Both regular builds succeed and match across 160 relevant generated methods. All 45 WorldManager suites pass; the independent library client passes 29,929 checks, including 64 new provider checks. Default failures fall from 30 to 28 out of 332; the full retained inventory is 1420/1907 with no new failing names. `slice/simpleSugar` and `user/getUser` are recovered. Tests preserve distinct self-dependent instances, requested size, unknown source extents, streaming prefixes and open-list obligations. Protected fixtures and prior registrations remain unchanged. One older unsupported scalar-spec assertion now checks the supported result; the nominal-evidence test now checks preservation of an explicit source name.

## D047 Explicit scalar replacement creates a checked new value (2026-10-13)

**Decision.** `<<=` replaces a positive numeric or string value and its extent with the checked RHS facts. An anonymous RHS retains the destination's declared nominal; an explicitly named RHS supplies the new primary name. The operation creates one new value goal at the destination occurrence, reusing ordinary meaning and retained parent-listSpec discovery. Proofs about the old value do not establish constraints on the new one. A retained edge marker prevents preparing the same replacement twice across continuations; this is not a reset of the original goal.

The RHS's completed expression and identity cursors are not replayed. Parser waits stay at the RHS or newly requested meaning. Source writes use existing staged occurrence publication; rejection, missing values and cancellation publish nothing. Publication replaces a discarded extent even when the replacement size is unknown. Existing source POVs and unrelated members survive. Ordinary identities still reject conflicting values. List replacements and negative/qualified replacements remain explicit boundaries.

**Cost and limits.** Each supported replacement adds one value frame plus any ordinary required meanings or parent constraints. No planner, path cost or fallback engine is introduced. Only retained relationships can constrain the new value: previously discharged anonymous value/extent evidence is deliberately replaced; declared nominal meanings are requested again for this new semantic state. Sparse duplicate replacement ordering remains outside the supported scalar-occurrence write path.

**D047 acceptance.** Both regular CodeDog builds succeed and agree across 160 relevant generated methods. All 46 WorldManager suites pass; the independent regenerated library passes 29,998 native checks, including 69 replacement assertions. Default failures fall from 28 to 27 out of 332, recovering `merge/ident/force`; the full inventory is 1419/1908 with no new failing names. Protected fixtures, historical registrations, archived assertions and unrelated `myTests.tst` remain unchanged.

## D048 External associations are another source of checked RHSs (2026-10-13)

**Decision.** `^` reads or asserts an external property on an exact occurrence. The existing IdentityRegistry owns persistent associations; the normalizer stages new records and value writes until publication. The bearer and property value are not equated. A borrowed definition's navigation context anchors the property to its actual instance, not the shared meaning. A retained parent view carries its proved source alias across publication.

`~` first requests ordinary member correspondence. Only an explicit no-match proof exposes the external tier. Unknown candidates, parser waits, ambiguity and conflicts with a selected direct member do not justify fallback. Existing ordered first-match behavior is retained. Structural dot operators remain dot operators; resolving a word such as `first` still uses a word predicate. The same external-value provider supplies a normally normalized RHS's associated value when a positive requested type differs from the bearer type. Applying the definition itself does not perform that projection.

External values use ordinary scalar/record normalization, predicate checks and staged occurrence writes. New property storage is separate from the descriptor and shared RHS. Existing property updates do not create duplicate associations. Alias lookup recognizes an explicit alias endpoint wrapped by a later POV of the same stored view; it does not broaden general POV identity or identify equal descriptions. Missing properties and multiple external candidates remain unresolved. Preserving the asserted reference's unexpanded presentation remains separate from checking and returning its normalized value.

**Cost and lifecycle.** The direct scan retains existing cursors and no-match evidence; external lookup is requested only at that boundary or a typed RHS projection. Registry snapshots and existing alias proofs are reused, without a second solver or path-cost plan. Current registry lookup scans associations and explicit identity edges; its existing identity traversal can be quadratic in edge count, and endpoint alias candidates can multiply that cost. Indexing should follow measured demand. Parser waits retain frames and staged effects; rejection and cancellation publish neither associations nor source edits.

**D048 acceptance.** Both regular CodeDog builds succeed; 164 relevant generated methods, including registry association lookup, agree between targets. All 47 WorldManager suites pass; the independent library passes 30,078 native checks including 80 new association assertions. Defaults improve from 27 to 22 failures out of 332; the full inventory is 1414/1909 with no new failing names. Direct resolution, external fallback, direct precedence, name-value isolation and typed RHS association projection fixtures are recovered. The asserted-name-reference fixture now returns a checked expanded value and remains a presentation/selection-demand difference. Protected fixtures, historical tests, archived assertions and unrelated work remain unchanged.

## D049 English text yields lexical word occurrences (2026-10-13)

**Decision.** Restore the existing `english-text` to `english-phrase` primitive from Proteus3 `splitLangText` and Proteus4 `WordForms`. Once a positive string value has a proved finite endpoint and its requested work is settled, scan its borrowed text leaves once and produce an ordered sequence of lexical word occurrences. Literal spaces delimit words; repeated spaces contribute no empty word. Spelling bytes, including apostrophes and Unicode, are preserved. The primitive creates lexical descriptions with checked `word` qualification; it does not evaluate a dictionary definition merely because its name matches a token.

This is a deterministic graph value operation, not a second normalizer. Generated member facts use normal staged publication. Source strings and shared definitions stay unchanged, and local parser waits continue the original frame. Unknown string endpoints remain strings rather than being turned into closed token sequences. Token names without requested semantic values remain partial, including on later normalization. General tokenization, punctuation rules, dictionary interpretation and other language transforms are separate work.

**Cost.** O(B+W) work for B source bytes and W output words, with the existing text cursor crossing each borrowed leaf once and one generated member frame per word. No repeated substring scan, planner, path cost or new scheduler is introduced.

**D049 acceptance.** Both regular CodeDog builds succeed and agree across 165 relevant generated methods. All 48 WorldManager suites pass; the independent regenerated library passes 30,121 native checks, including 43 lexical assertions. Defaults improve from 22 to 21 failures out of 332, recovering `lang/splitText`; the full inventory is 1413/1910 with no new failing names. Protected fixtures, historical registrations, archived assertions and unrelated work remain unchanged.

## D050 Future member templates are demanded by members (2026-10-13)

**Decision.** A named unbounded list with no represented members and no local listSpec may request its declared shape even during value acquisition. When an empty open list has no current identities demanding members, retain its listSpec as a deferred frame and future requirement. Read its header for ordinary pattern memoization, without claiming that its body has been checked or subscribing to an unused parser input. A member request evaluates that same frame through the existing prerequisite continuation. No additional scheduler, normalization restart or repeated template scan is introduced.

Two positive unbounded lists containing only a sole unknown tail need no positional alignment. If the target has no local/future/member requirements or retained work, ordinary adoption can supply the source layout and future template. Existing members, bounds, qualifiers and constraints keep the existing correspondence path. Staged publication installs the retained template on an existing empty body as well as on an adopted body. The shared source/template remains unchanged.

**Representation and validation.** Three compiled assertion sites formerly required the future constraint to remain on a redundant RHS. They now require the same constraint directly as a listSpec; subsequent valid and conflicting finite closure assertions remain unchanged. No protected `.tst` expectation changes. The `cube/getLstSpec` query now obtains the declared temporal list and structured member template; its printer still emits an inferred unknown-size prefix inside that template, a remaining presentation difference from the historical fixture.

**Cost and boundaries.** An empty future template costs one retained frame and one header read, with no member applications or input subscription. Later finite closure checks the template once and applies it linearly across requested members. Counts, existing spans, overlapping prefixes/suffixes and qualified relationships retain their previous alignment requirements. This does not settle eager scalar RHS evaluation or expand an unbounded tail.

**D050 acceptance.** Both regular CodeDog builds succeed; all 165 compared generated methods agree. All 49 WorldManager suites pass, and the independently linked regenerated library passes 30,158 native checks including 37 new deferred-template assertions. Defaults remain at 21/332 with no new failing names; the cube result now contains its declared temporal shape and listSpec, leaving only the unknown-size spelling difference. The full inventory is 1413/1911. Protected fixtures, archived assertions, prior registrations and unrelated work are unchanged.

## D051 Inserted streams supply input to the current request (2026-10-13)

**Decision.** `%INSERT` requests a parser-owned child through the existing InfonStreamLoader and its protocol/origin policy. Cache that child on the insertion node under the model lock, so a continued or repeated request does not reopen the same stream. WorldManager retains one child frame and resumes through the normal exact-input subscription. The child has no independent Agent session or normalizer: its declarations, associations and writes belong to the outer request's staging and publish only when that request permits publication.

Connector creation runs on a loader-owned startup worker, outside the model lock. The existing startup/shutdown barrier includes queued workers; exceptions release it, and shutdown joins workers and parser-only streams before the host disappears. The loader's ordinary `startNewConnection` API still starts a normalizer/session as before. Connection rejection and parser errors propagate through the same child input; cancelling one request removes its subscription without publishing its result.

**Publication.** Imported declarations are attached as the original declarations when a parsed list becomes part of a result. They are not copied as value assertions; ordinary declaration-copy restrictions remain. Insertion publication changes the placeholder's item mode and source origin. Closed ordered list lengths inferred from their contents are recomputed after their input members become known. Explicit extents, including an explicitly unknown extent, remain constraints.

**Cost and boundaries.** One connection worker, parser/input stream and dependency frame per inserted source, with ordinary linear traversal of its parsed members. Deferred sources do not restart parent goals. Partial streamed-prefix publication and reply effects remain outside this increment. Kernel loading now parses its 17 source documents; initializing its `world` value encounters the separate unresolved size expression `*(20000+_)+{T million-year|...}`. File insertion does not solve that symbolic-size requirement.

**D051 acceptance.** Both regular CodeDog builds succeed and agree across 175 relevant generated methods, including the input loader and Agent entry. All 50 WorldManager suites pass; the independent regenerated library passes 30,193 native checks, including 35 stream insertion assertions. Defaults remain at 21/332; the full inventory is 1413/1912 with no new failing names. The first full run caught inferred extent recomputation erasing a fractional span boundary; the final implementation retains invalid extents for correspondence and the original boundary assertion passes again. Kernel loading reaches its 17 inserted source documents and then the separate symbolic-size limitation. All protected fixtures, archived assertions, historical cases, prior registrations and unrelated work remain unchanged.

## D052 Anonymous typed lists expose their implied plural description (2026-10-13)

**Decision.** Factor the existing ModelManager plural-name inference into a read-only helper. Virtual list reads can expose that description as nominal evidence before source publication, so ordinary correspondence can find `feet` in `{foot|foot1,foot2}`. Explicit container names keep precedence. Negative templates and selections do not establish a positive homogeneous member type. This does not implement general morphological definition lookup.

A positive type-only parent assertion can qualify a bare named member with no available definition or primitive value/type. Keep its written name and store the checked qualification. Mark that bare name as interpreted for this occurrence so subsequent reads consume the stored evidence rather than treating it as an unchecked conjunction. Bound meanings, primitive values, negative requirements and ordinary nominal identities retain their previous checks. This extends D041's inherited-type representation; it does not identify sibling declarations.

A closed unordered list can discharge a checked type-only listSpec using the same coverage proof as an ordered list. Each member retains the qualifier; open tails and explicitly unknown extents retain the template. Publication omits qualification evidence identical to the published primary name, preventing a redundant self-qualification from becoming an unsupported conjunction on the next read.

A checked RHS with the same nominal identity can carry its meaning-applied proof through the ordinary merge when that proof is context-free. Contextual sources retain occurrence-specific proof obligations. This also prevents later reads of normalized composite units from treating retained implicit plural evidence as an unprocessed nominal conjunction.

**Cost and lifecycle.** Inference uses the existing word inflector without walking member values or changing a source. Applying a template remains one ordinary derived merge per demanded member, and checked qualification is retained through ordinary staged publication. Exact parser waits and cancellation retain their existing continuation. No query-name special case, new solver, planner or restart is introduced.

**D052 acceptance.** Both regular CodeDog builds succeed and agree across 177 relevant generated methods, including the shared ModelManager helper. All 51 WorldManager suites pass; the independently linked regenerated library passes 30,257 native checks including 64 plural/type-evidence assertions. Defaults improve from 21 to 20 failures out of 332, recovering `word/findPlural`; the full inventory is 1412/1913 with no new failing names. The first full run exposed four nested-unit regressions where a checked same-type RHS did not carry its context-free meaning proof into the destination. The final merge preserves that proof; focused tests and the four original fixtures verify subsequent reads and atomic rejection of conflicting writes. Protected fixtures, archived assertions, historical cases, prior registrations and unrelated work remain unchanged.


## D053 Missing relative context controls template applicability (2026-10-13)

**Decision.** Preserve the existing main-branch initial-condition semantics, which the user confirmed already worked there. A template requiring `%prev`, `%next`, or an analogous relative link does not apply at an occurrence where that link cannot resolve because the required neighbor is absent. Mark the template's relative-context requirement and retain the applicability result for the particular occurrence. A missing predecessor can exclude the first application; a missing successor can exclude the last. A template without such a dependency has no first-item exemption. Non-applicability is neither a contradiction nor a rejection of the member or its enclosing list.

**Reason.** A supplied initial value does not by itself authorize ignoring a template assertion. `1 = *256+_` acquires the size and gives `*256+1`; a further applicable assertion of `*256+3` contradicts it. The old `time/t2` expectation relied on bypassing that assertion without a missing-relative-link condition. The user confirmed that the fixture predates the settled initial-condition rule and explicitly requested its removal. Remove that registration rather than weakening ordinary assertion checks or replacing its expected result with current engine output. Record the exact removed fixture and before/after hashes in `retired-normalizer-tests.json`; earlier audit snapshots remain historical evidence.

**Streaming and reuse.** Proven absence is distinct from a neighbor whose existence or value is still pending. Preserve the existing exact-link continuation in the latter case; do not turn a temporarily unavailable successor into permanent non-applicability. Relative-context requirements can be shared with the template, while applicability and resolved values belong to the occurrence. Record attempted applications and continue local waits without resetting the enclosing goal. This rule adds no scan of earlier prefixes and does not require enumerating an unrequested tail.

**Implementation status.** This is an unported main-branch behavior, not a new language feature or an undecided applicability rule. This change records that compatibility requirement and removes the obsolete fixture; the replacement still needs the implementation. Current `WorldPOVGraph`/`WorldManager` temporal navigation represents proved absence as a terminal `UNDEFINED`; ordinary merging can consequently reject a template application with `Incompatible terminal values`. Live probes `{T _ = %tprev | 1 1}` and `{T _ = %tnext | 1 1}` both expose that gap. Implement applicability at the template/occurrence boundary, preserving the reason for unavailable relative context through its dependent expression, rather than treating every terminal mismatch as optional. Direct standalone cursor presentation is a separate contract and is not changed by this clarification. Finite template-tail materialization also remains independent work.

**D053 validation.** The unchanged executable reads the updated fixtures and reports 19 failures out of 331 defaults. The only removed failing name is `time/t2`; every retained failure message is identical to the D052 run. The fixture diff is exactly one removed line. All 15 manifest hashes match the explicitly recorded exception, archived assertions and historical/compiled registrations are preserved, and unrelated `myTests.tst` is unchanged. No solver source changed, so no rebuild or broader runtime validation was needed.

**Main-branch source audit.** In `/home/bruce/devl/Proteus`, `main` at `86321ea` declares `pureInfon.undefined` in `Proteus.Lib.dog:52` specifically for a missing `%prev` or an expression depending on an undefined item. `lookUpCursorRules`, lines 1325–1345, marks missing `%prev`/`%next` this way without setting rejection. The user confirms that applicability worked in this engine. The replacement's `WorldPOVGraph.read` instead converts this flag into a completed terminal value, and `WorldPOVGraph.merge` rejects its mismatch with a numeric value. Preserve the old distinction between unavailable relative context and contradiction when porting template application; do not imitate incidental acceptance of an already-known scalar. This audit inspected source at the named main revision; it did not rebuild or rerun that revision.


## D054 Retain applied listSpecs and hide them only in ordinary printing (2026-10-13)

**Decision.** A listSpec remains part of the stored model after application to a finite list. The user clarified that the old engine hid this redundant syntax when printing rather than deleting the template. Restore that separation. Later member requests and writes must still see and enforce the template, and shared template bodies remain unchanged.

**Reference evidence.** `InfonViewPrinter.isNiceList` in Proteus main (`86321ea`, `infonIO.dog:1345`) returned true for a processed literal list without an unfinished tail, except in debug mode. The printer used it to suppress only the listSpec text. The replacement removed that helper in `82378ee`; subsequent publication code explicitly cleared covered listSpecs. The latter is the representation error being corrected. D054 supersedes earlier D03/D052 wording that describes deleting or discharging a listSpec; discharge of completed work does not authorize deleting its semantic source.

**Implementation.** Keep the original listSpec reference during publication and adoption. Reuse the existing coverage check to record `listSpecApplied` on the published occurrence instead of clearing the pointer. Restore `isNiceList` in the printer, using that checked application marker rather than the retired scheduler's `wasProcessed` flag. Normal printing omits the checked template on a closed literal list; debug printing still shows it. Open or unproved applications remain visible. A new supplied constraint invalidates the display marker through `noteNormalizationWork`; it does not erase the template. For ordinary refinement of the same existing member occurrence, this proof also prevents redundant parent-template application: its constraints already remain in that member or its future template. A replacement value has a fresh frame and must still acquire the parent template. Parent-template requests carry the same containing context as ordinary listSpec application. A deferred projection does not invalidate a type-only coverage proof when each embedded child retains the same positive template; the goal remains partial and the templates remain stored.

**Cost and lifecycle.** Keep one borrowed template reference and one display marker per occurrence; no additional member scan is introduced beyond the existing coverage check. Publication remains staged and atomic. Exact parser waits, cancellation and the no-new-goals path for completed unchanged requests are retained. This does not implement D053's relative-context applicability; that remains a separate compatibility gap.

**D054 acceptance.** Both regular CodeDog targets build successfully (library 143.93 seconds; executable 232.55 seconds), and 180 relevant generated methods agree, including the printer and invalidation hook. All 52 WorldManager suites pass. The independently linked regenerated library passes 30,322 native assertions, including 65 retention/printing checks. Default failures remain 19/331 with identical failing names and messages. The full inventory is 1411/1913 with no new failing names; compared with D052, only the separately authorized removal of `time/t2` changes the old failure set. All protected fixture hashes, archived assertions, historical/prior registrations and unrelated `myTests.tst` are preserved. Two replacement-specific checks that formerly required template deletion now require retention and application proof. Validation caught the missing parent-template context, redundant reapplication during member refinement, and sparse display coverage after deferred projection; the final checks include later reads and atomic rejection of conflicting replacement values. No language expected output changed.


## D055 Audit the nineteen remaining default failures before further implementation (2026-10-13)

**Scope.** The user requested classification of the nineteen default failures. This entry records evidence and prioritization, not a new normalization rule, fixture retirement or permission to replace expectations with current output. The [consolidated classification](normalization-design.md#remaining-default-test-classification-2026-10-13) and per-fixture inventory (`graph/default-test-classification.json` in Git history) contain the findings.

**Finding and rationale.** The fresh default run is unchanged at 19/331. Four are formatting/printed-representation mismatches; seven concern reference expansion, normalization depth or pending/no-match result handling; six stop during world loading in three prerequisite families; one combines a numeric-capture fixture problem with unsupported sparse composite work; one is explicitly deferred. Thirteen names exist in the inspected main snapshot, and fourteen fail in the saved original-Proteus4 comparison. Historical status, fixture validity and present semantic correctness are separate questions. Do not treat nineteen failures as nineteen independent engine defects or accept a historical pass as a semantic oracle.

**Next-action boundary.** Investigate shared prerequisites and general correspondence/demand rules before individual query symptoms. Preserve pending effects and retained listSpecs. Do not turn constant listSpecs into defaults to load an inconsistent model. Review symbolic reference and child-expansion expectations explicitly; the hour probes prove values, not appropriate demand or cost. The already deferred ambiguous-alignment case remains deferred. The 1,384 unported assertions and eight historical compiled failures are outside this step.

**Validation.** Default failure names and messages exactly match D054. Current-library probes confirm partial unknown-endpoint writes, out-of-range sparse selection versus an aligned control, the mixed composite-capture problem, correct hour values, both rejected writes with unchanged values, the symbolic-size boundary, and successive Rubix load blockers. Each probe group used an isolated process with the current generated header/library. Full user-model failure localization and normalization-depth/cost proofs remain incomplete. Protected fixtures and archived assertion sources remain unchanged; no source regeneration is needed for the documentation/inventory-only change.


## D056 Correct agreed displays and isolate default world fixtures (2026-10-13)

**Accepted scope.** The user approved the three recommended expectation corrections and investigation of shared loading blockers. They then required regression tests to avoid changing real user/world files and explicitly chose small synthetic fixtures. This does not approve the other proposed output-contract changes or changes to listSpec assertion semantics.

**Changes and rationale.** Correct `this/lvl1` spacing and the two rejected-write follow-up displays, preserving their inputs, rejection assertions and values. Replace external world resources in the two default load tests with seven small committed synthetic files (753 bytes). Preserve unresolved symbolic world size in those cases and add a finite bootstrap/public-import control. Resolve a public fixture's kernel beside the requested fixture, with the existing origin-relative stream resolver. The reasoning engine and application loader are unchanged. A frozen copy of the full application model was considered and rejected in favor of the user's selected focused fixtures; these tests no longer claim full application-model smoke coverage.

**Diagnostic finding.** A temporary shared-library trace of the current generated test core confirms the first user-world contradiction is `xPos:20` against its parent's `xPos:40` template. Rubix loading first stops at the undeclared `reel`. These are now located failures, not guesses from the fixture contents. The user fixture's intended constraints and the Rubix composition gap remain future work. The symbolic-world limitation is reproducible with the synthetic kernel.

**Validation and cost.** Regenerate TestProteus with CodeDog. In a directory without external public assets, the default run is 16/332, WorldManager is 0/52, the world-loading group is 2/3 (the finite control passes), and the full inventory is 1408/1914. The recovered defaults are exactly the three approved expectations; remaining failure messages are unchanged. Every default world fixture and transitive import is local to tracked/proposed assets. Fixture/hash corrections are explicitly recorded, archived assertions and unrelated work are preserved, and no runtime solving work or planner is added. See the consolidated D056 section and the classification inventory's follow-up for evidence and limits.

**D056 fixture correction follow-up (2026-10-13).** The user authorized changing the first CodeDog TaskList's `xPos:20` to `40`, and the Rubix numeric spelling from `reel` to `rot`. The standalone Rubix fixture now supplies `#rot = *_+_` locally, preserving unknown-size numeric meaning without a live world dependency. These are resource corrections, not changes to listSpec or normalization semantics. Record before/after resource hashes in `retired-normalizer-tests.json`.

**Verification.** The user fixture now reaches `yPos:100` against its parent's `yPos:90`; the earlier x-position conflict is gone. Rubix now reaches `Unordered correspondence needs member matching` at the `edgeCube` definition. Focused results are 3/4 user failures and 1/1 Rubix failure; defaults remain 16/332 with the same failing names and only the Rubix message changed. The exact file-loader traces and logs are indexed in `default-test-classification.json`. All fifteen protected language fixtures and archived assertions remain unchanged. No generated code rebuild or full-inventory rerun is needed for these resource-only corrections.


## D057 Rebuild behavioral tests as semantics are implemented (2026-10-13)

**User decision.** During the semantic-family review of the 1,384 unported registrations, the user chose to start fresh and regenerate tests as work proceeds. Retire those placeholder registrations from the active runner. Keep the default language fixtures, historical parser/model checks, already ported behavioral cases and current WorldManager suites. The sixteen default failures remain deferred as requested. This supersedes the earlier requirement that every unported registration remain selectable and fail as `NOT_PORTED`.

**Reason.** The old registrations mix language behavior with solver-specific assertions. Representative source review found automatic subscriptions for quiescent unknowns, forced intermediate copies, exact cache/evidence identities, priced strategy cutoffs and expectations encoding old unsupported boundaries. Those do not automatically define the replacement's contract. Twenty-one isolated input-level probes also show that several old results already work while their registrations remain placeholders; probes are not complete ports of those assertion bodies. The old first-ambiguous-parse expectations differ from the accepted preservation of unresolved alternatives. Retiring the placeholders makes the active failure count informative without claiming semantic parity.

**Archive and scope.** Preserve every original registration, source line, checkpoint and assertion-source hash in `engine-test-migration.json`; mark the 1,384 retired entries `archived_reference`. Verify each archived registration against that source and repair 25 stale line locations, retaining their previous line numbers for provenance. Keep all 198 active compiled registrations and all 332 defaults. Retain the fourteen standalone native drivers as historical references, not a migration backlog. Remove the placeholder macro, its wrappers, the stream-insertion placeholder helper and the unused failure helper. Record exact counts and source hashes in `retired-normalizer-tests.json`. No solver, parser, production loader, language fixture, expected output or active assertion body changes.

**New-test contract.** Develop tests alongside a coherent semantic capability. Prefer small self-contained models that exercise the real Agent/WorldManager path. Check results and constraints, qualification/context and occurrence identity, source preservation and atomic failure. Add partial-input, exact-link continuation, cancellation and ownership checks where the feature needs them. For traversal optimizations, test work growth and sparse materialization with justified bounds; do not reintroduce path pricing, exact legacy trace strings, cache layouts or a requirement to fill every intermediate infon. Use the archive to discover missed cases, not to prescribe implementation. Preserve active failures and record any separately authorized expectation changes.

**Review limits.** All 1,384 names were assigned a primary semantic family; representative assertion bodies were reviewed across the families. This is not an individual keep/delete verdict on every old assertion. The user chose the fresh-suite policy before a full assertion-by-assertion port. The consolidated design retains the family counts as a coverage checklist, not quotas. The unported Rubix palette/transition cases depend on live world assets; any regenerated versions require fixed local fixtures under D056.

**D057 acceptance.** CodeDog regeneration/build succeeds in 187.43 seconds. The isolated full run is **24/530**, with exactly the same sixteen default failures and eight existing compiled failures as before the reset, including identical diagnostics. All 52 WorldManager suites pass within that run; no `NOT_PORTED` result remains. All 198 active registrations, 58 protected historical cases, fifteen fixture hashes, the archived source hash and unrelated `myTests.tst` are preserved. Every archived source location was verified, including the 25 repaired pointers. The original source also matches the pinned Git checkpoint. This is a harness/documentation change; no solver or shared-library rebuild was required.

## D058 A unique positive qualification can identify an anonymous record field (2026-10-13)

**Decision.** Field correspondence uses a written primary name when present; otherwise one positive nominal qualification can identify the field. Multiple qualifications require further proof. This uses D052's existing inferred plural description of a listSpec, without renaming the anonymous list or introducing a separate matching algorithm. Both record comparison and record merging use this identity accessor. The index still rejects duplicate descriptions and checks bound nominal identity before pairing.

**Reason.** A piece containing named location/orientation fields and an anonymous `{side|...}` list already carries the `sides` description. Ignoring that evidence unnecessarily blocked composition as unordered correspondence. Positional pairing of unordered members would be incorrect; the existing indexed field alignment is justified by the same unique type evidence used in selection. Shared definitions and templates remain immutable.

**Completion and cost.** The fully specified synthetic piece gives explicit unordered extents; an implicit unordered remainder retains its existing partial semantics. Known rot values still complete with unknown numeric size. At fixed piece width, existing linear field traversal and member pairing remain unchanged. Completed requests create no new frames or relationship reads.

**D058 validation.** Both CodeDog targets regenerate successfully. All 53 WorldManager suites pass; the new suite passes 87 checks in both the executable and an independent shared-library client. Full validation is 24/531 failures with no new failing names. The Rubix fixture now loads past the former unordered-field blocker and stops later at an unsupported request. Protected test inputs and unrelated work are unchanged.

## D059 Member correspondence follows field identity and ancestor containment (2026-10-13)

**Decision.** A member request can request identities on higher containing lists. A retained correspondence projects one non-embedded containment level at a time; intermediate frames request only a source occurrence, not its normalized value. Embedded spans retain the existing coordinate machinery. Whole-list requests retain their shared field/positional traversal.

For unordered records, a member correspondence reads each side's field headers once and requires unique effective field names plus bound nominal identity. It does not pair by physical position or choose the first duplicate. This is the member-demand form of D058's existing whole-record field alignment; the resulting RHS still enters ordinary merge/publication. Equal explicit finite extents may use whole-record alignment, retaining the target's extent check. Other unresolved explicit extents remain outside this fast path.

**Layout proof.** A represented list of uniquely described, non-embedded members with strict identities has stable named occurrences. Selection may traverse those headers before all identities are solved; the demanded member requests its corresponding parent constraints. Unknown/embedded layouts, replacements and type-changing relations retain the existing guard. An unrelated member's value is not a prerequisite of the requested field. No persistent parent merge-progress cache is introduced.

**Cost and continuation.** A single field request makes linear header scans at the relevant containing levels and creates value goals only on its requested route. The ancestor route is built once and retained by shared ownership; each descent consumes one entry. Neither repeatedly walking the remaining depth nor copying the remaining route is allowed. Thus route work and storage are O(depth), in addition to the field-header scans. Depth and width scaling checks measure ancestry steps, correspondence positions and created frames. Whole-list work still makes one shared merge at each level. The current header, cursors and intermediate occurrence projections survive parser waits; unrelated arrivals do not restart them. Ambiguous or conflicting writes publish nothing, and reads leave their source untouched.

**Validation.** Both CodeDog targets regenerated. The independent library client passes all active WorldManager checks, including 440 checks in the new piece-correspondence suite. Depth 8/32/128 fixtures construct the graph directly to isolate solver cost from parser cost; width and whole-list scaling remain covered. The full Engine run is 24 failures / 532 registrations with the same failing names as the starting baseline. All 15 protected fixtures and unrelated `myTests.tst` are unchanged.

## D060 Apply contextual templates at occurrences; absence is not contradiction (2026-10-13)

**Decision.** Evaluate context-free listSpecs once as before. A recipe requesting a neighbour without an occurrence records `contextRequired`, rather than claiming an absent neighbour or publishing a value. Application binds that immutable recipe to the member occurrence. A contextual recipe at another occurrence is a different goal; no live goal is cleared or restarted. Pure finished subexpressions remain reusable. Agent continues to own the session and request lifetime.

A closed occurrence boundary can prove the requested neighbour absent. That evidence propagates through the required recipe, including expressions and nested lists. At the template-application boundary, discard only that inapplicable application; its type, size and value constraints contribute nothing. The immutable listSpec stays attached. Applicable constraints still reject conflicts atomically. Direct absent neighbour reads, including a root with no containing list, retain the established UNDEFINED result. An unbound template cursor, open future, or unfinished parser header does not prove absence; they remain partial or wait at the exact input link.

`%prev`/`%next` use adjacent physical ordered members and stop at that list's boundary. `%tprev`/`%tnext` retain temporal traversal across nested T-lists. The providers return ordinary occurrences, allowing the same correspondence to serve an entire state or a demanded coordinate. This does not add arbitrary descendant projection of ancestor listSpecs: a leaf can use its enclosing state's explicit temporal identity; a whole state can request its parent's template.

**Reuse and cost.** A normalized source already supplies the facts for list correspondence. Mark its source resolved so merging never re-evaluates the source expression at a child's context. This both removes a redundant traversal and preserves temporal meaning. Completed occurrence proofs also serve members reached ahead through `%next`, so the later containing-list pass does not repeat that inference. Completed scalar template applications discharge their source edge when no unresolved work remains.

For fixed-width states in a flat chain, expected work and storage are linear in the number of states (the occurrence maps use hash tables). The 8/32/128-state checks bound created frames, relationships and applications in both directions; the 128-state probes use 515 frames/258 relationships backward and 769 frames/512 relationships forward. This is not a linearity claim for arbitrary ambiguous alignment, graph inference, or unbounded nesting. Waits preserve current frames/cursors; unrelated arrivals perform no work. Completed whole-list requests produce no new goals.

**Alternatives rejected.** Deferring every listSpec changed existing future-template and parser-continuation behavior, so only contextual evaluation is deferred. Treating missing context as UNDEFINED before an occurrence was supplied silently skipped valid future work. Reusing an active contextual expression merely by its source infon conflated different occurrences; non-contextual active cycles and same-occurrence temporal cycles still terminate without a circular proof.

**Separate performance observation.** A textual fixture with 32 nested named records exceeded the bounded parsing probe before normalization began. The depth regression therefore constructs small wrappers directly. It establishes the solver route bound, not a parser scaling claim; the parser cost still needs separate profiling.

**Validation.** Both maintained CodeDog targets regenerate successfully (final library 155.80 s; executable 202.19 s). The independent library client passes all active WorldManager checks; the fresh temporal suite passes 110/110 checks and the earlier piece suites pass 87/87 and 440/440. The full regenerated executable reports 24 failures / 533 registrations, with exactly the same failure names as the starting baseline. The only changed baseline diagnostic is the D058 Rubix fixture advancing past model loading to a later unsupported request. All 15 protected fixtures and unrelated `myTests.tst` remain unchanged. This validates the synthetic Engine model; it does not establish Slipstream rendering or general ancestor-template projection.


## D061 Asserted named identities combine compatible checked definitions (2026-10-13)

**Decision.** The user confirmed that `#front-color=color`, `#red=color:{hue:0}` and `front-color=red` must succeed after checking their definitions. An explicit positive identity can combine separately named meanings when ordinary scalar/list merging proves their constraints compatible. This revises D045's blanket rejection of sibling names for assertions. A shared parent or equal payload does not, by itself, prove that an unasserted type predicate matches another declaration; nominal selection remains directional.

**Mechanism.** When a positive asserted identity has no existing nominal proof and the target has an unchecked definition, keep the already resolved RHS and its relationship on that frame. Request the missing target meaning through the ordinary definition edge, then continue the saved identity through the existing scalar/list merge. This is a local prerequisite, not a change to the general relationship order. Once both meanings have been checked, nominal merging retains their qualifications and ordinary value/field correspondence decides compatibility. Unknown contents remain partial; conflicting values or sizes reject atomically. Undeclared labels do not gain fabricated definition evidence.

**Reason and rejected alternatives.** The live cube's first directly requested state rejected `front-color=red`. Merely relaxing the nominal rejection was unsound: the pending scalar-comparison path could accept two record headers without propagating the red hue or detecting a later blue conflict. Acquiring every definition before supplied identities fixed that example but regressed replacement and temporal-context behavior. The missing prerequisite belongs to this identity merge; it must preserve the resolved RHS and later resume the normal merge. No cube-specific rule, fallback solver, goal reset or copied adjacency graph is introduced.

**Cost and coverage.** Meanings and RHS relationships are requested through their existing retained cursors; each is consumed once per frame. Fixed-width repeated color assertions use 55/175/655 frames and 44/140/524 relationships for 8/32/128 occurrences. These measurements establish linear work for that family, not for arbitrary type conjunctions or ambiguous search. Regression checks cover actual hue propagation, both assertion directions, chained assertions, unknown values, distinct compatible scalar declarations, incompatible record/scalar values and sizes, source preservation, nominal search, local parser waits and cancellation.

**Integration boundary.** This change removes the initial nominal rejection; it does not implement implicit temporal preservation or complete the real cube's inherited field/face selections. The actual model remains an integration probe, not a dependency of permanent tests. Slipstream still needs migration to the replacement WorldManager interface and visible rendering validation after the engine can supply the demanded fields.

**D061 validation.** Both maintained CodeDog targets regenerate successfully (library 136.75 s; executable 193.69 s). The independent library client passes the five focused suites, including all 111 nominal-evidence checks and the unchanged replacement and temporal suites. The full executable reports 24 failures / 533 registrations, with the same failing names and diagnostics as the baseline (apart from the crash-protection engine banner). Assertions formerly rejecting compatible named scalars and listSpec siblings now follow the user-approved semantics. All protected `.tst` inputs and unrelated `myTests.tst` remain unchanged. The real-model probe still reports unresolved inherited layouts and implicit temporal preservation; no Slipstream GUI claim follows from these results.

## D062 Temporal preservation is a constraint; compound independence covers the whole value (2026-10-13)

**User clarification.** In the example with earlier `{x:1, y:2}` and later `{x:9, y:_}`, x:9 causes the whole thing to fail. The user also confirmed that `%?` applies to the whole compound value where it is placed.

**Decision.** An ordinary supplied later value does not authorize overriding preservation. If preservation applies, x:1 and x:9 conflict, and the containing state constraint is rejected. Do not infer an exception merely because the later value is already known or disagrees with the earlier one. Other language-defined change relationships remain a separate semantic question. This corrects the assistant's proposed example that accepted x:9 while inheriting y:2.

`%?` on a compound value withholds implicit preservation throughout that value, including descendant requests reached through ancestor correspondence. An explicit relationship can still supply a component; independence neither provides a value nor asserts inequality. Independence on one component leaves its siblings' preservation intact. Later occurrences remain distinct from earlier ones.

**Semantic examples, not implemented test results.**

| Earlier value | Later constraints and independence scope | Required result |
| --- | --- | --- |
| `{x:1, y:2}` | `{x:_, y:_}`, no independence | Preserve x:1 and y:2 |
| `{x:1, y:2}` | `{x:9, y:_}`, no independence | Reject the whole state constraint |
| `{x:1, y:2}` | `{x:9, y:_}`, independence on x only | x:9 is permitted; preserve y:2 |
| `{x:1, y:2}` | `{x:9, y:_}`, independence on the whole record | Keep the supplied x:9; y remains unknown absent another relationship |

**Consequences for the design.** Implicit temporal correspondence must carry the applicable preservation/independence scope into member requests. Known later values still require checking an applicable preservation constraint; preservation cannot be limited to filling unknown holes. Required conflicts reject atomically through ordinary solving. Whole-span work should propagate the same scope with its shared cursor rather than repeat ancestor discovery for every member. These are obligations for the upcoming implementation, not claims that the current engine implements implicit preservation.

**Validation.** Documentation-only clarification; no engine, tests, or fixture expectations changed. Reviewed the examples against the user's two answers and checked the documentation diff. The prior engine validation remains unchanged.


## D063 Project ancestor requirements through ordinary correspondence (2026-10-13)

**Decision.** After its local evidence, a member request can obtain an RHS from an unchecked containing definition or from a structured listSpec on a higher ancestor. The listSpec constrains the ancestor's member; correspondence then projects from that member to the demanded descendant. A containing definition is requested after that parent's supplied relationships, when the member still needs facts. Existing completion policy is unchanged: a member request is not a coherence check of every enclosing object.

**Mechanism and scope.** Retain the ancestor's immediate member alongside the existing parent relationship cursor. Reuse the field/span correspondence and shared descent route; do not normalize every enclosing list or add another matching algorithm. Definition correspondence uses uniquely identified record fields even when their physical representation is ordered and omits another definition field, just as whole-record definition merging does. Ambiguous identities, unresolved template layouts and embedded-span projection retain their existing boundaries.

A borrowed definition/template is a boundary for discovering additional ancestor requirements. Its source still carries the caller's occurrence and navigation context. When the borrowed source has exhausted its own evidence, return that partial result to the caller, which continues its remaining relationships. Otherwise an unknown borrowed field can climb back into the caller's constraints and falsely rediscover the same requirement. There is no reset operation, persistent parent-progress cache or copied source model.

An unspecified corresponding container contributes no descendant facts; exhaust that route without demanding a nonexistent layout. A synthetic partial-color record reproduces the real cube regression that exposed this case. Self references bind to the represented containing object rather than the surrounding query expression. Borrowed named layouts retain their definition marker, so `%` has the same containing definition context through direct definition and listSpec routes. Source definitions stay immutable; direct normalization and successful selected assertions retain target occurrence identity, and failed assertions publish nothing.

**Cost.** One member request scans the relevant field headers and follows one retained route. The extra ancestor-member pointer advances once per containing level. Depth and width costs are linear for the unambiguous fixed-layout families tested here. Whole-list normalization keeps its existing shared propagation and makes no per-member parent lookups in the regression family. This does not claim linear bounds for arbitrary ambiguity, parser depth, or repeated independent member requests.

**Reference precedence.** The user requested main-branch behavior over conflicting recent semantic suggestions. A clean snapshot of `/home/bruce/devl/Proteus`'s literal `main`, commit `86321ea75fbdbfa3cfd8cf356eb3eb2495b4efc8`, was built and probed. `{T 1 _}` remains unknown; `{T 1 9}` succeeds; the compound changed-value example remains unchanged; `%?` is parsed as two items. This reference therefore does not establish implicit preservation or whole-compound temporal independence. D062 describes the proposed behavior if preservation applies; it is not evidence that this main branch implements it. No implicit temporal or `%?` rule is added in this cycle. The user has been asked which historical implementation should supply that later comparison. The independent ancestor-correspondence work proceeds without assuming an answer.

**Short-cycle evidence.** The specification, representative traces, scaling counts, remaining boundaries and final validation are consolidated in `Docs/Design Docs/Historical/member-requirements-2026-10-13.md`. New permanent tests use synthetic models, not mutable world resources.

**D063 validation.** Both maintained CodeDog targets regenerate successfully (library 139.12 s; executable 199.16 s). The independent regenerated-library client passes all 470 ancestor-requirement checks. The full executable passes all 56 WorldManager suites and reports 24 failures / 534 registrations: the same sixteen default and eight existing compiled failures, with identical names and diagnostics. The known cube coordinate still returns zLoc:1.1; state 2 and the hue/layout probes retain the documented incomplete boundaries. All 15 protected language fixtures and unrelated `myTests.tst` are unchanged. No Slipstream source or live world resource was modified.


## D064 Share graph cursors between ordinary normalization and temporal navigation (2026-10-13)

**User decision.** The proposed temporal cursor should also be reused by regular normalization. Treat temporal movement as an operation of the common virtual-graph traversal mechanism. WorldManager continues to own the reasoning interface and Agent the session lifetime.

**Reason.** Ordinary normalization already needs occurrence context, retained traversal progress, corresponding RHSs and borrowed facts. A temporal cursor needs those same facilities. Sharing the interface lets member requests, list co-propagation and time navigation use the same correspondence and constraint solving. Movement need not copy the previous state's values or materialize intermediate infons. Existing specialized walks can retain the state required by their traversal; this decision does not require replacing them with a second solver or one oversized cursor implementation.

**Lifecycle and semantics.** A cursor identifies an occurrence and its navigation context. A normalization frame can retain cursor positions while requesting relationships and continuing at waiting links. Independent goals and branches retain independent positions, while sharing immutable structure and applicable proved facts. Moving a caller's cursor does not retarget an outstanding request. Reusing a value across temporal occurrences still requires the relevant relationship or proof; cursor movement alone establishes no preservation, override, or independence rule. Existing publication and atomic-write rules remain in effect. Cross-session deduction sharing remains deferred.

**Cost obligations.** Cursor movement should reuse structure rather than copy a complete state. Whole spans retain shared traversal instead of restarting a member lookup for each element. Retained source references must avoid repeated walks through the entire temporal history for already justified reads. Constant-time adjacent movement is possible with an established neighbour link; nested traversal, correspondence and newly demanded inference keep their actual costs. Exact API, storage and proof-reuse lifetimes remain implementation choices to validate, not accepted performance claims.

**Status and validation.** Design decision only. The existing positions, walks and temporal providers are implementation starting points; a persistent common cursor interface has not been implemented. Reviewed both design documents for consistency and checked the diff. No engine, test, fixture or runtime behavior changed, so the D063 validation remains the current baseline.


## D065 TCursor owns temporal materialization and uses lower-level solving (2026-10-14)

**User clarification.** Name the proposed class `TCursor`, leaving room for an eventual `SCursor`. Initialize it with a POV, preserving parent and surrounding occurrence structure. Do not require an Agent or session merely to construct or move a lightweight cursor; supply execution context only when needed. Start with `goNext()` and `goPrev()`. Integer/rational movement and detailed materialization controls are deferred. For T-lists the cursor is responsible for materialization to the requested level, using the item's wrkList, applicable ancestor listSpecs, correspondences and other available evidence. It can schedule work at the goal-queue level and use justified local strategies. This corrects the earlier example that made the cursor only find a reference and then called public `normalize()` to fill it in.

**Integration recommendation, not yet implemented.** TCursor is a resumable producer of temporal occurrences materialized to its current demand. A normalizer handling a T-list consumes/drives that producer. TCursor uses the same lower-level graph reads, correspondence, constraint merging and publication machinery as ordinary solving. When necessary, it submits a specific prerequisite to the existing work context and yields; the scheduler resumes its retained continuation. It does not call public `normalize()` or recursively drain a second queue. Ordinary non-temporal walks need not become TCursors; an SCursor or common base class is not part of this decision.

**Ownership and local work.** TCursor retains the occurrence, traversal/correspondence progress and materialization demand. WorldManager retains scheduling, dependency lifetime, cancellation and publication. Reuse the caller's work context when already inside normalization. A standalone cursor can attach a minimal execution capability when actual queued work is required; Agent/session lifetime remains external. Without that capability, expose the deferred work honestly rather than claiming materialization. The exact attachment API remains to be designed. Known structure and already justified values can be reused locally; inline deterministic merges must use the shared semantic primitives, with the same constraint and publication rules as queued work. Heuristics choose justified work or its order; they do not introduce different semantics or the deferred cost planner.

**Avoiding cycles and repeated work.** The active materialization demand has one retained continuation. Do not schedule a second whole-item normalization that immediately asks the same cursor for the same materialization. Request the missing premise, definition, correspondence or member constraint instead. Waiting retains the candidate occurrence and tried sources. Repeated driving of a pending step continues that step; moving elsewhere must not silently retarget its outstanding work. A proved boundary, unresolved extent, parsing wait, partial value and contradiction must remain distinguishable. Exact public status representation and movement behavior while work is pending remain API details to settle.

**Scope and spans.** Materialize what is needed at the requested level; do not fill all descendants or copy the previous state as an incidental consequence of movement. Preserve symbolic spans, hierarchy, occurrence context and correspondence where available. A possible TSpan can later consume aligned ranges or spans at different levels through the same machinery. This motivates avoiding an interface that only exposes flattened leaf values, but does not require a TSpan API now. The precise default meaning of level across nested T-lists remains to be specified before implementation. Existing temporal semantic questions are unchanged; this decision concerns how established relationships are executed.

**Cost and implementation starting points.** Known adjacent movement can reuse its position and structure; materialization costs the inspected relationships, newly required output and applicable inference. Whole spans should retain co-propagation rather than perform independent ancestor searches for every member. No general O(1) materialization claim follows from cursor movement. `WorldPosition`, `WorldWalk`, `WorldPath.cursor`, `cursorSource()` and `walkReady()` supply existing context, traversal and prerequisite-continuation mechanisms; `makeFrame()` and `WorldRequest.ready` are current internal scheduling machinery, not a proposed public API. Public `normalize()` currently constructs/registers a request and runs it, confirming that it is too high-level for a cursor prerequisite.

**Validation.** Design/documentation only. Read the current implementation and revised the consolidated cursor section to distinguish the user's requirements from the recommended integration. No source, tests or fixture expectations changed; the D063 runtime baseline remains current.

## D066 Reuse one shallow cursor infon; write back explicitly (2026-10-14)

**User clarification.** Initialization may allocate an empty infon shaped from the initial POV, for example a rubix-cube state. This same cursor infon always represents the current item. Its `mySymbol()` must not establish semantic identity. `goNext()` fills what is available at that level and applies the given changes, without recursively filling substructure. Other represented states stay as they are. Add `writeBack()` to materialize the cursor's current view. This supplies the initial level contract left open in D065; TSpan can address associated substructure levels later.

**Representation and scope.** Keep the reusable working infon separate from the current temporal POV/occurrence and its surrounding context. The initial POV determines the working shape and level; allocate or borrow the known main-level shape without expanding a complete object tree. Unknown shape can remain unresolved. Movement updates the working view at that level from the destination's supplied information, applicable relationships and already justified facts. Nested structures remain references or deferred descriptions; merely moving does not enumerate their members. `goPrev()` has the same scope and obtains evidence for its destination rather than assuming every forward change has an arithmetic inverse. Storage reuse does not by itself prove preservation, authorize an override, or resolve the deferred temporal semantic questions.

**Write-back interpretation.** Filling the working infon and storing it in the model are separate operations. `writeBack()` explicitly materializes the represented current occurrence through the existing checked publication machinery. It stores the available shallow result and retained constraints/references; it is not a request to fully normalize descendants. Later cursor movement must not mutate an earlier written result through the reusable buffer. Reuse immutable payloads and the existing safe publication/copying rules where possible. The returned value/status is an implementation detail; unresolved work and contradictions must remain visible, and failed publication remains atomic.

**Identity and continuation.** The buffer's address and debug symbol describe storage, not the temporal occurrence it currently represents. Preserve the real occurrence/context in traversal and prerequisite work. Completion facts from one position cannot become facts about another solely because the same buffer is reused. Existing `WorldPosition` occurrence/context handling is the starting point; no new global identity registry or cache-generation scheme is required by this decision. Pending work remains tied to its original position and continues at its waiting link. Moving to another temporal position is a new demand, not clearing and restarting that pending goal.

**Integration and cost.** Keep D065's shared lower-level solving: normalizer drives TCursor, which performs justified local work or requests a specific prerequisite in the caller's work context. Agent/session attachment stays optional until needed. One reusable current container avoids allocating a full state at every step. Initial shape discovery, inspected main-level relationships, changed slots, demanded inference and explicit write-back output still have their actual costs. Reuse established correspondences and borrowed substructure; do not rebuild the whole shape, scan the entire history, or independently search from the parent for each sibling on every step. Constant-time movement/materialization is not promised without those premises.

**Implementation evidence and future checks.** `WorldManager.dog` has no `mySymbol()` calls. `samePosition()` uses occurrence paths; request maps also use POV/infon pointers, so cursor integration must retain the occurrence distinction when using those maps. No identity mechanism is being changed in this documentation increment. Behavioral checks should cover stable cursor-infon storage across moves, distinct temporal occurrences, main-level filling without descendant traversal, unchanged source states before write-back, a written result surviving later cursor movement, and continuation at the correct position. Measure work against inspected shape and supplied changes rather than total nested object size.

**Validation.** Documentation-only clarification, checked against the user's requested model and the current occurrence/publication implementation. No engine, tests or expected outputs changed; D063 remains the runtime baseline.


## D067 Compute new values normally; retain unaffected cursor values (2026-10-14)

**User clarifications.** A face-turn rule supplies the changed cublets; the cursor does not proactively ask for more facts once that work has drained. Definitions and listSpecs can supply work, but the first implementation should get the wrkList path working. A transition can provide a changed value. The user corrected the proposed use of `=:` as replacement: the colon permits a partial match from the left/start. Finally: “The regular process will or should already get the new values. It just won't carry over the old ones.”

**Decision.** Use ordinary normalization for the next item's given constraints, and add only retention of unaffected previous values. Keep source occurrence, previous value and mutable output separate. Retention happens after given work drains and uses the existing correspondence/merge queue. It is an internal relation, not parsed `=`, `==`, `=:` or `==:`. New concrete values are not compared to old values merely because the cursor retains other fields. There is no transition-provenance/change-authorization subsystem. Explicit conflicting new constraints still reject atomically.

This narrows D062 for the cursor execution mode: its old-versus-new equality interpretation is not imposed on a computed transition result. Ordinary explicit identity constraints retain their meaning. `%?` still withholds retention throughout its scope. D066's “level” is semantic, not an arbitrary tree-depth cutoff: supplied work may produce nested changes; unrelated retained material is not recursively requested. No parser qualifier is changed. `:` remains `looseTop`; the existing `<<`/`forceID` behavior is unchanged.

**Why this representation.** A frozen prior view lets all rules in a step read the same inputs, including permutations. Staging keeps the visible cursor intact on wait, rejection or cancellation. The normalizer receives an occurrence context separately from source/destination storage; no fake prev/next/parent links are installed in the model. A shallow payload snapshot and owned immediate wrappers avoid copying all descendants or mutating source wrappers when the current view is reparented. Explicit write-back stores the available description, independent of later cursor movement.

**Shared machinery.** `solve()` is the common internal entry below public normalize. The same request owns ordinary rule work, the retention relation, subscriptions and atomic publication. `TCursor.adjacent()` is also used by ordinary relative navigation. An already proved scalar snapshot carries its completion witness, preventing each `%prev` expression from replaying earlier transition recipes. Successive steps retire the previous internal request when it is last in the dedicated cursor session; explicit write-back and other requests remain Agent-tracked, and caller-retained handles remain valid. Agent retains session ownership.

**Scope.** This milestone applies supplied wrkList work and definitions, including their required expression dependencies. It stops new ancestor-source discovery after that work. Ancestor listSpecs and model-specific primary-level materialization remain subsequent integration work. A bare parsed initial literal list is borrowed without evaluating descendants, so it can still contain unresolved child recipes. Immediate backward navigation uses the saved prior value; further backward movement uses available destination evidence, without a general history reconstruction or inverse solver. The interface exposes partial and unsupported outcomes rather than filling those gaps with the old engine.

**Alternatives discarded.** A fixed depth limit hid work required by nested rules. A special transition-authorization flag duplicated semantics already handled by normal solving. Interpreting `=:` as replacement changed language meaning. Copying previous values into the new constraints would assert unwanted equality and make permutations order-dependent. Re-running normalize for the whole prior history would violate the intended work bound. These alternatives are absent from the maintained implementation.

**Validation.** See `Docs/Design Docs/Historical/tcursor-work-2026-10-14.md` for regenerated builds, behavioral checks, scaling measurements and remaining boundaries. Slipstream rendering requires separate visible validation; engine checks do not establish that the real cube is rendered.

## D068 Materialize deferred definition fields in their occurrence (2026-10-14)

**Decision.** Acquiring a composite definition's record layout borrows its literal composite fields. An unbound field-name requirement adds no demand for that field's interior. When correspondence actually combines two such fields, the ordinary frame evaluates the deferred input and retains its list requirements. A requested inherited literal record still acquires its own definition; having a literal body is not proof that inherited constraints were applied. No subtree is declared complete merely because it was borrowed.

**Context and identity.** Published deferred fields retain their definition context. On demand, a direct definition field binds that context to a borrowed wrapper for its materialized parent occurrence. The same shared definition can therefore read different `%self` values in different instances, including fields supplied by the definition. Binding does not mutate the source definition, infer identity from storage, or store a parent/child ownership cycle in the published view. Traversal supplies membership for borrowed expression operands; their original physical parent need not equal the virtual expression parent. Record-field matching requires unique field identities; ordered repeated types remain distinct positions.

**Supplied work.** An explicit selection's input correspondence is part of executing supplied work. Suppressing unsolicited ancestor discovery must not suppress that input. The retained parent cursor consumes it once; there is no restart. When ancestor discovery is suppressed, an unknown named value can still request its own definition rather than repeatedly deferring to a parent it will never request. `materialize` exposes this execution option through the same solve path used by TCursor.

**Viewer integration.** Slipstream TimeView uses TCursor. Renderer demands publish into scene-owned occurrences and keep their handles across waits. Each demand is requested once per displayed state, and changing state closes that scene session. Rendering requests parts, poses and surface colors without demanding unrelated face-slot metadata. This is a consumer of the generic graph and materialization interface, not a model-specific solver.

**Cost and alternatives.** Borrowing does not visit composite descendants. Binding copies a position and parent wrapper on demand, not a containing subtree. Field uniqueness and correspondence scan their immediate lists. Retaining the same deferred value payload adds no information and returns the incoming description immediately. Fixed layout work remains proportional to inspected fields; explicit selection can still scan the relevant source and context depth. This makes no general linear claim for arbitrary patterns or repeated independent queries. Eagerly normalizing all definition descendants was rejected because unrelated metadata could prevent a valid view and multiply work. Dropping definition context or replacing unknown fields with renderer-specific facts was rejected because it loses supplied constraints.

**Validation.** Synthetic tests cover two differently colored instances, inherited defaults, repeated ordered types, deferred contradictory metadata, explicit rejection when that metadata is demanded, inherited composite conflicts, source preservation and state 2 retaining its coordinate. Final build and runtime evidence is recorded in `Docs/Design Docs/Historical/tcursor-viewer-2026-10-14.md`.

## D069 Fixed cube verbs are ordinary state-change definitions (2026-10-14)

**User decision.** A sequence such as `{T solvedState turn-red-face-clockwise turn-blue-face-counterclockwise}` describes successive states. Each verb evaluates the new changes; the cursor retains unaffected facts. Start with fixed, non-parameterized face names.

**Implementation.** Keep move geometry in the public model. Twelve ordinary definitions update nine named positions, reading their occupants and orientation indices from `%tprev`. An independent occupant scope prevents merging the new occupant with the former occupant of a destination. The existing cursor merge supplies the remaining positions and overall pose. A 24-entry orientation catalogue and per-turn permutations compose exact cube frames; this avoids incorrect Euler-component addition and numeric wrapping. Positions name places, not cubie identities. The render projection retains the existing parts/faces vocabulary and is supplied in each new state's definition, so deferred self references bind to the new occurrence.

**General prerequisites.** Cursor retention does not treat a closed previous record as a constraint excluding newly supplied fields; new explicit extents still constrain the resulting record. Temporal relative references climb structural ancestors to the nearest T-level, matching `CursorPathResolver.getTemporalRelativeAnchor` in the reference checkout. Ordinary `%prev` remains local. Computed index frames inherit the caller's navigation and template context. Finally, remove the old scalar-milestone rejection of multiple `addedTypes`: the current parser does not produce that representation; WorldManager produces checked nominal/unit evidence and already binds each qualification on read. A partial occurrence can retain these facts before its own meaning is demanded. Keep that meaning pending rather than falsely marking it applied. The new repeated-projection regression failed on the preceding engine and now succeeds.

**Alternatives and costs.** The older two-state turn relations remain available; they are not the verb API and their locally edited files are untouched. The new model uses named-field correspondence rather than repeated unstructured occupant searches for each destination. Each step has 26 inventory entries, nine supplied moves, and a bounded 24-entry orientation lookup. Model tests measure constant frame count per step over 8, 32 and 128 mixed turns, with one cursor request retained. This is linear in steps for this fixed-size cube, not a claim of constant work for arbitrary-width models. Renderer projection costs are separate and checked explicitly. Planning, path-cost calculation, ancestor temporal listSpec transitions, parameterized verbs and general backward reconstruction remain deferred.

**Validation.** See `Docs/Design Docs/Historical/rubix-verbs-2026-10-14.md` for regenerated-engine, geometry, regression and GUI evidence. Core tests use small synthetic definitions; model integration tests deliberately validate the public model and do not become engine fixtures.

## D070 Pragmatic normal form, explicit print modes, and cursor follow-up (2026-10-17)

**User decision.** Keep the current normal form until a concrete problem requires
changing it; generally this is the compressed stored representation. Storage and
printing are separate choices. Do not deepen template evaluation, expand large
listSpecs, or change wrkList merging as part of preparing the printer. Normalizing
templates before application is a possible optimization, and multiple or nested
templates should compose by ordinary wrkList merging; neither is implemented by
this printer change.

**Printer step.** Add `InfonPrintMode` with compressed as the default, expanded,
and debug. Pass the choice through recursive printing, including nested values,
work and paths. Debug retains the printer's existing size and retained-template
diagnostics. Expanded intentionally uses compressed output until cursor-based
expansion is ready. Keep the one-argument `toString` overload because CodeDog's
overload resolution needs that exact signature; the overload supplies compressed.
A seventh `.tst` column selects the print mode independently of execution mode.
No existing fixture expectations change. The two native retained-listSpec checks
now request debug explicitly instead of setting the removed mutable debug flag.

**Cursor audit of this checkout.** `TCursor` in `WorldManager.dog` already stages
ordinary solver work, preserves unaffected shallow values, keeps the visible
value intact during a wait or rejection, and implements explicit `writeBack()`
through `solve()`. `settle()` copies each result into its reusable `current` POV;
it does not return an existing materialized source directly. Movement follows
physical prev/next members and requires a temporal parent. Immediate backward
movement can reuse the saved previous value; general backward history
reconstruction, virtual sparse positions and a general S-list cursor are not
implemented by this class. `WorldWalk`, `WorldListCursor` and correspondence are
existing structural traversal machinery to reuse, rather than duplicating list
interpretation for printing.

The live request already retains its continuation when a particular parser input
is unfinished, and `inputReady()` resumes it. That is narrower than a general
wait-for-member facility: a missing successor returns partial, and the cursor has
no subscription for that successor's eventual insertion. There is no member-load
priority API. `WorldRequest.waitForCompletion()` waits for active work under the
model lock; it can return with the request still waiting. No list-backed automatic
cursor cache or cache-clear policy is implemented here.

**Updated direction.** This revises D066's requirement that the reusable working
infon always be the exposed result. When a materialized occurrence exists, return
that occurrence directly; otherwise use the cursor's working infon. Cache values
by publishing into the list through ordinary inference, with explicit provenance
identifying entries that may be cleared. Explicit `writeBack()` makes that item
persistent. Clearing must preserve supplied or subsequently asserted facts,
constraints and occurrence identity. Start with a simple explicit clearing policy;
no eviction budget is chosen yet.

**Suggested sequence.** First implement returning existing occurrences together
with list-backed cache ownership, reversible clearing and writeBack promotion.
Verify multiple forward/backward steps, independent occurrences, asserted facts,
and cancellation. Then expose member readiness using the existing request and
continuation machinery, including missing members, and let demanded fields carry
priority when a loader can honor it. Next unify virtual T-list/S-list navigation
through structural traversal before enabling bounded expanded printing. Measure
template pre-normalization only when repeated application supplies a concrete
optimization case; occurrence-dependent expressions must keep their context.
These are follow-up steps, not changes to the normalizer in this commit.

**Alternatives.** A detached value cache would bypass normal inference and require
separate validity rules. Eagerly materializing a whole repeated list would defeat
compressed storage. Requiring the same returned address forever would prevent
using an existing stored occurrence directly. Those approaches are not adopted.

**Validation.** Regenerated with `codeDog Proteus.Lib.dog`; build successful.
The ten new print-mode fixtures pass in one process, including a default-mode
case after debug output. All 57 WorldManager suites pass, including all 273
TCursor checks and the retained-listSpec checks. Default fixtures remain at
16 failures out of 332; the full active suite remains at 24 failures out of 535.
WorldManager, cursor, default and full-suite logs are byte-identical before and
after the change. All 15 protected fixture files and the user's `myTests.tst`
are byte-for-byte unchanged. No cursor behavior or GUI behavior was changed.


## D071 Return stored cursor occurrences, clear disposable values, replay history (2026-10-17)

**User decision.** Implement the first three cursor follow-ups in Proteus4-redesign:
return materialized occurrences directly, cache in the list with explicit permanent
write-back, and support repeated backward movement. Keep the pragmatic stored normal
form and existing printer modes. General member waiting/priority, virtual sparse
T/S navigation and expanded printing remain subsequent work.

**Storage and lifetime.** `current` is the represented list POV on a hit or successful
writable step. `working` is the read-only fallback. A cache record belongs to that
occurrence, points to its current infon/revision, and retains its original description
for clearing. Computed values live only in the list. A shared use token protects each
live cursor's current entry; destruction releases it without retaining the cursor.
`clearCache()` restores unused disposable descriptions. Explicit `writeBack()`, a
successful ordinary assertion into the value, or new unprocessed work makes it
permanent. Dirty or unrecognized changes are conservatively retained. No automatic
eviction or size budget is introduced.

**Inference and sharing.** Cache misses use the existing solver and publication.
An unchanged writeBack still performs checked publication and promotes the item.
Ordinary selected writes into a borrowed nested value prepare private headers and
copy only the represented lists on that write path. Untouched descendants stay
shared. All validation precedes attaching the private branch. Publishing against
the real destination keeps parent links and identity witnesses valid. This is
necessary because shallow retention deliberately shares infon headers and child
storage; merely marking the root cache permanent would allow a nested assertion to
mutate an earlier state. Rejected writes neither change that state nor pin the cache.

**Navigation.** Cache hits expose the existing POV and require no request. A miss
scans backward to the nearest retained state and replays forward once, caching the
successful prefix. Suspended replay retains its current request and keeps the old
visible value until the destination is ready. No inverse transition is inferred.
Forward and backward cached movement no longer depends on a single saved predecessor.
Slipstream's scene index now follows the returned occurrence when its timeline moves.

**Costs and boundaries.** Clearing and locating a missing predecessor each scan the
represented list/prefix once. Replay uses ordinary per-step inference; fixed-width
prefixes are checked through 128 steps. Writing a shared branch copies each demanded
containing level once per transaction, rather than expanding unrelated descendants.
Physical temporal neighbours remain the navigation boundary. This does not implement
virtual positions in compressed listSpecs, a general S-list cursor, general missing-
member subscriptions, loader priorities or automatic invalidation of every derived
fact when arbitrary external storage is changed. Mutations must use normal inference
and normalization-work tracking. Existing unsupported sparse/ambiguous correspondence
remains unsupported; no fallback solver is introduced.

**Validation.** Regenerated `codeDog Proteus.Lib.dog` (215.82 s),
`codeDog BuildProteusGraph.dog` (142.17 s), and the linked
`codeDog Slipstream.dog` (108.28 s) successfully. All 58 WorldManager suites pass,
including the 273 existing cursor checks and 464 cache checks. The latter cover
shared cursors, unchanged and changed write-back, exact source restoration,
borrowed scalar/nested/composite writes, parent links, rejection, read-only views,
independent occurrences, pending/cancelled replay and cleared prefixes through 128
states. All ten print-mode fixtures pass. The full active suite reports 24 failures
out of 536 registrations; all failing names and diagnostics exactly match the
24/535 baseline. The 15 protected fixtures, print-mode fixture and user's
`myTests.tst` are unchanged.

The maintained World Rubix driver now checks this stored-occurrence contract in
place of its obsolete reusable-address/source-list expectations. The independent
geometry oracle is unchanged: all 12 verbs, 206 turns, inverse/four-turn identities,
78 projected cubies and 468 surfaces pass. Each of its 16 sequences also verifies
backward/forward cache hits and a full reconstructed state after clearing the
prefix. Mixed sequences of 8, 32 and 128 turns retain the same 536–554 frames per
new step; hits create no request. Shared definitions and original recipes remain
unchanged. No World or Slipstream model resource was edited.

On a private Xvfb display, the rebuilt Slipstream renders a colored cube and accepts
three Next clicks followed by three Previous clicks. Every move succeeds; backward
steps return the earlier occurrence pointers with a null request. Screenshots
confirm that the cube remains rendered. Existing preview rotation remains active,
so pixel equality across wall-clock times is not a state oracle. The two existing
world-loading NRMERR messages remain; no DISPLAY failure occurs. Evidence is in
`/tmp/proteus4-cursor-cache/` (`world-final.log`, `full-final.log`,
`model-final.log`, build logs and `gui/`).

## D072 Retire native test scaffolding and remove the failed checkout (2026-10-17)

**Request and scope.** The user retired the failed Proteus4 fork and requested
cleanup of Proteus4-redesign, especially verbatim test implementations. The scope
is tests; production native bindings are reserved for a later review.

**Decision.** Remove all native C++ test bodies from ProteusTests.dog, their 140
compiled registrations, and the 14 standalone drivers for the removed graph
engine. This includes 57 WorldManager suites and 83 graph compatibility wrappers.
Retain 64 ordinary CodeDog checks: the 58 historical parser/model checks, five
plain string assertions and incomplete-RHS parsing. CodeDog macro expansions
remain CodeDog even though their quoting syntax also uses `<% ... %>`.
All 16 tracked .tst files and the user's untracked myTests.tst are unchanged.
Future tests use ordinary CodeDog or language fixtures. This supersedes earlier
instructions to retain the native suites or migrate their implementation APIs.
Retirement reduces test coverage; it is not evidence that those behaviors pass.

**Provenance.** The active inventory lists current registrations only. The
retirement manifest records removed names, files and protected fixture hashes.
The full pre-cleanup source and inventory remain at `bd7078b`; the failed engine
remains at ancestor `b52322a`. Historical reports are retained as evidence, not
current build instructions. No engine or language implementation was changed. The standalone streaming
test retains its checks; its one native lock adapter now uses the existing
WorldModelLock binding from ordinary CodeDog.

**Repository cleanup.** Proteus4-redesign formerly used Git metadata stored in
Proteus4/.git. Copy and verify that metadata as an independent repository before
removing the failed checkout and merged codex/proteus4 branch. Preserve the
redesign branch, other refs, untracked myTests.tst and the external World resource
symlink. The original Proteus repository remains untouched. Remove Slipstream's
unused GraphFoundation proxy into the deleted checkout; its current engine
interface already targets Proteus4-redesign.

**Validation.** `codeDog Proteus.Lib.dog` regenerated and compiled successfully.
The complete retained suite reports 24 failures out of 396 registrations versus
24/536 before cleanup. Every failure name and diagnostic is identical. All ten
print-mode fixtures pass. All 16 tracked .tst files and untracked myTests.tst
retain their pre-cleanup hashes; implementation source is unchanged. Git fsck
passes in the independent repository after removing the failed checkout and
merged branch. The obsolete WorldManagerBuild outputs were also removed.
`codeDog streamReplyTest.dog` also regenerated and compiled successfully. Its
read adapter holds Nested_Lock_Mutex over the same recursive mutex; standalone
streaming behavior was not rerun. After deleting the failed checkout, `ldd -r`
on Slipstream resolves the redesign shared library without missing dependencies
or undefined symbols. No GUI runtime claim is made by this test-only cleanup.

## D073 Suspend the parser lock at the actual input wait (2026-10-17)

**Request.** Remove the failed fork's per-operation input wrappers while retaining
safe streaming. The user approved a shared input-wait facility, correct lock
ordering on wake, and explicit progress opportunities during buffered parsing.

**Decision.** The parser owns a scoped `InputLock` supplied by CodeDog's C++ thread
runtime (CodeDog commit `e3dec0e` or later). All 15 input adapters now call the ordinary buffer/iterator methods
directly; `pauseInput` and `inputMayBlock` are removed. The one actual blocking
buffer loop uses `waitForInput`. The buffer knows nothing about WorldManager.
A thread-local scope chain identifies owned locks, including nested registered
recursive acquisitions. Other readers cannot release this parser's lock.

The wait suspends the registered model locks while retaining the buffer lock
until the condition-variable wait atomically releases it. On wake it releases
the buffer lock, restores model ownership, then retakes the buffer lock and
rechecks the predicate. Exception unwinding releases the buffer before restoring
the model lock too. This prevents inversion against model-then-buffer users.
All recursive acquisitions spanning input waits must use InputLock; arbitrary
raw/protect acquisitions cannot be discovered or fully released by a scope.

`waitingForBuffer` only inspects state, so it uses ordinary CodeDog `protect` and
never suspends model ownership. Host syntax-error callbacks use a lexical
`InputPause` with exception-safe restoration. The existing native `doParse`
exception/lifetime boundary remains; unrelated verbatim blocks are outside this
change. The recursive-mutex support in `protect` alone cannot substitute for
suspending an owned outer lock during a condition-variable wait.

After an item or list prefix is consistently published, the parser calls
`yieldInputLock`. After at least five milliseconds since the previous yield, the runtime suspends the
registered locks for one millisecond, providing a scheduling opportunity without
per-character unlock/relock. This is cooperative progress at safe boundaries,
not a real-time bound for a single large token or solver computation. Deferred
prefix publication retains its existing semantics.

**Tests.** Four new ordinary CodeDog tests cover another query completing before
EOF, another query completing before a 10,000-item buffered parse finishes,
a syntax-error callback waiting for another model-using thread, and the real
InfonStream cancellation-before-close shutdown sequence. The progress tests use
nested registered acquisitions. CodeDog's native runtime tests separately force
a model/buffer wake-up race and verify exception restoration, nested callbacks,
and ordinary waits without registration. No native assertion bodies were added
to the Proteus tests. Existing language fixtures remain unchanged.

**Validation.** Regenerated and compiled `codeDog Proteus.Lib.dog` (156.16 s),
`codeDog BuildProteusGraph.dog` (142.23 s), and linked `codeDog Slipstream.dog`
(104.43 s). The four new tests pass, including ten consecutive scheduling runs.
The full retained suite reports 24 failures out of 400 tests; all failing names
and diagnostics exactly match the 24/396 cleanup baseline. All ten print-mode
fixtures pass. All 16 tracked .tst fixtures and untracked myTests.tst retain their
pre-cleanup hashes. The CodeDog runtime checks report nine passes and one skipped
toolchain test, including a generated ordinary CodeDog producer/consumer test
that releases nested scopes through strBuf. Its library-manager test also passes.
`ldd -r` resolves the rebuilt Slipstream to the redesign shared library without
missing dependencies or undefined symbols. No GUI behavior was changed or
visually retested. Evidence is in `/tmp/proteus-input-lock-fix/`, including the
build logs, focused and repeated concurrency runs, `full.log`, `print-modes.log`,
`runtime-all.log`, `runtime-generated.log` and `validation.json`.

## D074 Use UInt64Parser for null identities and review document completion (2026-10-17)

**Decision.** `parseNullIdentity` now uses CodeDog's `UInt64Parser` in ordinary
CodeDog. Keep the identity scope's positive int64 domain, including its exact
range errors and source positions. Unlabelled `NULL:` remains valid; leading
zeros are accepted. Values above INT64_MAX are rejected even when UInt64Parser
can represent them. Conversion overflow is reported as a parser error.

**History and lifecycle review.** Commit `d4f3bf487` introduced the native
`doParse` wrapper and renamed its previous body to `parseDocument`. That body
is still identical to both its pre-wrapper version and the original Proteus
checkout's `doParse`. The current WorldManager ownership, root-completion guard
and error-before-completion ordering came from redesign commit `82378ee1`.
The old GraphPublication mechanism is gone.

Keep the parsing body in CodeDog and retain the current lock and exception
boundary. WorldManager resumes waiting requests synchronously in `inputReady`,
so a root must not complete before trailing syntax checks and error publication.
The old bare parsing body cannot replace that lifecycle. CodeDog currently has
no try/catch action syntax, so exception notification still needs a native
boundary. D073 supplies lock suspension and restoration at actual input waits.

The current split is useful, but its bookkeeping can be simplified in a later
cleanup: `parseDocument`'s final streaming `parseDone` notification is suppressed
by the root guard and is redundant. Success/failure completion and context cleanup
could be consolidated into ordinary CodeDog helpers while keeping a small native
exception boundary. No production lifecycle behavior is changed by this review.

**Tests.** Two ordinary CodeDog tests exercise accepted identities (including
INT64_MAX and leading zeros), zero/negative IDs, values above INT64_MAX, uint64
overflow, and unchanged error locations. A third test starts a waiting normalize
request, parses `1#3`, and verifies that the request receives the trailing syntax
error when the root completes. The four D073 input-lock regressions also pass.

**Validation.** `codeDog Proteus.Lib.dog` regenerated and compiled successfully
(140.45 s), as did `codeDog BuildProteusGraph.dog` (132.54 s). All seven focused
parser checks pass. The complete suite reports 24 failures out of 403 tests;
every failure name and diagnostic matches the prior 24/400 baseline. All 16
tracked .tst fixtures retain their protected hashes, and the active inventory
matches all 71 compiled registrations. `ldd -r` resolves Slipstream to the rebuilt
redesign library without missing dependencies or undefined symbols. GUI behavior
was not retested. Evidence is in `/tmp/proteus-identity-parser-review/`, including
`history.json`, the focused logs, `full.log`, `validation.json` and build logs.

## D075 Simplify parser entry and permit later input (2026-10-17)

**Decision.** The user does not require a migration diagnostic for the retired
`#` indexing spelling. Parsing one infon must permit later input, including input
from a stream; it must not require the entire buffer to be exhausted. Remove the
trailing-input check entirely, with no replacement end-of-document validation.
`@[...]` remains the indexing syntax, and `#` still introduces list definitions.

Remove `parseDocument` and its redundant streaming `parseDone` notification.
Its two remaining calls, `clearError` and `parseInfonView`, run directly inside
`doParse`'s existing try block. The native call supplies the same parse context
and notification arguments previously supplied by CodeDog's default-argument
expansion. `doParse` retains responsibility for publishing success or failure
and final completion.
This supersedes D074's recommendation to retain the separate helper and its
trailing-validation rationale. The lock, actual parse-error publication and
exception responsibilities still apply.

Replace the dedicated legacy-index test with ordinary CodeDog checks that later
input is accepted and the parsed infon completes in both parser modes. Change
D074's waiting-request test to use an incomplete RHS (`1 =`), an actual syntax
error within the infon. The compiled test count remains 71. Existing .tst fixtures
and expectations are unchanged.

**Validation.** Regenerated and compiled the final sources with
`codeDog Proteus.Lib.dog` (148.68 s) and `codeDog BuildProteusGraph.dog` (141.58 s).
All 26 focused parsing, input-lock, identity and completion checks pass. The full
suite reports 24 failures out of 403 tests, with every failing name and diagnostic
identical to the prior baseline. All 16 tracked .tst fixtures retain their hashes,
and the inventory matches all 71 compiled registrations. Removing the exported
helper changes the library interface fingerprint. Regenerated and relinked
Slipstream with `codeDog Slipstream.dog` (92.98 s); `ldd -r` then reports no
missing dependencies or undefined symbols.
GUI behavior was not retested. Final evidence is in
`/tmp/proteus-document-syntax-cleanup/`: `build-tests.log`, `build-shared.log`,
`parse.log`, `lifecycle.log`, `input.log`, `identity.log`, `full.log`, and
`validation.json`, `build-slipstream.log` and `linked-library.log`. Superseded
build logs there are not validation of this change.

## D076 Checked decimal input and ordinary CodeDog parser entry (2026-10-17)

**Evidence.** Before removing the native catch, parsing `1/` reproduced
`std::invalid_argument` from GMP's `mpq_set_str`; the same input followed by a
newline parsed the valid prefix `1`. `strBuf.scrapeFlexNum` removed an unfinished
separator at a delimiter but retained it at EOF. The string assignment also
used auto-base conversion: `08` and `08/09` threw, and `010` parsed as `8`.
These are numeric parser defects, not reasons to retain the exception wrapper.

**Decision.** The user chose to fix the throwing numeric path before converting
`doParse`. CodeDog's numeric scanner now leaves a trailing dot or slash outside
the numeric prefix at EOF, matching its existing delimiter behavior. Add
`FlexNum.parseDecimal`, an ordinary CodeDog checked base-10 conversion using the
existing nonthrowing BigFrac conversion. It accepts signed integers, fractions
and decimals, rejects invalid tokens and zero denominators, and preserves the
previous value on failure. Existing `fromString` behavior for other clients is
unchanged. Proteus uses the checked conversion for decimal tokens and reports
failure through `setError` at the token's start; binary/hexadecimal parsing and
null identity ranges are unchanged.

Convert `doParse` to ordinary CodeDog with a nullable `InputLock`. Preserve the
root-completion guard, prefix acceptance, error publication before final
completion, and scoped lock release. Remove the unused `failDocument` helper
and the catch that marked an unexpected exception then rethrew it. This
supersedes D074/D075's retained exception-boundary recommendation. Unexpected
native failures still propagate; there is no generic failure publication on
that path. The lock's destructor still releases ownership. Explicit identity
scope exhaustion and runtime/callback failures are not claimed impossible.

Add ordinary CodeDog checks for the reproduced numeric cases, valid arbitrary
precision and zero-denominator syntax errors; extend prefix checks with `1/`
at EOF and before a newline. CodeDog's generated runtime regression covers the
conversion's failure contract and numeric prefix lengths. No native test
assertions or tracked .tst fixture changes are introduced. The inventory now
contains 72 compiled checks. Only three macro definitions in infonIO.dog still
use `<% ... %>`; they expand to ordinary CodeDog.

**Validation.** CodeDog dependency commit `2a6c20e` contains the numeric scanner,
checked conversion and generated CodeDog regression. Its runtime suite passes
10 tests with one unavailable-toolchain skip. Regenerated and compiled
`codeDog Proteus.Lib.dog` (154.94 s) and `codeDog BuildProteusGraph.dog`
(143.73 s). All 27 focused parser, input-lock, identity and completion checks
pass. The full suite reports 24 failures out of 404 tests; every failing name
and diagnostic matches the prior 24/403 baseline. All 16 tracked .tst fixtures
retain their hashes and the inventory matches all 72 compiled registrations.
Regenerated and relinked Slipstream (99.41 s) for the changed exported interface;
`ldd -r` resolves the rebuilt redesign library without missing dependencies or
undefined symbols. GUI behavior was not retested. Evidence is in
`/tmp/proteus-codedog-parser/`: the pre-fix exception and decimal probe logs,
`runtime-decimal.log`, `runtime-all.log`, all three build logs, `parse.log`,
`lifecycle.log`, `input.log`, `identity.log`, `full.log`, `validation.json` and
`linked-library.log`.

## D077 Remove obsolete native identity helpers and inline origin publication (2026-10-17)

**Decision.** After reviewing the 15 remaining native C++ uses outside infonIO,
the user approved cleaning up the obvious remnants first and reviewing the rest.
Defer large Proteus and shared-library builds, and any Slipstream rebuild, until
this native-block cleanup is finished.

Remove `IdentityRegistry.bindOccurrenceName` and its otherwise unused
`namedOccurrences` map. The only former production caller was in the retired
GraphFoundation; neither the replacement nor Slipstream calls the function.
Remove `infonView.hasRHS`, replacing its three callers with the existing
`workListContainsInfonView` check. Its extra registry scan only consulted
`IdentityRelation.leftWorkOwner`/`rightWorkOwner`; the replacement never assigns
those fields. Remove the fields and their obsolete consolidation comment too.
Ordinary identity relationships and current work-list duplicate checks remain.

Inline `parentAgent!.worldManager.setOrigin(toFill, originID)` in stream
initialization and remove the C++ `publishOrigin` wrapper. Preserve its position
before worker startup and the WorldManager lock; do not replace it with an
unprotected field assignment or rely on later parser initialization.

Twelve native uses remain: five identity operations, five stream-loading
operations, the POV self-identity comparison, and the cursor shared-use check.
Independent identity imports remain an optional parse feature with no current
callers enabling it; retiring that option is separate from removing unreachable
binding code. The stream workers and cursor cache lifetime behavior serve the
replacement engine and are not discarded because they use native code.

**Validation for this pass.** The CodeDog parser accepted Proteus.Lib.dog and all
its included sources (49.98 s), with no code generation or compilation. Source
checks confirm that all six retired names are absent from tracked .dog files,
12 native uses remain, and the unchanged inventory matches all 72 compiled test
registrations. `git diff --check` passes. No tests or language fixtures changed.
Runtime tests and export/consumer regeneration are deferred with the large builds
at the user's request; existing binaries do not validate this source revision.
Evidence: `/tmp/proteus-native-cleanup/syntax-check.log`.

## D078 Convert identity comparisons and consolidate the identity allocator (2026-10-17)

**Decision.** Implement the three follow-ups approved after D077. Express
`POV.isThisPOV` with ordinary CodeDog pointer identity. Convert
`IdentityRegistry.areIdentical` to ordinary CodeDog, extracting its existing
local equality predicate into `sameOccurrenceIdentity`. Keep direct POV identity
and shared scoped token identity distinct from equal numeric IDs or equal values.
Preserve null rejection at the public query, traversal of identity edges in both
directions, the pending stack, pointer-based visited list, and the registry lock.
No graph traversal or matching semantics are changed intentionally.

Move the unchanged native allocation body into `freshIdentity` and remove
`allocate`. The forwarding wrapper existed because CodeDog rejects a call named
`allocate`; there is now one entry point. Keep the scope lock, ID allocation and
registration, and exhaustion exception exactly as before. This step does not
change identity error policy or the optional independent-import feature.

Nine native uses remain: `claim`, `freshIdentity`, `importIdentity`, the five
stream-loading operations, and the cursor shared-use check. Large builds and
Slipstream regeneration remain deferred until the full native-block review is
finished, as requested under D077.

**Validation for this pass.** A small standalone CodeDog program extracts the
exact edited methods plus their identity types and dependencies into minimal
containing types. It generates and compiles successfully and passes 24 ordinary
CodeDog checks: null handling, self comparison, shared tokens versus distinct
tokens with equal IDs, symmetric/transitive edges, token aliases through edges,
cycle termination, repeated calls after traversal, and allocation/registration
around claimed IDs. The renamed allocator body is byte-for-byte identical to
`allocate` in `e5fc512`, including its overflow behavior. Generated code confirms
pointer comparison and scoped mutex ownership. The first isolated compile caught
a pointer-list literal generation limitation; initialization now uses the normal
append operation. No generator change was needed.

`git diff --check` passes and the source inventory confirms nine native uses.
No maintained test registrations or language fixtures changed. No full engine,
shared-library or Slipstream rebuild was run; integration and full runtime checks
remain deferred under D077. Evidence and the repeatable extraction/build check
are in `/tmp/proteus-identity-cleanup/verify.py`, `identityProbe.dog`, `build.log`
and `run.log`. Test assertions in that probe are ordinary CodeDog.


## D079 Express the cursor shared-use check through CodeDog (2026-10-17)

**Decision.** Retain the cursor-cache protection accepted in D071 and replace
`WorldCursorValue.inUse` with ordinary CodeDog:
`return(sharedUseCount(use)>1)`. A cache entry owns one use token reference;
current cursors own additional references. Moving or destroying a cursor releases
its reference automatically. Keep the existing model lock, token ownership,
cache clearing rules, and permanent-value policy unchanged.

Add `sharedUseCount(value)` as a CodeDog ownership operation. It requires one
`our` argument and returns `int64`. The C++ backend inspects the pointer directly
with `use_count()`, without copying it or adding an inspection reference. The
expression is evaluated once at runtime. Empty typed pointers return zero;
other ownership types, bare NULL, and unsupported backends are rejected during
CodeDog generation. Reference counts do not replace the model lock. Do not add
manual counters and cursor destruction hooks just to remove a native expression.

The user also chose to retain `independentIdentities=true` and its consistent
remapping for independent inputs. Its current lack of callers does not authorize
removing that feature. No identity parser or remapping code changes in this pass.

**Validation.** All 27 focused CodeDog shared-ownership and explicit-dereference
unit tests pass, including a generated ordinary-CodeDog program with 14 lifetime
checks. These cover empty pointers, aliases, nested fields, container elements,
holder destruction, scope exit, and evaluating an argument once. Diagnostics
cover argument count, ownership types, and unsupported backends.

A second small program extracts the exact production `WorldCursorValue` type,
`cursorValueReady`, `selectValue`, and `clearCursorCache` methods into minimal
containing types. Its 15 ordinary-CodeDog checks pass for multiple live cursors,
movement, destruction, scope exit, restoring original descriptions, and retaining
permanent or changed values. Evidence: `/tmp/proteus-cursor-use-check.py` and
`/tmp/proteus-cursor-use-check/{cursorUseProbe.dog,build.log,run.log}`; CodeDog test
output is `/tmp/codedog-shared-use-tests.log`.

No native function bodies remain in WorldManager.dog. Eight remain elsewhere:
three identity operations and five stream-loading operations. No maintained
Proteus tests or .tst fixtures changed. `git diff --check` passes. Full Proteus,
shared-library, and Slipstream rebuilds remain deferred under D077; the isolated
checks do not establish full engine or consumer integration.


## D080 Convert identity scopes and use standard file open modes (2026-10-17)

**Decision.** Convert `InfonIdentityScope.claim`, `freshIdentity`, and
`importIdentity` together to ordinary CodeDog. Keep positive-int64 validation,
identity registration, token-based independent-import remapping, null imports,
reuse of local/imported tokens, and exhaustion exceptions. `protect(scopeMutex)`
retains locking and release on exceptions. Both allocation paths share
`freshIdentityLocked`; its callers already hold the nonrecursive mutex, so it
must not acquire that mutex again. Keep the existing order of checks: reusing a
known identity remains possible after new-ID capacity is exhausted.

CodeDog exposes `throwInvalidArgument` and `throwOverflowError` through its public
runtime API, with C++ bindings to the existing standard exception types. Preserve
the messages and stack unwinding instead of changing these methods to return NULL
or terminate on errors. This does not introduce general CodeDog try/catch syntax.
The isolated compile also exposed the missing `<climits>` include required by
CodeDog's existing `INT64_MAX` binding; its C++ runtime now includes that header.

**File streams.** Add the standard mode-string overload `FileStream.open(path,
openMode)`, with C++ support for `r`, `w`, `a`, their `+` variants, and binary `b`
modifiers in either order. Read mode requires an existing file without requiring
write access; write mode creates/truncates; append mode writes at the end. Invalid
mode strings set stream failure without opening or truncating the file. Keep
one-argument open, openNew, and openAppend behavior unchanged. The non-C++
backends explicitly reject the new overload as unsupported while retaining their
existing methods; this pass does not implement their incomplete file I/O APIs.

Replace AssetFileConnector's native `openForReading` wrapper with the direct
CodeDog call `dataFile.open(filePath, "r")`. Normal file-open failures continue
through the connector's existing failure/status handling.

**Validation.** Twenty ordinary-CodeDog checks pass against the extracted exact
identity scope: claims, fresh allocation, local and independent imports, colliding
numeric IDs from different scopes, consistent remapping, empty slots, and the
last usable ID. A small native caller of the generated methods checks ten error
and concurrency outcomes, including exception types/messages, unchanged state
on validation/exhaustion failures, lock release, and four concurrent workers
claiming/importing/allocating without duplicates or lost registrations. No native
assertion body was added to a .dog test.

Fourteen focused CodeDog tests pass (stream modes, existing stream writes,
standard-error bindings, and library API visibility). The file program exercises
all fifteen supported mode spellings, missing and read-only files, invalid modes,
content preservation/truncation/append, reopening after EOF, and single evaluation
of arguments. The exception test passed on its focused rerun after correcting a
test-only C++ field/type name collision. Evidence: `/tmp/identity-scope-check.py`,
`/tmp/proteus-identity-scope-check/`, `/tmp/codedog-identity-file-tests.log`, and
`/tmp/codedog-standard-errors-test.log`.

Four native blocks remain, all in InfonStreamLoader.dog: the input worker, open
worker, requestParsedInput, and startConnection. No maintained Proteus test or
language fixture changed. `git diff --check` passes. Full Proteus, shared-library,
and Slipstream rebuilds and integration validation remain deferred under D077.


## D081 Express stream exception cleanup in CodeDog (2026-10-17)

**Decision.** Use the new CodeDog try/catch support for the four remaining native
function bodies: `ThreadedStreamInput.run`, `ThreadedStreamOpen.run`,
`InfonStreamLoader.requestParsedInput`, and `startConnection`. The requested
read-only file open was already inline as `dataFile.open(filePath, "r")` under
D080; no additional wrapper remains there.

Keep both startup counts (queued open worker and connection creation), origin
allocation, relative path resolution, parse-only mode, registration order, and
cleanup of partially started streams. Release each startup count after success,
rejection, or an exception, including exceptions raised during cleanup or error
reporting. Connector/parser/stream locals unwind before releasing the connection
startup count. Keep the manager mutex out of connector creation and stream
startup. Register a pending job before incrementing the startup count so an
allocation failure cannot leave shutdown waiting on a nonexistent worker.

Add `rethrow()` to CodeDog because cleanup must preserve the original exception,
not swallow it or replace it with a message-only error. It is a standalone action
with no arguments, valid only within a catch block. C++ uses native rethrow;
Java, Kotlin, and Swift throw the original hidden exception binding. Nested
handlers retain their own bindings, and changing the visible message does not
change the exception. Native binding names remain collision-free. Document and
test the operation rather than retaining native cleanup wrappers in Proteus.

CodeDog's general catch also handles nonstandard C++ exceptions. Consequently,
the input and open workers now report these through their existing error paths
with `Unknown native exception`, whereas their former std::exception-only
handlers let them escape. Existing standard exception messages and cleanup
ordering remain intact. Typed catches and finally remain unsupported.

**Validation.** Thirteen focused CodeDog tests pass, including compiling and
running the portable exception/rethrow program on C++, Java, Kotlin, and Swift.
They cover nested and unnamed handlers, catch scope and invalid arguments,
message mutation, original C++ exception object/type preservation, nonstandard
thrown values, and exception-safe lock release. The tightened C++ object-identity
check also passes separately. Evidence: `/tmp/codedog-rethrow-tests-final.log`
and `/tmp/codedog-rethrow-identity-test.log`.

Thirty-six ordinary-CodeDog checks pass using the exact four production method
bodies in an isolated program, with deterministic stand-ins for thread start,
connectors, parser, and stream lifecycle. They cover successful and rejected
starts, parent origins, parse-only mode, nested startup counts, failed connector
creation/init/start, finish/join exceptions, failed job registration, exceptions
from error reporting, and input-pump errors. Evidence:
`/tmp/proteus-stream-exceptions-check.py` and
`/tmp/proteus-stream-exceptions-check/{streamExceptionsProbe.dog,build.log,run.log}`.
These checks do not establish real worker scheduling or full engine integration.

No native C++ function bodies remain in the maintained Proteus .dog sources;
CodeDog macro definitions still use the same delimiters. No maintained Proteus
test or .tst fixture changed. Full Proteus, shared-library, and Slipstream
rebuilds and integration validation remain deferred under D077.


## D082 Finish parser failure and thread completion in CodeDog (2026-10-17)

**Decision.** Restore an unexpected-exception boundary in `doParse`, using
CodeDog try/catch and rethrow. D076 fixed ordinary decimal input failures but did
not make identity imports, callbacks, allocations, or publication nonthrowing.
The user approved cleanup and failure publication at the parser boundary, plus
containment at the native parser-thread entry point. This supersedes D076's
choice to propagate unexpected failures without document failure publication.

`doParse` retains the registered InputLock across parsing and failure publication.
On an exception, set finishingDocument, clear documentRoot/worldManager, mark
the document parseDone with its graphParseError, and notify inputReady when a
manager exists. Do not invoke successful-parse completion on this path: that
would also resolve end-relative references, which can itself have failed. Do not
synthesize a syntax error or invoke syntax-error callbacks. A secondary failure
while resuming input waiters is contained so rethrow preserves the original
exception. That notification is an attempt, not a guarantee of recovery from a
failing continuation. An empty exception message gets a nonempty document error
(`Unexpected parser exception`), since an empty graphParseError denotes no error;
the original rethrown exception is unchanged.

`ThreadedInfonParser.run` catches runtime failures and reports a system error
through its connector after the parser's model-lock scope has unwound. Contain
exceptions from that report as well: they must not escape the native thread or
skip completion signaling. The original document error remains available even
if the host cannot accept the report. Set parseCompleted and notifyAll under
chkParseDone once, after either outcome. Preserve the normal syntax-error path;
multiple completion waiters can now all finish. No new native bodies or wrapper
functions are introduced.

**Validation.** Before editing, an isolated probe using the exact production
doParse/notification methods reproduced missing terminal state, retained parser
references, missing runtime error text, and skipped failure publication after
injected exceptions. The final probe passes 157 ordinary-CodeDog checks. It uses
the exact ThreadedInfonParser implementation and actual CodeDog/C++ thread,
condition-variable, and input-lock bindings, with small parser/host/model stand-ins
for deterministic faults. Cases cover success, ordinary syntax-error status,
parse/host-callback/completion/publication exceptions, empty exception messages,
preserving the original error when failure publication also throws, clearing
temporary state, parser reuse, and model-lock release. Real parser threads with
two waiting callers finish even when syntax or system error reporting throws.

Evidence: `/tmp/proteus-parser-exception-check.py` and
`/tmp/proteus-parser-exception-check/{parserExceptionProbe.dog,build.log,before.log,after.log}`.
The small stand-ins do not establish full parser/reasoner or consumer integration.
No maintained Proteus tests or .tst fixtures changed. Full Proteus, shared-library,
and Slipstream rebuilds remain deferred under D077.


## D083 Complete full validation after native-block cleanup (2026-10-17)

**Decision.** The user authorized the previously deferred large builds and tests,
lifting the D077 validation boundary. Retain CodeDog's `_strm_open` helper and
`dataFile.open(filePath, "r")`: the helper translates string modes to C++ stream
flags and remains necessary independently of try/catch. No further production
changes were needed. The maintained Proteus .dog files contain only CodeDog macro
uses of the verbatim delimiters, with no native C++ function bodies remaining.

**Validation.** Regenerated and built `codeDog Proteus.Lib.dog` (155.53 s),
`codeDog BuildProteusGraph.dog` (139.05 s), and linked
`codeDog Slipstream.dog` (101.42 s). All three report Build Successful. The full
active Proteus suite with per-case crash protection reports 24 failures / 404
tests: 380 pass, and all 24 failure names and diagnostics exactly match D076's
last full-build baseline. All ten print-mode fixtures pass. The full discovered
CodeDog Python suite passes all 110 tests, including native C++, Java, Kotlin and
Swift runtime checks for the relevant compiler features, with no skipped tests.
Existing compiler warnings remain; no new failure required a source change.

`ldd -r` reports no missing dependencies or undefined symbols for either the
shared library or Slipstream. Slipstream resolves the rebuilt redesign library.
A 20-second startup smoke test on a private Xvfb display runs until the deliberate
timeout. Its log includes the same two existing normalization errors (semantics
beyond the scalar milestone and open-source correspondence needing span alignment),
with no syntax or system errors. This is startup validation, not renewed visual
rendering, navigation or graceful-shutdown validation.

Hashes of all tracked source files and existing nonignored untracked user files
remain unchanged across all three repositories before adding this decision.
All 16 tracked .tst fixtures are unchanged, and the test inventory still matches
all 72 compiled registrations. Existing CodeDog and Slipstream working-tree edits
were preserved and included as they stood in these builds.

Evidence: `/tmp/proteus-cleanup-full-validation/` contains per-stage logs and
timings, the source snapshot, exact baseline comparison in `validation.json`,
linkage output, and the bounded startup log. The comparison baseline is
`/tmp/proteus-codedog-parser/full.log`. No maintained tests or expectations were
modified, and the known unsupported semantic cases remain visible as failures.


## D084 Promote the redesign to canonical Proteus main (2026-10-17)

**Decision.** The user approved importing and publishing the cleaned redesign
as `Proteus:main`, then requested an annotated Git tag named `Proteus4` on the
final integration commit. The label is a Git tag; runtime and language version
labels are unchanged. Remote main at `86321ea` is an ancestor of redesign
checkpoint `d49e557`, with 325 incoming commits and no main-only commits.
Fast-forward main to that checkpoint, then add the canonical-path documentation.
Preserve the full history, `proteus3b` at `73752c4`, and the imported
`codex/normalizer-redesign` checkpoint. No force push or history rewrite is needed.

Develop in `/home/bruce/devl/Proteus`. Update current repository instructions,
build documentation and the design's working-location references; historical
reports retain their original evidence paths. Slipstream's proxy and exported
interface both select `../Proteus`, with its generated RUNPATH pointing to the
canonical SharedBuild directory. `Resources/public` still resolves to the
sibling World repository. Solver code and all language fixtures remain identical
to the validated redesign.

Coordinate publication with CodeDog `e0dae8e`, including the nine compiler
commits ahead of its previous remote main, and Slipstream's existing
`codex/proteus4-insert-compat` branch. Stage only Slipstream's two build-path
changes and canonical build instructions. Preserve its broader local README
additions, model edits and untracked files, plus CodeDog's local ReactGUI edit.
The original Proteus untracked research files remain in place. Recovery copies
and hashes of existing local work are in `/tmp/proteus-main-migration/`.

**Validation.** Rebuilt from the canonical checkout using a clean checkout of
committed CodeDog `e0dae8e`, so publication does not rely on its local ReactGUI
edit: test executable 160.86 s, shared library
140.15 s, Slipstream 107.54 s.
All three builds succeed. All 110 discovered CodeDog tests and all ten print-mode
fixtures pass. The full Proteus run has 380 passes and the same 24 failures out
of 404 tests; failure names and diagnostics exactly match D083. All 16 tracked
.tst files and 72 compiled registrations are unchanged.

Both shared-library and Slipstream `ldd -r` checks report no missing dependencies
or undefined symbols; Slipstream resolves the canonical engine library. Its
20-second private-Xvfb startup run reaches the deliberate timeout, reporting only
the two existing normalization errors and no syntax/system errors. This run uses
the existing local application/world resources; it does not revalidate visual
rendering, navigation or graceful shutdown. Existing local edits are preserved.

Retire the unused standalone checkout by moving it intact, including its Git
metadata and ignored files, to
`/home/bruce/devl/.retired/Proteus4-redesign-2026-10-17-d49e557`.
The canonical repository retains the imported history independently. Evidence:
`/tmp/proteus-main-migration/` contains build/test logs, timings, source and local-
work checks, linkage/startup output and the retirement record. The publication
checkpoint retains the documented unsupported semantics and known failures.


## D085 Organize documentation under Docs (2026-10-17)

**Decision.** The user requested moving Markdown documents into `Docs`,
`Docs/Design Docs`, and `Docs/Design Docs/Historical`. Move the build, shared-library
and test-ambiguity guides into Docs. Keep the main design, decision log, semantic
contracts and working temporal/identity notes in Design Docs. Place dated
checkpoint reports and superseded implementation plans in Historical, including
reports for the current engine whose later milestones changed their details.

Move 95 existing documents without changing their semantic content. Preserve the
six previously untracked research documents in the documentation commit. Keep
the root README, AGENTS.md and Resources/README.md in their conventional locations.
Add navigation indexes and update documentation references, including links to
unchanged graph fixtures and diagnostic assets. Historical Git commands and
source/evidence references retain their original meaning. Existing user cleanup
deletions and the Archive ignore rule remain separate from this organization.

**Validation.** Verified all 95 moved documents against the original contents,
allowing path updates, the documented navigation additions, and three Markdown
hard breaks rewritten without trailing spaces. All 127 previously
valid local links still resolve; the move introduces no broken links and repairs
four old documentation links. The remaining 23 broken links refer to historical
source or evidence. Engine, fixture and unrelated tracked-file hashes are
unchanged, and the user's earlier cleanup deletions remain intact. This
documentation-only change does not require engine or Slipstream rebuilds.


## D086 Refresh README guidance for the current engine (2026-10-17)

**Decision.** Following the documentation moves, update the root README to
describe the maintained WorldManager implementation, Agent sessions and request
handles. Replace obsolete agenda-engine claims, unsupported application promises,
missing-file entries and the old Tic-tac-toe example with a current project map
and links to the design references. Preserve authorship and license information.

Keep build and test details in Docs/README.md, with a short getting-started path
in the root README. Document separate test/shared-library builds, focused fixture
selection and the printed-failure-count requirement. Date the D084 full-suite
baseline instead of presenting it as a newly run result. Point historical report
references to their new folder and identify Proteus4 as the promotion Git tag.

**Validation.** Checked local links and heading anchors in all five README files
and verified every path in the root project table. The documented focused command,
`./TestProteus -t defaultTests.tst:parser/list/simple -T 3`, passes 1/1 with the
existing executable. The previously recorded full run remains 380 passes and
24 known failures out of 404 tests. No full suite or engine/Slipstream rebuild was
needed for these documentation edits. Tracked-file hashes confirm source and
fixtures are unchanged; earlier user cleanup edits remain separate.


## D087 Centralize language fixtures in Tests (2026-10-17)

**Decision.** Move all 16 retained `.tst` suites from the repository root and
graph/ into Tests/. These remain runnable fixtures, including separate suites
for unresolved semantics. Preserve their exact contents and expected outputs.
Generated copies in ignored build directories are not maintained fixture sources.

For a bare filename, ProteusTests.dog now reads ../Tests first, then retains the
working-directory and parent-directory fallbacks. This applies to the default
suite, command-line selections and @include names, with optional .tst extension.
Explicit relative and absolute paths keep their existing meaning. Prefer Tests
over a stale build-directory copy without introducing a legacy-path alias map.

Update both Python audit helpers, current build guidance and the moved fixture's
Markdown link. Historical result inventories and recorded commands retain their
checkpoint paths. While verifying run_language_baseline.py, its selected cases
passed but it rejected the run because it still expected GRAPH_CASE lines from
the retired implementation. Remove that obsolete marker check; retain the exit
status, failure summary and exact selected-test-count checks.

**Validation.** Regenerated TestProteus from CodeDog successfully in 149.29 s.
The full run remains 24 failures / 404 tests. The twelve separate suites add
117 cases with 41 existing failures. All 521 case results and diagnostics match
the pre-move runs exactly after normalizing file qualifiers. No fixture input,
expected output, compiled registration or engine source changed.

Eight temporary loader probes pass: preferred-directory precedence over a stale
local copy, extensionless selection, explicit relative and absolute paths,
current-directory and parent-directory fallbacks, repeated includes, and the
existing empty-file fallback. The crash-protected runner requires ./TestProteus
in its working directory; the isolated probe directory supplies a symlink to
the rebuilt executable. The regular audit helper passes its selected parser
fixture. The baseline helper passes ten numeric fixtures and still returns a
failure for the known failing merge/dots/align4b fixture.

All 16 moved fixture hashes match their originals. Current documentation links
resolve, and existing user cleanup edits remain separate. This test-loader change
does not require a shared-library or Slipstream rebuild. Evidence, before/after
logs and the loader probes are in /tmp/proteus-tests-folder/.


## D088 Remove graph artifacts and their historical reports (2026-10-17)

**Decision.** The user requested removing graph/ and the Markdown files moved
from it into Historical, provided the files were already stored in Git. All 61
remaining graph files are tracked and unchanged, with no untracked or ignored
contents. Commit 3c5e4cc records the 78 report moves from graph/ into
Docs/Design Docs/Historical/. Remove those 139 files from the checkout; retain
their complete history at the pre-cleanup commit 5dbbe10.

Keep all 16 active .tst files in Tests/, the current design documents and guides,
and the four historical documents that came from theory/. Remove the graph audit
helpers and inventories along with its diagnostic assets, as requested. Update
navigation and current instructions so they no longer depend on graph/. Preserve
citations in semantic notes as explicit Git-history paths, with recovery commands
in the Historical index. The fixture-ambiguity notes remain as historical
semantic questions; the ordinary TestProteus run does not apply the retired
audit helper's skips.

**Validation.** Verified that all 139 removed files are recoverable from 5dbbe10.
All remaining engine, test-loader and fixture hashes are unchanged. The full
existing executable run reports the same 24 failures / 404 tests, with output
identical to the pre-cleanup run. Checked surviving documentation links and
introduced no new broken targets. No engine or Slipstream rebuild was needed.
The user's earlier cleanup edits remain separate. The exact removal lists,
source snapshot, link validation and test output are in
/tmp/proteus-graph-cleanup/.


## D089 Require selected cursor fields before presenting a temporal state (2026-10-17)

**Problem and decision.** The user accepts pink progressive cube colors but wants
to remove the initial incorrect placement during navigation. They explicitly
identified this as a cursor change as well as a Slipstream change and approved
caller-selected readiness requirements. Add `TCursor.requireField(path)` before
initialization. Slipstream requests the six location/orientation coordinates for
3D timelines; other cursors retain their existing shallow behavior. Acquire those
requirements before optional scene/color demands, and retain the old visible
cursor occurrence until all of them have known values. Priority reduces delay;
readiness prevents presenting invented zero coordinates.

**Implementation.** Compile canonical represented field paths into a shared-prefix
tree. Acquire each demanded parent/field through the ordinary WorldManager solver
with the original occurrence/definition context. Index each acquired parent's
represented members once and reuse explicit contexts for its children, rather
than locating every sibling from the parent again. Frozen source views and owned
output branches remain separate. The virtual graph stores checked required facts
in the selected cursor occurrence after the whole requirement set succeeds;
read-only traversal transfers the same result to `working`. Owned staged members
are transferred with valid parent pointers. No second value cache, solver,
recursive whole-state normalization or restart API is added.

`preparedView()` recognizes headers already acquired for the current occurrence.
Slipstream's scene reset consumes these values directly. Renderable child objects
also wait for all their represented pose coordinates before contributing geometry,
so pending cublets do not accumulate at the origin. Their colors remain pink until
available. Slipstream retains the last rendered object while the new parts acquire
their poses, avoiding a blank interval between states. Structural grouping nodes
retain their identity transform. Timeline
initialization records that its first demand was attempted, so an exhausted unknown
cannot become an idle-loop retry.

**Waiting, failure and scope.** A parser dependency retains its WorldRequest and
subscription; repeated refresh and unrelated input do not recreate the request.
Cancellation, rejection, a missing/ambiguous field or an exhausted unknown does not
advance the visible cursor or expose partially prepared axes. Numeric readiness
requires a value, without demanding size. A cache hit must still satisfy this
cursor's field requirements. This increment covers represented named record paths;
embedded/sparse field layouts and general later member arrivals remain explicit
boundaries. Registration order supplies priority within preparation, before
Slipstream's optional requests. It does not add loader priorities or preempt a
solver operation already executing.

**Alternatives.** Reordering color and location reads alone still exposes missing
coordinates across redraws. Blocking the GUI thread would prevent useful progress.
Waiting for the complete cube would discard the desired progressive colors.
Keeping acquired values only in detached cursor views would conflict with D071's
list-backed cache policy. Hard-coding Rubix fields into the engine would couple the
cursor to one renderer. These alternatives are not used.

**Validation.** Regenerated successfully with `codeDog Proteus.Lib.dog`,
`codeDog BuildProteusGraph.dog` and `codeDog Slipstream.dog`. Eleven ordinary
CodeDog readiness checks pass, covering shared prefixes, zero/unknown values,
retained parser waits, cancellation/rejection, missing fields, cache hits,
navigation, atomic publication, read-only traversal and unchanged shallow cursors.
For 8/32/128 represented sibling fields, requests, frames, queue steps and members
scanned each equal the width; relationship attempts remain zero. The full
`./TestProteus -T 3` run reports 391 passes / 415 tests, with the same 24 failure
names and diagnostics as the pre-change 380/404 run. The explicit
`./TestProteus -t defaultTests.tst: -T 3` run retains 16 failures / 332 cases.
No fixture expectations changed.

The regenerated consumer resolves `libproteusGraph.so` from this checkout;
`ldd -r` finds no missing dependencies or undefined symbols for the library or app.
A private Xvfb display reproduced the tiny pink cube before the change. The stale
generated baseline had an obsolete first-field-only presenter predicate; that
predicate was aligned with the existing maintained CodeDog source for the visual
reproduction. The final consumer was fully regenerated, with no dependency-source
edits. Four final 60 fps recordings (two new states, backward and cached forward)
show correctly placed progressive pink geometry and retain the old object while
the new poses load. All 960 captured frames contain visible cube geometry; none
contains the tiny pink fallback or blank transition seen in the baseline.
Build/test logs, screenshots and frame measurements are in /tmp/cursor-readiness/.
Existing unsupported startup normalization notices and the 24 baseline failures
remain outside this change.


## D090 Prepare contained Things in the cursor before publishing (2026-10-17)

**Decision and reason.** After D089 the cube stayed correctly positioned, but
preparing child poses through successive display demands still froze the retained
mesh briefly. The user requested trying built-in Thing preparation in the cursor.
When a state has represented `thing` or `parts` fields and no explicit caller
requirements, TCursor now prepares the finite containment tree before selecting
that state. `thing` means its location and orientation coordinates. An explicit
`parts` collection supplies children; structural collections preserve member
occurrence order, including repeated types. A Thing leaf's other fields and an
assembly's reference/metadata fields remain optional. This follows containment,
not all references reachable from a model, and adds no Rubix-specific type names.
Explicit `requireField` callers retain their selected requirements; ordinary
nonspatial states retain shallow cursor behavior.

**Progress and publication.** Preparation uses the existing staged field path,
solver, original contexts and atomic list-backed publication. The previous cursor
occurrence remains selected while every contained Thing is acquired, so Slipstream
continues drawing and animating it. On completion, the renderer reads the prepared
parts and poses directly; colors still arrive progressively. Slipstream no longer
registers six root-only paths or discovers the cublet poses over successive redraws.
The renderer also starts at most sixteen optional display demands per pass, so
color refinement cannot drain the whole pending collection inside one draw.

Readiness metadata lives on the existing stored cursor value and identifies its
prepared headers. A valid cache hit reuses those facts without re-solving derived
parts or allocating another value tree. Replacing the value or publishing into any of
its descendants invalidates that readiness metadata. This is not a second cache
of computed values.

WorldManager can yield an ordinary runnable request after a queue-step budget;
the same frames and ready queue resume later. Default requests still drain
synchronously. Cursor preparation defaults to 4096 queue steps per refresh; zero
permits synchronous draining. Budget exhaustion is `worldReady`, creates no input
subscription and does not publish an incomplete field. Parser arrivals keep their
request's budget; real input waits keep their existing subscription. This bounds
queue work per preparation call, not the elapsed duration of an individual solver
step. No worker thread, reset/restart path or second solver is introduced.

**Boundaries and alternatives.** Unknown poses or containment stop partial without
presenting zero coordinates. Open/embedded containment remains unsupported;
repeated source headers along a containment ancestry reject cycles. Shared sibling
instances remain distinct. Eagerly normalizing colors, metadata and the complete
model would add unnecessary work. Keeping child acquisition in rendering retains
the extra discovery/redraw cycles. An unbounded synchronous preparation batch could
freeze the GUI. None of those alternatives is used.

**Validation.** Seven new ordinary CodeDog checks cover recursive/repeated Thing
occurrences, parser waits, unknown poses, read-only navigation, cooperative
continuation, containment boundaries and scaling. They also check cache reuse,
readiness invalidation after descendant publication, and optional fields staying
unprepared. All seven and the eleven D089 checks pass. The full regenerated suite
reports 398 passes and 24 failures out of 422; the failure names and diagnostics
exactly match D089. Default language fixtures retain 16 failures out of 332, with
no fixture or expectation changes.

Widths 8, 32 and 128 take respectively 641, 2561 and 10241 queue steps;
relationships are 280, 1120 and 4480, and preparation header allocations are
82, 322 and 1282. These measurements cover finite fixed-depth containment, not
arbitrary inference. Revisiting a valid prepared state starts no field requests.
Yielding introduces no parser subscriptions or accumulating request handles.

`codeDog BuildProteusGraph.dog`, `codeDog Proteus.Lib.dog` and
`codeDog Slipstream.dog` regenerate and build successfully. The consumer resolves
this checkout's shared library, and `ldd -r` reports no missing dependencies or
undefined symbols. Four private Xvfb recordings at 60 fps exercise two new states,
backward navigation and cached forward navigation. The longest unchanged cube
image drops from 25-26 frames (0.417-0.433 seconds) under D089 to 5-6 frames
(0.083-0.100 seconds). This measures visible animation pauses in these captures,
not a general latency bound. All 960 final frames contain visible cube geometry;
none contains the tiny pink fallback or a blank transition. Colors fill more
gradually while the correctly placed pink cube keeps rotating. Existing unsupported
startup notices remain. Build/test logs, screenshots and frame measurements are in
`/tmp/cursor-things/`; comparison captures are in `/tmp/cursor-readiness/`.


## D091 Restore display-driven child materialization (2026-10-17)

**User decision.** The user found D090 substantially slower overall and requested
returning to the preceding method, accepting its animation stutter. Revert the
paired engine change `1f86d87` and Slipstream change `523b82f`. D089 remains active:
explicit root pose requirements and the last rendered geometry preserve placement
while renderer demands acquire child fields.

**Restored behavior.** Remove automatic recursive Thing preparation, its readiness
metadata and cooperative solver budgets. Ordinary requests drain synchronously.
Slipstream again registers the six root pose fields for 3D timelines and processes
all pending scene demands in each pass. Keep the canonical engine linkage,
stored cursor occurrences, CodeDog portability fixes and existing SceneModel.

**Evidence boundary.** D090's recorded reduction in frozen animation frames did
not establish faster state presentation or color completion. The user's observed
latency takes precedence over that narrower metric. Future performance work must
measure time from navigation to a usable complete view as well as animation pauses.
The D090 record above is historical; its implementation and seven feature-specific
checks are reverted. The eleven D089 cursor-readiness checks remain active.

**Rollback validation.** The shared engine, TestProteus and Slipstream regenerate
and build successfully. The full suite reports 391 passes and the same 24 failures
out of 415 tests, with identical failure names and diagnostics to D089. The eleven
cursor-readiness checks remain covered. Slipstream resolves the canonical shared
library without missing symbols. Private Xvfb next/previous navigation captures
480 frames with visible cube geometry throughout and no tiny pink fallback;
the retained animation stutter and brief progressive pink coloring remain. The
application exits with status zero after normal window closure. Evidence is in
`/tmp/slipstream-d090-rollback/` and `/tmp/proteus-d090-rollback-*.log`.

## D092 Optional definition roles; binding and application syntax open (2026-10-18)

**Accepted direction.** Word definitions may expose optional role names as an
interface to participants already described by their meaning. A role header is
not required on every definition. The user chose named roles over requiring a
narrow model type for each parameter. The meaning still supplies its actual
constraints; moving a restriction from a header into the body does not remove it.
No parameter syntax or engine behavior is implemented by this decision record.

**User proposals, not settled syntax.** A body could refer to roles with `%item`,
`%actor`, and similar references. Verbs might conventionally expose `actor`,
`item`, and `object`; whether this is a fixed inventory remains open. Explicit
application could use positional `gave(Bruce, the box, Arthur)` or named
`gave(actor::Bruce, item::the box, object::Arthur)` bindings. A natural-language
form such as `Bruce gave Arthur the box` could acquire its bindings by examining
alternative interpretations. These examples are schematic: phrase boundaries,
entity resolution, and meaning selection need their own contracts.

**Binding questions.** Specify which application owns each role reference,
how nested definitions and forwarding preserve that scope, and how a binding
refers to the model participant without mutating the shared declaration.
Distinguish an omitted header, an omitted argument, an unknown participant, and
a participant that does not exist. State-change roles must retain the distinction
between the participant and its earlier/later occurrences. Positional application
needs a declared order; natural-language word order need not match that order.

**Grammar evidence and alternatives.** `infonIO.dog` currently recognizes a fixed
set of percent references, including `%self` and `%args`; it rejects arbitrary
role tags. Parentheses introduce `emConcat` expressions, and commas are currently
restricted to brace lists, where they select unordered correspondence. A bare
name has no parenthesized call suffix. A role call therefore needs an explicit
grammar rule, with a decision between a new postfix-parentheses production and
a distinct application marker. Named binding punctuation must also be checked
against existing colon qualification and boundary operators. Grammar must not
silently change according to whichever definitions are currently loaded.

**Proposed composition.** Named, positional, and interpreted applications should
produce the same occurrence-specific role relationships and use ordinary meaning
application. Natural-language constructions can propose correlated bindings;
model constraints can reject proved contradictions without treating missing
evidence as a mismatch. Remaining interpretations must stay separate. The search
strategy, ambiguity representation, role inventory, argument rules, and concrete
syntax remain open; this does not accept a planner or add a separate evaluator.

**Follow-up proposals.** The user suggested requiring the opening parenthesis to
immediately follow the word, distinguishing `gave(...)` from `gave (...)` without
consulting declarations. Whitespace/comment treatment and compatibility with
existing adjacent word/expression forms still need specification and checking.
The user also proposed `turn(%ctx.rubix-cube.red-face, clockwise)` (using the
existing `%ctx` spelling). This motivates definition-specific parameter names,
such as `item, direction`, beyond participant conventions such as `actor, item,
object`. Direction is itself a supplied description; it need not be an actor or
another physical participant. A possible header is `#turn: item, direction = ...`,
with body references `%item` and `%direction`. These remain syntax proposals.

**Cube example obligations.** The argument's context path must retain the caller's
context and the selected face's occurrence/containing-cube relationship when used
inside the body. Clockwise needs a viewing convention, and direction alone does
not specify an angular amount. D069's fixed cube verbs use the view from outside
the named center color; a parameterized model must state its own corresponding
convention and turn extent. Supplying a face does not limit the changed facts to
that face; the model describes the affected layer and related cube positions.
No general overload selection or parameterized cube implementation is accepted
by this example.

**Current scope: explicit application first.** The user considered receiver syntax
such as `%ctx.rubix-cube.red-face.turn(clockwise)`, then deferred it because of
the additional result/receiver questions. Continue with `turn(...)`. A definition
may also evaluate to an independent value, as in the proposed `sqrt(9)` example;
application must not universally identify its result with an argument or presume
that the result becomes the next receiver. This does not claim an implemented
`sqrt` definition or settle the result of `turn`.

**Exploratory composition example.** The user supplied the schematic sequence
`%ctx.file.paragraphs[1]~; paragraphs[3]~; 'primary font'=Ariel; paragraphs[2].sentences[2]~`.
Use it to examine how calls compose with selection, reads, assertions and retained
path bases. Keep the exploratory base, selected source occurrence, definition
bindings, and resulting value distinct. The later relative paths appear intended
to remain relative to the file; that interpretation is not yet a specified scope
rule. Questions remain about how that base is established, whether argument
expressions use it, how a call result is selected or queried, and how a described
state change is applied. A call returning a scalar is not by itself authorization
to change the next path's base or update an argument. Current parser syntax uses
`@[...]` for indices and `>>` for replies; the example is not a runnable fixture.
`%ctx` parses but WorldManager's cursor path still requires an occurrence provider
for it. No exploratory-interface implementation is accepted by this record.

**Application on a temporal identity RHS.** The user proposed
`%ctx.rubixCube.next = turn(direction::clockwise)`, possibly supplying
`item::%self`, then observed that the assignment-like use of identity in a T-list
could make `.next` unnecessary. Continue examining
`%ctx.rubixCube = turn(...)` as a description of the destination state selected
by the enclosing temporal step. This is not a general rule that `=` outside that
context advances time, nor an assertion that the preceding and resulting values
are equal. D067 already separates given new-state work from retention of
unaffected previous values.

The remaining binding choice is whether `item` denotes the participant whose
temporal states the body relates, or a particular input-state description. The
prior input and resulting occurrence must remain distinct. `%self` currently
refers to a containing definition occurrence; selecting an arbitrary LHS does
not by itself rebind it. Explicit `item::%self` therefore requires an established
caller scope, and omitting `item` requires a specified default or contextual
binding relationship. Neither convenience is implemented or accepted as an
automatic rule for all applications. A cube face turn also needs its face/layer
identified; naming the cube and a direction alone does not select the red face.

**User clarification: selected face and an unnamed direction.** Applying the
example to `rubixCube` means turning the whole cube. For a face turn the user
instead intends `rubix-cube.red-face = turn(clockwise)`, with the more realistic
LHS `rubix-cube.faces~red`. The intended participant comes from the selected face,
and `clockwise` supplies the direction role. This does not establish a universal
rule binding every definition's first argument to its result destination.

The user expects the model to recognize that `clockwise` fits `direction`.
Distinguish two possible mechanisms: context first supplies `item`, leaving
`direction` as the sole remaining role; or an unnamed argument is matched to
candidate roles through their model relationships. The latter extends the earlier
purely positional-call proposal. Named `direction::clockwise` remains explicit.
Role compatibility must be justified by the meaning and context, not a special
case for the token `clockwise` or an inferred global parameter type. Unknown
compatibility is not rejection, and multiple viable assignments remain correlated
alternatives rather than being selected merely by evaluation order. The general
rules for mixing positional, named, contextual and inferred bindings remain open.
The face selector retains its existing correspondence/occurrence semantics;
parameter binding does not authorize replacing it with a separate name matcher.

**Validation boundary.** Documentation only, based on the current parser source
and the accepted definition/context contract. No parser, engine, fixture, or
test expectation is changed, and no runtime support is claimed.

## D093 Unambiguous applications and temporal coverage cases (2026-10-18)

**User decision.** Start with only unambiguous application syntax. Defer role
inference discussed in D092. Work out how ordinary and parameterized words
describe objects and their changes through T-lists and other notation, covering
whole systems and individual parts at instants and over intervals. The starting
example is `cube-face:{T| state1 state2 turn(item::%prev, direction::clockwise) &move-sequence ...}`.
During the discussion the user clarified that `&` before a verb describes a
sequence of state changes. The subsequent walking example below clarifies that
this uses ordinary list embedding, not a separate verb-expansion operation.

**User clarification: sequence-valued definitions.** A verb that implies many
steps can itself describe a T-list: `#walk: destination = *_+{T takeStep | ...}`.
Each member describes the resulting state of taking a step. Applying
`&walk(destination::door)` fills a span in the containing T-list with those
members, using the existing meaning of `&{...}`. The meaning of `walk(...)`
remains that list; omitting `&` does not select its endpoint. The definition
determines what the list contains. Embedding does not invent steps, drop or add
an initial state, establish a duration, or decide when the destination is reached.

**Correction and reason.** The first assistant draft introduced a paired
ordinary-result/`&`-sequence interpretation using `turn`, with a proposed law
equating the ordinary result to the sequence's endpoint. That interpretation was
not established by the user and is withdrawn. Ordinary application plus existing
embedding is sufficient: the definition determines whether its value describes
one state or a sequence. E09 now uses walking to test per-step listSpec context,
entry and exit relationships, destination binding, and unknown span extent. The
actual step, support and completion relationships still need specifying; the
schematic header alone does not supply them.

**Discussion basis.** [Word application and temporal description coverage](word-application-and-time-cases.md)
uses explicit named roles for worked applications and records nineteen example families,
cross-cutting dimensions and equivalence checks. Its new grammar and semantic
rules are proposals, not blanket acceptance or implementation claims. Fully
supplied positional calls, deterministic defaults and missing-role policy are
separate questions; none of its examples depends on them. The earlier D092
receiver and role-inference alternatives remain historical proposals.
The later E09 refinement preserves D094's suggestive user sketch separately.

**Reasons and boundaries.** A finite list cannot enumerate arbitrary compositions.
Cross whole/part scope with instant/interval/history scope, then vary description
source, constraints, context, occurrence identity and information completeness.
Use explicit source/destination references as the comparison form for relative
ones. Preserve the agreed relative assignment, boundary, duration/count and D067
retention distinctions. In particular, check that an explicit predecessor
reference is not shifted twice on an identity RHS, and that a state result does
not silently establish an interval trajectory or a physical effect.

**Validation.** Documentation only. Checked the draft against current design
notes, TCursor's accepted contract and existing temporal fixtures; checked the
documentation diff. No source, test body, expectation or runtime behavior changed.

## D094 Walk cycles combine stepping and reorientation (2026-10-18)

**User refinement, suggestive syntax.** The walk's repeated model can be
`*_+{T {T {step(left-foot) reorient(direction)} {step(right-foot) reorient(direction)} }| ... location=destination}`.
`step` changes the stepper's location. Walking consists of successive successful
steps with reorientation until arrival. This is an incremental model, not a
complete physical account or acceptance of the sketch as exact grammar.

**Interpretation for discussion.** The model combines ordered left/right phases,
step and reorientation requirements within a phase, repetition of the cycle,
and a final destination constraint. Each phase concerns the same stepper, with
distinct temporal occurrences. Preserve nested cycle structure when embedding
the walk; `&` embeds one list level and does not erase all nested temporal lists.
The body and contextual relationships must connect the final location assertion
to the stepper at completion. Merely asserting the destination cannot repair an
incompatible required step. The updated E09 preserves the user's sketch and
shows how its calls could use explicitly declared named roles.

**User confirmation.** The walk example answers the basic simultaneous-process
versus sequence question: stepping and reorientation combine within a phase;
the T-list orders the phases. Keep that composition distinction settled while
working out participant binding, temporal support and state references. The
coverage document now separates these answered questions from its remaining
language decisions and the details supplied by individual word models.

**Open choices and alternatives.** Exact shared-target references,
foot and stepper references, direction's relationship to each phase, and terminal
location projection remain open. A repeated complete pair ends after a right
step; a final partial cycle or alternation at individual-step level can allow
arrival after a left step. An endpoint constraint alone does not specify stopping
at the first arrival. These are coverage questions revealed by the example,
not newly accepted rules for truncation, first-match termination or route planning.

**Validation.** Documentation only. Compared the interpretation with the accepted
occurrence/listSpec and nested T-boundary contracts and checked the documentation
diff. No parser, engine, fixture or test expectation changed; no runtime support
for this model is claimed.

## D095 Context references remain provisional pending temporal models (2026-10-19)

**User clarification.** `%` and `%self` currently mean the same thing. Their
rough interpretation is to ascend the parent chain until reaching an item from
a definition or listSpec. Their final useful and complete semantics should be
revisited after good temporal systems have been modeled. Self may need to account
for levels of being, such as a Rubix cube, its material, or its lattice.

`%ctx` has session scope and holds recently accessed noun-like model references;
later it can hold other things. `%prev` and `%next` work within `%self` as an
ordered S-list and have no meaning when self is unordered. `%tprev` works in
self's T-list. Preserve these distinctions rather than treating any nearby
ordered or temporal ancestor as sufficient. This records the user's intended
semantics; historical provider implementations are not proof of a final contract.

**Assistant proposal, not yet accepted.** Give each expression a subject binding
through its enclosing definition/listSpec application context. `%self` denotes
that subject occurrence at the application's model level and temporal context;
`%` remains an alias. Parent traversal discovers the binding, rather than allowing
physical layout or evaluation order to redefine it. Retain the expression's
application provenance across embedding, projection and delayed evaluation.

Keep subject identity separate from the structural and temporal positions needed
for neighbour lookup. Cube-level rules keep their cube subject when reading
material properties; rules applied within a material/lattice model use the
subject/view established there. Session context and named role bindings remain
separate. This fits the existing occurrence/context preservation principles while
leaving the practical scope boundaries open for examples.

**Unsettled choice and reason.** A listSpec may constrain a member while retaining
an enclosing model subject, or introduce a subject scope at that member. The
current clarification does not resolve every such case. Determine which model
applications establish a new self binding using ordered-list, unordered-state,
nested walk and cube/material examples. Do not silently identify subject, current
member, participant argument and temporal predecessor, or finalize new syntax.

**Validation.** Documentation only. Compared the clarification and proposal with
the current occurrence, definition-context and temporal notes; the parser fixture
also records `%self` printing as `%`. Checked the documentation diff. No runtime
tests were run and no engine behavior or existing fixture expectation changed.

## D096 Explore `%` as the member being described (2026-10-19)

**User proposal, provisional.** `%` could denote a lower-level self: the member
being defined, lying between `%prev` and `%next`. This would distinguish `%`
from `%self`; D095's alias description records the current behavior rather than
settling the eventual design.

**Interpretation for discussion.** Keep `%self` as the enclosing model subject
and bind `%` to the member described by the current application. A listSpec can
then use a different `%` for each member with the same enclosing `%self`.
Structural neighbours are relative to that member within the ordered scope.
The local member can still exist in an unordered scope, where `%prev` and `%next`
have no meaning. `%ctx` remains session-scoped, and the temporal anchor of
`%tprev` remains distinct from this structural triple.

**Reasons and open boundaries.** Separating the described member from its
enclosing model addresses the two competing roles identified in D095. Bindings
must survive ordinary expression traversal, projection and delayed evaluation;
`%.thing.location` must retain its original `%` binding while advancing the path
target (the path is corrected under D097). Determine
which nested definition/listSpec applications establish a new local member or
enclosing self, using walk cycles/phases and cube/material models. A local member
is not automatically a prior-state snapshot or a different physical model level.

**Validation.** Documentation only; checked the diff. No parser, engine, tests or
expectations changed, and the proposed distinction is not claimed implemented.

## D097 Distinguish modeled location from list position and external relationships (2026-10-19)

**User clarification.** `x.y` finds a member fitting description `y`. An external
relationship uses `x^y`, such as `x^size` potentially referring to an item's size.
Location and orientation are fields of `thing`; location is reached through
`x.thing.location`, or `x~location` using deeper search. These modeled spatial
properties are distinct from an item's position in a list.

**Correction.** The assistant's `%.location` example intended the modeled spatial
location, not list-position metadata, but omitted the `thing` selection. Replace
it with `%.thing.location` or `%~location`. The path may advance through selected
members without rebinding its original `%` reference. `%` versus `%self` selects
the starting subject; it does not alter the meanings of `.`, `^` or `~`. No
new spelling or default relationship for a list position is inferred.

**Validation.** Documentation only; checked the diff. No parser, engine or fixture
changes, and no implementation claim about these operators follows from this note.

## D098 Definition confinement and proposed scope inheritance for embedded lists (2026-10-19)

**User requirement.** Scope rules must prevent a definition from escaping and
modifying things outside itself. Record this independently of the existing rule
that shared declarations remain read-only during application.

**User proposal, provisional.** An embedded list may share the scope of the parent
it is embedded in. In particular, the listSpec in `&{ LS | ... }` should be able
to refer to that parent. The user explicitly wants the most useful practical
rule established through examples, rather than treating this guess as final.

**Interpretation for discussion.** Separate visible context, the occurrences
described by a listSpec, and the scope a definition may modify. A fragment can
inherit its parent's `%self` while `%` denotes the current embedded member.
Its own LS still applies to its embedded members; parent visibility does not
extend LS to the parent's other members. Applicable ancestor requirements retain
their ordinary projection into the fragment.

References through parameters, aliases, `%ctx`, member selection or external
relationships must not automatically extend the definition's effect boundary.
The same issue occurs in constraint propagation: a walk cannot satisfy arrival
by modifying an outside destination, nor rewrite its prior input state. The exact
boundary and treatment of derived external facts still need specifying. Parent
visibility is not a blanket grant to modify everything reachable from the parent.

**Open cases and alternatives.** Compare literal and named embedded lists with
explicit context/destination correspondence. Determine the inherited scope for
`&word(...)` without making embedding a way around a definition boundary. Check
structural/temporal neighbour behavior at embedded edges separately from LS
coverage. Keep both the user's scope guess and these mechanisms provisional;
the no-escape requirement is the settled constraint they must satisfy.

**Validation.** Documentation only; checked against the occurrence and definition
contract and checked the diff. No engine changes or runtime enforcement claims.

## D099 Consolidated participant scope, time-slice and session context (2026-10-19)

**Accepted checkpoint.** The user clarified ordinary nested scope, approved
caller-side argument resolution, specified common time-slice semantics and
reserved parameter names, then accepted the initial `%ctx` proposal and requested
one consolidated documentation commit. This entry resolves the corresponding
open alternatives in D095–D098. The `%`-as-member versus `%self`-as-model-scope
distinction remains a working proposal to revisit after substantial temporal
models, rather than a claim that the current aliases have been changed in code.

**Ordinary nested scope.** In `{ A {b c} E }`, call the nested list B. The outer
list sees A, B and E; an outer listSpec's type requirement applies to B at that
level. Within B, b has no local predecessor. The outer listSpec can relate `B.b`
to `A.b`, but that relationship cannot be asserted from inside B through implicit
parent lookup. A must instead be an explicit argument or supplied global
reference. Definitions have class/function-style scope and cannot depend on which
data structures will contain them.

**Embedding.** In `{ A &{ B C D } E }`, B's `%prev` is A, D's `%next` is E, and E's
`%prev` is D. Neighbours follow the enclosing logical sequence across embedded
boundaries. The wrapper is not an additional neighbour-visible item. A named
`&word(...)` gets its primary explicit outside connections through arguments and
retains the surrounding list context supplied by embedding. Embedded listSpecs
can refer to the parent context without applying their own constraints to the
parent's other members. Ordinary nested lists retain their separate scope.

**Arguments, parameters and explicit context.** Resolve argument expressions in
the caller's scope, then use the definition body's own context. Selecting an
LHS does not silently rebind `%` inside a supplied argument to that selected
destination. Parameter names cannot be reserved words. Parameters belong to
their own definition and do not capture same-named parameters by searching lists
above it; forward outer arguments explicitly. Outside connections may be passed
or use supplied percent-prefixed global/context references. Those references
retain their own meanings; the prefix is not arbitrary data-structure-parent
access and does not place every parameter in one global namespace.

**Time and level.** Unless another time-slot or T-span is explicitly referenced,
references including `%`, `%self`, `%prev`, `%next`, participant arguments and
selected model references describe states at the current time-slice. Everything
in an S-list shares that slice. In a T-list, L-values refer to the next state,
consistent with `LHS[n+1] = RHS[n]`. An explicit temporal reference such as
`%tprev` selects its stated occurrence without a second implicit shift. Stable
caller binding preserves a referent and explicit temporal qualification; it does
not automatically freeze the referent's state at entry. To obtain intermediate
or parallel states at a different level, convert the S-list into a T-span at the
desired level. `%self` follows these same rules. Conversion notation and detailed
correspondence remain open.

**Initial `%ctx` contract.** Use a session-scoped, recency-ordered collection of
model references established through explicit agent interactions:

- Ordinary assertion lists can use it; T-lists are not required. Source order
  establishes contextual bindings without advancing modeled time.
- References explicitly addressed or supplied in assertions and queries become
  available, including referents on both sides. Definition-internal searches
  do not silently populate the session context.
- Selection uses ordinary model matching. `%ctx.planet` selects the most recently
  established reference fitting `planet`; no type is inferred from the spelling
  of `favoritePlanet` and no separate name matcher is introduced.
- Each assertion resolves references against the context available before it,
  then contributes its resolved referents for subsequent assertions. A resolved
  reference is not redirected when context changes, and is not a frozen state
  copy merely because its binding is stable.
- Context lasts for the session, not just one list. An unordered collection
  cannot obtain recency from evaluator scheduling; use an established context
  or explicit bindings.

The user's interaction example is:

```text
{
    %U.bike.color=red
    %U.favoritePlanet=Mars
    %ctx.planet.color = %ctx.bike.color
}
```

The first assertion establishes a red bike and makes that bike available. The
second establishes the user's favorite planet and makes the Mars referent
available. The third relates that planet's color to that bike's color, hence red
for the planet when the models support the selections. All facts concern one
time-slice. After contextual binding, the list's information is a conjunction of
assertions, not a temporal sequence of physical changes. Later session activity
must not change which bike or planet the third assertion describes.

**Reasons and remaining boundaries.** Keeping caller binding, current time-slice
and interaction recency separate avoids accidental entry-time snapshots, implicit
temporal succession in an S-list and evaluation-order-dependent reference lookup.
Embedded neighbour access no longer needs a special first-member workaround.
The no-escape requirement remains, but visibility of explicit external references
does not yet settle whether they may be modification targets inside definitions,
including reverse constraint propagation. An agent interaction's assertion scope
does not automatically establish the same permissions for a word definition.
Missing-argument/default policy, concrete temporal conversion, richer `%ctx`
organization/reset/failure behavior and final `%`/`%self` ergonomics remain open.

**Documentation and validation.** Consolidated the current account in
[word-application-and-time-cases.md](word-application-and-time-cases.md), aligned
the accepted contract and time/word plan, and removed resolved questions from the
active open-issue list. Checked documentation whitespace, structure and local
links. No parser, engine, fixture or expectation changes; no runtime tests run
or new implementation coverage claimed.

## D100 Template application, model-defined completion and temporal views (2026-10-19)

**Accepted clarification and documentation checkpoint.** The user clarified
template application, missing parameters and sequence completion, chose `^T`
and `^S`, confirmed `tItem@[1]^S`, and requested an organized update of the word
application and time cases. This resolves the corresponding open questions in
D099. The first development cases remain discrete and deliberately simple.

**Definitions contribute constraints.** Noun-like models may describe members,
allowed values and evolution; verb-like models contribute states or constraints
in a T-context. Adjective-like and adverb-like uses constrain existing situations,
and function words may select spans. These uses share template expansion and
may be combined in one model. For example, World defines red as a constrained
color, so `object.color=red` applies that description at the selected occurrence.
No separate `isRed(object)` mutation mechanism is needed.

The no-escape requirement concerns reference scope and the occurrences to which
constraints apply. Parameters, supplied global references and inherited embedded
context provide the established connections. Ordinary constraint propagation
through explicit relationships may determine unknown facts. It preserves
qualifications, known prior states and shared declarations; it does not provide
arbitrary data-parent access or force-replace conflicting facts. This clarifies
the earlier external-modification question through ordinary template semantics.
Physical execution remains a separate contract.

**Missing parameters.** Normalize as far as available information permits.
Independent facts can resolve while dependent facts remain partial, and other
constraints may determine an omitted value. Authors should write models that
work with missing parts. Omission alone does not reject a call. First-parameter
autofill is a later convenience; no general defaults or role inference are
required for the initial examples.

**Completion is model-defined.** A constraint applying only at the final member
can identify that member; proved nonmatching continuation can end repetition.
The existing Earley-like correspondence approach supplies the mechanism. A
separate loop/termination operator is unnecessary, and missing information is
not proof of a nonmatch. For the simple completed walk, the final state satisfies
the destination constraint and all preceding walk states fail it. A destination
may later describe a region or other range of acceptable values without changing
this condition. Initial-goal and zero-new-step cases follow the chosen model.

Later incompatible activity can bound an earlier activity without a successful
goal state: walking at 6:00 and studying by 8:00, under models establishing their
incompatibility, prevents walking from continuing into studying. An intervening
`&{...}` leaves the intermediate history unspecified. It does not establish an
exact endpoint or arrival. Well-written domain models can constrain further
continuations; model debugging and recovery are separate work.

**Temporal views.** `x^T` is the short spelling for the suggested `x^asTSpan`:
select the T-span corresponding to the chosen object's state. Selecting a part
first provides its lower-level view; `%self^T` and `%^T` retain their respective
subjects under the working scope rules. The span's temporal parent evaluates to
that object's lifetime T-list. This semantic relationship is independent of
the physical storage hierarchy and does not authorize implicit parent traversal.

`tItem@[1]^S` selects the first temporal member, then gives its S-item view while
preserving subject and support. The user explicitly confirmed `@[1]`: item
indices are one-based. `^S` abbreviates the suggested `^asSList`. T-list selection
uses the same mechanisms as S-list selection, including the proposed
`@[start, end-desc]` sugar and intersection-based selection by position,
description, pattern and duration. The longer span-selector grammar and direct
`^S` on an unselected multi-state span still need examples. Storage may choose
an economical level while preserving subjects, supports, cuts and occurrence
distinctions. The view design remains amenable to pragmatic refinement.

**Interval composition and scope.** The user's walking sketch has an embedded
prefix with a not-at-store listSpec followed by an at-store member. The prefix
requirement excludes the final member. Additional descriptions using different
partitions combine through qualified correspondence under `=` and `==`; they
need not all be step-based or share change boundaries. No ordinal zipping or
replacement of operator qualifications is implied. The reorganized coverage
file includes a provisional binary-part example of asynchronous and implied
changes; the user will supply a fuller example.

**Reasons, alternatives and limits.** Template constraints compose existing
normalization relationships across word uses. Partial normalization avoids an
unnecessary all-arguments-required rule. Model-defined completion avoids a
special walking controller. `^T` / `^S` retain the external-relationship operator
and shorten the verbose view names. Keep realistic walking, complex locations,
continuous trajectories, final self ergonomics and richer session context as
later work. Grammar proposals and examples do not establish engine coverage.

**Documentation and validation.** Reorganized
[word-application-and-time-cases.md](word-application-and-time-cases.md), preserved
E01–E19 identifiers, separated the next discrete cases from deferred models, and
aligned the brief design-contract and time-plan summaries. Checked the diff,
Markdown structure and local links. No runtime, parser, fixture or expectation
changes; no runtime tests or new implementation claims.

## D101 Parameter declarations and temporal-view parser syntax (2026-10-21)

**Request and scope.** The user chose call-shaped parameter declarations such
as `#give(actor, item, object) = ...` and requested parser support for `^T` and
`^S`. This checkpoint implements their syntax and preserves the information
needed for later template binding and temporal conversion. It does not implement
call-site arguments, conversion semantics or the cursor integration redesign.

**Declaration grammar.** An optional parenthesized list follows the defined
word and precedes existing usage tags: `#give(actor, item) <en verb> = ...`.
Names are comma-separated, case-sensitive identifiers using the existing
`%name` identifier grammar. Whitespace and comments are accepted in the header.
Omitted signatures remain valid; explicit `()` is accepted and retained by the
printer. Preserve names in declaration order, without adding parameter types,
defaults or inference. Reject duplicate names, trailing commas and reserved
context/syntax names. The former suggestive colon header is superseded.

The reserved names are `self`, `W`, `U`, `ctx`, `args`, `vars`, `prev`, `next`,
`tprev`, `tnext`, `INSERT`, `PROTEUS`, `NULL`, `T` and `S`. Local `%actor` and
`%item` references carry their parameter names separately from reserved context
references. Ordinary nested lists retain the current definition's scope. Every
nested definition introduces its own scope, even without a signature, and cannot
capture the enclosing definition's parameters. Undeclared references are syntax
errors. These rules implement the agreed function/class scope boundary while
leaving runtime argument binding for later work.

**Temporal postfix operations.** Exact uppercase `^T` and `^S` have dedicated
path modes. They consume just their view token, so later selection, paths and
identity constraints apply to the result: `cube^T@[1]^S.location` and
`cube^T = {T ...}`. The printer preserves the chain. Other names, including
`^size`, `^Timeline`, `^State`, `^t` and `^s`, remain ordinary external-property
paths. Existing `.asTList` parsing is preserved. Retaining dedicated operations
avoids treating the new views as arbitrary user properties or attaching their
following work to a descriptor named `T` or `S`.

**Implementation boundary.** The parser/model retain signatures and local
references through printing and copying. Demanding a local parameter reference
without an implemented binding provider reports unsupported, as does demanding
a temporal view conversion. This is an implementation boundary, not a new
semantic rule requiring every parameter: D100's partial-normalization contract
remains the intended behavior. No fallback engine supplies either operation.

**Cursor direction.** The user clarified that cursors should "surf" lists being
produced by the main normalizer. The normalizer owns member production and
normalization order; a cursor must not duplicate that work, and need not stop
normalization at its own position. The supplied-work cursor path is not the
final integration design. Discuss that interaction before implementing it.
No cursor production, scheduling or readiness behavior changes in this commit.

**Validation.** Regenerated the maintained CodeDog test target with
`codeDog Proteus.Lib.dog`. Added six ordinary CodeDog checks for metadata, local
scope, invalid/reserved names, streamed parser input, postfix structure and
explicit unsupported runtime results, plus 24 parse/print language fixtures.
All 30 additions pass. With `-T 3`, the full suite reports 24 failures in 445
tests and `defaultTests.tst:` reports 16 in 356; both have exactly the same
failure names as the pre-change baselines (24/415 and 16/332). Existing fixture
expectations are unchanged. Separately regenerated and built the shared library
with `codeDog BuildProteusGraph.dog`. Consumer and visible-rendering validation
remain outside this parser checkpoint.

## D102 Explicit parameterized word applications (2026-10-21)

**Request.** Implement parameterized words after D101's declaration/parser
checkpoint. Preserve template expansion, partial information, caller argument
scope and definition-local references. Cursor integration and temporal view
conversion are separate work.

**Calls.** An attached `(` introduces arguments: `word(item::value)` or
`word(value)`. Named arguments may be reordered; positional arguments use the
declaration's order. Both are unambiguous, without inferring roles from types.
Reject mixed forms, duplicate labels, trailing commas, unknown labels and excess
positional arguments. Whitespace/comments are permitted inside calls. Separated
`word (...)` retains its existing interpretation. `word()` and a bare use leave
all parameters unknown; a positional prefix leaves the remaining slots unknown.
Call metadata is separate from the older function-like list operators.

**Application scope.** The shared declaration is borrowed through the ordinary
meaning relationship. Each application supplies a name-to-argument scope with
private expression headers and unknown slots for omissions. Resolve demanded
arguments in their caller context and `%parameter` references in lexical scope.
Retain that lexical scope separately when listSpec correspondence projects a
template to another member position. Include the binding scope in contextual
reuse checks. This avoids shared-definition substitution and prevents one
application from using another's argument values. Nested calls forward outer
parameters explicitly; nested declarations still cannot capture them.

Unused arguments are not evaluated. A path through a parameter first acquires
its reference, so selecting a field does not evaluate unrelated fields. A literal
argument's members have their own structural list context while retaining caller
parameter scope; the argument is not inserted as a member of the caller's list.
Bindings and pending direct reads belong to the request's lifecycle, including
parser waits and cleanup.

**Constraints and publication.** Parameter constraints use ordinary frame
composition and staged occurrence writes. Known conflicts reject the request
without publication. A missing scalar slot can be determined by a model
constraint, and earlier direct reads of that slot receive the checked fact.
Returned parents must use the same staged facts as their referenced children.
The final argument-result pass refreshes only already produced frames and their
list completeness summaries; it neither produces members nor restarts an
expression. Its visits contribute to the existing sequence-visit counter.

Signature validation uses the existing name scan; argument slots allocate in
proportion to the declared signature. Expressions and structured payloads remain
borrowed until demanded. Normalizing body work uses the existing frame,
relationship and queue accounting. No general inference complexity claim or new
cursor-owned producer is introduced.

For 16/32/64 independent scalar applications, measured work is 49/97/193
frames, 32/64/128 relationship reads and 97/193/385 queue steps, with one
sequence-node visit per batch. Re-normalizing each completed application creates
zero frames and performs zero queue steps. These measurements cover independent
calls with known scalar arguments, not arbitrary inference or ambiguity.

**Boundaries.** This implements the tested finite scalar, structural-read,
embedded-list and temporal/listSpec applications. It does not add recursive
parameterized proofs, overload selection, role inference, temporal conversion or
retiming, or general joint inference through an already partial expression.
Inverse binding through correspondence also remains unsupported: matching
`same():{7 8}` against `#same(item)={%item %item}` must not treat the two uses
as independent wildcards. Unresolved argument facts retain a binding obligation
through grouping and partial publication; acquiring supplied values through
that route requires a binding proof. Known arguments and direct local model
constraints use the supported paths above.
Recursive applications report unsupported. Writes into literals borrowed from
another shared definition still require instance construction and report
unsupported rather than altering that definition. Broader retention and
continuation of partial contextual applications remain part of the unfinished
general definition/relationship semantics, not a new rebinding policy.

**Tests.** Added ordinary CodeDog checks for application isolation, invalid
bindings and partial/constraint behavior, expanded streamed parser coverage to
split calls and labels, and added a language fixture covering call syntax and
normalization. The D101 parser check now expects omitted parameters to normalize
partially instead of reporting the retired binding-provider boundary. Existing
language expectations are unchanged. Record-result and field-selection cases
also verify that selecting a member removes the original call's argument metadata.

**Validation.** `codeDog Proteus.Lib.dog` and the separate
`codeDog BuildProteusGraph.dog` both report `Marker: Build Successful`.
The 40 new language fixtures and three new compiled tests pass. The full
`./TestProteus -T 3` run reports **24/488 failures/tests**, compared with
**24/445** before this change; `./TestProteus -T 3 -t defaultTests.tst:` reports
**16/396**, compared with **16/356**. Both failure-name sets exactly match the
baseline. No old fixture expectation was changed. Consumer and visible-rendering
validation remain separate from this engine implementation.

## D103 Logical structural neighbours across embedded scopes (2026-10-21)

**Request and evidence.** Fix the audit's “Embedded structural neighbours violate
the newer scope rule” without a syntax-specific workaround, repeated prefix
scans or unbounded expansion. D099 supersedes D060's physical-sibling policy
for `%prev` and `%next`. The three audit cases reproduce before this change:
`{1 &{%prev 2} 3}@[2]` yields UNDEFINED instead of 1;
`{1 &{2 3} %prev}@[4]` yields the wrapper instead of 3;
`{1 &{2 %next} 4}@[3]` yields UNDEFINED instead of 4.

**Common occurrence traversal.** Extend the same `WorldWalk` used by indexing
and correspondence to walk in either direction and start after a known
occurrence. Structural neighbours use that walker. It borrows member links,
named layouts and occurrence ancestry; it neither flattens/copies the source
nor invokes an execution cursor. A lookup begins in its immediate ordered
scope. Only exhausting an embedded scope requests an outer continuation.
Ordinary nested lists remain individual members and close their internal
scope. No ancestor stack is built before a local sibling can be used.

Borrowing a definition's representation preserves its application owner,
occurrence, embedding, parent and supplied relationships. The shared definition
body remains read-only. The selected occurrence then enters ordinary
normalization, including the applicable scoped listSpecs. Neighbour visibility
does not extend a listSpec's coverage or establish new occurrence identities.
Literal, grouped and named embedded layouts use the same route. The execution
cursor retains its existing supplied-work behavior; its integration with
normalizer-owned production remains separate work.

**Unknown boundaries and lifecycle.** Reverse traversal encounters an open suffix
before the last stored member. It does not substitute that stored member for
an unknown logical endpoint. An explicit positive extent also needs a proved
endpoint: reuse an ordinary completed occurrence when available, otherwise
remain partial. A zero-width open span can be skipped when the existing width
predicate establishes it. Unordered and negative layouts do not establish an
ordered positive neighbour. Ordinary local unordered references retain their
unavailable-neighbour behavior.

Parser waits retain the exact walker and application context, with one input
subscription. Unrelated arrivals do no work. Cancellation releases the wait
and publishes nothing. Once a neighbour is found, release the walk's levels
and proof tables; retain only the selected occurrence needed by normalization.
There is no persistent flattened sequence or new producer/cache epoch.

**Empty-layout proof and bounds.** A direct adversarial test exposed exponential
traversal in the first implementation: a shared binary graph of empty layouts
took 64 layout visits at depth 4 and 1,024 at depth 8. A walk now reuses a proved
empty layout only after traversing its entire closed structure, or establishing
its zero extent. Anchored suffix scans, unresolved work, negative descriptions,
contextual path layouts and unproved open tails cannot establish that proof.
Child dependence propagates to the containing proof. Unused parameter bindings
alone do not make a literal empty structure contextual; reading a parameter or
another path to establish its layout does. The proof retains no argument value
or occurrence substitution.

These empty proofs are local to one walk. They bound shared empty DAG traversal
by the distinct structural layouts/edges inspected instead of the number of
syntactic expansions. The existing closed-record shape predicate also retains
its positive syntax proof for the current request, avoiding repeated member
scans when multiple lookups inspect the same qualified layout. Writes are
staged until publication, and this request-local table is released with progress.
Shape-member visits, neighbour scope visits, allocated walk levels and peak
walk depth are counted alongside existing frames, relationships and queue work.
No general linear bound is claimed for arbitrary inference or ambiguous layouts.

**Preserve cursor assertions.** A conflict check uncovered an existing independent
loss of work: `%prev=2` read the selected value but discarded its own constraint.
Cursor-local work now uses ordinary constraint frames, qualified relationship
composition and staged occurrence writes. Known conflicts reject atomically;
unknown caller facts can be learned without modifying a shared declaration.
The existing final refresh of produced occurrence facts now covers all staged
writes, rather than being gated on a parameterized application. It does not
produce members or replay normalization.

**Validation.** Final regeneration with `codeDog Proteus.Lib.dog` and the separate
`codeDog BuildProteusGraph.dog` both report `Marker: Build Successful`.
The 41 new language cases and four ordinary CodeDog checks pass. All 17 original
audit cases pass, compared with three failures before this change.
`./TestProteus -T 3` reports **24/533 failures/tests**, compared with **24/488**
at baseline. `./TestProteus -T 3 -t defaultTests.tst:` reports **16/437**, compared
with **16/396**. Both failure-name sets match the baseline exactly; no existing
fixture expectation changed. The remaining failures are the existing reference
registry/index-lowering, sparse alignment, external-property, cube/Rubix, user,
search, unit/day and world-loading cases.

Measured work for sizes/depths **16 / 32 / 64**:

| Workload | Frames | Relationships | Queue steps | Layout visits | Walk levels allocated | Peak walk levels |
| --- | --- | --- | --- | --- | --- | --- |
| Backward embedded recurrence | 66 / 130 / 258 | 65 / 129 / 257 | 163 / 323 / 643 | 78 / 158 / 318 | 47 / 95 / 191 | 2 / 2 / 2 |
| Forward embedded recurrence | 66 / 130 / 258 | 65 / 129 / 257 | 147 / 291 / 579 | 78 / 158 / 318 | 47 / 95 / 191 | 2 / 2 / 2 |
| One predecessor across nested embedded scopes | 20 / 36 / 68 | 19 / 35 / 67 | 41 / 73 / 137 | 19 / 35 / 67 | 18 / 34 / 66 | 1 / 1 / 1 |
| Shared binary empty graph, closed or proved zero-width open leaves | 2 / 2 / 2 | — | 3 / 3 / 3 | 68 / 132 / 260 | 34 / 66 / 130 | 18 / 34 / 66 |

A separate 64-member local recurrence inside 64 embedded ancestors uses exactly
64 scope visits and 64 walk levels, with one level live at a time. Waiting tests
verify one subscription, no work on unrelated arrivals, continuation without
rebuilding the scope walk, and cancellation without publication. A billion-wide
unknown span stays partial with bounded work rather than allocating its extent.

These checks establish the stated structural and lifecycle cases, not arbitrary
dynamic-layout, temporal-conversion or general inference support. Consumer and
visible-rendering validation remain separate from the engine builds.

## D104 Normalizer-owned occurrence demands and retention (2026-10-21)

**Recovery point.** Before implementation, atomically pushed `main` at
`6dbd49ad52200ad4a0680edc01300d121f70f200` and the annotated tag
`checkpoint/pre-cursor-demand-integration-2026-10-21`. The remote branch and
peeled tag were verified. This preserves the preceding implementation without
requiring a destructive reset of subsequent work.

**Ownership and demand.** WorldManager creates a `WorldDemand` from a POV or an
existing qualified `WorldPosition`, with the same caller-supplied locale, world
and identity context used for normalization. It owns selection, state acquisition,
required-field work, replay and checked publication. `TCursor` is a compatibility
adapter exposing this handle's position and value. Direct demands, cursors and
expanded printing use the same queue, parent relationship discovery, listSpec
application and correspondence. Moving these responsibilities does not introduce
a second matcher, substitute solver or mutable semantic cursor occurrence.

A demand has a source occurrence/context, a selection and required facts.
`inList()` anchors selection in a list; `seek()` uses one-based bracket-index
semantics, `select()` accepts an existing supported PartPath, and next/previous
use the shared logical-neighbour walker. Reference selection returns provenance
without evaluating the selected recipe. An established absence differs from an
unknown endpoint. A closed ordered primary layout can establish coordinates
without evaluating member recipes when its direct extent is proved and no
replacement, argument or unresolved type conversion can change that layout.
That structural proof does not certify the members against parent constraints.
Existing unsupported selection/alignment cases remain explicit.

Demanding a state makes its enclosing requirements required, including a known
literal's listSpec and overlay. This differs from opportunistic ancestor search
on an unrelated scalar prerequisite: it does not make every ancestor or sibling
an eager goal. Immediate composite descriptions remain borrowed; correspondence
or an explicit required field acquires their interiors when needed. Required
field completion is distinct from occurrence existence and shallow value
availability. The visible value changes only after the requested facts are ready.

**Temporal production and progress.** Given work and retention of unchanged
values use the ordinary normalization loop. A known non-list supplied value or
explicitly independent state cannot receive information through retention; its
own explicit prerequisites still run. An already-produced permanent shallow
value is checked against enclosing requirements without executing its temporal
carry again. Unknown/composite state reconstruction uses retained predecessor
values and normal reference traversal. This remains the supported discrete
predecessor-retention model, not a general inverse-transition solver.

Completed step requests are retired through validated session slots, using
constant registry work even when callers retain unrelated request handles.
Retiring a request leaves its result and status accessible. A demand retains
bounded reusable correspondence progress rather
than completed proof frames for its entire prefix. Suspended selection, field
work and replay retain their exact normalizer requests across parser waits.
Cancellation publishes no pending result. Backward reconstruction retains its
destination and a few traversal anchors, then walks forward; it does not store a
vector of all missing states or retain a request per historical state.

**Cache proof and lifetime.** A stored value's validity is separate from its
retention priority. Proofs identify the occurrence, bindings, enclosing source
headers/revisions, session, world source, effective registry and locale. Ancestor
proof metadata is shared across states, with only the current frontier indexed
by the demand. Opaque lifetime identities distinguish replaced headers/sessions
without owning the model or creating POV/cache ownership cycles. Read-only
working values have demand-owned proofs and preserve read-only permission on
navigation. Tracked enclosing changes require reacquisition from the saved
recipe; new supplied work and accepted writes remain durable facts.

These checks are not a general dependency invalidation service for arbitrary
mutation of earlier states or external references. Validation reads the
qualified ancestry, so its cost includes depth. Cross-session deduction sharing,
arbitrary later semantic link propagation and global consistency checking remain
outside this milestone.

**Optional retention and preparation.** `configureRetention(recent, stride,
maxCheckpoints)` enables fixed-capacity recent/checkpoint rings. Unconfigured
handles retain the existing explicit-clear policy. Keyframes are retained
materializations of existing occurrences; they never add states to the model.
The stride counts acquired visits rather than claiming an inferred global time
coordinate. Checkpoints support the implemented predecessor reconstruction; an
arbitrary temporal proof may require a larger dependency frontier.

Policy eviction addresses a known entry directly, without scanning a growing
prefix. Current-value and checkpoint leases protect entries; deferred eviction
is retried when a demand moves off its displayed value. Explicit cache clearing
can also reclaim unleased entries after readers are dropped. Ordinary accepted writes,
including writes into descendants, survive eviction. `preprocess(maxItems)` is
an explicit bounded prefix demand through the same acquisition path and resumes
across waits. It is not a second expansion pass or an unbounded tail request.

**Expanded output.** `WorldManager.printExpanded` returns a bounded, resumable
display handle with text, status and truncation information. Header readiness and
member acquisition use normalizer requests. It expands one logical ordered list
level; nested values use the compressed formatter. A member cap bounds demanded
occurrences, not bytes in an already stored scalar/nested value. It does not
request an extra state merely to prove the endpoint after reaching the cap.
Partial members, unresolved endpoints and parser waits remain distinguishable.
Context-free `toString` stays pure because it has no Agent session or qualified
occurrence; its expanded mode remains compressed. The language-fixture path
with an Agent uses the context-bearing expanded API.

**Alternatives rejected.** Keeping a cursor-owned producer would preserve the
parent-requirement bug and duplicate inference. Normalizing the entire parent
before every step would eagerly demand unrelated work. Keeping all completed
requests or replay positions would defeat bounded value retention. Treating a
cache entry or literal value as proof of its parent constraints would hide new
contradictions. Automatically using inverse transitions would add semantics not
provided by the model.

**Validation.** `codeDog Proteus.Lib.dog` regenerated and built the maintained
source. All **40** new ordinary CodeDog checks pass. The full timeout-protected
run reports **24/573** failures/tests, with exactly the same failure names as the
pre-change **24/533** baseline. `defaultTests.tst:` remains **16/437**; the separate
`print-mode-tests.tst:` run passes **13/13**, including three new expanded-output
fixtures. No existing expected result changed. The remaining failures are the
known reference-registry/index-lowering, sparse alignment, external-property,
cube/Rubix, user, search, unit/day and world-loading cases.

Measured sequential work at widths **16 / 32 / 64**:

| Parent requirements | Frames | Relationships acquired | Correspondence positions | Queue steps | Retained step requests |
| --- | --- | --- | --- | --- | --- |
| Temporal recurrence listSpec | 108 / 220 / 444 | 47 / 95 / 191 | 30 / 62 / 126 | 171 / 347 / 699 | 1 / 1 / 1 |
| Positional overlay | 63 / 127 / 255 | 16 / 32 / 64 | 65 / 129 / 257 | 112 / 224 / 448 | 1 / 1 / 1 |

For histories with **32 / 64 / 128** transitions, configured retention holds **5** policy slots
at every size, and cold reconstruction holds **3** traversal anchors while
producing **33 / 65 / 129** states. Increasing an untouched descendant record
from **16** to **64** fields leaves state acquisition at **17** value frames and
**4** relationships. Retiring the same interleaved demand work among **16** or
**64** unrelated historical requests takes **19** registry reads in either case.
Scope-proof sharing is checked separately across ancestry depths. These are
fixed-width, fixed-context traversal bounds; work may depend on depth and active
relationships, and arbitrary inference has no asserted linear bound.

Coverage includes parent contradictions and waits, exact continuation and
cancellation, embedded neighbours, read-only values, required descendant work,
named-definition scope, tracked parent replacement, durable descendant writes,
cache leases, known-prefix versus unresolved-endpoint selection, and bounded
printing. `codeDog BuildProteusGraph.dog` also regenerated and built the shared
library successfully. Slipstream consumer and visible rendering validation were
not performed.

## D105 — Temporal acquisition in ordinary list normalization (2026-10-21)

**Decision.** A represented temporal member has an acquisition obligation inside
its ordinary normalization frame. Its supplied relationships, definitions and
required enclosing listSpecs/overlays are acquired before predecessor retention.
The original occurrence frame owns this phase; its derived retention relationship
uses the existing scalar/field/list correspondence and cannot recursively acquire
itself. Demand roots use this same phase. `WorldDemand` still selects occurrences
and reconstructs missing predecessor materializations, but it has no separate
value-normalization or retention implementation.

A logical T-list has one predecessor frontier. Embedded storage spans share that
frontier; nonembedded nested lists establish their own levels. A state is added
to the frontier only after its acquisition settles. Unknown values can retain
prior evidence; explicit new values and `%?` keep their existing semantics.
Constraint-source lists do not independently run a second temporal process before
contributing their descriptions to the target. Ordinary whole-history requests
retain their requested descendant work; a shallow occurrence demand does not
thereby acquire every descendant.

Enclosing correspondence progress belongs to the member acquisition, with one
shared progress owner per logical temporal frontier. Each member begins one
continuation generation. Lookups capture their owner and generation across waits;
they do not borrow a mutable request-wide current cursor. Saved continuations
release their owner back-reference, avoiding an ownership cycle. Whole-list
normalization still checks the containing list's own relationships and endpoints.

**Checked predecessor views.** Before retaining a computed record or traversing
`%tprev.field`, a request can expose its checked facts through a private read-only
representation. The representation preserves the logical occurrence and uses the
existing publication writer on detached headers, without committing effects,
registering another request or invoking another solver. An iterative memoized
walk shares unchanged child payloads. The request also retains the associated
readiness proof, so sharing a checked subtree does not turn it back into an
unacquired description. Both maps are released when execution finishes or is
cancelled; published model values contain no frame or predecessor-history chain.

Ordinary results remain transactionally published: a wait, rejection or
cancellation does not publish an already computed temporal prefix. Existing
partial-result publication rules remain in force for exhausted unknown values.
Explicit accepted writes use the existing copy-on-write publication path.

Retained list descriptions explicitly record borrowed member ownership. Ordinary
publication, including publication without a cursor, takes ownership of one
represented level before writing through that boundary. Copying owned immediate
members also copies their mutable headers; deeper payloads remain shared. Owned
outer occurrence wrappers stay stable. Parent pointers alone do not prove that
a header or member list is exclusive.

**Boundary.** This integration covers represented temporal members and closed
embedded spans. A correspondence that would introduce new temporal occurrences
from an open tail, or adopt an unacquired temporal constraint source into a bare
target, currently returns unsupported without publication. Those
members need target occurrence contexts before listSpecs, `%tprev`, `%tnext` and
other references can be applied; using the RHS occurrence would be wrong.
Ordinary non-temporal finite-tail closure remains supported. General temporal
occurrence generation, sparse/ambiguous alignment, external-change invalidation,
continuous time and inverse transitions remain later work.

A definition applied to an already supplied list is a constraint source, not a
second temporal producer. It can still establish the T type of known scalar
states. If that temporal context becomes known only after the members were
evaluated, states needing retention require earlier header/context readiness;
the request reports unsupported rather than publishing an unacquired history.
A post-hoc retention pass would not safely repair contextual expressions that
had already been evaluated at the wrong level.

**Alternatives rejected.** Wrapping full normalization in a cursor or nested
`solve()` loop would duplicate production and break its transaction/wait boundary.
Applying carry before enclosing constraints would preserve stale values. Keeping
whole predecessor-frame chains in published views would retain execution history.
Copying every unchanged subtree for each output state would multiply payload size
by history length. Skipping the containing list's final constraint checks to fix
prefix rescans would weaken semantics; retaining its actual correspondence cursor
addresses the cost directly.

**Result formatting.** The optional seventh `.tst` column already selects
`compressed`, `expanded` or `debug` for parse, norm, multi, world and graph checks.
Additional fixtures compare the same input across modes and select all three
modes after whole-history normalization. Expanded output remains a bounded
context-bearing demand, currently one ordered list level with a 64-member limit;
context-free `toString` remains pure. See `Docs/README.md` for the fixture format.

**Measured work.** For represented histories of **16 / 32 / 64** states:

| Case | Frames | Relationships acquired | Correspondence positions | Queue steps |
| --- | --- | --- | --- | --- |
| Record updates with retained fields | 126 / 254 / 510 | 35 / 67 / 131 | 0 / 0 / 0 | 131 / 259 / 515 |
| Temporal recurrence listSpec | 67 / 131 / 259 | 65 / 129 / 257 | 0 / 0 / 0 | 148 / 292 / 580 |
| Positional parent overlay | 51 / 99 / 195 | 33 / 65 / 129 | 51 / 99 / 195 | 132 / 260 / 516 |

Increasing an unchanged descendant record from **16 to 128** fields adds **112**
checked-view nodes, **112** checked member wrappers and **112** publications at
both **4** and **32** states. The corresponding frame increase is **336** in
both histories. Tests also check actual payload sharing, occurrence identity and
absence of unnecessary input subscriptions. These bounds concern fixed-width,
fixed-context histories; they assert no general bound on ambiguous inference.

**Validation.** `codeDog Proteus.Lib.dog` regenerated and built the executable;
`codeDog BuildProteusGraph.dog` separately regenerated and built the shared
library. All **17** new compiled temporal acquisition/sharing checks pass. The
full timeout-protected run reports **24/590** failures, with exactly the same
failure names as the **24/573** baseline. The default fixture run remains
**16/437**, and the separate print-mode fixture suite passes **23/23**. The existing
`rubix/sparseNestedContinuation` now reports the earlier unsupported named-list
template correspondence during world loading instead of the scalar-milestone
diagnostic; its expected result is still unsatisfied.
All prior fixture expectations were preserved. Validation covers successful and rejected
writes through both ordinary publication and cursor-selected states, plus
wait/cancel atomicity and explicit unsupported boundaries. Slipstream consumer
and visible rendering validation were not performed.

## D106 — Named layout readiness and retained template obligations (2026-10-21)

**Problem.** Acquiring a represented state requires its containing definition's
constraints. Applying that definition previously required traversing the members,
but traversal rejected supplied named lists with unapplied listSpecs. Slipstream's
Rubix timeline reached this cycle as `Named list layout needs template correspondence`.
A related ordering issue let demands decide retention from the written S/T header
before an inherited definition established the semantic T context.

**Decision.** Add a request-local structural proof to the common virtual graph.
For a pure open repetition, each template must have a proved single-occurrence
scalar, wildcard or closed unordered record shape. The declaration contributes
its S/T header and retains the exact template obligations and lexical bindings.
Aliases are followed within their definition scope; supplied arguments are
inspected in their caller scope. Scalar expressions need scalar shape evidence,
not an evaluated contextual value. No prefix, boundary or new occurrence is
introduced by this proof. Shared definitions and represented occurrence wrappers
remain unchanged.

The proof establishes addressing and context, not value validity. Member
acquisition applies the retained templates through ordinary frames. Descendants
use existing correspondence to project the higher template. Known selected
scalars still check these obligations; a known value is not evidence that its
enclosing definition holds. Whole-list normalization retains its final definition
and endpoint checks. Layout acquisition never marks a meaning applied.

Header consumers, logical traversal, temporal reference ascent/descent, ordinary
member acquisition and demand readers use the same proof. Before cache or
predecessor-retention decisions, a demand acquires its containing semantic header
through WorldManager. Waiting preserves the exact request and movement destination;
completion continues that movement. Expanded output uses the acquired temporal
header. Request release removes layout records and their execution references.

**Scope of the proof.** Root refinements or dynamic structural arguments, finite
definition extents, represented prefixes and general regrouping need their normal
correspondence proof. An unordered supplied layout cannot borrow ordered repetition
coordinates; a direct member demand must retain the same member-matching boundary
as whole-list normalization. Closed ordinary non-temporal definitions retain the existing
record/positional path only after their declaration chain establishes that the
fallback is appropriate. An existing but unexamined, pending, ambiguous or
dynamically evaluated meaning cannot authorize a raw S context. An absent
applicable definition remains an opaque nominal constraint under the existing
rules; it contributes no structural equation in this request.

Named units require coordinate correspondence even when their definition is a
scalar base: the supplied representation can contain larger groups. They are not
accepted by the single-occurrence theorem. The existing finite homogeneous unit
provider remains supported. For implicit indexing, an unapplied named meaning
without proved declared units cannot fall back to the written storage units.
Explicit unit requests retain their existing provider and boundaries. Template
classification waits at a pending nominal definition and rechecks that nominal
after completion, so parse timing cannot bypass the unit rule.

**Alternatives rejected.** Bypassing the named-layout guard would confuse stored
slots with declared members. Normalizing the parent before each state creates a
dependency cycle and repeated prefix work. A general value-normalization frame
with a layout-only flag could evaluate `%tprev` or other contextual values before
their target context exists. Marking a definition applied after header inspection
would discard its constraints. A cursor-specific expansion path would duplicate
the normalizer. Instead, this narrow structural theorem leaves unsupported layouts
with their correspondence providers and retains ordinary acquisition obligations.

**Cost.** A request memoizes declaration layout by qualified occurrence, and
template classification retains its position across waits. Direct repeated
templates are projected without replaying the containing prefix. Separate demand
requests may inspect the fixed declaration chain again; they do not retain
completed normalization requests to obtain cross-request caching. Work includes
declaration depth and template shape; no bound is asserted for arbitrary inference.

For named temporal recurrence histories of **16 / 32 / 64** represented states:

| Consumer | Frames | Relationships acquired | Correspondence positions | Queue steps | Layout header checks |
| --- | --- | --- | --- | --- | --- |
| Whole-list normalization | 132 / 260 / 516 | 96 / 192 / 384 | 0 / 0 / 0 | 325 / 645 / 1285 | 3 / 3 / 3 |
| Sequential demand | 127 / 255 / 511 | 47 / 95 / 191 | 32 / 64 / 128 | 177 / 353 / 705 | 144 / 288 / 576 |

The demand check retains at most one member request after each step. Neither
consumer leaves input subscriptions on these closed histories. The tests also
check untouched suffix recipes, stable occurrence identity, distinct argument
instances, caller-relative expressions, descendant parameter projection, and
transactional rejection of conflicting known values.

**Validation.** `codeDog Proteus.Lib.dog` regenerated and built the final executable;
all **18** new ordinary CodeDog checks pass. The full timeout-protected run reports
**24/608** failures/tests, with exactly the same failure names as the **24/590**
baseline. The separate print-mode fixtures pass **23/23**. No existing language
fixture expectation changed. Checks include header/member waits, cancellation,
parse-order-independent unit classification, both directions of grouped unit
storage, the existing fixed-hour selection, unordered-layout boundaries and
inherited-T expanded output. `codeDog BuildProteusGraph.dog` separately regenerated
and built the shared library.

Slipstream was fully regenerated against the new shared interface; its generated
ABI agrees with the library manifest and its runtime path points to the canonical
Proteus shared build. In an isolated GUI run, the initially empty timeline panel
now visibly renders the Rubix cube and the original named-layout diagnostic is
absent. Next/Previous were exercised; navigation still reaches
`Corresponding record field is not established`. A read-only trace identifies
`rubix-positions` in a derived `rubix-turn-state`: projection of the inherited
`rubix-state` constraint cannot establish that added field from the base record's
`thing`, `parts` and `faces` fields. This inherited-record projection boundary is
the next consumer issue; successful state navigation is not claimed.
The existing startup normalization diagnostics remain.
The app closed successfully and no maintained Slipstream source changed.

## D107 — Parent requirements may contribute no field constraint (2026-10-21)

**Problem.** Whole-record definition application permits extra fields under an
implicit unordered remainder (D03Z), but direct descendant acquisition required
every parent source to contain a matching field. Slipstream's second Rubix state
adds `rubix-positions` to the base `rubix-state` record. Its inherited requirement
therefore stopped at `Corresponding record field is not established`, even though
the base record contributes no constraint on that added field.

**Decision.** Give correspondence an explicit no-constraint result, enabled only
when projecting a parent requirement. A positive unordered source with no stated
total or symbolic tail permits additional instance fields when its complete
field-identity scan proves unique known names. The source and any borrowed named
alias wrappers must have no unexamined root work, input, meaning or structural
operation. Negative fields and qualified/replacement relationships remain outside
this proof. Values inside unrelated fields are not acquired to prove their names.

The result exhausts only the current source. Normalization preserves existing
target facts and provenance, then continues the remaining requirements. Intermediate
ancestor projections propagate the result before reading a source position.
The existing unconstrained-container case uses the same result on parent routes.
No artificial POV, value, target-completion flag or public reference-absence result
is introduced. Shared definitions remain borrowed and unchanged.

**Alternatives.** Treating the failure as a missing query would conflate a source
with no requirement and a requested object that cannot be found. Skipping every
unmatched field would discard explicit membership bounds or unresolved root
constraints. Normalizing the whole parent first would force unrelated values and
reintroduce a dependency cycle. A viewer-only exception would duplicate inference.
The explicit result instead composes with the existing requirement and projection
paths, and retains conservative unresolved boundaries when its premises fail.

**Lifecycle and cost.** Reuse the retained field walk, including its pending
header and duplicate-name evidence. Resumption does not restart a completed prefix.
No new subscriptions, persistent cache or continuation ownership are introduced.
Each projection scans its containing records; fixed-width histories have bounded
per-state projection work without scanning earlier history members. Wider-record
indexing is a separate optimization if measured demand workloads require it.

**Engine validation.** Final CodeDog regeneration/build succeeds. All **8** new
ordinary CodeDog checks pass, covering direct and nested added fields, multiple
definition levels, other resolving/conflicting constraints, direct missing-field
selection, explicit totals, root work, parser waits/cancellation, temporal carry
and source immutability. Complete whole-record controls state their target extent;
implicitly unordered membership alone correctly remains partial. Separate tests
retain unknown-total targets for descendant acquisition.

The full timeout-protected run reports **24/616** failures/tests, exactly the same
failure names as the **24/608** baseline. The existing named-layout checks pass
**18/18**, and print-mode fixtures pass **23/23**. Existing expectations are unchanged.
For histories of 16/32/64 fixed-width records, direct added-field demands use
32/64/128 frames, 112/224/448 correspondence positions and 64/128/256 queue steps;
projection checks and skips are 16/32/64 each. Whole-history controls use
205/413/829 frames, 82/162/322 relationship reads and 306/610/1218 queue steps.
No input subscriptions remain. These measurements establish bounded per-state
work for this workload, not a general bound for unordered inference.

**Consumer validation.** The shared library and Slipstream were separately
regenerated; the consumer ABI matches the exported interface and the runtime
path uses the canonical shared build. An isolated visible GUI run selected
`solved-rubix-turn-state` at index 0, `turn-red-face-clockwise` at index 1, then
the original occurrence at index 0. The cube renders at all three points and
the turned state displays changed stickers. No `TCURSOR` or `DISPLAY` diagnostic
was produced; the app exited successfully. Existing startup normalization
diagnostics remain. No maintained Slipstream source changed.

A temporary ordinary CodeDog consumer loaded the actual Foundation and Rubix
model files and passed **52/52** checks through the production `TCursor` API.
Front-west and front-south top-color hues change from 4/55 to 55/110; the front
center's frame changes from 1 to 10. The back-center frame and overall z location
remain 5 and 3.5. Previous restores the initial facts and occurrence, and a held
initial snapshot stays unchanged after Next. Normalized facts and visible
rendering therefore both establish navigation between distinct states.


## D108 — Acquire finite generated temporal occurrences at their target (2026-10-22)

**Problem.** Finite list correspondence could establish a missing temporal
suffix, but reusing its source frames would evaluate contextual transitions at
the source and omit target acquisition. The earlier guard correctly refused
that shortcut. Matcher terminology also used “goal” for an internal matching
problem, which could be mistaken for a destination condition in a word model.

**Decision.** Give deterministic finite correspondence a request-owned target
layout. Copy immediate prefix wrappers once while preserving their logical
occurrence identities, share their descriptions, and reserve fresh suffix
occurrences from the proved finite remainder. Existing graph traversal uses this
layout during the request; no stored sibling link changes during inference.

Each new occurrence receives the already-matched source member through an
ordinary qualified member relationship. Source lexical context stays with the
source frame. Parent requirements and accumulated tail requirements run through
the common acquisition path before predecessor retention. The checked result
of each correspondence step advances the temporal frontier, including the last
logical leaf of an embedded prefix. A refined seed therefore supplies its latest
checked value to the next transition. No cursor-owned evaluator is introduced.

Publication reuses the reserved suffix POVs so that inference and later navigation
refer to the same occurrences. Prefix POVs remain in place. Request cleanup
explicitly severs scratch and unpublished sibling links; clearing container
roots alone would leave owning next/previous cycles. Published suffix links
survive cleanup. The private predecessor cache checks qualified occurrence
context before reusing facts from a shared node.

**Alternatives.** Copying a normalized source member directly loses target
context. Moving an ancestor's whole-list relationship into an inner list changes
its scope. Reconstructing the prefix for every new state repeats work, while
attaching speculative states to the stored list violates atomic cancellation.
The private finite layout and ordinary acquisition continuations avoid those
problems. General repetition identity and cache lifetime for indefinite production
remain deferred; this step does not create a global generated-occurrence registry.

**Terminology and boundary.** Rename `WorldPatternGoal` and `patternGoal()` to
`WorldPatternMatchProblem` and `patternMatchProblem()`, and use
`WorldPatternMatchState` / `patternMatchState()` for progress within a match. A
model can have any number of segments and intermediate conditions. No destination
predicate, first-goal termination rule or special final goal state is added.
Finite source correspondence establishes membership; an open tail or a request
to move next does not. Other temporal introduction routes retain explicit
unsupported boundaries rather than falling back to another normalizer.

**Engine validation.** Final CodeDog regeneration/build succeeds for both the
test executable and the separate shared library. All **7** new compiled checks
pass, covering scalar recurrence, refined seeds, structural and temporal
neighbours, retained record payloads, parameterized source scope, multiple
segments, embedded target and source spans, and empty finite targets. Later
demands preserve generated occurrence identity, backward movement and held
snapshots. A rejected later transition publishes nothing. Parser waits are tested
both before production and after `productionMembers` proves that a private
occurrence has been created; resume continues the request and cancellation leaves
the stored prefix unchanged.

The full run reports **24 failures / 623 tests**, with exactly the same failing
names as the **24 / 616** baseline. The three formerly unsupported direct finite
introduction cases now have positive assertions; other introduction boundaries
remain tested. No existing `.tst` expectation changed. Print-mode fixtures pass
**23/23**, and eight additional language probes pass, including ancestor-bounded
embedded production, multiple source constraints and an open recurrence that
proves no additional membership.

For finite histories of 16/32/64 scalar states, the requests allocate
146/290/578 frames and 16/32/64 production wrappers, perform 113/225/449
relationship reads and 339/675/1347 queue steps, and visit 38/70/134
correspondence positions. Checked predecessor views number 15/31/63, with no
copied list members or remaining subscriptions. These measurements support
bounded per-state work for this fixed-width workload; they do not establish a
general bound for ambiguous inference or indefinite history retention.

**Consumer validation.** Slipstream was separately regenerated against the new
shared library. Its imported ABI matches the exported interface, and runtime
linking resolves to the canonical Proteus shared build. An isolated GUI run
renders the cube at index 0, advances to `turn-red-face-clockwise` at index 1,
then returns to the original `solved-rubix-turn-state` occurrence at index 0.
The cube remains visible throughout. There are no `TCURSOR` or `DISPLAY`
diagnostics, and the app exits successfully. The two baseline startup
normalization diagnostics remain unchanged: semantics beyond the scalar
milestone and open source correspondence needing span alignment. No maintained
Slipstream source changed.

## D109 — Demand-driven temporal continuations with reclaimable occurrences (2026-10-22)

**Problem and scope.** D108 acquires newly established finite suffixes correctly,
but repeating finite closure for successive cursor movements would copy the
represented prefix repeatedly and retain one stored POV per generated state.
The next increment supports uniquely determined temporal continuations through
finite demands. The model may have no supplied numerical extent and may contain
any number of supported segments. Neither a cursor request nor an open tail
establishes membership by itself.

**Continuation proof.** A known remaining extent establishes another slot. In
an unknown repeated span with required later segments, the ordinary constraints
must establish which consuming route follows. Candidate state descriptions are
acquired through normalizer frames, including the covering listSpecs and checked
predecessor. Exactly one established route may advance the continuation. A
rejected optional route does not reject another viable route; an unresolved
route cannot be discarded as if it contradicted the constraints. A required
contradiction is not an endpoint. A trailing open repetition with no further
membership evidence remains partial. Forward dependencies must not treat the
materialized frontier as a proved final member.

This is a deterministic structural continuation within the normalizer, not a
second evaluator for transitions. The sequence can contain several repeated
spans and intervening required states; there is no destination predicate or
privileged final-goal segment. Broader ambiguous mappings remain an explicit
boundary. Parser waits retain the pending candidate and exact queue position;
cancelled or unsuccessful candidates cannot publish assertions.

**Identity and ownership.** Generated occurrences have qualified logical
coordinates independent of their current POV allocation. The enclosing occurrence
and bindings distinguish histories, including ordinary nested levels. Replaying
one coordinate recovers that occurrence's identity without a permanent identity
record for every visited state. Session ownership of deductions does not make
occurrence identity session-relative. Source descriptions remain compressed and
read-only during traversal; generated sibling links do not own the entire history.

Keep compact structural progress, bounded cached occurrences and the evidence
needed for reconstruction. Checkpoints require continuation information as well
as values. Live handles and required dependencies may retain additional evidence.
Explicit accepted writes are sparse durable assertions owned by the model, with
qualified scope keys; ending a session or evicting derived values must not erase
them. Ordinary normalization and publication remain responsible for validating
those assertions.

A transient generated occurrence retains its exact qualified model parent for
navigation. A durable assertion stores the pure scope key instead, avoiding an
owning link back to the model that owns the assertion. Validated publication
removes snapshot navigation that would make a written node own itself; its
generated coordinate and qualified parent preserve navigation. Releasing the
model and its active handles must also release written payloads.
The same rule applies when refreshing a generated cache: newly owned member
wrappers use their new parent context instead of importing source navigation
that can own the destination. Borrowed payloads remain shared.

Private checked member lists use owning forward links and weak backward links.
The list retains its head and tail; a qualified position retains its containing
value during navigation. Insertion, removal and copying preserve this ownership
policy. Ordinary supplied lists keep their existing policy. The native weak
reference wrapper supplies lifetime operations only; layout, traversal and
normalization remain CodeDog. A bounded cache alone would be insufficient if
evicted record members still owned one another in a cycle.

Alternative probes retain separate ordinary-frame deductions. The enclosing
request's caches and predecessor context are restored between candidates and
completed states, while checked values retain only the evidence they need.
Reading or evicting an already written occurrence does not publish another
assertion or advance its write revision. A missing cached predecessor is another
ordinary occurrence request, with the same wait and replay behavior.

**Current boundary.** The structural program requires literal ordered layouts.
Unresolved cross-segment extents, branch-dependent external effects, external
reads without captured dependencies, parameter scopes without canonical
application identity, assertion-bearing indexed selections, and nested generated histories
needing a growing series registry report the corresponding unresolved/unsupported
result. Re-created argument bindings cannot stand in for persistent application
identity. A cyclic structural description is detected;
there is no fixed segment-count or syntactic-depth limit. Forward dependencies
still require evidence beyond the generated frontier. Cache validity checks
cover the captured model headers, revisions and request environment.
Changing a world leaf need not change the world root's revision, so a root
revision alone is not a dependency proof for external reads. A selection's
assertions must not be discarded when its occurrence is generated. Cursor
write-back and ordinary assertions on an acquired generated occurrence retain
their normal publication path; assertion-bearing indexed production awaits that
selection integration.

**Alternatives and costs.** Extending the stored prefix permanently avoids replay
but grows with traversal length. Re-running D108 for every Next adds repeated
prefix work. Retaining completed normalization requests would keep obsolete
frames and proof chains. A virtual occurrence provider and compact continuation
avoid those costs. Bounded retention trades memory for replay distance; it cannot
guarantee fast access to every old state. Fixed-width deterministic sequential
work is measured separately from model size, active handles, durable writes and
replay distance. No constant-memory or linear-work promise is made for arbitrary
inference.

**Validation.** CodeDog regeneration and builds succeeded for `Proteus.Lib.dog`
and `BuildProteusGraph.dog`. From `LocalBuild`,
`./TestProteus -t unit/demandProduction/ -T 3` passes all 13 groups. The groups
cover counted prefixes, several unbounded segments, embedded occurrence identity,
eviction/replay, durable scalar and descendant writes, parser waits/cancellation,
ordinary indexed reads, expanded printing, changed parent constraints and explicit
unsupported boundaries. Two direct language fixtures for indexed scalar and
record production also pass.

`./TestProteus -T 3` reports 24 failures among 642 checks, with exactly the same
24 failing names as the pre-change 623-check baseline. The working-tree count
also includes six concurrent connector checks outside this change. No existing
fixture expectations were changed.

Fixed-width sequential scaling, measured with `-T 0` to show the successful
check's counters:

| Requested traversal length | Frames | Relationships | Queue steps | Generated candidates | Evicted cache nodes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 64 | 2414 | 580 | 3645 | 194 | 54 |
| 128 | 4206 | 1028 | 6333 | 322 | 118 |
| 256 | 7790 | 1924 | 11709 | 578 | 246 |

Each run retains ten generated occurrence-cache nodes, at most four temporal
value slots and one request, with no completed input subscription. Production
checkpoints have their own bounded limit. Weak-reference checks verify actual
release of evicted record roots and fields, and of written roots and payloads
after their required owners are released. Durable assertions remain readable
across session closure; replaying them does not advance the write revision.

The separately regenerated Slipstream consumer links this checkout's shared
library with matching exported ABI. An isolated real display check confirms
visible cube rendering and navigation from index 0 to 1 and back to the same
index-0 occurrence (`solved-rubix-turn-state`, `turn-red-face-clockwise`, then
`solved-rubix-turn-state`). There are no `TCURSOR` or `DISPLAY` diagnostics and
shutdown exits normally. The two existing normalization diagnostics remain:
semantics beyond the scalar milestone and open source correspondence needing
span alignment. This consumer check covers the represented Rubix history.
No maintained Slipstream source changed in this work.

## Connector input availability (2026-10-22)

The terminal queries `InfonConnector.isOpen()` rather than inspecting parser
thread fields. This means that more input can still be consumed for the current
infon: an unattached connector, parser termination, EOF, a closed input buffer,
or requested shutdown returns false. It does not certify remote-peer health or
completion of pending normalization/results. Diagnostics alone do not close it.
Inspecting only the connector pointer, the input worker's lifetime, or current
normalizer quiescence would give the wrong answer for push-based input.

`closeInput()` marks EOF and wakes the input buffer; `failInput(message)` first
publishes document failure, then closes input and reports the system error.
Closure is preserved when failure publication or reporting throws. The input
worker contains reporting exceptions so its parser cannot remain asleep due to
a failed diagnostic callback. File readers also distinguish I/O failure from
normal EOF. Network startup runs after the stream's parser buffer is attached.

CodeDog needs no language/compiler addition for this query. Its existing QUIC
library callbacks now forward connection/stream closure and read/write errors to
the client protocol, including zero-byte FIN, and do not treat EAGAIN as failure.
Connection closure releases pending/active registrations before callbacks; a
later request does not reuse a known-closed cached connection. Silent loss still
requires transport failure/timeout detection. Threads.isActive remains a stub
and is deliberately not used as a source of lifecycle truth.

The query takes the buffer and parser-completion locks separately, never
holding both. It performs no joins, I/O, callbacks, or model-lock acquisition.
Failure publication and error callbacks execute outside those lifecycle locks.
The existing input-wait binding releases the buffer lock before restoring a
paused model lock. Focused checks call the query under the model lock while a
real parser waits for input, and cover completion, syntax failure, explicit
closure, shutdown, transport failure and failure during diagnostic reporting.

**Connector validation.** Both an isolated checkout and the main checkout pass
six real-worker connector lifecycle tests, four parser input-lock regressions,
and parser error-before-completion ordering. The main UI was rebuilt against its
matching exported engine interface and visually checked for Live to Ended after
silent parser completion and fatal direct-input failure. QUIC client callback
checks cover EOF, cancellation, read failure, premature/control-stream closure,
request rejection, fragmented/truncated task IDs, and notification cleanup. The
network checks use controlled callbacks, not a live remote-peer fault-injection
run. Concurrent normalization edits are preserved. Evidence is under
`/tmp/slipstream-connector-validation`, `/tmp/slipstream-connector-final-ui`, and
`/tmp/slipstream-connector-*.log`.

## D110 — Parameterized words in ordinary demand production (2026-10-22)

**Decision.** Extend D109's production provider to temporal histories supplied by
word definitions, starting with literal scalar arguments. The ordinary named
list-layout proof follows the definition relationship and establishes its
structural source and binding scope. Production consumes that proof and runs
the existing acquisition machinery for the states, parameter references and
covering listSpecs. Cursors continue to request occurrences rather than expand
words or evaluate transitions.

The qualified application is the occurrence owner. Its shared definition is
constraint evidence, never the writable owner. A persistent application key
combines declaration identity with the qualified call occurrence. Temporary
bindings may be reconstructed without changing that key. Argument values are
excluded from identity: two distinct calls with equal values remain distinct,
and changing a call's argument invalidates deductions rather than changing its
logical identity. Call and argument headers/revisions participate in dependency
validation. A call-root revision alone cannot prove that an argument is unchanged.

Pure keys do not own declarations, callers or sessions. Scalar binding snapshots
used by retained checked values must likewise avoid an owning path back into
the model. Bounded recent occurrences and checkpoints retain replay progress;
explicit writes remain sparse durable assertions. Candidate frames and unresolved
parameter readers must not accumulate in the retained frontier. The work and
storage checks distinguish model size, active handles, explicit writes and
replay distance from the length of sequential traversal.

Missing arguments retain D102's partial-information semantics. An unused slot
does not prevent acquiring another part of the history. A required unresolved
slot does not justify choosing a value, discarding a viable segment or claiming
an endpoint. The initial literal-scalar boundary does not add computed argument
evaluation, parameter-dependent layout, recursive word proofs, general external
effects, indexed assertions or nested generated histories. These retain their
explicit unresolved/unsupported boundaries.

**Alternatives.** A producer-specific word expander would duplicate definition
binding and scope rules. Binding-allocation identity would lose durable writes
when bindings are recreated. Keying by argument values would merge distinct
calls and change identity on revision. An immortal application/occurrence map
would defeat bounded retention. Reusing the ordinary proof plus pure qualified
identity avoids those problems while keeping argument changes in the existing
dependency-validation responsibility.

Logical identity and reusable proof context are distinct. Request-local frame,
layout and predecessor caches continue to require the exact lexical binding
objects that established their deductions, including mutable omitted slots.
Generated-value caches additionally validate a pure production-evidence token
against the live source dependencies. A missing token is not valid evidence for
a generated occurrence. Refreshing a changed state requests its coordinate
through the ordinary provider before reading the new binding snapshot.

The structural-body boundary also checks the resolved nominal type. Looking
only at the raw syntax's type binding could skip an inherited definition whose
meaning is discovered by ordinary lookup. Such additional structural constraints
remain unsupported until their correspondence is established. Direct descendant
refresh after changed production evidence likewise requires reacquiring the
containing state first.

A produced state's coordinate and its checked value are separate evidence.
Consuming an unchanged checked value can reuse the current source proof. A
changed value or a new session re-establishes the coordinate through the same
production operation, then uses ordinary acquisition/correspondence to check
the supplied assertions against the frozen result. This proof request does not
overwrite the caller's pending assertions. An unchanged disposable cache can
adopt the newly proved value; an edited or durable value remains a constraint.
No other session's frames or frontier are borrowed to justify the result.
Refreshing a derived value does not create a durable assertion or advance the
generated write revision. A completed unchanged value with current evidence
returns without publication; supplied or edited assertions use durable
publication after validation.

Named indexed selection waits for an unresolved definition header before
choosing its traversal provider. The existing path, checked index and layout
continuation survive the wait. A pending header does not establish that the
eventual layout will be temporal; an ordinary list still uses its ordinary
selection path after completion.

Durable record assertions use established ordinary field correspondence. This
increment does not add general sparse record alignment: a closed one-field
description cannot silently stand for a larger record. The write regression
supplies the existing fields with an unknown marker, so the parameter must
still provide that field's value while the new assertion supplies the written
field.

Newly owned publication members and copied wrappers inherit their owning list's
private-link policy. Nested generated records therefore use weak predecessor
links as well as their outer list; a later write cannot recreate a sibling
ownership cycle. Borrowed source payloads are unchanged. The descendant-write
regression checks both replay of the durable value and reclamation after the
owning application is released.

**Engine validation.** Final CodeDog regeneration passes all nine new ordinary
CodeDog test groups, all thirteen existing demand-production groups and all
forty word-argument language fixtures. The complete run reports 24 failures
out of 651 tests; its failure names exactly match the pre-change 24/642
baseline. No existing fixture expectation changed. Coverage includes positional
and named calls, numeric and string literals, embedded calls, multiple repeated
segments, qualified call identity, eviction/replay across sessions, durable
scalar and nested writes, argument invalidation, missing arguments, parser
wait/resume and cancellation.

For sequential traversals of 64, 128 and 256 states, measured relationship
attempts are 257/513/1025, queue work is 2384/4752/9488, frame creation is
1545/3081/6153 and generated occurrences are 129/257/513. Retention stays at
four temporal cache slots, ten live generated nodes (also the measured peak) and eight
checkpoints, with zero retained request binding slots or live requests after
each demand. The tests additionally check released-node weak references and
completed-input subscriptions. These are fixed-width deterministic examples,
not a bound on arbitrary inference or random-access replay cost. Evidence is
under `/tmp/proteus-parameter-production-20261022/`.

**Consumer validation.** The separately regenerated shared library and
Slipstream executable expose the same ABI symbol, and the consumer resolves
this checkout's library. An isolated real display check shows both Rubix
states, advances index 0 to 1, and returns to the same index-0 occurrence.
There are no `TCURSOR` or `DISPLAY` diagnostics; shutdown exits normally. The
two existing diagnostics about semantics beyond the scalar milestone and open
source span alignment remain. This checks the represented Rubix history, not
a new parameterized animation. No maintained Slipstream source changed.

## D111 — Ordinary acquisition of computed production arguments (2026-10-23)

**Decision.** Extend D110's literal scalar boundary to scalar expressions and
lexical parameter forwarding. Ordinary parameter acquisition proves the value;
production retains a detached representation of those checked facts. Cursors
continue to request occurrences through the common provider.

Argument acquisition is lazy. A pending or unresolved argument is not evidence
against a state that does not use it. When an argument is needed, the ordinary
frame and input subscription own the continuation. Repeated polling cannot
recreate it, and an input arriving after cancellation cannot publish its state.
The original input header remains the wait target rather than a frozen copy of
its pending parse status.

Detached lexical environments form a shared graph. Their application keys are
pure identity metadata; their lexical edges do not retain caller positions,
definitions as binding environments, requests or acquisition frames. Sharing
must be established from the exact source binding environment, since equal
logical identity alone does not establish equal current proof context. Pending
source expressions are bounded by the reachable model, not the number of
generated states. Successfully acquired scalar slots retain checked value facts
and release their pending expression and evaluation-scope links.

Only structural application scopes belong to the retained frontier. Helper
bindings and wrappers used while acquiring an argument belong to the request
and are released with its production scratch. Repeating an unresolved demand
must not add another helper environment to the retained frontier.

The cached scalar is the base argument result. A constraint or inversion on a
particular parameter reference is applied afterward through ordinary derived
relationships. A rejected speculative candidate must not replace that shared
base with its own constraint. Checked scalar publication preserves nominal
qualifications, size evidence and text values; extracting only a primitive
number or string would lose semantic information.

Dependency evidence follows demanded argument sources, forwarded outer inputs
and scalar meanings discovered by ordinary name binding. Syntax-only traversal
of an initially unbound word is insufficient. Argument-source replacement and
nested-header revision changes must invalidate old deductions even when the
call-root revision is unchanged. Evidence validity remains separate from
qualified occurrence identity and sparse durable assertions.

Ordinary helper calls inside transition descriptions retain their existing
semantics. Their demanded arguments and resolved meanings contribute dependency
evidence separately from isolated scalar-argument acquisition. The scalar-only
argument guard must not restrict a transition's ordinary temporal references.

**Alternatives.** Evaluating expressions in the production compiler would
duplicate normalization and its waits. Eagerly acquiring every parameter would
block independent states on unused information. Retaining live bindings would
keep caller contexts and proof frames alive through cached or written states.
Reconstructing request-local bindings on every demand would repeat structural
work and complicate pending continuations. Detached lexical scopes plus ordinary
lazy acquisition preserve the existing semantic and retention boundaries.

Parameter-dependent extents, general object/reference arguments, recursive
parameterized proofs, external effects and ambiguous continuation selection
remain separate work. The existing uniquely determined continuation rule is
unchanged. Arithmetic operators and nominal arithmetic rules are unchanged;
broader arithmetic work is deferred.

**Engine validation.** Final CodeDog regeneration passes all six new ordinary
CodeDog test groups, the nine existing parameter-production groups, the thirteen
demand-production groups and all forty word-argument language fixtures. The
complete run reports 24 failures out of 657 tests; the failure names exactly
match the pre-change 24/651 baseline. One compiled boundary assertion now
accepts its formerly unsupported computed argument. No `.tst` expectation
changed.

Coverage includes numeric and string expressions, nested lexical forwarding,
nominal scalar helper results, candidate-local constraints, partial and unused
arguments, exact input waits, cancellation, late helper-body arrival, transitive
operand invalidation, replay identity, durable scalar and descendant writes,
and source dependency capture for ordinary transition helpers. Operand-mutation
fixtures preserve the existing addition marker while changing a number; they
do not change arithmetic semantics.

For sequential traversals of 64, 128 and 256 states, relationship attempts are
261/517/1029, queue work is 2398/4766/9502 and frame creation is
1552/3088/6160. Retention stays at four temporal cache slots, ten generated nodes
(also the measured peak), eight checkpoints, two detached scopes and three
argument slots, with no retained live requests after a completed demand. Twenty
fresh partial queries retain one scope and one argument slot. Tests also check
weak-reference reclamation and bounded dependency records for repeated helper
transitions. These measurements cover fixed-width deterministic examples, not
a bound on arbitrary inference or random-access replay. Evidence is under
`/tmp/proteus-computed-production-20261023/`.

**Consumer validation.** The separately regenerated shared library and
Slipstream executable use the same ABI symbol, and the consumer resolves this
checkout's library. An isolated display check renders both represented Rubix
states, advances index 0 to 1 and returns to the same index-0 occurrence. No
`TCURSOR` or `DISPLAY` diagnostics occur, and shutdown exits normally. The two
existing diagnostics about semantics beyond the scalar milestone and open
source span alignment remain. This checks the existing Rubix history; computed
argument behavior is covered by the engine tests above. No maintained
Slipstream source changed.

### Work paused after D111 (2026-10-23)

**Checkpoint.** Commit `41c6efc` completes computed and forwarded scalar
arguments through ordinary demand production. D109-D111 preserve ordinary
normalization ownership, waiting continuations, bounded retention, qualified
occurrence identity and durable writes. The validation above is complete:
the full suite retains the same 24 known failures across 657 tests, and the
represented Rubix history was checked in Slipstream. There is no unfinished
implementation from this increment to resume.

**Priority.** Pause dedicated expansion of demand production and return to
building the world model. Use concrete discrete model examples to determine
the next engine priorities. For a blocked example, retain the smallest model
and intended result, distinguish missing model constraints from an engine gap,
and implement the capability the example actually needs. The remaining engine
boundaries are candidates to revisit, not a fixed implementation queue.

**Recorded candidate.** Parameter-dependent finite list and segment lengths
were recommended but have not been implemented or selected as the next task:

```proteus
#sized(width)=*(%width)+{T (%tprev +1)|0 ...}
sized(5)
```

The intended example has five states, 0 through 4. If this increment is selected,
acquire its extent through ordinary size-expression normalization, preserving
the waiting continuation and retaining only checked extent facts and dependency
evidence. The extent includes represented members and embedded spans. Unknown
counts must not fabricate membership or an endpoint. Cover zero-length and
multiple segments, changed counts, cancellation, eviction and replay. A smaller
bound must not silently discard or relocate durable writes at established
coordinates; the incompatible bound/write case needs an explicit outcome.

Other recorded boundaries include object/reference arguments, recursive
parameterized proofs, external effects, ambiguous continuation and general
alignment, and bounded ownership of generated nested histories. Concrete world
models may make one of these more useful than parameter-dependent lengths.
Broader arithmetic work remains explicitly deferred. Preserve the ordinary
normalization path and the D109-D111 identity, waiting and retention guarantees
when any of these capabilities is developed.

## D112 — Astronomy histories and simultaneous populations (2026-10-23)

**Decision.** Replace the old galaxy T-list of solar systems and solar-system
T-list of `star, planets` with histories of explicitly named S-state models.
`galaxy-state` contains a solar-system population; `solar-system-state` contains
star and planet populations. Temporal succession is at the owning object's
level, and its simultaneous parts remain within each state. Generic population
sizes are open; the general solar-system model permits several stars. Remove
the arbitrary minimum population from the former galaxy declaration.

World commit `b8e7b1c` owns these definitions in
`public/Nature/Space/Space.pr`. `KernelKB.pr` imports them through the existing
Nature tree rather than retaining a conflicting second set of definitions.
`public/Nature/Space/Sol.pr` describes Sun, Mercury, Venus, Earth, Mars, Jupiter,
Saturn, Uranus, Neptune and Sol-System. The supplied Sol state contains one star
and eight planets. The current inventory is sourced from NASA's
[planet overview](https://science.nasa.gov/solar-system/planets/); no new empirical
formation dates, orbital measurements or motion equations are introduced.

World correction `5d59228` distinguishes the general models above from named
individuals (D113). Sol.pr associates each body with its name through `^name`,
then Sol's supplied state references the same Sun and planets through `~Sun`,
`~Earth`, etc. PublicKB similarly names one Milky-Way and one Andromeda, then
references them in a simultaneous galaxy population. Its supplied Milky-Way
state references the named Sol-System. There are no `#Earth`, `#Sun` or other
individual-body templates, and no `known-galaxies` wrapper definition. The
existing broad Milky Way start constraint is retained on the named individual.

Earth's tiny history supplies two local orientations, `(0,0,0)` and `(0,0,1)`
radians in a chosen frame, and an open future. No elapsed time, formation date,
location, orbit or rotation rate is asserted. Both states belong to the single
Earth occurrence inside Sol, rather than introducing two Earths. These local
positions do not assert a shared time step for Earth, Sol and Milky Way.

**Validation and next evidence.** World's `tests/check_astronomy.py` checks the
authored S/T hierarchy, inventory, absence of individual word definitions and
twelve `^name` associations. The real Proteus parser passes all four source
checks on KernelKB, Space, Sol and PublicKB. The acceptance fixture now has
14 cases, retaining the original intended scalar values and using `~Earth`
and `~Sol-System` to resolve individuals. The external-name lookup control and
external-field parser case pass. Three individual-name cases report `Named
value has no available definition`. Seven actual Earth/Sol reads stop during
context loading at that diagnostic, before their queries execute. Two finite
history controls load only the generic astronomy prerequisites, independently
reporting `Named list template needs an occurrence-width proof`. The runner
returns nonzero for these 12 failures. No fallback or weakened expectations
make the model appear executable.

The corrected model identifies individual-name association and contextual
resolution as an earlier prerequisite than the inherited-history/layout gaps
seen with the previous template-based data. Basic `~name` property lookup is
already supported; resolving a named bearer must use the ordinary resolution
and occurrence relationships, rather than adding astronomy-specific dispatch.
The symbolic World bootstrap and general temporal rooting remain separate
known prerequisites. Dedicated production expansion and arithmetic changes
remain paused; this increment changes models and acceptance cases.

The earlier complete Proteus run at this engine implementation retained the
same 24 failing names across 657 tests. The focused resolution baseline is 0/2;
the name baseline is 1/3, retaining the existing expanded-name/reference mismatch.
No engine source changed in this correction, and the full suite was not rerun.
An isolated Slipstream run reads the final fresh shared World sources, visibly
renders both represented Rubix states and navigates 0 -> 1 -> 0, returning to
the same index-0 occurrence. There are no cursor/display errors, and shutdown
exits normally. The existing open-source span-alignment diagnostic remains.
This is consumer regression coverage, not proof of astronomy normalization.
Evidence is in `/tmp/proteus-individual-names-20261023/`.

## D113 — General definitions and named individuals (2026-10-23)

**Decision.** The namespace has two distinct sources: `#` word definitions for
generalization, and names associated with individuals through `^name`. A name
association can be a `^name=Bob` field in a description. It need not be expanded
into an explicit spelling/pronunciation record in the simple world model.
`^name` establishes the external association; `~name` looks up the name
relationship. Resolving `~Bob` identifies its bearer through contextual
resolution. A name value and the individual carrying it are different values.
An individual reference must retain occurrence identity, including the same
history and facts learned through other references.

**Reason and rejected alternative.** Writing `#Earth = planet:{...}` gives Earth
a reusable template, which can create new occurrences when applied. Adding name
records to those occurrences does not repair the distinction. World commit
`5d59228` replaces that use in `b8e7b1c` with individual name associations and
resolution references. It also removes the wrapper whose only purpose was to
provide `%self` paths for those redundant associations. The single-token names
`Milky-Way` and `Sol-System` remain explicit; no space/hyphen alias rule is added.

**Boundary.** The parser accepts the external field and the engine supports a
basic external `~name` lookup. The new word-valued name, bearer lookup and shared
fact cases still fail; the accepted naming semantics are not complete merely
because the source parses. Naming scope, collisions, multiple bearers and
richer name metadata are not settled by this example. Future implementation
must compose the ordinary relationship and resolution machinery, preserving
qualification, context and occurrence identity. No special individual-definition
syntax, second identity store or old-solver fallback is introduced here.


## D114 — Unified template and individual bindings (2026-10-24)

**Decision.** Supersede D113's second naming mechanism with a single scoped
catalogue. A declaration binds a reusable template or an existing occurrence.
`#planet` reads a template; `planet` applies it; `#planet.listSpec` reads its
immediate state model. `#kind=#balloon:{color:'red'}` constructs a refined model
without instantiating it. A direct cursor RHS, `#Earth=%ctx.planet`, binds the
selected individual; `%Earth` is its explicit new-cursor reference. Parameterized
headers remain templates, including bodies that consist of a parameter cursor.
A template alias without a new header signature inherits its prototype's roles.

Bindings are immutable once established. Their values may describe histories,
but the bindings themselves do not have T-lists. Existing infon immutability
and ordinary checked publication govern new facts; no mutable-name history or
special replacement operation is added. Conflicting facts and rebinding reject
without publishing names, values or recency from the failed request.

The existing usage decorations remain on each binding. First tag means language;
the current locale compatibility check filters it. Later tags are retained and
compared as normalized sets for collision detection. Different language, model-ID
or usage-qualified declarations can coexist. Selecting among multiple applicable
meanings remains unsupported. Tags do not decide whether a value is a template
or an individual. An alias keeps its own header decorations; its source declaration remains
unchanged, and the prototype supplies the inherited parameter signature. No noun category is inferred.

**Scope and implementation.** Parsed lists carry lexical scope metadata. Ordinary
nested lists introduce scope; transparent embedded lists reuse the enclosing
scope. A per-name weak syntax index finds lazy local declarations without
repeated traversal from the beginning of an authored list. Runtime local bindings
are keyed by their owning occurrence; shared template syntax is never a runtime
environment. Definition relationships retain their original declaration binding
and lexical context through header probes and structured correspondence.

Initializers use ordinary normalization and its waiting/cancellation lifecycle.
A bare individual initializer requests a reference without eagerly normalizing
its whole lifetime. Explicit initializer constraints use ordinary checked
normalization. Cursor syntax leaves size unknown, including when its attached
constraints are evaluated as a value description; a default zero size must not
create a spurious endpoint constraint. Stored aliases retain qualified source positions; normal source
relationships acquire their values and stage checked facts back to the referent.
Exact reference wrappers do not register a second active semantic occurrence
for the source syntax: their source frame owns cycle detection, while wrapper
list requirements and navigation coordinates remain in place. A weak reference
from the stored representation avoids a backwards ownership cycle; the catalogue holds the durable selected occurrence. No second solver,
independent value cache or old-solver fallback is involved. Context wrappers
carry their actual source POV, and top-level assertions update request-local
recency in source order before atomic publication. Agent supplies its interaction
context through the WorldManager interface; context access and parser
continuation share the model lock, without caller writes to graph internals.

Authored local environments currently remain with the Agent. A declaration under
a demand-generated occurrence reports unsupported: retaining an environment per
generated state would defeat bounded temporal retention. General collection of
static environments, generated-scope retention and additional asynchronous
session-recency policies are later work. This increment claims no general
linear bound for ambiguous inference.

**Related correspondence fixes.** An open unordered record with a finite set of
unique named fields can still occupy one outer S-item without a closed field
layout. An unconstrained remainder imposes no constraint on an extra represented
field. These proofs reuse ordinary matching and preserve the existing unsafe-
absence controls. Record-field merging must not consume either side's listSpec
or retained tail requirements; those continue through ordinary correspondence.

**Migration and limits.** World commit `ac5ff75` uses one temporal definition
per astronomy model
with an inline S-listSpec, twelve `#Name=%ctx.type` individual bindings and `%Name`
references. The tiny Earth history and inventory are unchanged. `^name` has no
special namespace implementation to preserve: it remains generic external data,
just like other `^` properties. Removing its naming role and migrating clients
avoids a special parser ban and preserves existing property fixtures. Arbitrary
quoted phrase assembly, metadata writes, temporal conversion and overload
selection remain deferred; immediate `.listSpec` inspection is supported.

**Validation.** Focused language cases and ordinary CodeDog checks cover parsing,
refinement, inherited parameter roles, decorated collisions, lexical shadowing,
separate applications, read-only declarations, stable occurrence identity,
shared writes, failure atomicity, streaming readiness and cancellation. The final
ordinary CodeDog regeneration and optimized TestProteus build pass.
All six compiled naming checks and 25 language cases pass. The full run has
24 failures across 688 cases, with exactly the same failing names as the fresh
24/657 baseline. Parser negative controls now use malformed cursor/tag syntax:
unknown `%name` and prefix template reads are valid syntax in this increment.

## D115 — Concrete named construction and global participants (2026-10-25)

**Decision.** The user confirmed that Earth may be named inside Sol's inventory
while remaining globally accessible as `%Earth`. A reusable template supplies
constraints true of its applications; an individual initializer can supply its
own facts and history. Later identities and paths constrain that same individual.
Temporary assumption names remain deferred.

An ordinary typed initializer, `#Earth=planet:{...}`, constructs an individual.
`#planet=#{...}` explicitly constructs a template value, while `#other=#planet`
reads and aliases that template. The binding retains one resulting occurrence, and an inline
binding contributes a reference to that occurrence as its list member. Nested
individual constructors and aliases authored inside a concrete named initializer
publish in the existing global catalogue. Initializers, including declarations
inside its listSpec, are checked through ordinary frames before publication.
Repeating that inventory across states reuses its original individuals rather
than rebinding their names. Required identity bodies use the same rule. Shared
template bodies remain opaque to this declaration scan; applications keep their
local bindings and never export a participant merely because it is constructed.

The constructed occurrence has its own structural root, plus a captured lexical
context for name lookup and the existing parameter bindings. Treating the
declaration as its structural parent gave list/history lookup incorrect
coordinates and let ancestor publication reach a declaration as data. The binding
member borrows the initializer's retained description through the existing
reference/publication path, preserving incomplete open histories without copying
or expanding an unrequested tail. The finite authored declaration scan visits
each syntax node once per initializer, skips shared model bodies, and does not
enumerate virtual members. Generated names retain the existing retention boundary.

**Alternatives and compatibility.** Moving every name outside Sol or requiring
an outer alias would make this authored model unnecessarily indirect. Exporting
all names in arbitrary template applications would collide across instances.
The user rejected a compatibility distinction based on how the source model
was declared. Older reusable typed aliases are migrated to explicit template
references in models, generators and tests; ordinary applications consistently
construct individuals. Literal definition bodies and parameter headers retain
their template meaning. Semantic test expectations remain unchanged apart from
printed syntax where the source spelling changes. No
noun category, mutable binding, second catalogue or solver fallback is introduced.
Quoting a complete decorated body uses grouping, for example
`#Holder=#(thing:{}^measure={value:7})`; writing the property after a bare
template reference would instead address template metadata. The existing typed
external-association projection control retains its semantic expectation.
Lookup prefers the nearest lexical scope and then globals. The older
`sortResultsByScore(results, scopeID)` hook in ModelManager is a TODO, including
on `proteus3b`; conceptual-distance ranking is not an implemented guarantee.

**World boundary.** Sol's inventory remains before `|`, constraining its lifetime.
One S-list member after `|` contains `%Earth^T={T ...}` for Earth's finer history
over that Sol state. The authored checker now recognizes explicit templates and
nested constructors. Parser success does not establish temporal conversion: the
seven existing astronomy runtime failures now report that `^T` is unimplemented.
Their intended expectations remain unchanged. General temporal-view conversion,
open-history alignment, morphology and temporary assumption scopes are not added
by this naming change.

**Validation.** The optimized CodeDog regeneration/build succeeds. All thirteen
new language cases and both new compiled identity/scope checks pass. The full
suite has **24/703** failures, with exactly the same failing names as the
**24/688** baseline. Fifteen migrated source files pass parsing. Authored
astronomy checks, four astronomy parser cases, three Rubix geometry/specification
checks and generator reproducibility pass. The seven of fourteen astronomy
runtime failures remain explicit at temporal-view conversion. Shared-library
consumer and visible Slipstream rendering validation were not performed for
this naming change.

The actual World authored-structure check and all four source parser cases pass.
All five naming controls and both finite-history controls pass. Seven actual
Earth/Sol reads retain the open-source span-alignment failure during context
loading, before their queries run. All intended scalar values remain unchanged.
The separate optimized shared-library build passes, exporting
`proteusGraph_abi_bbf28e59a70aef609605`. Slipstream regenerates and builds against
that interface. An isolated real GUI run with the current World sources visibly
renders both Rubix states, navigates 0 -> 1 -> 0, and returns to the same index-0
occurrence. All three screenshots were inspected. There are no cursor/display
errors and shutdown exits zero; the existing open-source alignment NRMERR remains.
This is consumer regression coverage, not proof of astronomy normalization.
Generated C++ was used only for diagnosis; all accepted changes were ported to
CodeDog and regenerated. Evidence: `/tmp/proteus-unified-names-20261024/`.

## D116 Represented discrete temporal views (2026-10-25)

**Request.** Implement the first `^T` / `^S` execution increment for explicitly
represented discrete histories using ordinary normalization, retaining identity,
temporal support, waiting and durable writes. Whole/part alignment is deferred.

**Representation and scope.** An explicit history's `^T` retains its existing
occurrence. A represented member's `^S` retains that member and a support witness
containing its original state occurrence and lifetime history. Its `^T` supplies
an ordinary one-member T-list window whose member references that occurrence.
The wrapper owns sibling links, not a duplicate semantic state. Equal-valued
states have different supports; independently requested windows of the same
qualified occurrence have the same semantic position. Proof reuse additionally
requires the original binding environments. There is no invented timestamp or
duration and no ordinal alignment between independent histories.

`WorldTemporalViews.dog` supplies the support provider and the conversion adapter
called by `pathStep`. Conversion and index continuations share the existing path
consumer, and reference demands may request either view. The virtual graph's
boundary provider redirects a window to its selected state. Its temporal-parent
provider returns the lifetime; it does not install the lifetime as the wrapper's
structural parent. Doing that would incorrectly apply a history's state listSpec
to the window as though it were another state. Embedded storage is transparent
within an established temporal level; ordinary nested histories remain separate.
No implicit projection from a record field to that field's lower-level history
is inferred. A foreign lifetime encountered in another subject's temporal state
reports unsupported until support correspondence can establish the right span.
Direct `^S` on an unselected history also reports unsupported, even if its current
stored prefix happens to contain only one member.

**Ordinary acquisition and writes.** A window member uses the common reference
member path. Normalization previously rejected reference aliases unconditionally
as relationship operands; represented list operands now enter the existing
reference acquisition path, preserving source context and parent requirements.
No new transition evaluator, traversal matcher, parse wait registry or producer
is added. Continuation constraints are ordinary relationship work; a checked
window write maps its one corresponding member back through `stageOccurrence`.
Existing transactions reject contradictions without changing a known state or
its predecessor. Source permissions remain applicable. A published view retains
its support independently of the creating request, and its state references
resolve back to the original occurrence. Retention evicts acquired values, not
asserted writes or occurrence/support identity.

Window cache proofs also capture the existing source-state scope proof. The
same scope validator checks structural ancestry and that semantic dependency;
a checked source write invalidates a previously acquired window. Observing a
semantic dependency lazily allocates a pure publication token at its source.
The existing successful-publication ancestor notification replaces that token,
including for descendant changes which leave the record header intact. Scope
proofs compare the token alongside header evidence. This adds no global epoch,
subscriber list or reverse graph traversal; notification follows the ancestry
already visited for durable cursor writes. Unobserved occurrences allocate no
token. Proof metadata remains non-owning and introduces no model/cache cycles.

**Cost and alternatives.** Creating a state window allocates one header, one
reference member and a support witness; it does not enumerate the lifetime or
acquire sibling values. Classification and scope checks follow the existing
context/layout providers and ancestry. It does not retain every generated value
or build an index for the lifetime. The input history itself is already explicitly
represented. Value acquisition and matching retain the existing normalizer's
costs; arbitrary alignment is not claimed linear. Merely toggling `timelike`,
copying a snapshot into an unrelated singleton history, or placing lifetime in
structural ancestry would lose support/identity or apply the wrong constraints.

**Numeric construction.** The new window extent uses `FlexNum("1")`. Assigning
integer literal `1` selects the existing precision constructor and produces zero;
this local use is corrected without beginning the deferred arithmetic redesign.

**Validation.** Final optimized CodeDog regeneration/build succeeds. All **21**
new language fixtures and **five** ordinary CodeDog runtime checks pass. They
cover scalar/record paths, repeated conversions, independent nested levels,
embedded storage, inherited T context, parameters, named states, boundaries,
source listSpecs/overlays, parser waits and cancellation, session-independent
published windows, cache invalidation after descendant writes, durable writes,
rejection atomicity and predecessor isolation. The existing parser execution
staging check now asserts the remaining unsupported boundaries, including an
external lifetime inside literal and definition-backed T contexts. Existing
`.tst` expectations are unchanged.

For already selected positions in histories of 16, 64 and 256 members, each
window request creates **two frames**, takes **three queue steps**, reads **zero
relationships/positions**, allocates **one window/reference member**, and leaves
no input subscription. These are conversion costs after occurrence selection;
they do not assert constant-time indexing or general alignment.

The complete suite reports **24/729** failures, with exactly the same failing
names as the committed **24/703** baseline. The shared-library build succeeds.
Slipstream regenerates against ABI `proteusGraph_abi_11c9d79bf1ec1f845f76` and
builds successfully. An isolated real GUI run visibly renders the cube before
and after next/previous navigation; all three captures were inspected. There
are no cursor/display errors, and normal window closure exits zero. The known
World-load `Open source correspondence needs span alignment` error remains;
this increment does not claim Sol/Earth whole/part alignment. Consumer source
files and World sources are unchanged. Evidence:
`/tmp/proteus-temporal-views-20261025/`.

## D117 Part views within represented temporal states (2026-10-25)

**Request and increment.** Continue D116. The first whole/part correspondence is
provided by explicit S-containment: `system@[2]^S.part^T` views the original part
over the containing represented state's support. This does not align separate
histories. Several Earth states within one Sol state remain a subsequent case.

**Representation.** `WorldTemporalSupport` distinguishes `state` (the original
viewed occurrence), `extent` (the represented temporal state establishing its
support), and `history` (the subject's lifetime, when established). A temporal
member has its own extent and lifetime. An S-part borrows its containing state's
extent; containment does not establish that part's lifetime. The temporal-parent
provider returns no established lifetime for this case. Returning the whole's
history would identify different subjects; constructing a lifetime by collecting
same-named fields would presume persistence and alignment that the model has not
established. Both alternatives are rejected.

**Composition.** The ordinary layout provider classifies containing scopes.
Traversal stops at the nearest T-level or an existing selected support, and
respects constraint-root boundaries. Embedded storage is transparent; ordinary
S-list nesting retains its structural and lexical scopes while sharing time.
A nested T-list keeps its independent level. No value comparison, sibling index,
field spelling or nominal type is used as evidence of cross-history alignment.
The single-member T-window continues to reference its original source, and its
S-view retains that occurrence. Published S-views and reference members retain
the support witness when resolving aliases. Window identity compares occurrence,
qualified context and extent; equal values or shared boundaries alone do not
identify separate parts.

**Reads, writes and cost.** Both view boundary requests use the represented
extent. Part acquisition still receives enclosing listSpecs and overlays through
ordinary normalization. Parser waits remain on their existing request; cancelled
requests publish nothing. Window writes use the existing checked occurrence
staging and publication path. The D116 source-scope cache proof already includes
the containing S-context, so no new cache, invalidation mechanism, producer or
subscription registry is needed. Establishing a view reads only its source and
containing headers, proportional to containment depth. It allocates one support
witness and a one-reference window, independent of unrequested history length.
This is not a constant-time field selection or general alignment claim.

**Validation.** The maintained CodeDog test target regenerates and builds
successfully (269.17 seconds). All **13 new language fixtures** and **five new
ordinary CodeDog runtime checks** pass; the temporal-view fixture file now has
34 passing cases. Coverage includes nested and embedded S-parts, inherited T
context, independent nested histories, parameter forwarding, named and published
views, shared boundaries across requests, structural-neighbour and constraint
scope, pending ancestor headers and overlays, cancellation, cache eviction,
durable writes, contradiction atomicity and sibling/predecessor isolation.
The write test uses `%?` for an independently constrained later field; `_` would
correctly preserve its known predecessor and reject a conflicting assertion.

For already selected parts in represented open histories of 16, 64 and 256
states, each view reads **three headers**, creates **two frames**, takes **three
queue steps**, reads **zero relationships/positions**, allocates **one reference
member**, and leaves no input subscription. The complete suite reports
**24/747** failures with exactly the same failing names and diagnostics as the
D116 **24/729** baseline. Existing language fixture expectations are unchanged.
The optimized shared-library build also succeeds (187.33 seconds).

Slipstream regenerates and builds against ABI
`proteusGraph_abi_f1f313405654cdce9df8` (113.03 seconds). An isolated real GUI run
visibly renders the cube before and after next/previous navigation; all three
captures were inspected. No cursor/display errors occur, and normal window
closure exits zero. The known World-load `Open source correspondence needs span
alignment` diagnostic remains. Consumer source and World models are unchanged.
Evidence: `/tmp/proteus-part-views-20261025/`.

## D118 Retire legacy selection bookkeeping assertions (2026-10-25)

**Choice.** Keep the eight compiled selection cases reviewed against the
24/747 baseline, but remove requirements that normalization populate the old
`IdentityRegistry.selectionReferences` and `selectionRequests` indexes, emit a
particular repetition-materialization identity event, leave the identity store
empty, share result/source `pItem` pointers, or populate `POV.viewMap`. These are
implementation choices of the previous engine, not requirements on its
replacement. No production implementation or language fixture expectation
changes in this cleanup.

**Retained behavior.** Direct and ordered field reads still return `b:2` and
retain the original selected occurrence and containing list. Positive index,
first and last reads retain their original source POVs; a positive span returns
exactly `{20 30}` and retains both original source positions and context. The
returned `WorldRequest` retains status, result and source after another request.
Typed sugar and the explicit intersection must both return the final logical
`minute:{4 5 6}`, preserve the six supplying seconds, and retain the original
selected source window. The assertions use the current request/provenance
contract in the design's “Path reads and writes as correspondence consumers”
section. Exact source occurrence identity remains a semantic requirement;
result allocation and old reverse indexes do not.

**Reason and alternatives.** Deleting all eight cases would discard required
selection coverage along with obsolete machinery. Restoring registry writes or
`viewMap` aliases would couple callers to the retired representation. The tests
instead retain their expressions and semantic checks through `WorldRequest`.
The four passing tests of explicitly invoked registry helper APIs are outside
this cleanup. A typed window whose values are correct but whose original source
positions are missing must remain an active failure, rather than being reduced
to a value-only assertion.

**Validation.** `codeDog Proteus.Lib.dog` regenerates and builds successfully
(254.42 seconds). The reference-registry group passes **11/11** checks. Both
typed selection expressions return `minute:{4 5 6}` and preserve their six
supplying values, but subsequent public `WorldManager.select` requests do not
retain all original source-second occurrences and context. The typed-selection
case therefore remains an active semantic failure with a specific diagnostic;
no replacement `viewMap` requirement or fixed typed-provenance container layout
is imposed.

The full protected run reports **17/747**, down from **24/747**, removing
exactly the seven obsolete registry failures. The default run remains
**16/509**, with all 16 failing names and diagnostics identical to the baseline
and to the full run. All eight compiled case registrations remain. No new
failing names appear. Commands use `-T 3`; the printed counts were checked
because the harness exits zero despite failures. Evidence:
`/tmp/proteus-selection-test-cleanup-build.log`,
`/tmp/proteus-selection-cleanup-{registry,typed,all,default}.log`.

## D119 Review remaining language failures and retire obsolete snapshots (2026-10-25)

**Scope and authorization.** The user requested review of the remaining 16
language failures and work on the low-hanging fruit. After the fixture-protection
rule in AGENTS.md was identified, the user explicitly approved updating the six
verified obsolete output snapshots and adding focused behavior checks. This is
a scoped exception for those six expectations; it does not relax the rule for
unsupported or incomplete behavior. Inputs and registrations stay intact.

**Review.**

| Cases | Finding and action |
| --- | --- |
| `name/reference/externalProperty` | The old snapshot expected an unresolved `Morgan` token. The asserted external property has acquired spelling `Morgan` and pronunciation `mor`; update that property's snapshot to the expanded name record. Preserve the subsequent standalone `Morgan` check. |
| `cube/getLstSpec` | The state template contains an embedded `thing` with unknown logical extent. The current output explicitly prints that unknown size. Preserve the temporal/open listSpec and embedded member in the behavior check. |
| `search/adj1` | The first matching record is Bob. Its color has acquired blue's hue 4 and the inherited saturation 5; brightness remains unknown. Update the old unresolved `color = blue` snapshot without changing the selected record or values. |
| Three `unit/day/fromMinutes/read*Hour*` cases | The source contains complete three-second minutes. Both selected minutes now finish; the old snapshots retained listSpecs and open tails on already supplied members. Check logical hour/minute types, both minute members, all six seconds and exact finite output extent. |
| Three `user/*` cases | The shared model treats literal screen positions, empty member names and a placeholder title as overridable defaults. They are ordinary constraints. Correct schema fields to unknown numeric/string values while preserving actual instance data. The isolated corrected model then reaches the existing unsupported open-source alignment boundary; keep all three language expectations and failures active. |
| `merge/dots/align4b` | Ambiguous open-source alignment is explicitly deferred by D04A. Keep the fixture and failure. |
| `write/openNegativeLast` | The endpoint is unknown. The current result retains the pending write expression; the fixture prints only the source list. Do not discard the write or change this expectation without checking the pending-request and source-preservation contract. |
| `rubix/sparseNestedContinuation` | Sparse typed nested continuation remains unsupported on this path. Keep the expected cube data and failure. |
| Two `sparse/implicit` / `sparse/guard` cases | The request remains expressed instead of producing the demanded sparse member or the fixture's generic unknown. These need occurrence, alignment and no-skip checks; unchanged printing alone does not establish success. Keep active. |
| Two `world/load` cases | The symbolic kernel has an explicit unresolved size expression, unlike a bare unknown size under D02F. Its `world` application remains unresolved. The `wordDerefed` assertion is an old implementation detail, but removing it would not establish a list-valued world. Keep the bootstrap failures. |

**Model evidence.** The first rejected user-model target is `yPos:100`, while
the task-list schema fixes `yPos:90`. Replacing empty member strings alone leaves
that failure. Replacing the schema positions, member strings and placeholder
title with unknown fields exposes `Open source correspondence needs span
alignment`. No engine change grants literal default/override behavior. Focused
ordinary CodeDog controls require unknown schema fields to accept supplied data
and conflicting literal strings, titles and coordinates to reject atomically.

**Alternatives.** Restoring the old partially expanded output would retain
redundant work and hide already acquired facts. Merely deleting the six cases
would lose printing coverage. Updating their snapshots alongside independent
value/type/template checks preserves that coverage. Eagerly bypassing failed
world loading, dropping pending writes, or replacing unsupported results with
old-solver output remains prohibited. No production normalizer changes are made
in this increment.

**Rubix follow-up.** The working application uses the current World cube model
with explicit `parts.edge-cubes` and face-slot relationships. The historical
`rubix/sparseNestedContinuation` fixture uses a different model and implicit
`edgecubes` collection lookup; it is not the application's rendering path. Keep
current model/geometry regressions and generic template semantics distinct from
that deferred sparse/morphology requirement. A separate diagnostic run of
`rubixTransitionTests.tst` reports **13/17** failures, before its affected queries
run, at named-template correspondence or cyclic name binding in those historical
fixtures. This suite is not included by `defaultTests.tst`, and its expectations
are unchanged. These results are not regressions introduced by this cleanup.

**Validation.** `.tst` files load at runtime; the six approved snapshots pass
without rebuilding. The CodeDog regeneration is required for the four added
compiled behavior checks. The final build succeeds (261.60 seconds), all four
new checks pass, and the full suite reports **11/751**, down from **17/747**.
Default fixtures report **10/509**, down from **16/509**. Exactly the six approved
failing names disappear; there are no new failing names. The three corrected
user fixtures change only their setup diagnostic from contradictory scalar
values to unsupported open-source alignment. Every other retained failure's
diagnostic is unchanged. The separate typed-unit source-provenance failure
remains active.

Current World geometry checks also pass: 26 physical cubies, 54 transformed face
slots, nine outward stickers per color, 12 turn relations, 24 proper frames,
108 directional transfers and four-turn identities. These are source-model
checks, not a new visible Slipstream validation. Only the six approved snapshot
expectations change; all fixture inputs, modes, resource paths, case names and
registrations are preserved. Evidence: `/tmp/proteus-low-fruit/`, with original
baselines in `/tmp/proteus-low-fruit-baseline-{default,all}.log`.

## D120 Preserve partial requests in two legacy output snapshots (2026-10-25)

**Scope and authorization.** After reviewing the remaining ten language
failures, the user approved working on the pending negative write, the
nonaligning minute guard and the finite sparse composite read. The first two
are result-contract corrections backed by ordinary CodeDog behavior checks.
Their inputs, registrations and semantic requirements remain unchanged. This
does not authorize converting an unimplemented sparse read into a passing
snapshot of its unresolved expression.

**Pending write.** An end-relative write cannot identify its destination while
the endpoint is unknown. Keep `worldPartial`, publish no changes and retain
the entire update expression in the returned view. Printing only the source
would hide the still-required write. The focused check also verifies that two
normalization attempts retain the original prefix occurrences and open end,
and that a known endpoint accepts a matching assertion and atomically rejects
a conflicting one. Repeating normalization here checks preservation; it does
not introduce a reset/restart mechanism for live goals.

**Nonaligning unit guard.** A minute-sized skip does not fit the thirty-second
span followed by marker 303. The request stays partial without a proved source
occurrence. Retain the selector rather than publishing `_` as a replacement
answer. Check both read and write requests: neither may split the span, alter
its size or change the marker. An aligned sixty-second-prefix control must
still reach 303. These checks keep a blanket refusal from satisfying the guard.
This increment does not claim a general proof-of-no-match or a new rejection
policy for closed sparse patterns.

**Composite read remains active.** D042 makes a pure numeric `<_>` capture a
base-unit request; it is not an unconstrained list-valued wildcard. Consequently
the existing fixture's expected minute is not justified by that capture.
Temporary probes using `<minute>` and a direct index into the composite
capacity still reach the `Unit view needs a demanded sparse occurrence`
boundary. An unconstrained `<?>` probe reaches `Counted template needs bounded
predicate propagation`. Returning the stored minute recipe without a qualified
occurrence, treating base-unit offsets as stored composite indices, or deleting
the composite-gap guard would bypass unresolved identity and write-coordinate
requirements. Preserve the original fixture and failure until that capability
is developed with explicit source correspondence and sparse-cost checks.

**Alternatives and limits.** Dropping either pending expression to reproduce
the old display would discard relevant work. Broadly ignoring partial outcomes
in the harness would hide real failures. Keep exact output comparisons and add
specific status, source-preservation and successful-control checks instead.
No production normalizer or native bindings change. No library rebuild or
Slipstream rendering validation is needed for these test-contract changes.
The two `.tst` snapshots pass using the existing executable; regeneration is
needed only for the added compiled CodeDog checks.

**Validation.** `codeDog Proteus.Lib.dog` succeeds in 270.25 seconds. All six
`unit/fixtureContracts/` checks pass, including both new checks. Default fixtures
report **8/509**, down from **10/509**; the full suite reports **9/753**, down
from **11/751** with two new passing compiled tests. Exactly the two reviewed
names disappear, no new failing names appear and all retained failure
diagnostics are unchanged. The separate compiled
`unit/indexLowering/typedSugarMatchesIntersection` source-provenance failure
remains active alongside the eight default failures. Inputs, fixture modes and
registrations were compared against HEAD and preserved. Evidence, temporary
composite probes and build output are in `/tmp/proteus-next-fix/`.

## D121 World bootstrap requires a semantic list header (2026-10-25)

**Scope and decision.** Keep `world/load/kernel` and `world/load/publicKB`.
They cover kernel imports, construction of the Agent's world occurrence and
subsequent public-document loading. The user requested fixing these failures
and reviewing whether the coverage was obsolete. Their language inputs and
expectations remain unchanged. The obsolete requirement is in
`TestProteusCore.initializeWorldFromKernel`: it demanded a literal list in the
occurrence's storage and the internal `wordDerefed` flag after ordinary value
normalization.

The current virtual-list interface can establish a named temporal list's
semantic header without materializing its value or completing its extent.
After initialization, explicitly reject failed or unsettled initialization
statuses, then use the existing `WorldManager.acquireHeader` request. Require
that header request to complete and establish a list. Keep the initialization
and header handles separate: completion of the header request does not complete
the original world-value request. Missing names, scalar worlds and semantic
rejections must still fail bootstrap.

**Why the tests remain useful.** Slipstream's current startup waits for its
kernel stream, creates and normalizes a `world` occurrence, then loads public
knowledge. It explicitly permits that occurrence to remain partial. The test
helper additionally verifies a usable list header; requiring the world's raw
storage to contain a fully interpreted list imposes an older representation
contract. The synthetic finite-public fixture still checks actual `%W` member
access and a public declaration depending on a kernel-relative import. The
symbolic-public check verifies its document's supplied value and continued
access to declarations imported by the sibling kernel. These are current
loading behaviors, not old scheduler or cache assertions.

**Symbolic size remains required work.** `*(20000+_)+{T epoch|...}` retains its
entire explicit size expression, open temporal structure and epoch listSpec.
Ordinary world normalization remains partial. A separate request requiring
size also stays partial and publishes nothing. Header acquisition publishes
nothing and preserves its source occurrence. This refines D119's classification
of the two failures: deleting the flag check alone was insufficient, but the
existing virtual header proof establishes the needed structure without solving
or erasing the symbolic extent.

**Alternatives and boundaries.** Deleting the tests would remove useful startup
coverage. Substituting a finite size or dropping the expression would change
the world model. Merely accepting every partial normalization would also admit
an unproved or non-list world. A new solver rule is unnecessary because the
semantic header demand already exists. No production normalizer, native
binding, world asset or Slipstream source changes. These synthetic tests do not
establish that every real PublicKB rule or visible consumer renders correctly.

**Validation.** `codeDog Proteus.Lib.dog` regenerates and builds successfully in
273.79 seconds. All three `unit/worldLoad/` checks and all three original
`worldLoadTests.tst:` fixtures pass. Defaults report **6/509**, down from
**8/509**; the full suite reports **7/756**, down from **9/753** with three new
passing compiled checks. Exactly `world/load/kernel` and `world/load/publicKB`
disappear from the failure lists, with no new failures or changed diagnostics
in retained failures. The independent typed-unit source-provenance failure
remains active. Every `.tst` file and world asset is unchanged. Evidence:
`/tmp/proteus-world-load-{baseline,compiled,fixtures,default-final,all-final}.log`
and `/tmp/proteus-world-load-build-final.log`.

### D122 A bare open source constrains the list header without aligning members

**Model-driven increment, 2026-10-25.** The three retained `user/` fixtures first
fail while loading `Resources/user_3.pr`. The failing relationship is the
board's populated `data` list against its schema's `data:{...}`. The populated
list contains pending nested task-list requirements, so D03P's checked-layout
precondition rejects it before any query runs.

The anonymous reduction is `{{_| _ ...}| {} ...}={...}`. The left side alone
is a valid partial result with an unresolved nested requirement. A bare open
source supplies no member, endpoint or future-member predicate to align with
it. Proving that header relationship therefore does not depend on finishing
the target's children. The target's partial status and obligations must remain.

**Rule and implementation.** For a represented list target, a fully checked
ordinary source with only an open remainder contributes its nominal and list
type constraints through the existing merge operation. It contributes no
positional correspondence. The source must have no represented logical
members or open embedded spans, explicit extent, temporal/unordered decoration,
listSpec, future-member requirement, pending requirement, comparison,
contextual premise or retained relationship. Ordinary name, qualification and
parameter-binding checks still run. Successful discharge preserves the
target's sequence, endpoint knowledge, occurrence paths, listSpec and all
pending member work. Source POVs remain borrowed and unchanged.

The same proof avoids reverse endpoint projection for a closed target and
single-gap scanning for an open target. It never enumerates a symbolic extent,
closes an open tail or marks a pending child complete. A genuinely constrained
source continues through existing correspondence and its explicit boundaries.

**Reason and alternatives.** General ambiguous alignment is unnecessary for a
source that has no positional constraints. Relaxing D03P's representability
precondition globally could accept unsettled placement evidence. Discarding a
source merely because it has no stored members could lose its template,
endpoint or retained constraints. This guarded theorem uses the common
relationship continuation and staged publication; it adds no second matcher
or model-specific path. General two-open-list ambiguity, multiple-gap
alignment and later streamed-link arrivals remain separate Stage 5 work.

**Cost and lifecycle.** The source proof inspects checked constant-size header
and sequence summaries. It creates no member pairs or materialized tail
positions. Reading the source and completing any source prerequisites still
uses normal request scheduling and local parser waits. Cancellation retains
ordinary atomic publication behavior.

**Next exposed model obligation.** With the alignment blocker removed, the
unchanged user fixture reaches a required `kanban` versus `terminal` identity
and rejects it. The second board's `data` list declares a `terminal:{...}`
listSpec while explicitly containing a `kanban:{...}` member. No definition
establishes their nominal compatibility. This is distinct from sparse
alignment; removing name checks would violate the accepted nominal contract.
The failure was traced at the returned required merge, not inferred from the
diagnostic text alone. The user authorized allowing both member types. The
shared listSpec now has anonymous common `properties` fields and open `data`;
each member retains its own `kanban` or `terminal` identity and its own nested
data schema. Instance data and the original query inputs and expected outputs
are unchanged. This permits loading and makes `user/getUser3` pass.

The other two user fixtures now reach their queries and expose independent
composition gaps. The small expression
`*2+[{properties:{member:'Bruce'}} {properties:{member:'Tiffany'}}].properties.member`
is unsupported, while its `@[2]` form reads the expected field. A diagnostic
`@[2]` version of the real user read likewise returns `Tiffany`, but its write
does not persist to the original source occurrence. Neither query is rewritten
to hide these boundaries; `user/getNth` and `user/setNth` remain active.

**Validation.** Four ordinary CodeDog tests and four language fixtures pass.
They cover the reduction, preserved occurrence/source identity and pending
requirements, multiple target gaps, a billion-member declared extent, required
contradictions, constrained/qualified sources, parser continuation, cancellation
and unrelated-input silence. At 16/32/64 pending target members the requests
use 70/134/262 frames, 107/203/395 queue steps and 20/36/68 relationship reads;
all use zero member pairs and one sequence visit. The new header contribution
stays within constant additional work relative to each target-only control;
there are no subscriptions to the unknown remainder.

The regenerated test target passes **758/764**, leaving six active failures
(previously seven of 756). Defaults pass **508/513**, leaving five failures
(previously six of 509). Besides the two remaining user queries, the unchanged
failures are ambiguous `align4b`, the historical Rubix selection composition,
implicit composite-unit selection and typed selection source provenance.
No retained expectation was changed. The test build took 300.66 seconds and the
separate shared-library build took 204.96 seconds while running concurrently.
Evidence is in `/tmp/proteus-stage5-{compiled,fixtures,scaling,all-final,default-final}.log`;
source/query diagnostics are in `/tmp/proteus-stage5-{rejection,selection-probes}.log`.

The regenerated library changes the exported interface fingerprint. Slipstream
was regenerated and rebuilt against it (119.70 seconds); `ldd -r` then resolves
the canonical `SharedBuild/libproteusGraph.so` with no missing symbols. This
checks consumer build/link compatibility only. Interactive startup and visible
rendering were not exercised by this engine/fixture change. Evidence:
`/tmp/proteus-stage5-slipstream-build.log` and
`/tmp/proteus-stage5-consumer-link-final.log`.

### D123 Selected descendants retain open-tail templates during replacement

**Model-driven increment, 2026-10-25.** The `user/setNth` write changes
`member:'Tiffany'` to `member:'KTiffany'`. Its schema requires `member:$`, not
a seven-character string. The old literal supplies the discarded local size;
a size or literal explicitly imposed by a definition or listSpec remains a
constraint on the replacement. D047's destination checks are retained.

Two independent reductions expose the blockers. An inline intersection such
as `*2+[{properties:{member:'Bruce'}} {properties:{member:'Tiffany'}}]`
cannot previously serve as the base of `.properties.member`. The path now
asks the ordinary selection machinery for that base's occurrence before
applying the next path instruction, retaining the same request on waits.
Publishing the path result also clears the consumed intersection wrapper, so
the result prints and normalizes as the selected field rather than the old
bracket expression.

With `@[2]`, the write reaches destination constraint acquisition. An ancestor
schema supplies `data:{...}` or `data:{task:{...}| task:{...} ...}`. The second
instance member exists, but its corresponding schema position is in the open
remainder. The old projection treated that remainder as missing source data
and returned `Selected span needs more source positions` before publication.

**Rule.** For an ordinary parent requirement and an established nonembedded
target member beyond the represented prefix of a positive ordinary source
list, a root open remainder with no stated extent contributes its listSpec.
An absent listSpec contributes no individual-member constraint. A present
listSpec is a borrowed, read-only representation at the target occurrence;
its ordinary normalization and descendant projection still check values,
types, extents and pending relationships. The template's parameter binding
and the target's navigation context are retained. No source occurrence is
invented or appended to the open list.

The rule does not satisfy a query for an absent instance. It excludes
qualified relations, fixed or unresolved explicit extents, temporal and
unordered sources, pending source relationships and open embedded spans with
unsettled correspondence. Other retained parent requirements remain active.
The ordinary replacement path still stages all writes until the checks pass;
rejection or cancellation leaves the stored instance and schemas unchanged.

**Reason and alternatives.** Removing listSpec checks would accept invalid
numeric, fixed-width or literal-constrained replacements. Keeping the old
literal's width would incorrectly reject the allowed string update. Expanding
the schema's unknown remainder into stored members would fabricate instance
identity and turn a finite demand into unbounded work. Projecting the existing
template expresses the required member constraint directly through the common
correspondence and merge operations.

**Cost.** The source walk consumes its represented prefix once and projects
only the requested member's template. It does not enumerate the distance into
the open source remainder or request unneeded sibling values. Each inline
base retains one ordinary selection request; there is no reset or second
matcher. General ambiguous alignment remains outside this increment.

**Validation.** Three ordinary CodeDog checks and ten language fixtures pass.
The original `user/getNth` and `user/setNth` inputs and expectations pass
unchanged. A fresh indexed read returns `member:'KTiffany'` after the inline
write; the stored size is 8, the selected POV is unchanged, and siblings and
the borrowed schema retain their original values. Numeric replacement under
`member:$`, length 8 under `member:*7+$`, and a changed literal under
`member:'Tiffany'` all reject. Ordinary equality still rejects a conflicting
value. Parser completion continues the waiting replacement; unrelated input
does no work, and cancellation publishes nothing and removes the subscription.

At 16/32/64 represented target members, replacement uses 191/335/623 frames,
454/806/1510 queue steps, 59/107/203 relationship reads and 74/90/122
correspondence positions, with no subscriptions to the open remainder.

The regenerated executable passes **773/777**, leaving four previously active
failures: typed selection source provenance, ambiguous `align4b`, Rubix
nested selection and implicit selection in a sized composite
list. Defaults pass **520/523**. No retained expectation was changed and no
new failing name was introduced. The final executable build took 291.94
seconds; the shared-library build took 195.19 seconds. The three changed
generated methods match between the executable and shared-library targets.
Evidence: `/tmp/proteus-setnth-{compiled,fixtures-final,user-final,scaling,all-final,default-final}.log`
and `/tmp/proteus-setnth-{build-final,shared-build}.log`.

Slipstream was regenerated and rebuilt against the updated exported interface
in 132.71 seconds. `ldd -r` resolves the canonical
`SharedBuild/libproteusGraph.so` with no missing symbols. This verifies consumer
build/link compatibility; interactive startup and visible rendering were not
exercised. Evidence: `/tmp/proteus-setnth-slipstream-build.log` and
`/tmp/proteus-setnth-consumer-link.log`.

### D124 Typed selection retains source positions after completion

**Required behavior, 2026-10-25.** Both
`hour:{second| 1 2 3 4 5 6}@[-1]` and
`*(-1)+[<minute>] <~ hour:{second| 1 2 3 4 5 6}` already return
`minute:{4 5 6}`. A later public selection of each second must return the
original fourth, fifth or sixth source POV, with its original containing
context. D118 deliberately retained this assertion as a semantic contract.

**Cause.** Unit projection copied leaf descriptions into a synthesized group
and kept their source positions only in the execution request's `unitOrigins`.
`run` releases that execution state on completion. The published correspondence
pointed to the grouped value without its member mapping, so the next request
selected a copied leaf instead of the original occurrence.

**Choice.** Retain a per-container mapping from each demanded projected member
to its qualified `WorldPosition` on the returned position. The ordinary logical
layout walk consumes that mapping. A represented leaf's selection returns its
original source position; a regrouped composite has its own container and
retains mappings for its children. Nested typed selection composes through the
same walk. Preserve source writability and an intersection's supplied input
context. No execution frame or whole request is retained by this mapping.

The request-local origin records still serve checked write staging during the
request. Sparse recipes retain their existing identity/materialization
boundary; this change does not invent source occurrences inside a sparse gap.

**Alternatives and cost.** Retaining all execution progress would keep unrelated
work alive and couple public provenance to solver lifetime. Reusing source POVs
as physical members of the synthesized list would rewrite sibling/parent links
and identify differently sized containers. A value-based reverse lookup would
confuse equal-valued occurrences. The selected-position mapping preserves the
existing separation between representation and occurrence. It stores only
demanded output, with identity-keyed hash lookup at each group's represented
members; source traversal keeps its retained forward cursor. Under the map's
expected constant-cost lookup, construction grows with visited source and
demanded output. The mapping count is included in `correspondenceMappings`.

**Validation.** The original sugar/intersection test and four new ordinary
CodeDog checks pass (**5/5**). They cover distinct equal-valued leaves, source
sibling preservation, successive hour/minute/second selections after releasing
creating requests, read-only source ancestry, original previous/next neighbours,
exact parser waits, unrelated arrivals and cancellation without publication.
The neighbour control uses anonymous seconds with an explicit hour projection;
neighbour navigation through an unapplied named day still reaches its existing
general-template-layout boundary and is not claimed by this fix.

At 16/32/64 demanded minutes, construction uses 68/132/260 frames,
135/263/519 queue steps, 64/128/256 relationship reads, 49/97/193 visited
positions and 64/128/256 retained member mappings, with no input subscriptions.
The scale check also verifies the final original source occurrence through two
subsequent public selections.

The final regenerated executable passes **778/781**, recovering the original
typed-selection failure. All compiled checks pass. The three remaining language
failures are `merge/dots/align4b`, `rubix/sparseNestedContinuation` and
`sparse/implicit/readAfterSparsePrefixInSizedCompositeList`; their diagnostics
match the preceding baseline exactly. No `.tst` fixture or expectation changed.
Evidence: `/tmp/proteus-typed-{focused-final,scaling-final,all-final,remaining}.log`.

The final test build succeeds in 281.89 seconds and the shared-library build
in 190.70 seconds. All four changed generated methods agree between targets.
Slipstream regenerates and builds against the exported interface in 121.81
seconds; `ldd -r` resolves the canonical Proteus shared library with no missing
symbols. This is build/link validation; interactive startup and visible
rendering were not exercised. Evidence:
`/tmp/proteus-typed-{build-final,shared-build,methods,slipstream-build,consumer-link}.log`.


### D125 Read aligned native sparse composite occurrences

**Problem and capture contract, 2026-10-25.** The small example is
`[&*2+{minute| ...} <minute>] <~ *4+{minute| ...}`, with
`#minute = *60+{second| ...}` and `#second = _`. The native third minute
is available from the listSpec and known extent, but unit projection refused
all composite gaps. D042 still defines `<_>` as a numeric base-unit capture;
it cannot justify the minute expected by the original legacy fixture.

**Choice.** Extend the measured unit cursor only for one aligned member whose
nominal unit matches the source's native member unit. Keep both the measured
base-unit offset and the native ordinal, including an already represented
prefix. The existing repetition registry supplies the demanded occurrence
witness. The returned description is a detached compressed minute with its
known size and retained second listSpec; its qualified position retains that
witness and the original source position as parent. Repeated reads share the
occurrence witness without sharing execution frames or deductions. Equal-valued
members at different ordinals remain distinct. Tail events preserve their
qualified source position so subsequent selection retains context and access.

**Constraints and boundaries.** The unit shortcut accepts pure named recipes,
not names with attached work or paths. Definition member recipes receive the
same screening. Native sparse reads require an established instance layout;
borrowed layouts and ancestor predicates remain unsupported until their ordinary
correspondence is established. This prevents the compressed recipe from silently
discharging a containing listSpec. Numeric capture semantics are unchanged.
Native composite writes, including writes through a descendant selection,
remain unsupported before publication: base-unit offsets are not native write
indices. This increment does not implement arbitrary sparse predicates,
regrouping inside native composite gaps, or composite materialization.

**Alternatives and cost.** Removing the old guard alone would copy a recipe
without an occurrence and let write staging treat seconds as minutes. Expanding
the skipped prefix would make demand proportional to virtual extent. Retain one
registry occurrence per demanded native ordinal and one compressed description
per returned view instead. Source traversal retains its existing forward cursor;
identity lookup and retained output depend on demanded positions, not the
number of omitted members. A registry witness stores identity only; it does not
materialize a source child or assert that a differently sized unit is identical.


**Fixture correction and validation.** The user approved changing the existing
composite-capacity capture from numeric `<_>` to `<minute>` and retaining its
known size in `minute:*60+{second| ... }`. The selected minute remains the
15,433rd member of a 20,000-minute capacity. Remove the duplicate new large
control; keep the existing test name and resource. The compiled guard preserves
numeric capture semantics. These fixture-only edits were verified with the
existing executable, without rebuilding.

The final executable passes **787/789**. All three ordinary CodeDog checks, five
new language cases and the corrected existing case pass. The sparse fixture
group passes **28/28**. The compiled checks
cover repeated/distinct occurrences, retained read-only parent context, a later
second selection, unchanged source/listSpec, bounds and fractional capacity,
nonalignment, numeric capture, attached and ancestor listSpec predicates,
unsupported native writes, exact parser waits, unrelated arrivals and
cancellation without publication or occurrence allocation.

Public reference reads from capacities 4, 20,000, 1,000,000,000 and
9,007,199,254,740,994 each use four frames, seven queue steps, zero relationship
reads, one structural position and one retained mapping. Repeated last-member
reads plus a first-member read retain exactly two occurrence witnesses per
source. The largest case also checks exact integer conversion beyond floating
point precision. No input subscriptions remain.

The two remaining failures are `merge/dots/align4b` and
`rubix/sparseNestedContinuation`; both diagnostics are unchanged from D124.
No other existing fixture input or expectation changed. Evidence:
`/tmp/proteus-composite-{all-approved,sparse-approved,units-final,remaining}.log`.

The final test build succeeds in 301.12 seconds; the shared-library build
succeeds in 204.53 seconds. All seven changed generated method bodies match
between the targets. Evidence:
`/tmp/proteus-composite-{build-final,shared-build,methods}.log`.

Slipstream regenerates and builds against the exported interface in 123.69
seconds. `ldd -r LocalBuild/Slipstream` resolves the canonical Proteus shared
library with no unresolved symbols. This validates the build and link;
interactive startup and visible rendering were not exercised. Evidence:
`/tmp/proteus-composite-{slipstream-build,consumer-link}.log`.


### D126 Replace the obsolete Rubix snapshot with behavior checks

**Problem and scope, 2026-10-25.** The historical
`rubix/sparseNestedContinuation` fixture asks for the first cube state's
`edgecubes` collection. The current engine reaches both edge cubes and all
twelve nested sides. The remaining mismatch is the old returned representation:
an enclosing `solvedState` wrapper, generated `sides` labels, replacement of
primary color names with `color`, and omission of explicit unknown numeric
sizes. The fixture's original introduction in `359bff45` tested continuation
through already represented members of a typed list after nested normalization;
its old scheduler and materialization mechanisms are not the contract.

**Choice.** At the user's request, remove the obsolete
`defaultTests.tst:rubix/sparseNestedContinuation` snapshot. Retain its original
query and resource in an ordinary CodeDog behavior check. The requested
collection contains exactly two edge cubes with y coordinates -1.1 and 1.1,
each with six sides. Check every hue,
including the second cube's yellow first side and both orange fifth sides;
check the other coordinates and orientations as well. Primary `pink`, `orange`
and `yellow` names retain their `color` qualification and inherited unknown
saturation and brightness. The side listSpecs survive, repeated fresh requests
agree, the shared source remains unchanged and no input subscriptions remain.

The returned value is legitimately partial: its records and unknown color
facts are not made complete by traversing the represented members. D02F
preserves explicit unknown numeric sizes, D03Z retains primary record names,
and D054 retains listSpecs even when compact printing omits them. A populated
printout alone is not the acceptance test.

**Reduction and alternatives.** A two-member `batch` of two-member `pair`
lists exercises continuation with a much smaller model. A partial first pair
must still expose the second pair, and a contradiction in the final leaf must
reject against its listSpec. Keep all three controls in `sparseTests.tst`.
Changing the engine or printer to reproduce the legacy wrapper and aliases
would discard the current selection and naming contracts. The focused checks
retain the real-model regression without a large representation snapshot. This
work does not extend arbitrary chained selection or the separate Rubix transition fixtures,
and it does not validate application rendering.

**Validation.** The final CodeDog regeneration builds successfully in 267.10
seconds. The fixture-contract group passes **7/7**, the sparse fixtures pass
**31/31**, and the full suite passes **791/792**. All four added checks pass.
The only remaining failure is `defaultTests.tst:merge/dots/align4b`, still
reporting `UNSUPPORTED: Open source correspondence needs span alignment`.
No existing expectation was rewritten; only the authorized obsolete snapshot
row was removed. The Rubix model and engine sources are unchanged.

The reduced known-value case completes, its unknown-value variant is partial,
and its final-leaf contradiction rejects with zero publications. Coordinates
in the structural regression use exact `FlexNum` comparisons. Evidence:
`/tmp/proteus-rubix-{build-final,contracts-final,sparse-final,all-final,small-status}.log`.
This is test and contract validation; no shared-library, consumer or visible
rendering change was made or validated in this increment.

### D127 Normalizer-owned neighbours of measured unit windows

**Problem, 2026-10-25.** Unit selection already returned the correct grouped
minutes, but a subsequent `WorldManager.reference` or TCursor next/previous
reported a boundary. A synthesized group has no structural parent; its member
provenance alone does not describe the adjacent measured window. Repeated
absolute selection would also rescan an increasingly long represented prefix.

**Choice.** Retain a `WorldUnitWindow` on a projected composite position. It
records the qualified supplying occurrence, measured unit, start, count and
single-unit versus collection shape. The normalizer's ordinary cursor-source
relationship creates an adjacent unit selection and executes it with the same
`selectUnit`/`unitView` path as indexed and typed selection. WorldDemand no longer
assumes that a parentless position proves a boundary; it asks that relationship.
TCursor itself is unchanged.

Each nonempty window retains first/last measured segments and immutable
`WorldUnitAnchor` routes. A route contains the supplying layouts, their measured
bounds, and the raw sibling anchors. New requests reconstruct shallow logical
walks at those anchors, in either direction, and recheck layout evidence. Reverse
collection orders only the newly visited segments before using ordinary unit
projection. No prior result, request, solver frame or growing prefix index is
retained. At fixed unit width and nesting depth, adjacent traversal work and
new allocations are bounded per window. Initial absolute selection retains its
existing cost; this does not claim constant-time arbitrary random access.

A measured sparse gap is reused arithmetically. Native sparse members retain
the existing repetition witness. A changed layout description or revision
invalidates the bookmark explicitly instead of silently returning an endpoint
or rescanning. Reverse entry into a partially represented sparse container whose
prefix extent has not been measured remains unsupported. Unknown endpoints are
partial, and parser-completion waits retain their current request and progress.
General heterogeneous/temporal alignment and native sparse composite writes
remain outside this increment. Primitive leaves retain their original structural
neighbours; this work supplies traversal for composite unit windows.

**Identity and copying.** A regrouped window's identity includes source, unit,
coordinate, extent and collection shape; equal payloads do not identify distinct
windows, and a round trip reaches the same contextual window. Native sparse
positions continue to use their occurrence witnesses. The first cursor test
also exposed a separate representation boundary: normalizing a selected group
and then storing its value copies its immediate member wrappers. Pointer-keyed
member mappings no longer recognized those copies. Retain a model-free
`WorldUnitMemberIdentity` key on projected members, copy it through ordinary
publication and wrapper copying, and key the container's provenance map with
it. This preserves original source occurrences and read-only qualifications
without rewriting source links or retaining parent ownership cycles.

**Alternatives.** A converter in TCursor would duplicate normalization and
exclude ordinary reference consumers. Calling absolute selection for every step
would make a complete walk quadratic in a dense prefix. Retaining all previous
windows or the whole original execution request would make space grow with
traversal history. Treating regrouped containers as physical source members
would corrupt their distinct identity and containing scope. Boundary routes and
retained member correspondence are the normalizer-owned alternative.

**Reclamation.** Disposable unit lists use the existing private-member policy
with weak backward sibling links. Ordinary publication now carries that policy
from a private source when it creates a new list or alternative list; value
copying already preserves it. Deferred projected members retain their qualified
member origin, rather than their temporary group's parent context. A weak
unit-position link lets a retained projected child recover its own qualified
handle without owning its parent or itself. The reclamation regression checks
actual weak-reference expiry for abandoned minute/hour views and their members,
and again after closing the cursor. Policy queue sizes alone did not detect the
old owning sibling cycles.

**Validation.** Eight new ordinary CodeDog checks pass (**8/8**): next/previous
through flat, named, nested and embedded storage; end-relative entry; direct
normalizer and TCursor parity; equal-valued but distinct windows; original leaf
identity and read-only access; parser waits, unrelated arrivals and cancellation;
known/unknown endpoints; durable source writes after eviction; counted spans;
native selection within a billion-member sparse capacity; layout invalidation;
scaling and actual object reclamation. Existing fixtures and expectations are
unchanged. The regenerated full suite passes **799/800**. Its only failure is
the preceding baseline's `defaultTests.tst:merge/dots/align4b`, still reporting
`UNSUPPORTED: Open source correspondence needs span alignment`.

For 16/32/64 three-member windows traversed forward and back, direct normalizer
references visit 120/248/504 positions, take 150/310/630 queue steps and allocate
90/186/378 frames plus the same number of boundary bookmarks. They acquire no
additional semantic relationships or input subscriptions. TCursor visits
124/252/508 positions and takes 498/1010/2034 queue steps, including ordinary
value acquisition; its configured retention peaks at one entry. Minute and hour
views and their member wrappers expire after abandonment and after cursor
shutdown. This separately checks execution work, cache policy and ownership.

The final CodeDog test regeneration succeeds in 277.66 seconds; the separately
regenerated shared library succeeds in 183.08 seconds. A standalone ordinary
CodeDog TCursor consumer rebuilds against that exported interface in 79.81
seconds. Rerun against the final shared library, its former failing
seek/select/next/previous examples traverse both minutes correctly for flat
seconds and stored minute groups, preserving the unit definition's T metadata.
The ordinary represented-state control still works. Slipstream required a
rebuild for the changed exported interface; its CodeDog regeneration succeeds
in 112.57 seconds. `ldd -r` resolves this checkout's shared library without
missing symbols, and Slipstream's source tree remains unchanged. These checks
validate shared-library consumers; visible UI/rendering was not tested.
Evidence: `/tmp/proteus-unit-traversal-{build7,focused-final,all-final,metrics-final,shared-final,consumer-build,consumer-final,slipstream-build,slipstream-link}.log`.

### D128 Composable finite recurrence value projections

**Problem and choice, 2026-11-04.** PR #36, based on `6dbd49a`, proves scalar
projections of F(a,b)=(b,U(a)) from a finite literal table and a temporal
listSpec. Its binary map/relation composition is reused. Its root-only frame
completion is replaced with a value relationship consumed by the current
normalizer's ordinary selection, RHS merging, alternatives and publication.
A parenthesized expression, list member or argument can therefore request the
same proof. Constraints on the selected value use the existing merge path.

The extractor proves the supplying template, two-component seed, temporal
predecessor, uniform step, finite endpoint, table labels and index expressions.
It resolves declarations in their lexical context and follows explicit
parameter bindings in their caller contexts. Named and positional calls share
the argument lookup. Unknown phase choices must enumerate the finite row labels;
a numeric interval also admits fractions and proves no such domain. A shared
phase stays fixed across the path; a literal choice in each step supplies the
union relation before exponentiation. Ambiguous outcomes obtained through an outer parameter retain the existing
parameter-binding obligation on every branch. Ordinary merging therefore
reports unsupported when fixing such a branch would require a joint binding
proof. It cannot silently choose different phases for separate consumers of
the same parameter. Unique outcomes need no such choice; literal choices owned
by separate applications remain independent. General correlated binding
inference is outside this increment.

A derived scalar has a private coordinate witness recording its supplying
application, window and component. Its numeric RHS borrows no seed or table-cell
occurrence. This value theorem does not establish a materialized temporal
reference, temporal support, inverse inference or a write into that history.
Reference demands retain the existing occurrence-producing route. Parser
completion waits at the required meaning and retries that unresolved proof;
previously normalized surrounding work and the checked index remain retained.
No live request is reset. Cancellation publishes no result.

**Structural proofs and cycles.** Positive indexed walks may reuse a fully
traversed closed, ordered, context-independent block's width. Widths are local
to the walk, respect inherited bounds, and do not replace proof of the selected
occurrence. Argument-dependent extents, listSpecs, partial walks, skipped positive
children, pending input and staged edits prevent positive width reuse. Existing
zero-width reuse remains available. Active prerequisites are compared using the
current logical occurrence and application-binding identities. Several active
occurrences may borrow one expression; genuinely circular demands still stop.
Copy-on-change buckets preserve outer active contexts across production scratch
snapshots, including branches and refresh of generated occurrences.

**Alternatives and limits.** Merging the old engine integration would discard
newer occurrence, production and view contracts. Removing the root guard alone
would also bypass ordinary selected constraints. The derived relationship keeps
the tested calculation while using the current framework. Arbitrary recurrence
discovery, expression-dependent tables and general temporal inference remain
outside this increment. Finite table size and relation-edge work are capped at
262144; relation powers can become dense. At fixed table size, binary rounds
are logarithmic in the selected window. Explicit placeholder tails additionally
require inspecting their represented shape. No general inference bound follows.

The separate `theory/SingletMapping` reference model and additive experiments
are preserved unchanged. This theorem assumes the supplied transition law; it
does not derive singlet addressing, factor/span correspondences or additive
child-value rules, and does not replace those experiments.

**Validation.** Seven new ordinary CodeDog checks and 41 new language cases
pass. The final regenerated full suite passes **847/848**; the language-only
suite passes **570/571**. Both retain only the preceding baseline's
`defaultTests.tst:merge/dots/align4b`, with the same
`UNSUPPORTED: Open source correspondence needs span alignment` diagnostic.
No existing fixture expectation changed. The old PR's temporal examples and
width assertions are retained; its recursive zero-argument declaration uses an
explicit template header under the current naming contract.

The checks cover direct and parenthesized projections, arithmetic, list and
record members, arguments and forwarded bindings, named applications, computed
first indices, template aliases, lexical shadowing, named step arguments and
selected-value constraints. Literal ordinals beyond floating-point precision
and at signed 64-bit maximum are checked without intermediate production.
The maintained whole-pair oracle passes 248 queries over noncommuting and
noninvertible maps, distinguishing shared and fresh phases. A separate explicit
whole-pair evaluator passes another 176 queries over four tables with different
state/row counts. Unknown numeric intervals, fractional phases and out-of-range
endpoints do not acquire a derived proof.

Shared outer-phase controls preserve the existing binding obligation and stop
unsupported joint deductions atomically, with no publication. Concrete shared
phases and independent application choices still compose. Parser waits retain
their request and checked index; unrelated input does no work, cancellation
publishes nothing and subscriptions are released. Distinct equal-valued calls
retain distinct application witnesses; an unchanged completed result creates
zero new frames. Weak references verify actual witness reclamation after request
release. Shared source declarations remain unchanged.

For the virtual six-million-step source, direct windows 7, 6001 and 6000001 each
allocate six frames (including the private index adapter), take nine queue
steps, visit two structural positions and produce zero intermediate states.
They use 6/36/66 binary rounds and 24/129/228 relation-edge visits respectively.
Ordinary parentheses add one frame and two queue steps. The repeated-block
family at depth 3/12/24 visits 33/105/201 structural positions and allocates
9/18/30 frames; controls retain argument-dependent widths, constraints, open
extents and distinct selected occurrences.

The final CodeDog test build succeeds in 171.99 seconds and the separately
regenerated shared library in 116.87 seconds. An ordinary CodeDog client linked
against the exported interface rebuilds in 46.46 seconds and evaluates a
parenthesized projection-plus-one at window 6000001 to `*3+2` through the final
shared library (eight frames, 13 queue steps, 228 relation visits). Slipstream
regenerates and builds in 65.87 seconds. Both clients resolve the canonical
shared library with no unresolved dynamic symbols. Slipstream's source tree
is unchanged; visible UI/rendering was not exercised. A complete before/after
content hash comparison confirms `theory/SingletMapping` is unchanged.

Evidence: `/tmp/proteus-recurrence-{build-final,all-final,language-final,cost-final,
width-final,independent-final,shared-final,consumer-build,consumer-final,
consumer-link-final,slipstream-build,slipstream-link-final}.log`.

## D129 Grouping and ordered multiplicative and additive joins

**Language decision, 2026-11-09.** Ordinary
parentheses group an expression for evaluation. `**(…)` multiplicatively
joins an ordered list (the existing concatenation operation). `++(…)`
additively joins an ordered list of whole infons. Each opener is three
contiguous characters. Whitespace and comments inside the list follow the
ordinary list rules. The body accepts ordered list members and `&` embeddings.
Word-call argument binding applies to an attached word call such as `f(x::A)`.
The two joins use list syntax with whitespace-separated members. Ordinary
parentheses enclose one infon. Adjacent operands in `(A B)` therefore
require migration to an explicit join. Grouping introduces no cursor shift.

| Expression | Intended behavior |
|---|---|
| `(A)` or `A==(B=C)` | Group the inner expression and preserve the scope of its identities and qualifications. |
| `**(*4+2 *3+1)` | Multiplicative join, giving `*12+7`. |
| `**(*4+2 +(*3+1))` | The signed operand supplies a contextual displacement, giving `*4+3`. |
| `++(*4+2 *3+1)` | Structural additive join, giving `*6+3`. |
| `++( &{*4+2 *3+1} *2+1 )` | The embedded list supplies the first two operands. The following operand brings the sum to `*7+4`. |
| `++( &%itemsToSum )` | Apply the same additive join to the logical members of the referenced ordered list. |
| `**()` | A bare empty multiplicative join yields `?`. |

**Reason.** An infon's selected value can supply a displacement, while the
whole infon can participate as an additive part with its own singlets.
Selecting the operation from a solved operand's size would let later
information change an expression's meaning. Explicit list openers distinguish
the operations when parsed and retain a definite end for a streamed infon.
Grouping has its own meaning even if a singleton join gives the same value.

**Implementation plan**

1. Recognize the complete openers in both value and computed-size positions,
   before consuming a single size or displacement prefix. A partial opener
   on a live stream waits for its next character. Give grouping a distinct
   representation or an equivalent scoped inner view. Parse the full inner
   infon, including relationships and selectors, and attach outer constraints
   at their proper level. Parse both join bodies with the ordered-list member
   grammar, including nested joins, list specifications and explicit embedded
   occurrences. Reject comma-separated join bodies. Print each construct with
   its own spelling, retaining parentheses wherever precedence or qualification
   requires them.
2. Give each join an ordered operand-list view distinct from its result.
   Consume that view through ordinary list acquisition and logical member
   traversal. Before D129, `WorldPOVGraph.nextRelationship` walked raw
   `nextOperand` links and rejected embedded expression operands. A join needs
   the same occurrence resolution and embedding semantics as ordered lists.
   Use the normalizer's ordered layout walk (`WorldWalk`, `nextPosition`)
   or its sequence cursor (`WorldListCursor.nextMember`) once the members
   have been acquired. Preserve the position that supplied each operand.
   Resolve a referenced embedding in its own binding and caller context before
   entering its layout. An ordinary nested list contributes one operand. An
   embedded list contributes its logical members in place. Retain the current
   occurrence and progress across parser waits. An unresolved span or open tail
   keeps the whole join pending or partial until its endpoint is established.
   Scan sequentially, with no repeated indexed lookup from the start.
3. Keep the existing numeric radix, contextual displacement, text and list
   concatenation rules under `**(`. For discrete structural addition, a
   nonempty list of operands of positive finite size has extent
   `1 + sum(si - 1)` and value `sum(vi)`. A contextual operand such as
   `+1` needs a view that supplies its size to establish its contribution
   to the extent. The join opener determines the operation even when an
   operand's size is unknown. The shared first singlet explains the size
   formula. The evaluator applies that formula directly to operand sizes and
   values using exact integer arithmetic. Use the existing `FlexNum`/GMP
   arithmetic or machine arithmetic where the intermediate and final results
   fit. Traverse the logical operands once. Computing the join requires
   no singlet allocation, enumeration or mapping tables. Each occurrence
   contributes, including repeated references to the same unknown value.
   Preserve that shared value through the operand references. For a
   four-state X, `++(%X %X)` has extent seven and admits only 0, 2, 4 and 6.
   Numeric summaries alone cannot establish operand identity or discharge
   these constraints. Singleton joins preserve the member's meaning and
   qualifications.
4. Migrate existing multi-member parenthesized joins to `**(…)`. For example,
   the existing two-member parameter expression `(%item +1)` becomes
   `**(%item +1)`. Keep ordinary grouping, computed-size parentheses and
   attached word calls in their respective roles. Audit the printer, synthesized
   numeric ranges, computed sizes, layout classifiers and recurrence recognition
   as well as maintained inputs and expected syntax displays. Preserve the
   semantic results of legacy cases. Inventory shared World/Slipstream inputs
   for the coordinated grammar change.

**Acceptance checks.** Start with the standalone expression
`++( &{*4+2 *3+1} *2+1 )`. Its three logical operands give size
`1 + (4−1) + (3−1) + (2−1) = 7` and value `2+1+1 = 4`. The expected
infon is `*7+4`. With the same body, `**( &{*4+2 *3+1} *2+1 )` must
produce `*24+15`, which also checks traversal order. Check bare `**()`
against `?`, and a two-operand sum whose extent exceeds machine integer
width against its exact result.

Compare both joins with direct operands, nested embeddings, empty embedded
spans and an embedded reference between ordinary prefix and suffix members.
Check an unembedded list as one operand, repeated references and unknowns,
and a wait followed by completion without prefix replay or duplicate
contributions. Exercise parsing and printing, prefix splits across stream
chunks, forbidden split openers, ordinary word calls and qualified grouping.
Run migrated parser, numeric-range, word-argument,
list, string, recurrence and full regressions after CodeDog regeneration. Compare
the printed failure count and failing names with the pre-change baseline.

Three pre-change `TestProteus` controls passed on `3d74a600`. Under the
preceding grammar, `(*4+2 *3+1)` gives `*12+7`, `((*4+2) +(*3+1))` gives
`*4+3`, and `(*4+2)` gives `*4+2`.

**Empty lists.** A bare `**()` yields the unknown infon `?`. An empty
embedding inside a larger join contributes zero members and traversal
continues with the next sibling. The identity for `++()` is the zero-copy
sum `*1+0`. For a multiplicative join with a known result kind, the numeric,
text and list identities are `*1+0`, `''` and `{}`
respectively.

**Implementation.** The parser distinguishes grouping, multiplicative joins and
additive joins in both value and size slots. Each join acquires a literal
ordered view of its operands through the existing list evaluator. Its
`WorldListCursor` visits the acquired occurrences, including members supplied
by embeddings and list specifications. An inner `~` constrains the number of
operands. An outer extent constrains the result. Text, list and numeric
concatenation continue to use the existing value operations. Direct operands
inherit the join's evaluation position. For example, in the existing recurrence `**(%next +1)`, `%next`
reads the next enclosing item. Inside `&{…}`, `%prev` and `%next` have
the ordinary member positions of that embedded list.

Known discrete sums use exact `FlexNum` integer arithmetic. For unknowns, the
evaluator records the constant contribution, the coefficient of each shared
unknown, and its known bounds. Numeric comparisons can reject impossible
values from those bounds and coefficients. A possible value whose proof
requires constraining an operand remains a relationship for further reasoning.
For example, `twice(*4+_)` for `#twice(x)=++(%x %x)` has size seven. An
assertion that the result is three is rejected. An assertion that it is four
remains pending evidence about the input. Open operand lists likewise retain
their expression until their endpoint is established.

**Validation.** The regenerated full suite passed 896 of 897 checks. All 46
ordered-join fixtures and three new compiled checks passed. The sole failure,
`defaultTests.tst:merge/dots/align4b`, reported the same unsupported open
source span alignment in the pre-change run (847 of 848). The separate
numeric range, numeric literal, print mode and qualified text suites passed
all 66 cases. The canonical World kernel migrated in World commit `e74ba47`.
A client linked to the regenerated shared library parsed that kernel and
evaluated both inline embedding examples.

## D130 Grouped numeric negation

**Language decision, 2026-11-09.** The existing displacement prefix may
take an ordinary grouped infon. Resolve the inner infon in its own context,
then negate its selected numeric value. For `#back(x)=-(%x)`, a call with
`*10+3` supplies the displacement `-3`. The original occurrence still
has value three and size ten. A known text or list operand rejects the
numeric requirement. An unresolved operand can keep its expression.

| Expression | Reading |
|---|---|
| `-(3)` | `-3` |
| `-(*10+3)` | A displacement of `-3` from a ten-state operand. The group can be printed and read back. |
| `-(-(*10+3))` | `*10+3` |
| `**(*12+8 -(*10+3))` | `*12+5` |
| `*10-(*10+3)` | `*10+7` |
| `*12-(-(*10+3))` | `*12+3` |
| `-(*10+_)` | One unknown displacement among the integers from `-9` through `0`. |
| `*10-(*3+_)` | Receiving states `0`, `9` and `8` correspond to source values `0`, `1` and `2`. |

A leading minus already takes a scalar value, and parentheses already scope a
complete infon. A new operator or special list opener would add syntax for
the same operation. Interpreting the sign in the operand's own extent would
prematurely turn a displacement of `-3` into value seven. An explicit
receiving extent applies the existing single negative-offset translation.
For example, `*10-(*16+12)` has the same reading as `*10-12`. The established
display of that result is `*10-2`.

The evaluator uses exact numeric arithmetic on a local reading. A free
displacement retains the source facts needed for double negation. A discrete
structural sum can use that source's cardinality. With one four-state
parameter `x`, `++(%x -(%x))` therefore has size seven and value zero.
An independent four-state parameter contributes its own selected value.

Unknown arithmetic carries the coefficient of each value witness. Opposite
coefficients of the same witness cancel. To check a receiving state `r`
at extent `s`, the possible original displacements are `r` when `r >= 0`
and `r-s` when `r-s < 0`. Checking these preimages preserves gaps without
enumerating states. A feasible assertion that requires fixing an unknown
operand stays partial. More general constraints on several unknowns can
likewise stay partial.

**Validation.** The regenerated engine passed 925 of 926 checks. The sole
failure, `merge/dots/align4b`, also failed before this change. All 74
ordered-join fixtures passed, along with the compiled signed-reading check
covering the free and received domains, operand identity, print/read and
parser continuation. The separate numeric, print and qualified-text suites
passed all 66 cases. A client linked to the regenerated shared library
verified four signed expressions, and Slipstream rebuilt against that library.

## D131 Reciprocal radices for scaled rational readings

A positive divisor in a numeric size slot supplies its exact reciprocal as
the radix. For example, joining a four-state tick with `/4+0` maps its
reading and its extent to turns. A grouped divisor borrows the existing
size-expression frame, so a parameter can supply the count for that occurrence.
A missing divisor leaves the operation partial. A zero or negative divisor
rejects. Publication stores the resolved radix and clears the inversion flag
so a later read uses the same size.

The executable model in `Resources/scaledPhase.pr` uses whole ticks from
zero through N−1, as specified for this grid. A known turn alone establishes
a degree reading while its subdivision count can stay unknown. The discrete
structural sum checks integrality and a qualified range match checks the
bounds. These checks belong to the model because ordinary rational readings
can be fractional inside the same bounds. The inverse query divides a
bounded turn by the width of one tick and checks integrality. This also
recovers the tick extent N. Both directions use a fixed
number of scalar operations regardless of N, with arithmetic cost depending
on operand precision. The model uses the existing default numeric display.

## D132 Closed rational coordinates in the kernel

Represent a closed rational interval as one ordered numeric range. Track
inclusion of its upper endpoint alongside the existing bounds. A separate
endpoint alternative could establish membership but loses the linear
relationship under translation. Inflating the width would admit additional
fractions. Both endpoints can be signed and fractional. Exact comparison
of the coordinate works at unknown state size and density.

The contiguous two-operand form `..(lo hi)` supplies the relationship used
by the kernel definition `rat-closed(lo,hi)`. The parser already distinguishes
the three-dot open tail and stops postfix field parsing at a second dot.
Endpoint expressions use the ordinary scalar operand frames and lexical
parameter bindings. Cost is two endpoint evaluations and a fixed number
of exact rational comparisons regardless of subdivision count. Existing
width-plus-offset domains keep their half-open upper bound.

## D133 Shared subdivision counts and exact coordinate operations

Store a common divisor requirement as a kernel record. The least common
denominator summarizes all evidence needed for later membership checks.
Combining 1/4 with 1/6 rules out 18, admits 12 and 24, and preserves the
same whole-tick relationship for every positive multiple of 12. Selecting
the minimum would prematurely fix both the density and the tick readings.
A new observation combines with the old factor through the coordinate
1/factor, so callers can keep the summarized scale.

Use the existing expression operand frames for named numeric operations
inside parentheses. The dot immediately after the opening parenthesis
distinguishes a numeric operation from an ordinary word application.
Grouped closed intervals keep their existing spelling. Fold the reduced
denominators with integer GCD, dividing before multiplying. One forward
list cursor visits the represented observations. Euclidean remainder and
affine evaluation use exact arithmetic on selected coordinate values. A
typed input can supply its reading without carrying its nominal type,
state extent or cyclic behavior into the result.

A forwarded parameter used as a path source needs the original bound
occurrence and caller scope. Preserve that position through a reference
read, including a bare literal argument. This makes nested scale checks
and ordinary forwarded record selectors use the same lookup rule.

For a two-observation scale the request used 7 frames and 5 relationship
reads for tested denominators from 4 through 10⁶⁰+7. Sampling a represented
quarter-turn segment took 33 frames, 11 relationship reads and 67 queue
steps throughout the same range. Reading 1, 8, 32 and 128 observations
took 6, 13, 37 and 133 frames. Integer arithmetic cost still depends on
operand precision.

The count check must validate positive integral operands even when a caller
supplies a scale record by hand. A kernel composition of integer checks,
reciprocal and residue checked both operands in 51 frames and 30 relationship
reads for `scale-density(shared-scale({1/4 1/6}),12)`. The two-operand
`(.positive-multiple n f)` checks membership in 15 frames and 6 relationship
reads for that call. It returns the checked n. An omitted n leaves the result
partial. A separately known invalid divisor rejects even with n unknown.

## D134. Carry the domain on each linear witness

Extend the existing structural-sum coefficient map to describe rational
readings as well as whole counts. The source occurrence establishes identity.
Each term carries its rational interval and any whole-multiple and positivity
requirements. Exact affine maps reuse the same representation. This supports
both shared-density identities and correlations between repeated measurements
without choosing a default subdivision count.

A universal whole-number test on a linear expression rejects feasible
fractional differences between independent rational readings. Apply a lattice
test only when every contributing witness carries a stride. For rational
coefficients the lattice step is the rational GCD of the scaled strides.
Use attained endpoints for whole witnesses and propagate open boundaries
under sign reversal for dense ones. Bounds and lattice membership give
necessary conditions. A feasible unresolved relationship remains partial.
Multiplication of two unknown readings and unproved integrality of a
composite operand can also remain partial.

Keep storage layout and instrument conventions in kernel definitions. A
zero-valued structural summand widens a code while preserving its index.
The decoder independently checks the logical extent and the whole-state
requirement. Floor quantization uses lower-inclusive, upper-exclusive bins.
Nearest-quantum measurements use translated bins, and an explicit symmetric
error uses a closed interval. This lets callers choose a tie rule or an
error model independently of rational literal syntax and formatting.

## D135. Decode string literals at the Proteus parser boundary

The old parser copied the bytes between delimiters. For example, it gave
`'\u00e9\U0001f642'` an extent of 16. Decode escapes before counting or
publishing the string. This gives the same six bytes as `'é🙂'` to every
consumer, including equality, concatenation and printing. Byte escapes can
represent arbitrary data. Unicode escapes represent individual scalar
values, so a supplementary character uses one `\U` escape.

Use a new Proteus reader for both lookahead and parsing. CodeDog's existing
quoted-string scanners have other callers that consume source spans. The
Proteus reader walks the input with a buffer iterator. Lookahead stops at
the available boundary and a live parse can wait there for another chunk.
A completed literal supplies its decoded value and the source position
after the closing delimiter. Printing uses named control escapes or fixed
three-digit octal where a following digit could otherwise change the value.

## D136. Verify a fenced string before delivering its bytes

A closed fence supplies the same byte-string facts as D135. Its stored
format records a text tag or the presence of a binary checksum. Derive the
serialized count and CRC from the current payload so a replacement, window
or join can be serialized directly. Ordinary quotes keep their escape rules.

Count binary input against available buffer spans. A short read can split
any part of the framing. The declaration alone never reserves the payload.
For tagged text the closer determines the margin, so retain the raw lines
until that margin can be checked. A nonempty tag is compared byte for byte.
A following word byte or hyphen continues the tag. Serialization chooses
a fresh tag on collision. A removable space on the last empty line can keep
a terminal payload CR distinct from the serializer's framing LF.

Report each verified source packet to an optional host sink with its source
offset. ListSpec lookahead can visit an occurrence twice, so the parser
records the last delivered offset for that document. The callback receives
its own payload and format outside the model lock. This permits ordered
consumption during an open join. The normalizer retains ownership of the
final joined value and of any error from a later operand.

File connectors and Clip script input read byte counts directly. Clip's
inspection and extraction modes take one document from a file or stdin
and bypass world bootstrap. A bare closer or a checksum at the current
end of a live chunk needs a delimiter or EOF to determine its boundary.
Interactive summaries and bounded previews allow a terminal to display
binary-bearing documents without emitting the payload as terminal commands.

## Disjoint whole-coset experiment (2026-11-28)

The standalone [singlet tester](../../theory/infonTester/infTester.py) explores ordered
binary decompositions. Its additive rule allocates complete parent value
cycles to two nonempty children. Each child keeps the parent's frame order
and all value edges between its assigned singlets, including the closing
edge of each cycle. This lets either result be checked independently against
its assigned identities. For `*12+8` the four cycles admit fourteen ordered
allocations. Three cycles on the left give `*9+6` and the fourth gives
`*3+2`. A parent with one cycle has no such split.

The shared-first prefix alternative belongs to the earlier additive experiment
and the D129 language decision. The present experiment tests the disjoint
whole-coset hypothesis specifically. It preserves cycle closures explicitly
because zero and one can have the same flattened traversal.

The multiplicative control uses the phase-zero divisor prefix and quotient
stride from `theory/infonExper.dog`. Projecting actual parent successor links
onto the rows and columns of the factor frame supplies the child cycle slots.
The multiplicative **Correct results** count reads the completed child
frames and values. A pair rejoins its parent when the child sizes multiply
to the parent size and the left reading times the right frame size plus
the right reading equals the parent reading. A pair with an unreadable child
is counted separately. Both overview rows use this same check.
Both experiments use the same ghost rule. Place each selected identity at
its earliest forward occurrence in the desired frame order. Count one move
for each singlet lifted, retaining both parent positions in the log. A whole
coset allocation already has the desired frame order and needs zero moves.
The run overview counts each split once if either child needs a move. It
shows the total planned singlet moves separately, so a split with moves on
both sides contributes one case and can contribute several moves.
The overview also reports the same case statistics for splits in which
neither complete child reads `*1+0`. Both rows use the same emitted records.
A larger zero-valued child qualifies for the second row. The full run and
its export include every tested split.

The [local explorer](../../theory/infonTester/explorer.py) invokes the CLI on
each run and indexes its JSON lines in a temporary SQLite database. Parent
searches and split navigation retrieve slices of that run so a large sweep
does not require loading every case into the browser. The cycle diagrams use
the identities, frame order, and child membership emitted by Python.

The inspector pairs each frame with its stored value traversal. Cycle
boundaries stay visible in the value row, and each closing edge returns to
the cycle's first entry without adding a slot. Selecting a parent-local
singlet label traces that identity across both rows of all three infons.
Local slot numbers can differ between views, especially after a ghost move.

## Shared-first prefix experiment (2026-11-28)

The tester also exposes D129's shared-first selection as
`additivePrefixDecompose`. For each prefix length from one through the
parent size, the left child takes that prefix of the parent's value traversal.
The right child takes the very same first singlet followed by the unselected
suffix. Both singleton endpoints are included. Each child receives its own
cycle closures. With ghosts off, its frame keeps the selected singlets in
parent frame order. An inconsistent traversal remains visible as `INVALID`.

Ghosts follow the [prefix table experiment](../../theory/SingletMapping/proteus_singlet_lab/infon_additive_prefix_table.py)
with parent-step inference for the left child and the shared-first B0 rule
for the right. The left child projects each parent value edge at a child slot
origin onto the child frame. The right child keeps a valid inherited view.
For an invalid one, the number of frame wraps on its closed traversal
determines its slot links. Both reuse the tester's forward ghost placement.
Changing prefix closures can change its reading with zero singlets moved.

Each child verdict checks its structure and traversal identities. A separate
sum verdict compares the two completed child readings with the parent reading.
For `*4+1` and a prefix of two, the inherited children read one each. With
ghosts on, the same left singlets form two self-links and read zero.
This distinction keeps a failed additive hypothesis observable even when
both children are individually valid.

## Concatenated summands experiment (2026-11-28)

`additiveConcatDecompose` makes every cut between successive singlets of the
parent's flattened value traversal. The prefix and suffix each retain their
selected parent identities, and concatenating them reproduces the parent walk.
A size-`n` parent has `n - 1` cuts. For `*6+2`, the middle cut selects
`[0, 2, 4]` and `[1, 3, 5]`. Each child reads `*3+1`.

Both additive prefix experiments use the same closure and ghost rules so
their results can be compared. The suffix starts its inherited frame at its
own first singlet and continues in cyclic parent-frame order. That first turn
sets its source positions. Additional forward lifts count as ghosts and use
absolute positions in the repeated parent frame.

The sum check reads both completed children. For child sizes `k` and `n - k`,
the largest possible sum of their readings is `(k - 1) + (n - k - 1) = n - 2`.
Thus a parent reading `n - 1` already gives a counterexample. The middle cut
of `*6+5` yields two valid `*3+2` children with a combined reading of four.

### Repair invalid inherited children on both sides

`additiveConcatRepairInvalid` uses the same cuts and sum check as
`additiveConcatDecompose`. Each child keeps a valid inherited frame and
its cycle closures. For an invalid child, the original suffix rule counts
frame wraps on its selected traversal and places those same singlets in the
resulting slot order. With ghosts off, the tester displays the inherited
structure and reports the planned moves. The sum is read after both children
have been constructed.

For `*4+2` cut after three singlets, the valid inherited left child reads
two and the singleton reads zero. The new mode keeps both. For `*8+3` cut
in half, both inherited children are invalid. Each repair yields `*4+2`,
and the sum check records the mismatch.

### Project both children from the parent

`additiveConcatProjectBoth` applies the original left-child method to both
parts of each concatenated cut. Each section starts its parent-frame turn
at its first selected singlet and projects the parent's successor links onto
its own slots. This includes sections whose inherited structures already
read correctly. Ghosts off shows the inherited views and the planned moves.
With ghosts on, both children use their projected closures and frame order.

For `*8+3` split in half, each child reads `*4+1`, so the sum is one below
the parent. The projection rounds down independently on each side. If the
parent has size `n`, reading `v` and left size `k`, the two projected readings
sum to `v` exactly when `k*v` is divisible by `n`. Otherwise they sum to
`v-1`. This relationship gives an independent check on the recorded results.
The explorer's **Correct sums** metric counts pairs whose two completed
readings add to the parent, for both the full run and the subset without
a `*1+0` child.

### First return on both concatenated summands

`additiveConcatFirstReturn` gives the prefix and suffix the same closure rule.
Within each parent value cycle, retain just the singlets assigned to that child
and close the retained cycle back to its first member. Each child's frame follows
one turn of the parent frame from the child's first singlet. This requires zero
ghost moves. A child whose links give different steps in that frame is recorded
as unreadable. The sum is checked only after both structures have been built.

For `*5+2` cut after `0, 2`, the parent cycle is `0 → 2 → 4 → 1 → 3 → 0`.
First return gives the cycles `0 → 2 → 0` and `4 → 1 → 3 → 4`, each with
a reading of one. For `*6+2` cut after `0, 2`, the suffix retains the self-link
on `4` and the cycle `1 → 3 → 5 → 1`. These cannot give a common step in its
frame, so the sum is unreadable.

### Configure the section rules independently

Shared-first and concatenated summands now use one implementation. The cut
determines the selected singlets. The starting closure is either the existing
section-traversal rule or first return within each parent cycle. For each
child independently, the trigger can be always, only if the inherited child
is invalid, or never. A triggered strategy plans either a projection of parent
links onto child slots or a rotation based on wraps of the selected walk.
Both use the existing earliest-forward placement. The parent sum is checked
after both children are built.

The original mixed preset projects the left child on every cut and counts
wraps on the right only when invalid. Repair-invalid uses the latter rule on
both children. Project-both uses the former on both. The first-return preset
keeps the inherited first-return closure on both children with triggers off.
The previous operation names remain CLI aliases for these settings.

Ghosts off shows inherited structures and records any planned moves. A
triggered strategy can change cycle closures with zero moves, so each child
also records whether its strategy triggered. The CLI accepts one trigger or
strategy for both children, or two in left-to-right order. JSON cases and
summaries record the effective closure, triggers and strategies.

### Retry an operand required to change by an incorrect sum

This historical experiment was [retired after comparing the resulting structures](#retire-sum-directed-retries-from-the-singlet-tester).

For child sizes `a` and `b`, a parent reading above `(a - 1) + (b - 1)`
is unreachable. The explorer's **Cannot be fixed at these sizes** filter
shows these cuts, including ones with an unreadable child. For a reachable
target and a readable, incorrect sum, hold each operand fixed in turn. If
the required complement is outside the other child's range, the fixed
operand must change. Both operands can be required. When either alone could
change, the trigger skips the cut.

The `wrong-sum` child trigger waits for that test before planning its
configured strategy. Alternatively, `--on-wrong-sum` adds one follow-up
strategy to an existing experiment. An explicit child-level `wrong-sum`
uses that child's own strategy. Both decisions use the same initial pair
of planned structures. An unreadable sum supplies no retry target. The retry
rebuilds the selected child from its original singlets using the chosen
strategy. Its result is kept even when the sum still fails.

The case records the readings before retry, the diagnosis and the sides
retried. Ghosts off previews the same plan and shows the inherited children.
Move counts describe the final selected plans. For case 102 in the repair-invalid
run, keeping the right reading of three would require the size-two left child
to read two. The trigger therefore selects the right child.

### Count crossings in the original parent frame

The `parent-frame-crossings` strategy follows each selected singlet's outgoing
parent edge, including the closing edge of its parent cycle. An edge crosses
the boundary when its target precedes its source in the original parent frame.
The child uses one slot of rotation per crossing and the existing forward
ghost planner places its singlets. Both children use the same parent origin,
including when the suffix starts elsewhere. The strategy uses only parent
links, frame order and membership in the selected section.

For case 102 the right sources supply four crossings, giving `*5+4`, and the
left sources supply one, giving `*2+1`. For concatenated cuts each crossing
belongs to exactly one child. If every edge assigned to a child crosses,
its rotation is a full turn and reads zero. Across sizes 1–24 with the
strategy always applied to both children, 3,780 of 4,600 sums matched.
Excluding cuts with a `*1+0` child, 3,482 of 4,004 matched.

### Reassign a crossing at the end of a disjoint suffix

The `crossing-reassignment` strategy starts with the same parent edges and
boundary. If every suffix source crosses and at least two prefix sources do
not, count the suffix's closing edge at its target on the left. A whole cycle
cannot descend on every edge, so such a suffix ends in exactly one edge back
to the prefix. The two noncrossing prefix sources leave room for this transfer.
The parent links and the partition determine ownership before the children are
built. Each side using the strategy counts the owners in its own section and
uses the existing slot rotation and forward ghost planner.

In case 64, the edge `3 → 1` changes ownership. The children read `*4+3`
and `*2+1`. The case inspector and JSON record both ends of that edge. The
explorer preset selects concatenated cuts, sizes 1–24, ghosts on, both
triggers set to always, and the sum retry off. It gives 4,324 correct sums
in 4,600 cuts, or 3,773 in 4,004 cuts without a `*1+0` child. All 276
remaining cuts exceed the maximum sum for their child sizes.

### Reconstruct a shared-first parent from its children

The tester joins the two child traversals, skipping the repeated origin on
the right. It counts the actual backward value links in each child's own
frame, including cycle closures. This count sets the rotation of the empty
parent slots. Walking those slots in canonical cycle order places the joined
singlets into their reconstructed frame and cycles. Only then does the
tester compare both ordered structures to the original by singlet identity.
The explorer shows both verdicts and the child edges used in the count.

Running the same decoder for every shared-first setting makes losses visible.
For case 10 (sizes starting at 1), ghosts off with the mixed rules preserves
the value cycle and changes the frame. Projecting both children with ghosts
on preserves the frame and splits the value cycle into three self-links.

Each shared-first summary counts a reconstruction as exact when both ordered
views match. The second overview row applies the same check after excluding
cases with a `*1+0` child. The parent reconstruction mismatch filter selects
a case once if either view differs, including cases where both differ.

### Presets for successful additive cuts

Each operation has its own preset menu. The eight shared-first presets
produced two valid children, the correct sum and an exact parent reconstruction
on all 4,900 cuts through size 24. All eight use ghosts and leave the sum
retry off. Other settings remain available through the individual controls.

For concatenated cuts the two child frames can represent a combined reading
of at most their total size minus two. Testing both closures, all trigger
and strategy pairs, and every retry choice gave 14 settings that matched
every one of the 4,324 representable cuts. In each closure, reassigning
crossings on both children works directly. Starting the left with projection
or crossing count works with a reassignment retry on 544 cuts. Four more
settings per closure configure a retry after reassigning both children.
Those retries never fired. The menu distinguishes the three groups and
keeps the original concatenated 1–24 reference preset.

### Reconstruct a concatenated parent

Append the entire right child traversal to the left. Disjoint children each
supply their own first singlet. Count backward value links in each child's
frame, then use their combined count to place the joined traversal into frame
slots with the same cycle walker as the shared-first decoder. The decoder
takes only the two child infons. The tester compares the finished frame and
ordered cycles against the original by singlet identity.

For all 14 concatenated presets through size 24, both structures matched
on all 4,324 representable cuts, including all 3,773 without a singleton
child. The other 276 reconstructions differed. The explorer reports the
representable subtotal using the child-size bound, so a failed reconstruction
on a representable cut still counts in its denominator.

### Retire sum-directed retries from the singlet tester

The tester builds each child once and diagnoses the sum after both children
are complete. The mismatch diagnosis and the impossible-cut filter still
show what the two child sizes allow. Both the follow-up retry and the
per-child wrong-sum trigger are retired.

With ghosts on, all 14 former concatenated presets produced the same ordered
child frames, value cycles and ghost moves on all 4,600 cuts through size 24.
Eight retry variants never fired. Four retried 544 cuts each and produced the
same structures as direct crossing reassignment. The two direct presets keep
the section and first-return closures for inspecting inherited children with
ghosts off. For example, cutting `*4+2` after one singlet gives the right
child the cycle `(2,1,3)` under section closure and the cycles `(2)`, `(1,3)`
under first return.

### Compare the additive presets

The explorer runs every named shared-first and concatenated preset over the
same inclusive size range with the selected ghost setting. The comparison
window requests one tester summary at a time. It can display either the full
run or the subtotal without a `*1+0` child from that same summary. The
comparison uses the CLI's summary-only output so browsing a case or exporting
the main run can continue while the table fills.

### Publish the explorer with browser-side Python

The public explorer serves the reviewed Python sources and a downloadable ZIP
under `infonApps/assets/`. The page runs the same `run_tests` generator in a
dedicated browser worker using a pinned, self-hosted Python runtime. The desktop
server owns one shared run and can launch CLI processes, so it remains a
localhost tool. Visitors can inspect cases, export JSONL and compare presets
using their own device. IndexedDB holds the latest completed run when browser
storage is available. [Build and page integration](../../theory/infonTester/public-explorer.md)

The opening example uses shared-first cuts with ghosts on across sizes 1–24. The form previews
the number of cases for the selected operation and range. The overview labels
the settings that produced the displayed cases even after the form changes.
Sizes 1–24 give 4,900 shared-first cuts and 4,600 concatenated cuts. Whole
cosets are retired from the operation menu. Their 33,564,024 ordered
allocations through size 24 are still reproducible with the CLI, and saved
results remain readable in the inspector. The preview counts possible splits.
The Python tester still builds and inspects every child in the run.

### Structural additive rules in the standalone Decomposer

Shared First uses the Explorer's mixed preset. Concatenated uses section
closure and crossing reassignment. Only the parent constructor accepts a
numeric value. The child frames and links come from the parent structure and
the cut, and the sum check reads both children after construction. The page
includes these rules inline so the downloaded Decomposer also works offline.

The concatenated result displays its capacity diagnosis after the child reads.
The child sizes bound their sum even if a reading is invalid or ghosts are off.

### Compose typed infons from their singlet links

The standalone Composer assigns fresh identities to the input frames. Shared-0
reuses the first identity in every operand. Concatenated frames are disjoint.
The app folds the operand list from left to right using the Explorer's backward
edge reconstruction. It reads the completed parent's origin edge and verifies
the rotation on every frame slot before displaying the numeric signature.

### CLIP WebSocket evaluation

CLIP accepts one complete Proteus source document per text message. It drains
finite imports, then reads the outcome and value from the same WorldRequest.
Each evaluation runs in a fresh process. This keeps definitions and diagnostics
local to the request and lets the listener accept the next request after an
engine failure. The interactive prompt consumes individual lines and the
stream interface does not expose the root request's outcome.

The CodeDog Websockets request listener assembles fragments and queues replies
on the sending connection. CLIP binds it to the workstation's loopback address.
Model selection and transitive imports resolve under the installed public model
directory. [CLIP wire protocol](../clip-websocket.md)

## D137. Infer affine readings on the original occurrences

The CLIP reproductions exposed two distinct reference bugs. An explicitly
supplied unknown missed a later constraint because only omitted slots
registered their earlier readers. A forwarded T-list could have an existing
correspondence result with an empty position. The parameter now supplies its
actual argument position in that case. The temporary frame that evaluates a
parameter's constraint describes the RHS. The ordinary correspondence frame
still acquires and checks the target occurrence.

Extend D134's coefficient map with request-local equality evidence. A result
carries its required equations through grouping and arithmetic. At settlement
only the accepted result and staged occurrence updates supply evidence.
Sparse exact row elimination substitutes pivots into the rows that use them.
The original witnesses retain the domain checks, independent of pivot order.
A determined reading can refine a represented mutable source in the same
publication as the returned value. Inconsistent equations reject before
publication. A residual equation keeps its operands unresolved. Speculative
alternatives with different binding obligations require further evidence.

A computed reading can feed arithmetic when its application has a checked
arithmetic meaning, or when a selected field exposes an anonymous computed
number. Source names, extents and temporal support belong to their original
occurrences. Giving every numeric nominal an implicit conversion would lose
model constraints. Re-running an entire normalization after every deduction
would repeat work on unrelated occurrences. Both alternatives were declined.

Two earlier positive lattice tests now have unique solutions. The repeated
four-state argument in `linear/wholeOpenEnd` has reading 3. The affine
whole-reading case in `linear/fractionalLatticeHit` has reading 1. In both
cases the equation and the witness domain prove the operand. Feasible
equations with free operands continue to return partial. General nonlinear
solving, implicit unit conversion, and cross-history clock alignment remain
outside this increment.

The language fixtures exercise the two-interior-anchor example, one free
first difference, inconsistent anchors, and exact fractional histories. The
compiled checks retain the original source POVs across normalization and
check that a rejected history publishes no deductions.

Eight independent two-variable calls used 16 equations and 16 row
eliminations. Thirty-two calls used 64 of each. All 38 alternate-history
fixture cases passed, and all ten history examples returned the expected
outcome through the authenticated CLIP endpoint. The full suite retained
its existing open-span alignment failure, `merge/dots/align4b`, in 1,112 tests.

## D138. Evaluate temporal field relationships at the demanded occurrence

The repeated difference in the field-history plan read the previous structural
member of the recipe, a placeholder. Binding each member of a proved equal-width
ordered recipe to its actual record position gives the cursor both its sibling
and its enclosing T-state. A whole record advances these positions together.
A selected member uses its established correspondence and the recipe's lexical
bindings. Named temporal selection can evaluate a reference when its header
alone cannot supply the requested field. Subtracting two checked numeric readings
of the same unparameterized declaration yields a displacement. The two source
occurrences keep their own qualifications. Different declarations still need a
model expressing their conversion.

A predecessor snapshot can describe the same numeric operand as an earlier
record. Carry its original witness so equality evidence from successive
records joins the same equations. A single selected field may need incoming
observations. Index direct structural and fixed-index temporal uses in the
nearby represented ordered records, queue only asserted numeric observations
that use the selected occurrence, and follow their operand witnesses. The
ordinary evaluator checks each queued premise. Unobserved expressions remain
available for later demand. A known selected scalar can complete with free
rational operands when the checked equations are consistent. A residual bound
or lattice obligation still requires evidence. Publishing every determined intermediate would
erase a distinction that callers can observe between demanding one reading
and demanding all of them.

For sparse exact elimination, visit rows that have only one remaining unknown
first. Incidence lists locate the rows affected by each determined column.
A shared listSpec can also create many reading witnesses from one syntax node.
For ordinary positions, equal proof positions must have equal parent occurrences.
Use the parent as a lookup key, then compare the full proof position and binding
environment. Generated and virtual parents keep their existing identity checks.
The residual system still uses D137 elimination and checks the original witness
domains. Repeated full-system settlement would rescan earlier rows. A built-in
difference solver would tie evaluation order to a particular model. Neither
approach is necessary for these affine chains.

Field roles across a whole history remain a separate design question. Shared
temporal support under D117 establishes a field occurrence in one state.

## D139. Link a field-history cell to the field at its containing state

Accept the fixed state listSpec as the persistence evidence. One required
scalar role identifies separate occurrences across one subject’s represented
states. Observations alone cannot distinguish a persistent role from
coincidentally similar records. Qualify the role by its source subject and
declaration. Preserve the selected field and the containing state independently,
so two different fields can share boundary witnesses.

Use an ordinary grouped reference as the field-history listSpec, for example
`{T (%System.x)| ...}`. Parentheses delimit the path before the listSpec
separator. The relation retains the subject and role. A request starting
at a supported cell already has its containing state and can resolve another
field locally. A full read keeps the existing logical layout cursor across
records and embedded spans. Matching the two histories by searching a list,
or computing an ordinal for every cell and seeking into the other list,
would discard that evidence and can sum successively longer prefixes.

A bounded sparse selection can borrow a literal field declaration under its
source repetition occurrence. A checked write needs an actual writable field.
Plain data, an absent field, an open-ended state shape, competing declarations
and an independently timed field do not establish this correspondence. Stage 4
covers applying coupled constraints among these histories.

## D140. Apply a field-history listSpec at its original state

A named field history can give an embedded suffix its own required listSpec.
Its outer listSpec identifies the source role under D139. An explicit prefix
of independent cells delimits the suffix. The first backward difference can
therefore start at the second state and the second difference at the third.
The model supplies every boundary observation.

When the name resolves, check the subject, fixed scalar roles and lexical
bindings. Retain the recipe and its current, preceding or following field
references. At a demanded occurrence the evaluator follows those references
from the original state, including across embedded temporal storage. A reading
or a later observation through either representation uses the same qualified
operand. The ordinary numeric evaluator checks the instantiated expression.
The exact reading solver checks all connected equations before publication.

An earlier implementation picked pivots by allocation order. A new equation
could then rewrite every earlier row in the connected difference chain.
Processing field equations in support order and preferring a pivot at the
latest participating support keeps the earlier free coordinates available for
an interior anchor. This changes elimination order only. The fixed-width
scaling tests measure coefficient visits as well as graph work. Arbitrary
systems can still become dense.

Naming or counting a field view can leave every reading symbolic. For an
isolated demand governed only by same-cell rules, the checked position and a
bounded look behind it establish applicability. For coupled neighbouring roles,
a request walks the connected rules over the represented subject once. Temporary
equations may involve many cells. Only demanded readings and explicit writes
can change the original model. An open endpoint can leave a nonlocal inference
partial.

## D141. Check nested meanings at matched members

On `91f6c79`, `f(2)=f(1)` completed for `#f(x)={g(%x)}` and
`#g(x)=**(%x +1)`. Tracing the two member frames showed that the supplied
side had already computed 2. The receiving definition supplied a finished
predicate frame with the name `g`, its own lexical bindings, and no checked
reading. Member correspondence accepted that name and never requested its
meaning. Reversing the identity made 3 appear in the result.

When an explicit call contributes a matched member, resume that occurrence's
saved evaluation at value strength. The same demand applies to a named
predicate matched against a scalar reading. An already checked value remains
reusable. Record layout, cursor carry and an unselected sibling retain their
existing demand rules. Expanding every named field during layout acquisition
would also demand interiors that a caller had only selected past. Equating
the original arguments directly would reject valid non-injective models.

Two calls can each have a checked affine form before either has a known
reading. Preserve the particular retained definition edge that supplied a
fully checked symbolic form. When it is the field's only outstanding edge
and the matched field carries an equality proof, pass that proof to ordinary
request settlement alongside sibling observations. The definition remains
available and any additional pending relationship still requires evidence.

For batches of 8, 32 and 128 outer calls, each containing two inner calls,
the checked meaning counts were 24, 96 and 384. Member pairs numbered 16,
64 and 256. Queue steps, sequence visits and relationship reads together
numbered 562, 2,242 and 8,962. A separate selected-member test leaves an
invalid sibling untouched. Original operand and publication checks also
cover independent inputs to a constant mapping and conflicting observations
of a repeated argument.

## D142. Render a model reference in CLIP

A render command resolves its reference in the caller's selected world. The
renderer reads geometry from the resulting occurrence and materializes deferred
parts and fields in a scene-owned session, following Slipstream's display path.
A partly known model can produce an image when its required geometry is known.
An unplaced top-level model can be viewed in its own coordinate frame. Child
poses determine how an assembly fits together and require their known axes.
Rendering a text value uses the packet-summary printer so binary fields do not
become raw text.

Mesh generation and transforms come from CodeDog Render3D. The PNG surface
tests triangle depth per pixel because two intersecting meshes, such as a
shaft and its cap, cannot be ordered correctly as whole meshes. CLIP writes
the PNG before reporting its path and uses the existing length-specified
binary string with CRC-32C for optional byte transport.

The ChatGPT connector returns the saved PNG as a named binary MCP resource.
It reads the file on the workstation and verifies its size and content hash
before attaching it. Only the reference and file metadata cross the local
WebSocket, so attaching a PNG does not consume the WebSocket reply budget.
Clients can read the resource again using its content-addressed URI.

## D143. Give CLIP uploads immutable model IDs

An upload stages a private copy of the public Proteus documents and loads its
kernel and world layers through the ordinary CLIP worker. The adapter publishes
the directory by atomic rename after CLIP checks the documents. This keeps
relative inserts at their original logical paths and pins their bytes across
edits to the installed model. A supplied source path can replace either the
kernel or a component it inserts. A component opened by a base is loaded just
once. New world layers inherit the preceding definitions and supply the new
`%W`. The model ID names source files on disk. Each evaluation and render uses
a fresh Agent, so query-local bindings expire with the worker and IDs remain
usable across service restarts.

## D144. Reuse selected scalar readings of an applied model

Two consumers can ask for the same computed coordinate through different
argument paths. Recreating the application's binding environment on each
layout walk prevented reuse of the checked member. Repeated joint composition
then exhausted the CLIP worker's memory during ordinary scalar allocation.

A request can reuse the environment of a fully supplied application at the
same qualified caller in the same lexical scope. A positional value demand
can then reuse a completed numeric member at that exact proof position.
The request checks size demand and staged edits and releases these tables
with its other proofs. Each syntax site keeps its most recent occurrence in
each scope. A request for one coordinate still leaves other coordinates lazy.
The composition cost test checks frame and queue growth for a repeated
two-coordinate transformation.

The negative placement control exposed a second application issue. A supplied
list could turn a forwarding definition such as `#outer(x)=leaf(%x)` into a
bare name test. In strict correspondence the forwarded call supplies its
computed members, so the reverse comparison and the forward comparison both
reject a conflicting member.

## D145. Preserve the receiving temporal cell's reading witness

Retention used to replace an unknown numeric cell with a private description
of its equally unknown predecessor. Observations refined the receiving
argument, while its returned view still referred to the predecessor. When the
predecessor supplies only an unconstrained numeric occurrence, retain the
receiving witness. Known predecessor readings and explicit independent
states continue through ordinary retention. The history fixtures exercise
durable projections, different observations, conflicts and an unobserved cell.

## D146. Resume a grouped operand's pending nominal comparison

An explicitly qualified group can receive an operand with a checked meaning
before its outer meaning has been examined. Preserve the operand and its
comparison edge in the existing pending-check list. Applying the outer
meaning resumes the ordinary identity, value and extent checks. This allows a
computed sized phase to flow into a compatible role, while incompatible
readings still reject.

## D147. Check products after their operands become known

When both factors of an affine product are unknown, carry the two readings
and a result witness with the consuming expression's proof. Only required
proofs participate in settlement. After exact linear elimination establishes
both factors, their product supplies one exact row for the result. Each
additional pass settles at least one product. An undetermined required
product stays partial, and a contradictory product rejects. Repeated passes
preserve the original equation coefficients and pivot constants. This permits
checking a recovered phase's norm in either observation order without
inverting a square or introducing a new arithmetic operation.
