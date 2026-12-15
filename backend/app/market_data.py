import csv
import hashlib
import io
import json
import math
import random
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def content_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def validate_bars(bars):
    if not 80 <= len(bars) <= 10000:
        raise ValueError("A dataset must contain between 80 and 10,000 completed candles")
    previous = 0
    for bar in bars:
        if bar["time"] <= previous:
            raise ValueError("Candle times must be unique and strictly increasing")
        if datetime.fromtimestamp(bar["time"], IST).date() >= datetime.now(IST).date():
            raise ValueError("Use completed historical sessions ending before today")
        previous = bar["time"]
        values = [bar[key] for key in ("open", "high", "low", "close")]
        if not all(math.isfinite(x) and 0 < x <= 10_000_000 for x in values):
            raise ValueError("OHLC values must be finite, positive numbers")
        if bar["low"] > min(bar["open"], bar["close"]) or bar["high"] < max(bar["open"], bar["close"]) or bar["low"] > bar["high"]:
            raise ValueError("Invalid candle: low/high must contain open and close")
        bar["volume"] = None  # NIFTY index is not a traded-volume instrument.
    return bars


def sample_bars():
    rng = random.Random(260115)
    bars = []
    day = datetime(2026, 1, 5, 9, 15, tzinfo=IST)
    price = 24000.0
    for session in range(18):
        while day.weekday() > 4:
            day += timedelta(days=1)
        for j in range(75):
            index = len(bars)
            opening = price + rng.uniform(-5, 5)
            price = opening + math.sin(index / 22) * 8 + rng.gauss(0, 12)
            bars.append({"time": int((day + timedelta(minutes=j*5)).timestamp()), "open": round(opening, 2), "high": round(max(opening, price)+rng.uniform(2, 15), 2), "low": round(min(opening, price)-rng.uniform(2, 15), 2), "close": round(price, 2), "volume": None})
        day += timedelta(days=1)
    return bars


def parse_csv(text):
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if not {"time", "open", "high", "low", "close"}.issubset(set(reader.fieldnames or [])):
        raise ValueError("CSV needs columns: time,open,high,low,close. Time must be ISO 8601 with timezone.")
    bars = []
    for row in reader:
        if len(bars) >= 10000:
            raise ValueError("CSV is limited to 10,000 candles")
        try:
            date = datetime.fromisoformat(row["time"])
            if date.tzinfo is None:
                raise ValueError("timezone")
            bars.append({"time": int(date.timestamp()), **{key: float(row[key]) for key in ("open", "high", "low", "close")}, "volume": None})
        except (ValueError, TypeError, KeyError):
            raise ValueError(f"Invalid timestamp or price on CSV row {len(bars)+2}; include timezone, for example +05:30") from None
    return validate_bars(bars)
