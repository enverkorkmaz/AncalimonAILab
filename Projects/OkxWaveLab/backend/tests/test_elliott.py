"""Unit tests for backend.elliott."""
from __future__ import annotations

import copy
import unittest

from backend.elliott import detect_elliott_patterns, score_ratio_targets
from backend.models import Pivot


def _make_pivot(
    idx: int,
    price: float,
    kind: str,
    confirm_idx: int | None = None,
) -> Pivot:
    c_idx = idx + 2 if confirm_idx is None else confirm_idx
    return Pivot(
        idx=idx,
        ts=1_700_000_000_000 + idx * 60_000,
        price=price,
        kind=kind,  # type: ignore[arg-type]
        confirm_idx=c_idx,
        confirm_ts=1_700_000_000_000 + c_idx * 60_000,
    )


def _ideal_bullish_impulse_pivots() -> list[Pivot]:
    # W1 = +100 (100 -> 200)
    # W2 = -61.8 (200 -> 138.2)  => W2/W1 = 0.618
    # W3 = +161.8 (138.2 -> 300) => W3/W1 = 1.618
    # W4 = -61.8076 (300 -> 238.1924) => W4/W3 = 0.382
    # W5 = +100 (238.1924 -> 338.1924) => W5/W1 = 1.000
    w4_len = 161.8 * 0.382
    p4_price = 300.0 - w4_len
    p5_price = p4_price + 100.0
    return [
        _make_pivot(0, 100.0, "low", confirm_idx=2),
        _make_pivot(10, 200.0, "high", confirm_idx=13),
        _make_pivot(20, 138.2, "low", confirm_idx=24),
        _make_pivot(35, 300.0, "high", confirm_idx=39),
        _make_pivot(45, p4_price, "low", confirm_idx=48),
        _make_pivot(60, p5_price, "high", confirm_idx=66),
    ]


def _ideal_bearish_impulse_pivots() -> list[Pivot]:
    # Mirror of bullish around 500
    return [
        _make_pivot(
            p.idx,
            600.0 - p.price,
            "high" if p.kind == "low" else "low",
            confirm_idx=p.confirm_idx,
        )
        for p in _ideal_bullish_impulse_pivots()
    ]


class TestScoreRatioTargets(unittest.TestCase):
    def test_exact_target_scores_one(self) -> None:
        self.assertAlmostEqual(score_ratio_targets(0.618, (0.50, 0.618)), 1.0, places=6)

    def test_linear_decay_and_clamp(self) -> None:
        # 25% rel error with max_rel_error=0.5 => 0.5
        self.assertAlmostEqual(score_ratio_targets(1.25, (1.0,), max_rel_error=0.5), 0.5, places=6)
        # >= max_rel_error => 0.0
        self.assertEqual(score_ratio_targets(1.5, (1.0,), max_rel_error=0.5), 0.0)
        self.assertEqual(score_ratio_targets(float("nan"), (1.0,)), 0.0)
        self.assertEqual(score_ratio_targets(1.0, ()), 0.0)


