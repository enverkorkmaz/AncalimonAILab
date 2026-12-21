"""Rule-based and Fibonacci-scored Elliott Wave detector.

Supported v1 structures (evaluated on alternating confirmed Pivot sequences):
- 5-wave Impulse (`impulse_5`): bullish and bearish.
  Note: Truncated 5th waves are intentionally excluded in v1 to suppress noise.
- ABC Zigzag (`zigzag_abc`): bullish (upward A-B-C) and bearish (downward A-B-C).

Diagonals, flats, and triangles are out of v1 scope.
"""
from __future__ import annotations

import math
from typing import Literal, Sequence

from backend.models import ElliottPattern, Pivot, RuleCheck, WaveLeg

_BULLISH_IMPULSE_KINDS: tuple[str, ...] = ("low", "high", "low", "high", "low", "high")
_BEARISH_IMPULSE_KINDS: tuple[str, ...] = ("high", "low", "high", "low", "high", "low")
_BULLISH_ZIGZAG_KINDS: tuple[str, ...] = ("low", "high", "low", "high")
_BEARISH_ZIGZAG_KINDS: tuple[str, ...] = ("high", "low", "high", "low")

_IMPULSE_LABELS: tuple[str, ...] = ("0", "1", "2", "3", "4", "5")
_ZIGZAG_LABELS: tuple[str, ...] = ("0", "A", "B", "C")


def score_ratio_targets(
    ratio: float,
    targets: tuple[float, ...],
    max_rel_error: float = 0.5,
) -> float:
    """Return a 0.0..1.0 proximity score against the closest Fibonacci target.

    Score decays linearly with relative error ``|ratio - target| / target`` and
    clamps to 0.0 once relative error reaches ``max_rel_error``.
    """
    if not targets or not math.isfinite(ratio):
        return 0.0

    best = 0.0
    for target in targets:
        if target <= 0.0 or not math.isfinite(target):
            continue
        rel_error = abs(ratio - target) / target
        if max_rel_error <= 0.0:
            candidate = 1.0 if rel_error == 0.0 else 0.0
        else:
            candidate = max(0.0, 1.0 - (rel_error / max_rel_error))
        if candidate > best:
            best = candidate

    return max(0.0, min(1.0, best))


def _is_strictly_chronological(window: Sequence[Pivot]) -> bool:
    return all(window[i].idx < window[i + 1].idx for i in range(len(window) - 1))


def _to_wave_legs(window: Sequence[Pivot], labels: tuple[str, ...]) -> list[WaveLeg]:
    return [
        WaveLeg(
            label=label,
            idx=pivot.idx,
            ts=pivot.ts,
            price=pivot.price,
            confirm_idx=pivot.confirm_idx,
        )
        for label, pivot in zip(labels, window)
    ]


