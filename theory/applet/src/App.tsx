import { Pause, Play, RotateCcw, StepForward } from "lucide-react";
import { useEffect, useMemo, useState, type ReactNode } from "react";

import {
  buildAdditiveModel,
  type AdditiveChildAnalysis,
} from "./additiveModel";

type Mode = "divisor" | "quotient";

type Coset = {
  id: number;
  items: number[];
};

type Placement = {
  item: number;
  coord: number;
  slot: number;
};

type TransitionMeasure = {
  from: number;
  to: number;
  distance: number;
  spans: number;
  residual: number;
};

type GhostMove = {
  item: number;
  sourceSlot: number;
  ghostSlot: number;
  targetSlot: number;
};

type CaseAnalysis = {
  size: number;
  value: number;
  quotientSize: number;
  divisorSize: number;
  phase: number;
  mode: Mode;
  activeStep: number;
  selectedItems: number[];
  generatedItems: number[];
  mismatchIndex: number;
};

type Focus = "parent" | "divisor" | "quotient";
type DecompositionMode = "additive" | "multiplicative";
type AdditiveBMode = "end" | "zero";

const MAX_SIZE = 24;

const PALETTE = [
  "#dc5f45",
  "#2f9d7e",
  "#5d7ee8",
  "#c35fb7",
  "#d49b2f",
  "#2c9ab7",
  "#8c6ccf",
  "#76a83b",
  "#c45872",
  "#4f8fce",
  "#a86b3c",
  "#4d9a55",
];

const STAGES = [
  "Select",
  "Ignore",
  "Tick ring",
  "Rebase",
] as const;

const GHOST_STAGE = 2;
const REBASE_STAGE = 3;

function range(size: number): number[] {
  return Array.from({ length: size }, (_, index) => index);
}

function mod(value: number, size: number): number {
  return ((value % size) + size) % size;
}

function divisorsOf(size: number): number[] {
  return range(size)
    .map((index) => index + 1)
    .filter((candidate) => size % candidate === 0);
}

function canonicalTraversal(baseline: number[], value: number): number[] {
  const size = baseline.length;
  if (size === 0) return [];

  const indexByItem = new Map(baseline.map((item, index) => [item, index]));
  const items: number[] = [];
  let startItem = baseline[0];
  let currentItem = startItem;

  for (let index = 0; index < size; index += 1) {
    items.push(currentItem);
    const currentIndex = indexByItem.get(currentItem) ?? 0;
    currentItem = baseline[mod(currentIndex + value, size)];

    if (currentItem === startItem) {
      const startIndex = indexByItem.get(startItem) ?? 0;
      currentItem = baseline[mod(startIndex + 1, size)];
      startItem = currentItem;
    }
  }

  return items;
}

function decomposeCosets(baseline: number[], value: number): Coset[] {
  const size = baseline.length;
  const indexByItem = new Map(baseline.map((item, index) => [item, index]));
  const visited = new Set<number>();
  const cosets: Coset[] = [];

  for (const seed of baseline) {
    if (visited.has(seed)) continue;

    const items: number[] = [];
    let current = seed;

    while (!visited.has(current)) {
      items.push(current);
      visited.add(current);
      const currentIndex = indexByItem.get(current) ?? 0;
      current = baseline[mod(currentIndex + value, size)];
    }

    cosets.push({ id: cosets.length, items });
  }

  return cosets;
}

function makeCosetLookup(cosets: Coset[]): Map<number, number> {
  const lookup = new Map<number, number>();
  for (const coset of cosets) {
    for (const item of coset.items) {
      lookup.set(item, coset.id);
    }
  }
  return lookup;
}

function baselineDistance(from: number, to: number, size: number): number {
  return mod(to - from, size);
}

function modeOf(values: number[]): number {
  const counts = new Map<number, number>();
  let bestValue = values[0] ?? 0;
  let bestCount = 0;

  for (const value of values) {
    const count = (counts.get(value) ?? 0) + 1;
    counts.set(value, count);
    if (count > bestCount) {
      bestValue = value;
      bestCount = count;
    }
  }

  return bestValue;
}

// Measure successor links, not traversal neighbours. Every singlet has exactly one
// successor s(x) = frame[rank(x) + value]. A coset restart ("go forward one singlet")
// is not a successor link, so it is never measured. Under value 0 every link is a
// self-link of distance 0, which is how *N+0 (N cosets of one singlet) is told apart
// from *N+1 (one coset of all singlets) without any special case.
function parentTransitionMeasures(
  traversal: number[],
  quotientSize: number,
  parentSize: number,
  value: number,
  parentBaseline: number[] = range(parentSize),
): TransitionMeasure[] {
  const rank = new Map(parentBaseline.map((item, index) => [item, index]));
  return traversal.map((from) => {
    const fromSlot = rank.get(from) ?? 0;
    const to = parentBaseline[mod(fromSlot + value, parentSize)];
    const distance = baselineDistance(fromSlot, rank.get(to) ?? 0, parentSize);
    return {
      from,
      to,
      distance,
      spans: Math.floor(distance / quotientSize),
      residual: distance % quotientSize,
    };
  });
}

function selectDivisorItems(
  parentTraversal: number[],
  divisorSize: number,
  phase: number,
): number[] {
  const start = phase * divisorSize;
  return parentTraversal.slice(start, start + divisorSize);
}

function selectQuotientItems(
  parentTraversal: number[],
  divisorSize: number,
  quotientSize: number,
  phase: number,
): number[] {
  const parentSize = parentTraversal.length;
  const items: number[] = [];
  let startIndex = mod(phase, divisorSize);
  let currentIndex = startIndex;

  for (let index = 0; index < quotientSize; index += 1) {
    items.push(parentTraversal[currentIndex]);
    currentIndex = mod(currentIndex + divisorSize, parentSize);

    if (currentIndex === startIndex) {
      currentIndex = mod(currentIndex + 1, parentSize);
      startIndex = currentIndex;
    }
  }

  return items;
}

function restrictedBaseline(parentBaseline: number[], selectedItems: number[]): number[] {
  const selected = new Set(selectedItems);
  return parentBaseline.filter((item) => selected.has(item));
}

function baselinesMatch(sourceBase: number[], targetBase: Array<number | null>): boolean {
  return sourceBase.length === targetBase.length && sourceBase.every((item, index) => targetBase[index] === item);
}

// Answer-free child construction on an integer tick ring.
// Identity and position are separate. Identities follow the parent's own walk, with its normal
// "forward one singlet" restarts. Positions follow successor steps on a ring of ticks: every
// position is scaled by K = child size, a step is D * K ticks (D = parent-frame distance of the
// child's successor link), and the ring starts at N * K ticks. The ring grows one tick at a time:
//   - when a coset closes on its origin early (its length does not divide the child size), and
//   - until two checks on the child alone pass: (1) each coset's return to its origin is a real
//     successor step that crosses 0, and (2) the crossings counted along the walk equal what the
//     child's own link spacing implies.
// The value is the number of the child's crossings of 0. A walk that never crosses 0 is a set of
// one-singlet cosets and reads 0. Nothing here uses the expected quotient, remainder or frame.
type TickChild = {
  items: number[];
  positions: number[];
  ring: number;
  ticksPerSinglet: number;
  frame: number[];
  value: number;
};