class TestElliottImpulse(unittest.TestCase):
    def test_ideal_bullish_impulse(self) -> None:
        pivots = _ideal_bullish_impulse_pivots()
        snapshot = copy.deepcopy(pivots)

        patterns = detect_elliott_patterns(pivots, min_score=80.0)
        impulses = [p for p in patterns if p.pattern_type == "impulse_5"]

        self.assertEqual(len(impulses), 1)
        imp = impulses[0]
        self.assertEqual(imp.direction, "bullish")
        self.assertEqual([pt.label for pt in imp.points], ["0", "1", "2", "3", "4", "5"])
        self.assertGreaterEqual(imp.score, 99.0)
        self.assertEqual(len(imp.rules), 4)
        self.assertTrue(all(r.passed for r in imp.rules))
        self.assertEqual(imp.invalidation_price, 100.0)
        self.assertEqual(imp.confirm_idx, 66)
        self.assertAlmostEqual(imp.fib_ratios["w2_retr_of_w1"], 0.618, places=4)
        self.assertAlmostEqual(imp.fib_ratios["w3_ext_of_w1"], 1.618, places=4)
        self.assertAlmostEqual(imp.fib_ratios["w4_retr_of_w3"], 0.382, places=4)
        self.assertAlmostEqual(imp.fib_ratios["w5_to_w1"], 1.0, places=4)
        self.assertIn("P0", imp.summary)
        # Input must not be mutated
        self.assertEqual(pivots, snapshot)

    def test_ideal_bearish_impulse(self) -> None:
        pivots = _ideal_bearish_impulse_pivots()
        patterns = detect_elliott_patterns(pivots, min_score=80.0)
        impulses = [p for p in patterns if p.pattern_type == "impulse_5"]

        self.assertEqual(len(impulses), 1)
        imp = impulses[0]
        self.assertEqual(imp.direction, "bearish")
        self.assertEqual([pt.label for pt in imp.points], ["0", "1", "2", "3", "4", "5"])
        self.assertGreaterEqual(imp.score, 99.0)
        self.assertTrue(all(r.passed for r in imp.rules))
        self.assertEqual(imp.invalidation_price, 500.0)
        self.assertEqual(imp.confirm_idx, 66)

    def test_rejects_wave2_full_or_deeper_retracement(self) -> None:
        for bad_p2 in (100.0, 95.0):
            pivots = _ideal_bullish_impulse_pivots()
            pivots[2] = _make_pivot(20, bad_p2, "low", confirm_idx=24)
            impulses = [
                p for p in detect_elliott_patterns(pivots, min_score=0.0)
                if p.pattern_type == "impulse_5"
            ]
            self.assertEqual(impulses, [], f"Expected rejection for P2={bad_p2}")

    def test_rejects_wave3_shortest(self) -> None:
        # W1 = 100 (100 -> 200), W2 = -50 (200 -> 150)
        # W3 = 60 (150 -> 210), W4 = -5 (210 -> 205), W5 = 80 (205 -> 285)
        # len3=60 < min(len1=100, len5=80) => invalid even though trend & no-overlap hold
        pivots = [
            _make_pivot(0, 100.0, "low"),
            _make_pivot(10, 200.0, "high"),
            _make_pivot(20, 150.0, "low"),
            _make_pivot(30, 210.0, "high"),
            _make_pivot(40, 205.0, "low"),
            _make_pivot(50, 285.0, "high"),
        ]
        impulses = [
            p for p in detect_elliott_patterns(pivots, min_score=0.0)
            if p.pattern_type == "impulse_5"
        ]
        self.assertEqual(impulses, [])

    def test_rejects_wave4_overlap_with_wave1(self) -> None:
        for bad_p4 in (200.0, 195.0):
            pivots = _ideal_bullish_impulse_pivots()
            pivots[4] = _make_pivot(45, bad_p4, "low", confirm_idx=48)
            impulses = [
                p for p in detect_elliott_patterns(pivots, min_score=0.0)
                if p.pattern_type == "impulse_5"
            ]
            self.assertEqual(impulses, [], f"Expected rejection for P4={bad_p4}")

    def test_rejects_truncated_fifth_wave_in_v1(self) -> None:
        pivots = _ideal_bullish_impulse_pivots()
        # P5 below P3 (300.0)
        pivots[5] = _make_pivot(60, 290.0, "high", confirm_idx=66)
        impulses = [
            p for p in detect_elliott_patterns(pivots, min_score=0.0)
            if p.pattern_type == "impulse_5"
        ]
        self.assertEqual(impulses, [])

    def test_confirm_idx_uses_max_in_window(self) -> None:
        pivots = _ideal_bullish_impulse_pivots()
        # Put an unusually late confirmation index on an earlier pivot in the window
        pivots[2] = _make_pivot(20, 138.2, "low", confirm_idx=99)
        impulses = [
            p for p in detect_elliott_patterns(pivots, min_score=0.0)
            if p.pattern_type == "impulse_5"
        ]
        self.assertEqual(len(impulses), 1)
        self.assertEqual(impulses[0].confirm_idx, 99)