def _evaluate_impulse(window: Sequence[Pivot]) -> ElliottPattern | None:
    kinds = tuple(p.kind for p in window)
    direction: Literal["bullish", "bearish"]
    if kinds == _BULLISH_IMPULSE_KINDS:
        direction = "bullish"
    elif kinds == _BEARISH_IMPULSE_KINDS:
        direction = "bearish"
    else:
        return None

    if not _is_strictly_chronological(window):
        return None

    p0, p1, p2, p3, p4, p5 = window
    len1 = abs(p1.price - p0.price)
    len2 = abs(p2.price - p1.price)
    len3 = abs(p3.price - p2.price)
    len4 = abs(p4.price - p3.price)
    len5 = abs(p5.price - p4.price)

    if len1 <= 0.0 or len3 <= 0.0 or len5 <= 0.0:
        return None

    if direction == "bullish":
        # Directional consistency for alternating swing pivots
        if not (p1.price > p0.price and p2.price < p1.price and p4.price < p3.price):
            return None
        # Cardinal Rule 1: Wave 2 cannot retrace >= 100% of Wave 1
        rule_w2 = p2.price > p0.price
        # Cardinal Rule 3: Wave 4 cannot overlap Wave 1 price territory
        rule_w4 = p4.price > p1.price
        # Trend progression (no truncated 5th wave in v1)
        rule_trend = p3.price > p1.price and p5.price > p3.price
    else:
        if not (p1.price < p0.price and p2.price > p1.price and p4.price > p3.price):
            return None
        rule_w2 = p2.price < p0.price
        rule_w4 = p4.price < p1.price
        rule_trend = p3.price < p1.price and p5.price < p3.price

    # Cardinal Rule 2: Wave 3 cannot be the shortest of Waves 1, 3, and 5
    rule_w3 = len3 > min(len1, len5)

    if not (rule_w2 and rule_w3 and rule_w4 and rule_trend):
        return None

    w2_retr_of_w1 = len2 / len1
    w3_ext_of_w1 = len3 / len1
    w4_retr_of_w3 = len4 / len3
    w5_to_w1 = len5 / len1

    fib_ratios = {
        "w2_retr_of_w1": round(w2_retr_of_w1, 4),
        "w3_ext_of_w1": round(w3_ext_of_w1, 4),
        "w4_retr_of_w3": round(w4_retr_of_w3, 4),
        "w5_to_w1": round(w5_to_w1, 4),
    }

    score_raw = (
        25.0 * score_ratio_targets(w2_retr_of_w1, (0.50, 0.618))
        + 35.0 * score_ratio_targets(w3_ext_of_w1, (1.618, 2.618))
        + 20.0 * score_ratio_targets(w4_retr_of_w3, (0.236, 0.382))
        + 20.0 * score_ratio_targets(w5_to_w1, (0.618, 1.000))
    )
    score = round(max(0.0, min(100.0, score_raw)), 2)

    cmp_w2 = ">" if direction == "bullish" else "<"
    cmp_w4 = ">" if direction == "bullish" else "<"
    cmp_tr = ">" if direction == "bullish" else "<"

    rules = [
        RuleCheck(
            name="wave2_no_full_retrace",
            passed=True,
            detail=(
                f"P2 ({p2.price:.6g}) {cmp_w2} P0 ({p0.price:.6g}); "
                f"W2/W1={w2_retr_of_w1:.3f} (< 1.000)"
            ),
        ),
        RuleCheck(
            name="wave3_not_shortest",
            passed=True,
            detail=(
                f"len3 ({len3:.6g}) > min(len1={len1:.6g}, len5={len5:.6g}); "
                f"W3/W1={w3_ext_of_w1:.3f}"
            ),
        ),
        RuleCheck(
            name="wave4_no_overlap",
            passed=True,
            detail=(
                f"P4 ({p4.price:.6g}) {cmp_w4} P1 ({p1.price:.6g}); "
                f"W4/W3={w4_retr_of_w3:.3f}"
            ),
        ),
        RuleCheck(
            name="trend_progression",
            passed=True,
            detail=(
                f"P3 ({p3.price:.6g}) {cmp_tr} P1 ({p1.price:.6g}) and "
                f"P5 ({p5.price:.6g}) {cmp_tr} P3 ({p3.price:.6g}) "
                "(truncation excluded in v1)"
            ),
        ),
    ]

    invalidation_price = p0.price
    confirm_idx = max(p.confirm_idx for p in window)
    summary = (
        f"{direction.capitalize()} 5-wave impulse (score {score:.1f}/100): "
        f"W2/W1={w2_retr_of_w1:.3f}, W3/W1={w3_ext_of_w1:.3f}, "
        f"W4/W3={w4_retr_of_w3:.3f}, W5/W1={w5_to_w1:.3f}. "
        f"Full-count invalidation at P0={invalidation_price:.6g} "
        "(truncated 5th waves excluded in v1)."
    )

    return ElliottPattern(
        pattern_type="impulse_5",
        direction=direction,
        points=_to_wave_legs(window, _IMPULSE_LABELS),
        rules=rules,
        fib_ratios=fib_ratios,
        score=score,
        invalidation_price=invalidation_price,
        confirm_idx=confirm_idx,
        summary=summary,
    )