function tickWalk(count: number, ticks: number, step: number, ring: number): number[] | null {
  const positions: number[] = [];
  const used = new Set<number>();
  let origin = 0;
  let current = 0;
  let cosetLength = 0;
  for (let index = 0; index < count; index += 1) {
    positions.push(current);
    used.add(current);
    cosetLength += 1;
    if (index === count - 1) break;
    let next = (current + step) % ring;
    if (next === origin) {
      if (count % cosetLength !== 0) return null;
      next = (origin + ticks) % ring;
      let guard = 0;
      while (used.has(next) && guard++ < count + 2) next = (next + ticks) % ring;
      origin = next;
      cosetLength = 0;
    } else if (used.has(next)) {
      return null;
    }
    current = next;
  }
  return positions;
}

function tickCosets(positions: number[], step: number, ring: number): number[][] {
  const cosets: number[][] = [[0]];
  for (let index = 1; index < positions.length; index += 1) {
    if ((positions[index - 1] + step) % ring === positions[index]) cosets[cosets.length - 1].push(index);
    else cosets.push([index]);
  }
  return cosets;
}

function tickChild(items: number[], successorDistance: number, parentSize: number): TickChild | null {
  const count = items.length;
  const ticks = count;
  const step = successorDistance * ticks;
  for (let ring = parentSize * ticks; ring <= 4 * parentSize * ticks + 2 * ticks; ring += 1) {
    const positions = tickWalk(count, ticks, step, ring);
    if (!positions) continue;
    let crossings = 0;
    let closingIsSuccessor = true;
    for (const coset of tickCosets(positions, step, ring)) {
      coset.forEach((index, offset) => {
        const crosses = positions[index] + step >= ring;
        if (crosses) crossings += 1;
        if (offset === coset.length - 1 && coset.length > 1 && !crosses) closingIsSuccessor = false;
      });
    }
    if (crossings > 0 && !closingIsSuccessor) continue;
    if (count > 1 && crossings >= count) continue;
    const order = positions.map((_, index) => index).sort((left, right) => positions[left] - positions[right]);
    const rankOf = new Map(order.map((index, rank) => [index, rank]));
    const expectedRanks = canonicalTraversal(range(count), count === 1 ? 0 : crossings);
    if (!positions.every((_, index) => rankOf.get(index) === expectedRanks[index])) continue;
    return {
      items,
      positions,
      ring,
      ticksPerSinglet: ticks,
      frame: order.map((index) => items[index]),
      value: crossings,
    };
  }
  return null;
}

function tickPlacement(child: TickChild | null): string {
  if (!child) return "no ring found";
  return child.items.map((item, index) => `${item}@${child.positions[index]}`).join("  ");
}

function selectionOrder(items: number[]): Map<number, number> {
  return new Map(items.map((item, index) => [item, index]));
}

function isStageDisabled(index: number, focus: Focus, rebaseNeeded: boolean): boolean {
  if (focus === "parent") return index >= GHOST_STAGE;
  if (index === GHOST_STAGE) return !rebaseNeeded;
  return false;
}

function nextStage(current: number, focus: Focus, rebaseNeeded: boolean): number {
  for (let offset = 1; offset <= STAGES.length; offset += 1) {
    const candidate = (current + offset) % STAGES.length;
    if (!isStageDisabled(candidate, focus, rebaseNeeded)) return candidate;
  }

  return 0;
}

function stepLabel(
  focus: Focus,
  stage: number,
  divisorSize: number,
  quotientSize: number,
  phase: number,
  rebaseNeeded: boolean,
): string {
  if (focus === "parent") {
    return "Parent source: all singlet identities are visible";
  }

  if (stage === 0) {
    if (focus === "quotient") {
      const startSlot = phase * divisorSize;
      if (phase === 0) {
        return `Step 1: Select the first ${divisorSize} singlets`;
      }
      return `Step 1: Select ${divisorSize} singlets starting at traversal slot ${startSlot}`;
    }
    if (phase === 0) {
      return `Step 1: Select every ${divisorSize}th singlet`;
    }
    return `Step 1: Select every ${divisorSize}th singlet starting at traversal slot ${phase}`;
  }

  if (stage === 1) {
    return "Step 2: Ignore unused singlets";
  }

  if (stage === 2) {
    if (!rebaseNeeded) {
      return "Step 3: Place identities on the tick ring";
    }
    return "Step 3: Place identities on the tick ring; it grows one tick at a time until the child's crossings of 0 are consistent";
  }

  return "Step 4: Order identities by tick position and read the value from the child's crossings of 0";
}

function analyzeCase(
  caseSize: number,
  caseValue: number,
  caseQuotientSize: number,
  casePhase: number,
  caseMode: Mode,
): CaseAnalysis {
  const parentBaseline = range(caseSize);
  const parentTraversal = canonicalTraversal(parentBaseline, caseValue);
  const divisorSize = caseSize / caseQuotientSize;
  const transitionMeasures = parentTransitionMeasures(parentTraversal, caseQuotientSize, caseSize, caseValue);
  const divisorStep = modeOf(transitionMeasures.map((measure) => measure.spans));
  const quotientStep = modeOf(transitionMeasures.map((measure) => measure.residual));
  const divisorItems = selectDivisorItems(parentTraversal, divisorSize, casePhase);
  const quotientItems = selectQuotientItems(parentTraversal, divisorSize, caseQuotientSize, casePhase);
  const activeItems = caseMode === "divisor" ? divisorItems : quotientItems;
  const activePeriod = caseMode === "divisor" ? divisorSize : caseQuotientSize;
  const measuredStep = caseMode === "divisor" ? divisorStep : quotientStep;
  // Construction: the tick ring sees only the child's identities and its successor distance.
  const successorDistance = caseMode === "divisor" ? caseValue : mod(divisorSize * caseValue, caseSize);
  const child = tickChild(activeItems, successorDistance, caseSize);
  const activeStep = child ? child.value : -1;
  const childBaseline = child ? child.frame : [];
  const generatedItems =
    childBaseline.length === activePeriod ? canonicalTraversal(childBaseline, activeStep) : [];
  // Verification only: the successor-link measurement must recompose the parent value, and the
  // child's crossing count must agree with it. The old check could not see *N+0 read as 1.
  const recomposes =
    divisorStep * caseQuotientSize + quotientStep === caseValue && activeStep === measuredStep;

  return {
    size: caseSize,
    value: caseValue,
    quotientSize: caseQuotientSize,
    divisorSize,
    phase: casePhase,
    mode: caseMode,
    activeStep,
    selectedItems: activeItems,
    generatedItems,
    mismatchIndex: recomposes ? firstMismatch(activeItems, generatedItems) : 0,
  };
}

function scanCases(caseSize: number, caseMode: Mode): { total: number; failures: CaseAnalysis[] } {
  const failures: CaseAnalysis[] = [];
  let total = 0;

  for (const caseValue of range(caseSize)) {
    for (const caseQuotientSize of divisorsOf(caseSize)) {
      const divisorSize = caseSize / caseQuotientSize;
      const phaseCount = caseMode === "divisor" ? caseQuotientSize : divisorSize;
      for (let casePhase = 0; casePhase < phaseCount; casePhase += 1) {
        const analysis = analyzeCase(
          caseSize,
          caseValue,
          caseQuotientSize,
          casePhase,
          caseMode,
        );
        total += 1;
        if (analysis.mismatchIndex !== -1) {
          failures.push(analysis);
        }
      }
    }
  }

  return { total, failures };
}

