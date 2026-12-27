from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import asyncio
import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List
import httpx

# [Rest of your imports and setup code]

@app.get("/")
def read_root():

   return FileResponse("index.html")

# [Keep the rest of your existing endpoints below]

"""
NEPSE Hub Auto-Poller Backend (FastAPI)
---------------------------------------
Automatically polls an authorized/licensed NEPSE upstream JSON API during
Nepal market hours (Sun-Thu, 10:30 AM - 3:00 PM NST) and serves a cached,
CORS-enabled /today-prices endpoint compatible with NEPSE Hub.

Environment variables:
  UPSTREAM_NEPSE_API_URL   Your licensed/authorized NEPSE JSON endpoint URL
  UPSTREAM_API_KEY         Optional Bearer token / API key header value
  POLL_SECONDS             Polling interval in seconds (default: 30)
  ALLOW_OFF_HOURS_POLL     Set to "true" to keep polling outside NST market hours
"""

import asyncio
import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

NST = timezone(timedelta(hours=5, minutes=45))
UPSTREAM_URL = os.getenv("UPSTREAM_NEPSE_API_URL", "").strip()
UPSTREAM_KEY = os.getenv("UPSTREAM_API_KEY", "").strip()
POLL_SECONDS = max(10, int(os.getenv("POLL_SECONDS", "30")))
ALLOW_OFF_HOURS = os.getenv("ALLOW_OFF_HOURS_POLL", "false").lower() == "true"

# Fallback sample data so /today-prices works immediately before you plug in your real API URL
SAMPLE_COMPANIES: List[Dict[str, Any]] = [
    {"symbol": "NABIL", "name": "Nabil Bank Ltd.", "sector": "Banking", "open": 540, "high": 552, "low": 538, "prev": 538, "ltp": 548.0, "changePct": 1.85, "volume": 142300, "eps": 24.8, "bv": 215.4},
    {"symbol": "GBIME", "name": "Global IME Bank", "sector": "Banking", "open": 222, "high": 226, "low": 220, "prev": 223, "ltp": 224.0, "changePct": 0.45, "volume": 318450, "eps": 16.2, "bv": 168.5},
    {"symbol": "CHCL", "name": "Chilime Hydropower", "sector": "Hydro", "open": 498, "high": 516, "low": 496, "prev": 497, "ltp": 512.5, "changePct": 3.12, "volume": 98400, "eps": 11.8, "bv": 142.0},
    {"symbol": "HDL", "name": "Himalayan Distillery", "sector": "Manufacturing", "open": 1425, "high": 1495, "low": 1420, "prev": 1422.4, "ltp": 1485.0, "changePct": 4.40, "volume": 112600, "eps": 28.4, "bv": 165.0},
    {"symbol": "NLIC", "name": "Nepal Life Insurance", "sector": "Insurance", "open": 778, "high": 790, "low": 775, "prev": 777.8, "ltp": 785.0, "changePct": 0.92, "volume": 84200, "eps": 19.4, "bv": 162.8},
    {"symbol": "NTC", "name": "Nepal Telecom", "sector": "Others", "open": 910, "high": 918, "low": 905, "prev": 912, "ltp": 916.0, "changePct": 0.44, "volume": 42150, "eps": 38.6, "bv": 512.0},
]

cache: Dict[str, Any] = {
    "source": "sample",
    "last_updated_nst": None,
    "last_error": None,
    "companies": SAMPLE_COMPANIES,
}


def get_market_status_nst() -> str:
    now = datetime.now(NST)
    # Python weekday(): Mon=0..Sun=6. NEPSE open Sun(6), Mon(0), Tue(1), Wed(2), Thu(3)
    is_day = now.weekday() in (6, 0, 1, 2, 3)
    mins = now.hour * 60 + now.minute
    if is_day and 11 * 60 <= mins < 15 * 60:
        return "OPEN"
    if is_day and (10 * 60 + 30) <= mins < 11 * 60:
        return "PRE_OPEN"
    return "CLOSED"


def normalize_row(r: Dict[str, Any]) -> Dict[str, Any] | None:
    sym = str(r.get("symbol") or r.get("sym") or r.get("ticker") or "").upper().strip()
    ltp = float(r.get("ltp") or r.get("lastTradedPrice") or r.get("close") or 0)
    if not sym or ltp <= 0:
        return None
    prev = float(r.get("prev") or r.get("previousClose") or r.get("previousDayClosePrice") or ltp)
    chg_pct = r.get("changePct")
    if chg_pct is None:
        chg_pct = r.get("percentChange")
    if chg_pct is None:
        chg_pct = ((ltp - prev) / prev * 100) if prev > 0 else 0.0
    out: Dict[str, Any] = {
        "symbol": sym,
        "name": str(r.get("name") or r.get("securityName") or r.get("companyName") or sym),
        "sector": str(r.get("sector") or "Others"),
        "open": float(r.get("open") or r.get("openPrice") or prev),
        "high": float(r.get("high") or r.get("highPrice") or max(prev, ltp)),
        "low": float(r.get("low") or r.get("lowPrice") or min(prev, ltp)),
        "prev": prev,
        "ltp": ltp,
        "changePct": round(float(chg_pct), 2),
        "volume": int(float(r.get("volume") or r.get("totalTradedQuantity") or 0)),
    }
    if r.get("eps") is not None:
        out["eps"] = float(r["eps"])
    if r.get("bv") is not None:
        out["bv"] = float(r["bv"])
    return out


async def fetch_upstream_once() -> None:
    if not UPSTREAM_URL:
        return
    headers = {"Accept": "application/json"}
    if UPSTREAM_KEY:
        headers["Authorization"] = f"Bearer {UPSTREAM_KEY}"
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(UPSTREAM_URL, headers=headers)
            resp.raise_for_status()
            payload = resp.json()
        raw_list = payload if isinstance(payload, list) else (payload.get("companies") or payload.get("data") or [])
        normalized = [row for r in raw_list if isinstance(r, dict) and (row := normalize_row(r))]
        if normalized:
            cache["companies"] = normalized
            cache["source"] = "live_upstream"
            cache["last_updated_nst"] = datetime.now(NST).strftime("%Y-%m-%d %H:%M:%S NST")
            cache["last_error"] = None
    except Exception as exc:
        cache["last_error"] = str(exc)


async def auto_poller_loop() -> None:
    while True:
        status = get_market_status_nst()
        if UPSTREAM_URL and (status in ("OPEN", "PRE_OPEN") or ALLOW_OFF_HOURS or cache["source"] == "sample"):
            await fetch_upstream_once()
        await asyncio.sleep(POLL_SECONDS)


@asynccontextmanager
async def lifespan(_: FastAPI):
    task = asyncio.create_task(auto_poller_loop())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title="NEPSE Hub Auto-Poller API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
) in
@app.get("/")
def read_root():
   return FileResponse("index.html")


@app.get("/today-prices")
async def today_prices():
    return {
        "market_status_nst": get_market_status_nst(),
        "source": cache["source"],
        "last_updated_nst": cache["last_updated_nst"],
        "companies": cache["companies"],
    }
