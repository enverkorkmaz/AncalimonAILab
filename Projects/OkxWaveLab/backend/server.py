"""FastAPI backend server for OkxWaveLab (OKX SWAP + Elliott + Harmonic)."""
from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.elliott import detect_elliott_patterns
from backend.harmonic import detect_harmonic_patterns
from backend.models import (
    SUPPORTED_BARS,
    AnalysisResult,
    Instrument,
    ScanItem,
)
from backend.okx_client import CandleCache, OKXError, OkxSwapClient
from backend.pivot_engine import detect_pivots

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = PROJECT_ROOT / "web"
CACHE_PATH = PROJECT_ROOT / "data" / "okx_cache.sqlite3"

DEFAULT_SCAN_INSTS: tuple[str, ...] = (
    "BTC-USDT-SWAP",
    "ETH-USDT-SWAP",
    "SOL-USDT-SWAP",
    "XRP-USDT-SWAP",
    "DOGE-USDT-SWAP",
    "BNB-USDT-SWAP",
    "AVAX-USDT-SWAP",
    "LINK-USDT-SWAP",
    "ADA-USDT-SWAP",
    "SUI-USDT-SWAP",
)

app = FastAPI(title="OkxWaveLab API", version="0.1.0")

_cache_lock = threading.Lock()
_instruments_lock = threading.Lock()
_instruments_cache: dict[str, tuple[float, list[Instrument]]] = {}
_INSTRUMENTS_TTL_SEC = 1800.0


def _make_client() -> OkxSwapClient:
    cache = CandleCache(str(CACHE_PATH))
    return OkxSwapClient(cache=cache)


def _run_analysis(
    inst_id: str,
    bar: str,
    limit: int,
    pivot_method: Literal["percent", "atr"],
    pivot_param: float,
    tolerance: float,
    refresh: bool,
) -> AnalysisResult:
    inst_id = inst_id.strip().upper()
    if not inst_id.endswith("-SWAP"):
        raise ValueError("Yalnızca OKX SWAP enstrümanları desteklenir (ör. BTC-USDT-SWAP).")
    if bar not in SUPPORTED_BARS:
        raise ValueError(f"Desteklenmeyen zaman dilimi: {bar}. Geçerli: {SUPPORTED_BARS}")

    with _cache_lock:
        client = _make_client()
        try:
            candles, data_source = client.fetch_candles(
                inst_id=inst_id,
                bar=bar,
                limit=limit,
                refresh=refresh,
            )
        finally:
            if client.cache is not None:
                client.cache.close()
            client.close()

    pivots = detect_pivots(candles, method=pivot_method, param=pivot_param)
    elliott_patterns = detect_elliott_patterns(pivots)
    harmonic_patterns = detect_harmonic_patterns(pivots, tolerance=tolerance)

    return AnalysisResult(
        inst_id=inst_id,
        bar=bar,
        candle_count=len(candles),
        pivot_method=pivot_method,
        pivot_param=pivot_param,
        candles=candles,
        pivots=pivots,
        elliott_patterns=elliott_patterns,
        harmonic_patterns=harmonic_patterns,
        data_source=data_source,
    )


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "market": "SWAP"}


@app.get("/api/instruments")
def list_instruments(quote: str = Query(default="USDT", max_length=12)) -> dict:
    settle = quote.strip().upper()
    now = time.monotonic()
    with _instruments_lock:
        cached = _instruments_cache.get(settle)
        if cached and (now - cached[0]) < _INSTRUMENTS_TTL_SEC:
            instruments = cached[1]
            return {
                "instruments": [inst.model_dump() for inst in instruments],
                "count": len(instruments),
            }

    try:
        client = OkxSwapClient(cache=None)
        try:
            instruments = client.list_swap_instruments(settle_ccy=settle, live_only=True)
        finally:
            client.close()
    except OKXError as exc:
        raise HTTPException(status_code=502, detail=f"OKX API hatası: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Enstrüman listesi alınamadı: {exc}") from exc

    with _instruments_lock:
        _instruments_cache[settle] = (now, instruments)

    return {
        "instruments": [inst.model_dump() for inst in instruments],
        "count": len(instruments),
    }