function compactItems(items: Array<number | null>): number[] {
  return items.filter((item): item is number => item !== null);
}

function firstMismatch(left: number[], right: number[]): number {
  const maxLength = Math.max(left.length, right.length);
  for (let index = 0; index < maxLength; index += 1) {
    if (left[index] !== right[index]) return index;
  }
  return -1;
}

function classNames(...names: Array<string | false | undefined>): string {
  return names.filter(Boolean).join(" ");
}

function colorForCoset(cosetId: number): string {
  return PALETTE[cosetId % PALETTE.length];
}

function SingletChip({
  item,
  cosetId,
  muted = false,
  active = false,
  selectionIndex,
  label,
}: {
  item: number | null;
  cosetId?: number;
  muted?: boolean;
  active?: boolean;
  selectionIndex?: number;
  label?: string;
}) {
  const color = item === null ? "#d7dce2" : colorForCoset(cosetId ?? 0);

  return (
    <span
      className={classNames("chip", muted && "chipMuted", active && "chipActive")}
      style={
        {
          "--chip-color": color,
          "--selection-delay": `${selectionIndex ?? 0}`,
        } as React.CSSProperties
      }
      title={label}
    >
      {item === null ? "" : item}
    </span>
  );
}

function Row({
  title,
  items,
  cosetLookup,
  selectedSet,
  fadeUnselected,
  active = false,
}: {
  title: string;
  items: Array<number | null>;
  cosetLookup: Map<number, number>;
  selectedSet?: Set<number>;
  fadeUnselected?: boolean;
  active?: boolean;
}) {
  return (
    <section className={classNames("rowPanel", active && "rowPanelActive")}>
      <div className="rowTitle">{title}</div>
      <div className="chipRow">
        {items.map((item, index) => {
          const cosetId = item === null ? undefined : cosetLookup.get(item) ?? 0;

          return (
            <span className="chipWrap" key={`${title}-${index}-${item ?? "empty"}`}>
              <SingletChip
                item={item}
                cosetId={cosetId}
                muted={fadeUnselected && item !== null && !selectedSet?.has(item)}
              />
            </span>
          );
        })}
      </div>
    </section>
  );
}

function OperationExpression({
  size,
  value,
  quotientSize,
  divisorSize,
  divisorStep,
  quotientStep,
  focus,
}: {
  size: number;
  value: number;
  quotientSize: number;
  divisorSize: number;
  divisorStep: number;
  quotientStep: number;
  focus: Focus;
}) {
  return (
    <div className="operationExpression">
      <span className={classNames("exprToken", focus === "parent" && "exprTokenActive")}>
        *{size}+{value}
      </span>
      <span className="exprOperator">/ {quotientSize}</span>
      <span className="exprOperator">=</span>
      <span className="exprBrace">{"{"}</span>
      <span className={classNames("exprToken", focus === "quotient" && "exprTokenActive")}>
        *{divisorSize}+{divisorStep}
      </span>
      <span className={classNames("exprToken", focus === "divisor" && "exprTokenActive")}>
        *{quotientSize}+{quotientStep}
      </span>
      <span className="exprBrace">{"}"}</span>
    </div>
  );
}

