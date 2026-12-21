"""Locked shared data contracts for OkxWaveLab.

All parallel fleet lanes MUST conform to these exact models and field names.
Do not modify this file inside worker lanes.
"""
from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field

SUPPORTED_BARS: tuple[str, ...] = ("15m", "1H", "4H", "1D")
SUPPORTED_HARMONICS: tuple[str, ...] = (
    "Gartley",
    "Bat",
    "Butterfly",
    "Crab",
    "Cypher",
    "Shark",
)


class Instrument(BaseModel):
    inst_id: str
    base_ccy: str = ""
    quote_ccy: str = "USDT"
    settle_ccy: str = "USDT"
    ct_val: str = "1"
    ct_type: str = "linear"
    tick_sz: str = "0.01"
    lot_sz: str = "1"
    min_sz: str = "1"
    state: str = "live"


class Candle(BaseModel):
    """Normalized chronological OHLCV candle (closed candles only for analysis)."""

    ts: int  # Unix timestamp in milliseconds (UTC)
    open: float
    high: float
    low: float
    close: float
    vol: float
    vol_ccy_quote: float = 0.0
    confirm: Literal["0", "1"] = "1"


class Pivot(BaseModel):
    """Confirmed structural swing point with explicit confirmation index."""

    idx: int  # Index of the extremum candle in the input candle array
    ts: int  # Timestamp (ms) of the extremum candle
    price: float
    kind: Literal["high", "low"]
    confirm_idx: int  # Earliest candle index at which this pivot became known (>= idx)
    confirm_ts: int  # Timestamp (ms) of confirm_idx candle


class RuleCheck(BaseModel):
    name: str
    passed: bool
    detail: str


class WaveLeg(BaseModel):
    label: str  # "0","1","2","3","4","5" or "0","A","B","C"
    idx: int
    ts: int
    price: float
    confirm_idx: int


class ElliottPattern(BaseModel):
    pattern_type: Literal["impulse_5", "zigzag_abc"]
    direction: Literal["bullish", "bearish"]
    points: list[WaveLeg]
    rules: list[RuleCheck]
    fib_ratios: dict[str, float]
    score: float = Field(ge=0.0, le=100.0)
    invalidation_price: float
    confirm_idx: int  # Max confirm_idx among used pivots (no-lookahead marker)
    summary: str


class HarmonicPoint(BaseModel):
    label: str  # "X","A","B","C","D" (or "0","A","B","C","D" for Shark)
    idx: int
    ts: int
    price: float
    confirm_idx: int


class HarmonicPattern(BaseModel):
    pattern_name: Literal["Gartley", "Bat", "Butterfly", "Crab", "Cypher", "Shark"]
    direction: Literal["bullish", "bearish"]
    points: list[HarmonicPoint]
    ratios: dict[str, float]
    ideal_ratios: dict[str, str]
    prz_low: float
    prz_high: float
    invalidation_price: float
    score: float = Field(ge=0.0, le=100.0)
    confirm_idx: int
    summary: str


class AnalysisResult(BaseModel):
    inst_id: str
    bar: str
    candle_count: int
    pivot_method: str
    pivot_param: float
    candles: list[Candle]
    pivots: list[Pivot]
    elliott_patterns: list[ElliottPattern]
    harmonic_patterns: list[HarmonicPattern]
    data_source: str = "live"  # "live" | "cache" | "cache+live"
    disclaimer: str = (
        "Geometrik/algoritmik analiz çıktısıdır; yatırım tavsiyesi değildir."
    )


class ScanItem(BaseModel):
    inst_id: str
    bar: str
    last_close: float | None = None
    elliott_count: int = 0
    harmonic_count: int = 0
    top_signal_type: str | None = None
    top_direction: str | None = None
    top_score: float = 0.0
    error: str | None = None