class TestElliottZigzag(unittest.TestCase):
    def test_valid_bearish_zigzag(self) -> None:
        # 0(200) -> A(100) [lenA=100] -> B(161.8) [B/A=0.618] -> C(61.8) [C/A=1.0]
        pivots = [
            _make_pivot(0, 200.0, "high", confirm_idx=3),
            _make_pivot(10, 100.0, "low", confirm_idx=15),
            _make_pivot(20, 161.8, "high", confirm_idx=23),
            _make_pivot(30, 61.8, "low", confirm_idx=38),
        ]
        patterns = detect_elliott_patterns(pivots, min_score=80.0)
        self.assertEqual(len(patterns), 1)
        zz = patterns[0]
        self.assertEqual(zz.pattern_type, "zigzag_abc")
        self.assertEqual(zz.direction, "bearish")
        self.assertEqual([pt.label for pt in zz.points], ["0", "A", "B", "C"])
        self.assertGreaterEqual(zz.score, 99.0)
        self.assertEqual(zz.invalidation_price, 200.0)
        self.assertEqual(zz.confirm_idx, 38)
        self.assertAlmostEqual(zz.fib_ratios["b_retr_of_a"], 0.618, places=4)
        self.assertAlmostEqual(zz.fib_ratios["c_to_a"], 1.0, places=4)
        self.assertTrue(all(r.passed for r in zz.rules))

    def test_valid_bullish_zigzag(self) -> None:
        # 0(100) -> A(200) [lenA=100] -> B(150) [B/A=0.50] -> C(311.8) [C/A=1.618]
        pivots = [
            _make_pivot(0, 100.0, "low", confirm_idx=2),
            _make_pivot(10, 200.0, "high", confirm_idx=12),
            _make_pivot(20, 150.0, "low", confirm_idx=27),
            _make_pivot(30, 311.8, "high", confirm_idx=33),
        ]
        patterns = detect_elliott_patterns(pivots, min_score=80.0)
        self.assertEqual(len(patterns), 1)
        zz = patterns[0]
        self.assertEqual(zz.pattern_type, "zigzag_abc")
        self.assertEqual(zz.direction, "bullish")
        self.assertEqual([pt.label for pt in zz.points], ["0", "A", "B", "C"])
        self.assertGreaterEqual(zz.score, 99.0)
        self.assertEqual(zz.invalidation_price, 100.0)
        self.assertEqual(zz.confirm_idx, 33)

    def test_rejects_zigzag_when_b_breaks_origin(self) -> None:
        # Bearish B >= P0
        bearish_bad = [
            _make_pivot(0, 200.0, "high"),
            _make_pivot(10, 100.0, "low"),
            _make_pivot(20, 200.0, "high"),
            _make_pivot(30, 60.0, "low"),
        ]
        self.assertEqual(detect_elliott_patterns(bearish_bad, min_score=0.0), [])

        # Bullish B <= P0
        bullish_bad = [
            _make_pivot(0, 100.0, "low"),
            _make_pivot(10, 200.0, "high"),
            _make_pivot(20, 99.0, "low"),
            _make_pivot(30, 250.0, "high"),
        ]
        self.assertEqual(detect_elliott_patterns(bullish_bad, min_score=0.0), [])

    def test_rejects_zigzag_when_c_fails_to_pass_a(self) -> None:
        # Bearish C >= A
        bearish_bad = [
            _make_pivot(0, 200.0, "high"),
            _make_pivot(10, 100.0, "low"),
            _make_pivot(20, 150.0, "high"),
            _make_pivot(30, 100.0, "low"),
        ]
        self.assertEqual(detect_elliott_patterns(bearish_bad, min_score=0.0), [])

        # Bullish C <= A
        bullish_bad = [
            _make_pivot(0, 100.0, "low"),
            _make_pivot(10, 200.0, "high"),
            _make_pivot(20, 150.0, "low"),
            _make_pivot(30, 195.0, "high"),
        ]
        self.assertEqual(detect_elliott_patterns(bullish_bad, min_score=0.0), [])


class TestElliottFilteringAndEdgeCases(unittest.TestCase):
    def test_empty_and_short_inputs(self) -> None:
        self.assertEqual(detect_elliott_patterns([]), [])
        short = [
            _make_pivot(0, 100.0, "low"),
            _make_pivot(10, 150.0, "high"),
            _make_pivot(20, 120.0, "low"),
        ]
        self.assertEqual(detect_elliott_patterns(short), [])

    def test_min_score_filter_and_max_patterns_cap(self) -> None:
        pivots = _ideal_bullish_impulse_pivots()
        # Same pivots also contain valid bullish zigzag windows (e.g. P0..P3, P2..P5)
        all_found = detect_elliott_patterns(pivots, min_score=0.0, max_patterns=20)
        self.assertGreaterEqual(len(all_found), 2)

        capped = detect_elliott_patterns(pivots, min_score=0.0, max_patterns=1)
        self.assertEqual(len(capped), 1)
        self.assertEqual(capped[0].points[-1].idx, 60)

        strict = detect_elliott_patterns(pivots, min_score=99.9, max_patterns=20)
        self.assertTrue(all(p.score >= 99.9 for p in strict))
        self.assertEqual(detect_elliott_patterns(pivots, min_score=101.0), [])


if __name__ == "__main__":
    unittest.main()