def _evaluate_zigzag(window: Sequence[Pivot]) -> ElliottPattern | None:
    kinds = tuple(p.kind for p in window)
    direction: Literal["bullish", "bearish"]
    if kinds == _BEARISH_ZIGZAG_KINDS:
        direction = "bearish"
    elif kinds == _BULLISH_ZIGZAG_KINDS:
        direction = "bullish"
    else:
        return None

    if not _is_strictly_chronological(window):
        return None

    p0, p1, p2, p3 = window
    len_a = abs(p1.price - p0.price)
    len_b = abs(p2.price - p1.price)
    len_c = abs(p3.price - p2.price)

    if len_a <= 0.0:
        return None

    if direction == "bearish":
        # Downward A-B-C: high(0) -> low(A) -> high(B) -> low(C)
        if not (p1.price < p0.price and p2.price > p1.price):
            return None
        rule_b = p2.price < p0.price
        rule_c = p3.price < p1.price
    else:
        # Upward A-B-C: low(0) -> high(A) -> low(B) -> high(C)
        if not (p1.price > p0.price and p2.price < p1.price):
            return None
        rule_b = p2.price > p0.price
        rule_c = p3.price > p1.price

    if not (rule_b and rule_c):
        return None

    b_retr_of_a = len_b / len_a
    c_to_a = len_c / len_a

    fib_ratios = {
        "b_retr_of_a": round(b_retr_of_a, 4),
        "c_to_a": round(c_to_a, 4),
    }

    score_raw = (
        45.0 * score_ratio_targets(b_retr_of_a, (0.50, 0.618))
        + 55.0 * score_ratio_targets(c_to_a, (1.000, 1.618, 0.618))
    )
    score = round(max(0.0, min(100.0, score_raw)), 2)

    cmp_dir = "<" if direction == "bearish" else ">"
    rules = [
        RuleCheck(
            name="wave_b_no_full_retrace",
            passed=True,
            detail=(
                f"B ({p2.price:.6g}) {cmp_dir} P0 ({p0.price:.6g}); "
                f"B/A={b_retr_of_a:.3f} (< 1.000)"
            ),
        ),
        RuleCheck(
            name="wave_c_beyond_a",
            passed=True,
            detail=(
                f"C ({p3.price:.6g}) {cmp_dir} A ({p1.price:.6g}); "
                f"C/A={c_to_a:.3f}"
            ),
        ),
    ]

    invalidation_price = p0.price
    confirm_idx = max(p.confirm_idx for p in window)
    summary = (
        f"{direction.capitalize()} ABC zigzag (score {score:.1f}/100): "
        f"B/A={b_retr_of_a:.3f}, C/A={c_to_a:.3f}. "
        f"Invalidation at P0={invalidation_price:.6g}."
    )

    return ElliottPattern(
        pattern_type="zigzag_abc",
        direction=direction,
        points=_to_wave_legs(window, _ZIGZAG_LABELS),
        rules=rules,
        fib_ratios=fib_ratios,
        score=score,
        invalidation_price=invalidation_price,
        confirm_idx=confirm_idx,
        summary=summary,
    )


def detect_elliott_patterns(
    pivots: list[Pivot],
    min_score: float = 40.0,
    max_patterns: int = 12,
) -> list[ElliottPattern]:
    """Detect Elliott 5-wave impulses and ABC zigzags from alternating pivots.

    Does not mutate ``pivots``. Results meeting ``score >= min_score`` are
    sorted by recency (``points[-1].idx`` desc), then score desc, and capped
    to ``max_patterns``.
    """
    if max_patterns <= 0 or len(pivots) < 4:
        return []

    detected: list[ElliottPattern] = []

    if len(pivots) >= 6:
        for i in range(len(pivots) - 5):
            pattern = _evaluate_impulse(pivots[i : i + 6])
            if pattern is not None and pattern.score >= min_score:
                detected.append(pattern)

    for i in range(len(pivots) - 3):
        pattern = _evaluate_zigzag(pivots[i : i + 4])
        if pattern is not None and pattern.score >= min_score:
            detected.append(pattern)

    detected.sort(
        key=lambda p: (p.points[-1].idx, p.score, p.pattern_type == "impulse_5"),
        reverse=True,
    )
    return detected[:max_patterns]