function ParentIdentityMap({
  parentBaseline,
  parentTraversal,
  cosetLookup,
  selectedSet,
  fadeUnselected,
  selectedOrder,
  selectionActive,
  ghostActive,
  rebaseActive,
  ghostMoves,
  stepText,
  active,
  focus,
  size,
  value,
  quotientSize,
  divisorSize,
  divisorStep,
  quotientStep,
  onFocusChange,
  focusLabels = { parent: "Parent", quotient: "Quotient", divisor: "Divisor" },
  operationExpression,
}: {
  parentBaseline: number[];
  parentTraversal: number[];
  cosetLookup: Map<number, number>;
  selectedSet: Set<number>;
  fadeUnselected: boolean;
  selectedOrder: Map<number, number>;
  selectionActive: boolean;
  ghostActive: boolean;
  rebaseActive: boolean;
  ghostMoves: GhostMove[];
  stepText: string;
  active: boolean;
  focus: Focus;
  size: number;
  value: number;
  quotientSize: number;
  divisorSize: number;
  divisorStep: number;
  quotientStep: number;
  onFocusChange: (focus: Focus) => void;
  focusLabels?: Record<Focus, string>;
  operationExpression?: ReactNode;
}) {
  const cellWidth = 42;
  const chipCenter = 17;
  const ghostMoveByItem = new Map(ghostMoves.map((move) => [move.item, move]));
  const ghostMoveBySlot = new Map(ghostMoves.map((move) => [move.ghostSlot, move]));
  const showGhostSlots = ghostActive || rebaseActive;
  const maxGhostSlot = showGhostSlots
    ? Math.max(parentBaseline.length - 1, ...ghostMoves.map((move) => move.ghostSlot))
    : parentBaseline.length - 1;
  const trackCount = maxGhostSlot + 1;
  const trackWidth = trackCount * cellWidth;
  const baselineIndexByItem = new Map(parentBaseline.map((item, index) => [item, index]));
  const ghostMoveText = ghostMoves.map((move) => `${move.item}->${move.ghostSlot}`).join("  ");
  let previousCoset: number | undefined;

  return (
    <section className={classNames("parentMapPanel", active && "rowPanelActive")}>
      <div className="parentMapHeader">
        <div className="rowTitle">Parent identities</div>
        <div className="focusButtons" role="group" aria-label="Displayed object">
          <button
            aria-pressed={focus === "parent"}
            className={classNames(focus === "parent" && "selected")}
            onClick={() => onFocusChange("parent")}
            type="button"
          >
            {focusLabels.parent}
          </button>
          <button
            aria-pressed={focus === "quotient"}
            className={classNames(focus === "quotient" && "selected")}
            onClick={() => onFocusChange("quotient")}
            type="button"
          >
            {focusLabels.quotient}
          </button>
          <button
            aria-pressed={focus === "divisor"}
            className={classNames(focus === "divisor" && "selected")}
            onClick={() => onFocusChange("divisor")}
            type="button"
          >
            {focusLabels.divisor}
          </button>
        </div>
        {operationExpression ?? (
          <OperationExpression
            divisorSize={divisorSize}
            divisorStep={divisorStep}
            focus={focus}
            quotientSize={quotientSize}
            quotientStep={quotientStep}
            size={size}
            value={value}
          />
        )}
      </div>
      <div className={classNames("stepCallout", focus !== "parent" && "stepCalloutActive")}>
        {stepText}
      </div>
      {showGhostSlots && ghostMoves.length > 0 && (
        <div className="ghostMoveSummary">{ghostMoveText}</div>
      )}
      <div className="identityViewport">
        <div className="identityLabels">
          <span>Baseline</span>
          <span>Traversal</span>
        </div>
        <div
          className={classNames("identityTrack", rebaseActive && "identityTrackCompress")}
          style={
            {
              "--identity-count": trackCount,
              width: trackWidth,
            } as React.CSSProperties
          }
        >
          <div className={classNames("identityRow", rebaseActive && "identityRowCompress")}>
            {range(trackCount).map((slot) => {
              const item = parentBaseline[slot] ?? null;
              const targetMove = ghostMoveBySlot.get(slot);
              const keepInRebase = rebaseActive && targetMove !== undefined;
              if (item === null) {
                const ghostItem = parentBaseline[mod(slot, parentBaseline.length)];
                return (
                  <div
                    className={classNames(
                      "identityCell",
                      "identityCellGhost",
                      targetMove && "identityCellGhostTarget",
                      rebaseActive && "identityCellCompress",
                      rebaseActive && !keepInRebase && "identityCellCollapse",
                      keepInRebase && "identityCellKeep",
                    )}
                    key={`baseline-ghost-${slot}`}
                    style={
                      {
                        "--ghost-color": colorForCoset(cosetLookup.get(ghostItem) ?? 0),
                        "--selection-delay": `${targetMove?.targetSlot ?? 0}`,
                      } as React.CSSProperties
                    }
                  >
                    {keepInRebase ? (
                      <span className="identityRelabelWrap">
                        <span className="newLabelBadge">{targetMove.targetSlot}</span>
                        <SingletChip item={targetMove.item} cosetId={cosetLookup.get(targetMove.item)} />
                      </span>
                    ) : (
                      <span className="ghostSlotMarker">
                        <span>{slot}</span>
                        <strong>{ghostItem}</strong>
                      </span>
                    )}
                  </div>
                );
              }

              const ghostMove = ghostMoveByItem.get(item);
              const moving = ghostActive && ghostMove !== undefined && ghostMove.ghostSlot !== slot;
              const keepOriginalInRebase = rebaseActive && targetMove !== undefined;
              const collapseOriginalInRebase = rebaseActive && !keepOriginalInRebase;
              return (
                <div
                  className={classNames(
                    "identityCell",
                    rebaseActive && "identityCellCompress",
                    collapseOriginalInRebase && "identityCellCollapse",
                    keepOriginalInRebase && "identityCellKeep",
                  )}
                  key={`baseline-${item}`}
                  style={
                    {
                      "--selection-delay": `${targetMove?.targetSlot ?? selectedOrder.get(item) ?? 0}`,
                    } as React.CSSProperties
                  }
                >
                  <span
                    className={classNames("identityChipMover", moving && "identityChipMoverActive")}
                    style={
                      {
                        "--ghost-shift": `${((ghostMove?.ghostSlot ?? slot) - slot) * cellWidth}px`,
                        "--selection-delay": `${selectedOrder.get(item) ?? ghostMove?.targetSlot ?? 0}`,
                      } as React.CSSProperties
                    }
                  >
                    {keepOriginalInRebase && <span className="newLabelBadge">{targetMove.targetSlot}</span>}
                    {selectionActive && selectedSet.has(item) && (
                      <span className="selectionBadge">{(selectedOrder.get(item) ?? 0) + 1}</span>
                    )}
                    <SingletChip
                      item={item}
                      active={selectionActive && selectedSet.has(item)}
                      cosetId={cosetLookup.get(item)}
                      muted={fadeUnselected && !selectedSet.has(item)}
                      selectionIndex={selectedOrder.get(item)}
                    />
                  </span>
                </div>
              );
            })}
          </div>
          <svg
            aria-hidden="true"
            className="identityLines"
            preserveAspectRatio="none"
            viewBox={`0 0 ${trackWidth} 70`}
          >
            {parentTraversal.map((item, traversalIndex) => {
              const baselineIndex = baselineIndexByItem.get(item) ?? 0;
              const ghostMove = ghostMoveByItem.get(item);
              const rebaseLine = ghostActive && selectedSet.has(item) && ghostMove !== undefined;
              const lineTargetIndex = rebaseLine ? ghostMove.ghostSlot : baselineIndex;
              const cosetId = cosetLookup.get(item) ?? 0;
              const muted = fadeUnselected && !selectedSet.has(item);
              const selected = selectionActive && selectedSet.has(item);
              const lineDelay = `${(selectedOrder.get(item) ?? ghostMove?.targetSlot ?? 0) * 0.08}s`;
              const sourceX = traversalIndex * cellWidth + chipCenter;
              const baselineX = baselineIndex * cellWidth + chipCenter;
              const targetX = lineTargetIndex * cellWidth + chipCenter;
              return (
                <line
                  className={classNames(
                    "identityLine",
                    muted && "identityLineMuted",
                    selected && "identityLineSelected",
                    rebaseLine && "identityLineRebase",
                  )}
                  key={`line-${traversalIndex}-${item}-${rebaseLine ? targetX : baselineX}`}
                  stroke={colorForCoset(cosetId)}
                  x1={sourceX}
                  x2={baselineX}
                  y1={64}
                  y2={6}
                  style={
                    {
                      "--selection-delay": `${selectedOrder.get(item) ?? 0}`,
                    } as React.CSSProperties
                  }
                >
                  {rebaseLine && (
                    <animate
                      attributeName="x2"
                      begin={lineDelay}
                      dur="1.05s"
                      fill="freeze"
                      from={baselineX}
                      to={targetX}
                    />
                  )}
                </line>
              );
            })}
          </svg>
          {rebaseActive && (
            <svg
              aria-hidden="true"
              className="finalIdentityLines"
              preserveAspectRatio="none"
              viewBox={`0 0 ${trackWidth} 70`}
            >
              {parentTraversal.map((item, traversalIndex) => {
                const ghostMove = ghostMoveByItem.get(item);
                if (!selectedSet.has(item) || ghostMove === undefined) return null;

                const cosetId = cosetLookup.get(item) ?? 0;
                const lineDelay = `${ghostMove.targetSlot * 0.028}s`;
                const sourceX = traversalIndex * cellWidth + chipCenter;
                const compactSourceX = (selectedOrder.get(item) ?? ghostMove.targetSlot) * cellWidth + chipCenter;
                const startTargetX = ghostMove.ghostSlot * cellWidth + chipCenter;
                const targetX = ghostMove.targetSlot * cellWidth + chipCenter;
                return (
                  <line
                    className="finalIdentityLine"
                    key={`final-line-${traversalIndex}-${item}-${ghostMove.targetSlot}`}
                    stroke={colorForCoset(cosetId)}
                    x1={sourceX}
                    x2={startTargetX}
                    y1={64}
                    y2={6}
                  >
                    <animate
                      attributeName="x1"
                      begin={lineDelay}
                      dur="1.65s"
                      fill="freeze"
                      from={sourceX}
                      to={compactSourceX}
                    />
                    <animate
                      attributeName="x2"
                      begin={lineDelay}
                      dur="1.65s"
                      fill="freeze"
                      from={startTargetX}
                      to={targetX}
                    />
                    <animate attributeName="opacity" begin={lineDelay} dur="1.65s" fill="freeze" from="0.7" to="0.96" />
                  </line>
                );
              })}
            </svg>
          )}
          <div className={classNames("identityRow", "traversalIdentityRow", rebaseActive && "identityRowCompress")}>
            {parentTraversal.map((item, index) => {
              const cosetId = cosetLookup.get(item) ?? 0;
              const selected = selectedSet.has(item);
              return (
                <div
                  className={classNames(
                    "identityCell",
                    rebaseActive && "identityCellCompress",
                    rebaseActive && !selected && "identityCellCollapse",
                    rebaseActive && selected && "identityCellKeep",
                  )}
                  key={`traversal-${index}-${item}`}
                  style={
                    {
                      "--selection-delay": `${selectedOrder.get(item) ?? index}`,
                    } as React.CSSProperties
                  }
                >
                  {selectionActive && selected && (
                    <span className="selectionBadge">{(selectedOrder.get(item) ?? 0) + 1}</span>
                  )}
                  <SingletChip
                    item={item}
                    active={selectionActive && selected}
                    cosetId={cosetId}
                    muted={fadeUnselected && !selected}
                    selectionIndex={selectedOrder.get(item)}
                  />
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </section>
  );
}

function ParentCosetStack({
  parentTraversal,
  cosetLookup,
  horizontalPeriod,
  verticalPeriod,
  selectedSet,
  selectedOrder,
  selectionActive,
  fadeUnselected,
  active,
}: {
  parentTraversal: number[];
  cosetLookup: Map<number, number>;
  horizontalPeriod: number;
  verticalPeriod: number;
  selectedSet: Set<number>;
  selectedOrder: Map<number, number>;
  selectionActive: boolean;
  fadeUnselected: boolean;
  active: boolean;
}) {
  const columnCount = Math.max(1, Math.min(parentTraversal.length, Math.round(horizontalPeriod)));
  const rowCount = Math.max(1, Math.ceil(parentTraversal.length / columnCount), Math.round(verticalPeriod));
  const matrixRows = range(rowCount).map((row) =>
    parentTraversal.slice(row * columnCount, row * columnCount + columnCount),
  );

  return (
    <section className={classNames("cosetStrip", active && "rowPanelActive")}>
      <div className="cosetStackHeader">
        <div className="rowTitle">Parent cosets</div>
        <div className="cosetAxisLegend">
          <span>Horizontal period: quotient</span>
          <span>Vertical period: divisor</span>
        </div>
      </div>
      <div className="cosetStackViewport">
        <div
          className="cosetStack"
          style={
            {
              "--coset-cols": columnCount,
            } as React.CSSProperties
          }
        >
          {matrixRows.map((rowItems, row) => (
            <div className="cosetStackRow" key={`stack-row-${row}`}>
              {range(columnCount).map((column) => {
                const item = rowItems[column] ?? null;
                const cosetId = item === null ? undefined : cosetLookup.get(item) ?? 0;
                const selected = item !== null && selectedSet.has(item);
                const muted = item === null || (fadeUnselected && item !== null && !selected);
                return (
                  <div
                    className={classNames(
                      "cosetStackCell",
                      row === 0 && "cosetStackQuotientAxis",
                      column === 0 && "cosetStackDivisorAxis",
                      muted && "cosetStackCellMuted",
                    )}
                    key={`stack-cell-${row}-${column}-${item ?? "empty"}`}
                    style={
                      {
                        "--coset-color": colorForCoset(cosetId ?? 0),
                      } as React.CSSProperties
                    }
                  >
                    {item !== null && selectionActive && selected && (
                      <span className="selectionBadge">{(selectedOrder.get(item) ?? 0) + 1}</span>
                    )}
                      <SingletChip
                        item={item}
                        active={selectionActive && selected}
                        cosetId={cosetId}
                        muted={muted}
                        selectionIndex={item === null ? undefined : selectedOrder.get(item)}
                      />
                  </div>
                );
              })}
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function ScanPanel({
  scan,
  active,
}: {
  scan: { total: number; failures: CaseAnalysis[] };
  active: boolean;
}) {
  const sampleFailures = scan.failures.slice(0, 5);

  return (
    <section className={classNames("scanPanel", active && "rowPanelActive")}>
      <div>
        <div className="rowTitle">Current-size sweep</div>
        <div className="scanSummary">
          {scan.failures.length} failures / {scan.total} cases
        </div>
      </div>
      {sampleFailures.length > 0 && (
        <div className="failureList">
          {sampleFailures.map((failure) => (
            <div
              className="failureItem"
              key={`${failure.mode}-${failure.size}-${failure.value}-${failure.quotientSize}-${failure.phase}`}
            >
              <strong>
                *{failure.size}+{failure.value}, divisor {failure.quotientSize}, phase {failure.phase}
              </strong>
              <span>
                selected [{failure.selectedItems.join(" ")}], got [
                {failure.generatedItems.join(" ")}]
              </span>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

function TransportControls({
  playing,
  onPlayToggle,
  onReset,
  onStep,
}: {
  playing: boolean;
  onPlayToggle: () => void;
  onReset: () => void;
  onStep: () => void;
}) {
  return (
    <div className="transport">
      <button
        className="iconButton"
        onClick={onPlayToggle}
        title={playing ? "Pause" : "Play"}
        type="button"
      >
        {playing ? <Pause size={18} /> : <Play size={18} />}
      </button>
      <button className="iconButton" onClick={onStep} title="Step" type="button">
        <StepForward size={18} />
      </button>
      <button className="iconButton" onClick={onReset} title="Reset" type="button">
        <RotateCcw size={18} />
      </button>
    </div>
  );
}

function DecompositionStageRail({
  focus,
  rebaseNeeded,
  stage,
  onStageChange,
}: {
  focus: Focus;
  rebaseNeeded: boolean;
  stage: number;
  onStageChange: (stage: number) => void;
}) {
  return (
    <nav className="stepRail" aria-label="Evaluation stage">
      {STAGES.map((label, index) => {
        const disabled = isStageDisabled(index, focus, rebaseNeeded);
        return (
          <button
            className={classNames(
              "stepButton",
              index === stage && "selected",
              index < stage && !disabled && "complete",
            )}
            disabled={disabled}
            key={label}
            onClick={() => onStageChange(index)}
            aria-label={`Step ${index + 1}: ${label}`}
            type="button"
          >
            <span className="stepDot">{index + 1}</span>
            <span className="stepLabel">{label}</span>
          </button>
        );
      })}
    </nav>
  );
}

function DecompositionModeSwitch({
  value,
  onChange,
}: {
  value: DecompositionMode;
  onChange: (mode: DecompositionMode) => void;
}) {
  return (
    <div className="modeSwitch" role="group" aria-label="Decomposition mode">
      <button
        aria-pressed={value === "multiplicative"}
        className={classNames(value === "multiplicative" && "selected")}
        onClick={() => onChange("multiplicative")}
        type="button"
      >
        Multiplicative
      </button>
      <button
        aria-pressed={value === "additive"}
        className={classNames(value === "additive" && "selected")}
        onClick={() => onChange("additive")}
        type="button"
      >
        Additive
      </button>
    </div>
  );
}

function infonLabel(size: number, value: number | null): string {
  return value === null ? "—" : `*${size}+${value}`;
}

function additiveStepLabel(
  focus: Focus,
  stage: number,
  aSize: number,
  bMode: AdditiveBMode,
  rebaseNeeded: boolean,
): string {
  if (focus === "parent") return "Parent source: all singlet identities are visible";
  const child = focus === "quotient" ? "A" : "B";
  if (stage === 0) {
    if (focus === "quotient") return `Step 1: Select A's first ${aSize} traversal singlets`;
    return bMode === "end"
      ? "Step 1: Select B from A's shared end through the suffix"
      : "Step 1: Select B from shared singlet 0 and the unselected suffix";
  }
  if (stage === 1) return `Step 2: Ignore singlets outside ${child}`;
  if (stage === GHOST_STAGE) {
    return rebaseNeeded
      ? `Step 3: Move ${child} identities into minimal forward ghost slots`
      : `Step 3: Ghost slots not needed; ${child}'s inherited baseline already matches`;
  }
  return `Step 4: Shrink ignored and ghost singlets, then relabel ${child}`;
}

function AdditiveOperationExpression({
  size,
  value,
  a,
  b,
  focus,
  sumPassed,
}: {
  size: number;
  value: number;
  a: AdditiveChildAnalysis;
  b: AdditiveChildAnalysis;
  focus: Focus;
  sumPassed: boolean;
}) {
  return (
    <div className="operationExpression">
      <span className={classNames("exprToken", focus === "parent" && "exprTokenActive")}>
        *{size}+{value}
      </span>
      <span className="exprOperator">{sumPassed ? "=" : "≠"}</span>
      <span className="exprBrace">{"{"}</span>
      <span className={classNames("exprToken", focus === "quotient" && "exprTokenActive")}>
        *{a.selected.length}+{a.value}
      </span>
      <span className="exprOperator">+</span>
      <span className={classNames("exprToken", focus === "divisor" && "exprTokenActive")}>
        *{b.selected.length}+{b.value}
      </span>
      <span className="exprBrace">{"}"}</span>
    </div>
  );
}

function additiveGhostMoves(details: AdditiveChildAnalysis): GhostMove[] {
  return details.baseline.map((item, targetSlot) => ({
    item,
    sourceSlot: item,
    ghostSlot: details.lifts[targetSlot],
    targetSlot,
  }));
}

function AdditiveDecomposer({ onModeChange }: { onModeChange: (mode: DecompositionMode) => void }) {
  const [size, setSize] = useState(7);
  const [value, setValue] = useState(4);
  const [aSize, setASize] = useState(3);
  const [bMode, setBMode] = useState<AdditiveBMode>("end");
  const [focus, setFocus] = useState<Focus>("parent");
  const [stage, setStage] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1100);
  const activeValue = Math.min(value, size - 1);
  const activeASize = Math.min(aSize, size);
  const model = useMemo(
    () => buildAdditiveModel(size, activeValue, activeASize),
    [activeASize, activeValue, size],
  );
  const b = bMode === "end" ? model.bend : model.b0;
  const activeDetails = focus === "divisor" ? b : model.a;
  const sumPassed = bMode === "end" ? model.sumEnd : model.sum0;
  const rebaseNeeded =
    focus !== "parent" && !baselinesMatch(activeDetails.initialBaseline, activeDetails.baseline);
  const ghostMoves = useMemo(() => additiveGhostMoves(activeDetails), [activeDetails]);
  const generatedItems = canonicalTraversal(activeDetails.baseline, activeDetails.value);
  const mismatchIndex = firstMismatch(activeDetails.selected, generatedItems);
  const evaluationPassed = focus === "parent" || mismatchIndex === -1;
  const passed = evaluationPassed && (focus === "parent" || sumPassed);
  const activeItems = focus === "parent" ? model.parentTraversal : activeDetails.selected;
  const displayedSet = new Set(activeItems);
  const selectedOrder = selectionOrder(activeItems);
  const fadeUnselected = focus !== "parent" && stage >= 1;
  const selectionActive = focus !== "parent" && stage === 0;
  const cosetLookup = useMemo(
    () => makeCosetLookup(decomposeCosets(model.parentBaseline, activeValue)),
    [activeValue, model.parentBaseline],
  );
  const stepText = additiveStepLabel(focus, stage, activeASize, bMode, rebaseNeeded);
  const activeResult =
    focus === "parent"
      ? `*${size}+${activeValue}`
      : infonLabel(activeDetails.selected.length, activeDetails.value);
  const statusText =
    focus === "parent"
      ? "SOURCE"
      : !evaluationPassed
        ? `FAIL @ ${mismatchIndex}`
        : sumPassed
          ? "PASS"
          : "VALUE MISMATCH";

  useEffect(() => {
    setValue((current) => Math.min(current, size - 1));
    setASize((current) => Math.min(current, size));
  }, [size]);

  useEffect(() => {
    if (isStageDisabled(stage, focus, rebaseNeeded)) setStage(1);
  }, [focus, rebaseNeeded, stage]);

  useEffect(() => {
    if (!playing) return;
    const id = window.setInterval(() => {
      setStage((current) => nextStage(current, focus, rebaseNeeded));
    }, speed);
    return () => window.clearInterval(id);
  }, [focus, playing, rebaseNeeded, speed]);

  function handleFocusChange(nextFocus: Focus) {
    setFocus(nextFocus);
    setStage(0);
  }

  return (
    <main className="appShell">
      <header className="topBar">
        <div>
          <h1>Proteus Infon Decomposer</h1>
          <div className="signature">
            *{size}+{activeValue} {sumPassed ? "=" : "≠"} *{activeASize}+{model.a.value} + *{b.selected.length}+
            {b.value} ({bMode === "end" ? "shared end" : "shared 0"})
          </div>
        </div>
        <div className="headerActions">
          <DecompositionModeSwitch value="additive" onChange={onModeChange} />
          <TransportControls
            onPlayToggle={() => setPlaying((current) => !current)}
            onReset={() => setStage(0)}
            onStep={() => setStage((current) => nextStage(current, focus, rebaseNeeded))}
            playing={playing}
          />
        </div>
      </header>

      <section className="controlBand">
        <label className="control">
          <span>Parent size</span>
          <input min={1} max={MAX_SIZE} type="range" value={size} onChange={(event) => setSize(Number(event.target.value))} />
          <input
            min={1}
            max={MAX_SIZE}
            type="number"
            value={size}
            onChange={(event) => setSize(Math.max(1, Math.min(MAX_SIZE, Number(event.target.value))))}
          />
        </label>
        <label className="control">
          <span>Parent value</span>
          <input min={0} max={size - 1} type="range" value={activeValue} onChange={(event) => setValue(Number(event.target.value))} />
          <input
            min={0}
            max={size - 1}
            type="number"
            value={activeValue}
            onChange={(event) => setValue(Math.max(0, Math.min(size - 1, Number(event.target.value))))}
          />
        </label>
        <label className="control compact">
          <span>A size</span>
          <input
            min={1}
            max={size}
            type="number"
            value={activeASize}
            onChange={(event) => setASize(Math.max(1, Math.min(size, Number(event.target.value))))}
          />
        </label>
        <label className="control compact">
          <span>B overlap</span>
          <select value={bMode} onChange={(event) => setBMode(event.target.value as AdditiveBMode)}>
            <option value="end">A end</option>
            <option value="zero">Parent 0</option>
          </select>
        </label>
        <label className="control compact">
          <span>Speed</span>
          <input min={500} max={1800} step={100} type="range" value={speed} onChange={(event) => setSpeed(Number(event.target.value))} />
        </label>
      </section>

      <div className="animationShell">
        <DecompositionStageRail
          focus={focus}
          onStageChange={setStage}
          rebaseNeeded={rebaseNeeded}
          stage={stage}
        />

        <section className="workspace">
          <ParentIdentityMap
            active={focus === "parent" || stage <= REBASE_STAGE}
            cosetLookup={cosetLookup}
            divisorSize={activeASize}
            divisorStep={model.a.value}
            fadeUnselected={fadeUnselected}
            focus={focus}
            focusLabels={{ parent: "Parent", quotient: "A", divisor: "B" }}
            ghostActive={focus !== "parent" && stage === GHOST_STAGE && rebaseNeeded}
            ghostMoves={ghostMoves}
            onFocusChange={handleFocusChange}
            operationExpression={
              <AdditiveOperationExpression
                a={model.a}
                b={b}
                focus={focus}
                size={size}
                sumPassed={sumPassed}
                value={activeValue}
              />
            }
            parentBaseline={model.parentBaseline}
            parentTraversal={model.parentTraversal}
            quotientSize={b.selected.length}
            quotientStep={b.value}
            rebaseActive={focus !== "parent" && stage === REBASE_STAGE}
            selectedOrder={selectedOrder}
            selectedSet={displayedSet}
            selectionActive={selectionActive}
            size={size}
            stepText={stepText}
            value={activeValue}
          />

          {focus === "parent" && (
            <section className="additiveSumGrid" aria-label="Additive result">
              <div className="additiveSumCard parentSumCard">
                <span>Parent</span>
                <strong>*{size}+{activeValue}</strong>
                <small>canonical source traversal</small>
              </div>
              <div className="additiveSumCard">
                <span>A prefix</span>
                <strong>{infonLabel(model.a.selected.length, model.a.value)}</strong>
                <small>first {activeASize} traversal singlets</small>
              </div>
              <div className={classNames("additiveSumCard", sumPassed ? "sumPass" : "sumFail")}>
                <span>B · {bMode === "end" ? "shared A end" : "shared parent 0"}</span>
                <strong>{infonLabel(b.selected.length, b.value)}</strong>
                <small>{sumPassed ? "A + B values match the parent" : "A + B value mismatch"}</small>
              </div>
            </section>
          )}

          {focus !== "parent" && (
            <>
              <Row
                active={stage <= 1}
                cosetLookup={cosetLookup}
                items={activeDetails.selected}
                title={`${focus === "quotient" ? "A" : "B"} selected traversal`}
              />
              <div className="additiveInference">
                {focus === "quotient" ? (
                  <>
                    <div>
                      <span>Step inference</span>
                      <strong>mode ⌊distance × {activeASize} / {size}⌋ = {model.a.value}</strong>
                    </div>
                    <div>
                      <span>Parent distances</span>
                      <strong>
                        {model.a.stepInference?.zeroParent
                          ? "known zero cosets"
                          : `[${model.a.stepInference?.distances.join(" ") ?? ""}]`}
                      </strong>
                    </div>
                    <div>
                      <span>Scaled samples</span>
                      <strong>
                        {model.a.stepInference?.zeroParent
                          ? "[0]"
                          : `[${model.a.stepInference?.samples.join(" ") ?? ""}]`}
                      </strong>
                    </div>
                  </>
                ) : (
                  <>
                    <div>
                      <span>B selection</span>
                      <strong>{bMode === "end" ? "A end + suffix" : "parent 0 + suffix"}</strong>
                    </div>
                    <div>
                      <span>Initial classification</span>
                      <strong>{infonLabel(b.selected.length, b.valueBefore)}</strong>
                    </div>
                    <div>
                      <span>Ghost reconstruction</span>
                      <strong>{b.moves.length} additional {b.moves.length === 1 ? "move" : "moves"}</strong>
                    </div>
                  </>
                )}
              </div>
            </>
          )}

          <section className={classNames("resultBand", passed ? "passBand" : "failBand")}>
            <div>
              <span>Active result</span>
              <strong>{activeResult}</strong>
            </div>
            <div>
              <span>{focus === "parent" ? "Traversal" : "Selected"}</span>
              <strong>[{activeItems.join(" ")}]</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>{statusText}</strong>
            </div>
          </section>

          <section className="additiveCaveat">
            <strong>Experimental rule:</strong> A uses parent-scaled transition inference; B uses canonical/descent reconstruction. Canonical traversal and additive value agreement remain separate checks.
          </section>
        </section>
      </div>
    </main>
  );
}

function MultiplicativeDecomposer({ onModeChange }: { onModeChange: (mode: DecompositionMode) => void }) {
  const [size, setSize] = useState(10);
  const [value, setValue] = useState(5);
  const [quotientSize, setQuotientSize] = useState(2);
  const [phase, setPhase] = useState(0);
  const [focus, setFocus] = useState<Focus>("parent");
  const [stage, setStage] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1100);
  const mode: Mode = focus === "divisor" ? "quotient" : "divisor";
  const quotientOptions = useMemo(() => divisorsOf(size), [size]);
  const effectiveQuotientSize = quotientOptions.includes(quotientSize)
    ? quotientSize
    : quotientOptions[0] ?? 1;
  const activeValue = Math.min(value, size - 1);
  const divisorSize = size / effectiveQuotientSize;
  const phaseMax = focus === "divisor" ? divisorSize - 1 : effectiveQuotientSize - 1;
  const activePhase = Math.min(phase, phaseMax);

  useEffect(() => {
    if (!quotientOptions.includes(quotientSize)) {
      setQuotientSize(quotientOptions[0] ?? 1);
    }
  }, [quotientOptions, quotientSize]);

  useEffect(() => {
    setValue((current) => Math.min(current, size - 1));
  }, [size]);

  useEffect(() => {
    setPhase((current) => Math.min(current, phaseMax));
  }, [phaseMax]);

  function handleFocusChange(nextFocus: Focus) {
    setFocus(nextFocus);
    setStage(0);
  }

  const model = useMemo(() => {
    const parentBaseline = range(size);
    const parentTraversal = canonicalTraversal(parentBaseline, activeValue);
    const parentCosets = decomposeCosets(parentBaseline, activeValue);
    const cosetLookup = makeCosetLookup(parentCosets);
    const transitionMeasures = parentTransitionMeasures(parentTraversal, effectiveQuotientSize, size, activeValue);
    const divisorStep = modeOf(transitionMeasures.map((measure) => measure.spans));
    const quotientStep = modeOf(transitionMeasures.map((measure) => measure.residual));
    const divisorItems = selectDivisorItems(parentTraversal, divisorSize, activePhase);
    const quotientItems = selectQuotientItems(parentTraversal, divisorSize, effectiveQuotientSize, activePhase);
    const activeItems = mode === "divisor" ? divisorItems : quotientItems;
    const activePeriod = mode === "divisor" ? divisorSize : effectiveQuotientSize;
    const inheritedBase = restrictedBaseline(parentBaseline, activeItems);
    // Construction: both children are built on their own tick rings, from identities and
    // successor distances only. The measured steps above are kept for verification.
    const divisorChild = tickChild(divisorItems, activeValue, size);
    const quotientChild = tickChild(quotientItems, mod(divisorSize * activeValue, size), size);
    const activeChild = mode === "divisor" ? divisorChild : quotientChild;
    const activeStep = activeChild ? activeChild.value : -1;
    const activeBase = activeChild ? activeChild.frame : [];
    const ghostMoves: GhostMove[] = [];
    const rebaseNeeded = true;
    const childBaseline = activeBase;
    const generatedItems =
      childBaseline.length === activePeriod ? canonicalTraversal(childBaseline, activeStep) : [];
    const recomposes =
      divisorStep * effectiveQuotientSize + quotientStep === activeValue &&
      divisorChild?.value === divisorStep &&
      quotientChild?.value === quotientStep;
    const mismatchIndex = recomposes ? firstMismatch(activeItems, generatedItems) : 0;
    const scan = scanCases(size, mode);

    return {
      parentBaseline,
      parentTraversal,
      parentCosets,
      cosetLookup,
      divisorSize,
      divisorItems,
      quotientItems,
      activeItems,
      activePeriod,
      activeStep,
      divisorStep,
      quotientStep,
      inheritedBase,
      activeBase,
      activeChild,
      divisorTickStep: divisorChild ? divisorChild.value : -1,
      quotientTickStep: quotientChild ? quotientChild.value : -1,
      ghostMoves,
      rebaseNeeded,
      generatedItems,
      mismatchIndex,
      scan,
    };
  }, [activePhase, activeValue, divisorSize, effectiveQuotientSize, mode, size]);

  useEffect(() => {
    if (isStageDisabled(stage, focus, model.rebaseNeeded)) {
      setStage(1);
    }
  }, [focus, model.rebaseNeeded, stage]);

  useEffect(() => {
    if (!playing) return;
    const id = window.setInterval(() => {
      setStage((current) => nextStage(current, focus, model.rebaseNeeded));
    }, speed);
    return () => window.clearInterval(id);
  }, [focus, model.rebaseNeeded, playing, speed]);

  const activeItems = mode === "divisor" ? model.divisorItems : model.quotientItems;
  const displayedItems = focus === "parent" ? model.parentTraversal : activeItems;
  const displayedSet = new Set(displayedItems);
  const selectedOrder = selectionOrder(displayedItems);
  const fadeUnselected = focus !== "parent" && stage >= 1;
  const selectionActive = focus !== "parent" && stage === 0;
  const tick = model.activeChild;
  const tickText = tick
    ? `${tick.ring} ticks (${tick.ticksPerSinglet} per singlet, started at ${size * tick.ticksPerSinglet}): ${tickPlacement(tick)}`
    : "no ring found";
  const baseStepText = stepLabel(focus, stage, model.divisorSize, effectiveQuotientSize, activePhase, model.rebaseNeeded);
  const stepText =
    focus !== "parent" && stage === GHOST_STAGE
      ? `${baseStepText}. Ring of ${tickText}`
      : focus !== "parent" && stage === REBASE_STAGE && tick
        ? `${baseStepText}: ${tick.value} crossings, frame [${tick.frame.join(" ")}]`
        : baseStepText;
  const passed = focus === "parent" || model.mismatchIndex === -1;
  const activeResult = focus === "parent" ? `*${size}+${activeValue}` : `*${model.activePeriod}+${model.activeStep}`;
  const statusText =
    focus === "parent" ? "SOURCE" : passed ? "PASS" : `FAIL @ ${model.mismatchIndex}`;

  return (
    <main className="appShell">
      <header className="topBar">
        <div>
          <h1>Proteus Infon Decomposer</h1>
          <div className="signature">
            *{size}+{activeValue} = *{model.divisorSize}+{model.divisorTickStep} x *{effectiveQuotientSize}+
            {model.quotientTickStep}
          </div>
        </div>
        <div className="headerActions">
          <DecompositionModeSwitch value="multiplicative" onChange={onModeChange} />
          <TransportControls
            onPlayToggle={() => setPlaying((current) => !current)}
            onReset={() => setStage(0)}
            onStep={() => setStage((current) => nextStage(current, focus, model.rebaseNeeded))}
            playing={playing}
          />
        </div>
      </header>

      <section className="controlBand">
        <label className="control">
          <span>Size</span>
          <input
            min={1}
            max={MAX_SIZE}
            type="range"
            value={size}
            onChange={(event) => setSize(Number(event.target.value))}
          />
          <input
            min={1}
            max={MAX_SIZE}
            type="number"
            value={size}
            onChange={(event) => setSize(Math.max(1, Math.min(MAX_SIZE, Number(event.target.value))))}
          />
        </label>
        <label className="control">
          <span>Value</span>
          <input
            min={0}
            max={size - 1}
            type="range"
            value={activeValue}
            onChange={(event) => setValue(Number(event.target.value))}
          />
          <input
            min={0}
            max={size - 1}
            type="number"
            value={activeValue}
            onChange={(event) => setValue(Math.max(0, Math.min(size - 1, Number(event.target.value))))}
          />
        </label>
        <label className="control compact">
          <span>Divisor</span>
          <select value={effectiveQuotientSize} onChange={(event) => setQuotientSize(Number(event.target.value))}>
            {quotientOptions.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </label>
        <label className="control compact">
          <span>Phase</span>
          <input
            min={0}
            max={Math.max(0, phaseMax)}
            type="number"
            value={activePhase}
            onChange={(event) =>
              setPhase(Math.max(0, Math.min(phaseMax, Number(event.target.value))))
            }
          />
        </label>
        <label className="control compact">
          <span>Speed</span>
          <input
            min={500}
            max={1800}
            step={100}
            type="range"
            value={speed}
            onChange={(event) => setSpeed(Number(event.target.value))}
          />
        </label>
      </section>

      <div className="animationShell">
        <DecompositionStageRail
          focus={focus}
          onStageChange={setStage}
          rebaseNeeded={model.rebaseNeeded}
          stage={stage}
        />

        <section className="workspace">
          <ParentIdentityMap
            active={focus === "parent" || stage <= REBASE_STAGE}
            cosetLookup={model.cosetLookup}
            divisorSize={model.divisorSize}
            divisorStep={model.divisorTickStep}
            fadeUnselected={fadeUnselected}
            focus={focus}
            ghostActive={focus !== "parent" && stage === GHOST_STAGE && model.rebaseNeeded}
            ghostMoves={model.ghostMoves}
            onFocusChange={handleFocusChange}
            parentBaseline={model.parentBaseline}
            parentTraversal={model.parentTraversal}
            quotientSize={effectiveQuotientSize}
            quotientStep={model.quotientTickStep}
            rebaseActive={focus !== "parent" && stage === REBASE_STAGE}
            selectedOrder={selectedOrder}
            selectedSet={displayedSet}
            selectionActive={selectionActive}
            size={size}
            stepText={stepText}
            value={activeValue}
          />

          <ParentCosetStack
            active={focus === "parent" && stage === 0}
            cosetLookup={model.cosetLookup}
            fadeUnselected={fadeUnselected}
            horizontalPeriod={model.divisorSize}
            parentTraversal={model.parentTraversal}
            selectedOrder={selectedOrder}
            selectedSet={displayedSet}
            selectionActive={selectionActive}
            verticalPeriod={effectiveQuotientSize}
          />

          {focus !== "parent" && (
            <>
              <Row
                title={focus === "quotient" ? "Remaining quotient singlets" : "Remaining divisor singlets"}
                items={activeItems}
                cosetLookup={model.cosetLookup}
                active={stage <= 1}
              />
            </>
          )}

          <section className={classNames("resultBand", passed ? "passBand" : "failBand")}>
            <div>
              <span>Active result</span>
              <strong>{activeResult}</strong>
            </div>
            <div>
              <span>{focus === "parent" ? "Traversal" : "Selected"}</span>
              <strong>[{displayedItems.join(" ")}]</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>{statusText}</strong>
            </div>
            {focus !== "parent" && (
              <div>
                <span>Tick ring</span>
                <strong>{tickText}</strong>
              </div>
            )}
          </section>

          {focus !== "parent" && (
            <ScanPanel scan={model.scan} active={!passed || model.scan.failures.length > 0} />
          )}
        </section>
      </div>
    </main>
  );
}

function App() {
  const [mode, setMode] = useState<DecompositionMode>("multiplicative");
  return mode === "additive" ? (
    <AdditiveDecomposer onModeChange={setMode} />
  ) : (
    <MultiplicativeDecomposer onModeChange={setMode} />
  );
}

export { AdditiveDecomposer, App };