@app.get("/api/analyze", response_model=AnalysisResult)
def analyze(
    inst_id: str = Query(default="BTC-USDT-SWAP"),
    bar: str = Query(default="4H"),
    limit: int = Query(default=300, ge=50, le=1000),
    pivot_method: Literal["percent", "atr"] = Query(default="percent"),
    pivot_param: float = Query(default=3.0, gt=0.0, le=50.0),
    tolerance: float = Query(default=0.12, gt=0.0, le=0.5),
    refresh: bool = Query(default=False),
) -> AnalysisResult:
    try:
        return _run_analysis(
            inst_id=inst_id,
            bar=bar,
            limit=limit,
            pivot_method=pivot_method,
            pivot_param=pivot_param,
            tolerance=tolerance,
            refresh=refresh,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except OKXError as exc:
        raise HTTPException(status_code=502, detail=f"OKX API hatası: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analiz hatası: {exc}") from exc


@app.get("/api/scan")
def scan(
    bar: str = Query(default="4H"),
    limit: int = Query(default=250, ge=50, le=600),
    pivot_method: Literal["percent", "atr"] = Query(default="percent"),
    pivot_param: float = Query(default=3.0, gt=0.0, le=50.0),
    tolerance: float = Query(default=0.12, gt=0.0, le=0.5),
    inst_ids: str | None = Query(default=None),
) -> dict:
    if bar not in SUPPORTED_BARS:
        raise HTTPException(status_code=400, detail=f"Desteklenmeyen zaman dilimi: {bar}")

    targets = (
        [item.strip().upper() for item in inst_ids.split(",") if item.strip()]
        if inst_ids
        else list(DEFAULT_SCAN_INSTS)
    )
    targets = targets[:20]

    items: list[ScanItem] = []
    for inst in targets:
        try:
            result = _run_analysis(
                inst_id=inst,
                bar=bar,
                limit=limit,
                pivot_method=pivot_method,
                pivot_param=pivot_param,
                tolerance=tolerance,
                refresh=False,
            )
            candidates: list[tuple[float, str, str]] = []
            for p in result.elliott_patterns:
                label = "Elliott 1-5" if p.pattern_type == "impulse_5" else "Elliott ABC"
                candidates.append((p.score, label, p.direction))
            for h in result.harmonic_patterns:
                candidates.append((h.score, f"Harmonic {h.pattern_name}", h.direction))
            candidates.sort(key=lambda row: row[0], reverse=True)
            top = candidates[0] if candidates else None

            items.append(
                ScanItem(
                    inst_id=inst,
                    bar=bar,
                    last_close=result.candles[-1].close if result.candles else None,
                    elliott_count=len(result.elliott_patterns),
                    harmonic_count=len(result.harmonic_patterns),
                    top_signal_type=top[1] if top else None,
                    top_direction=top[2] if top else None,
                    top_score=round(top[0], 1) if top else 0.0,
                )
            )
        except Exception as exc:
            items.append(ScanItem(inst_id=inst, bar=bar, error=str(exc)))

    items.sort(key=lambda row: (row.error is None, row.top_score), reverse=True)
    return {
        "bar": bar,
        "items": [item.model_dump() for item in items],
    }


@app.get("/")
def serve_index():
    index_path = WEB_DIR / "index.html"
    if not index_path.is_file():
        raise HTTPException(status_code=404, detail="Web arayüzü henüz oluşturulmadı.")
    return FileResponse(index_path)


@app.get("/styles.css")
def serve_styles():
    p = WEB_DIR / "styles.css"
    if not p.is_file():
        raise HTTPException(status_code=404, detail="styles.css bulunamadı.")
    return FileResponse(p)


@app.get("/app.js")
def serve_app_js():
    p = WEB_DIR / "app.js"
    if not p.is_file():
        raise HTTPException(status_code=404, detail="app.js bulunamadı.")
    return FileResponse(p)


if WEB_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")
