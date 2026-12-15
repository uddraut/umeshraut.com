"""Read-only Kite adapter: deliberately exposes no order placement methods."""
from datetime import datetime, time as daytime
from typing import Protocol

from kiteconnect import KiteConnect
from kiteconnect.exceptions import TokenException

from .market_data import IST, validate_bars


class MarketDataProvider(Protocol):
    def historical(self, start, end, interval) -> list[dict]: ...


class KiteDataAdapter:
    def __init__(self, credentials):
        self.client = KiteConnect(api_key=credentials["api_key"], timeout=15)
        if credentials.get("access_token"):
            self.client.set_access_token(credentials["access_token"])

    def profile(self):
        return self.client.profile()

    def historical(self, start, end, interval):
        instruments = self.client.instruments("NSE")
        nifty = next((item for item in instruments if item.get("tradingsymbol") == "NIFTY 50" and item.get("exchange") == "NSE"), None)
        if not nifty:
            raise ValueError("NIFTY 50 is missing from the broker instrument master")
        rows = self.client.historical_data(nifty["instrument_token"], datetime.combine(start, daytime(9, 15)), datetime.combine(end, daytime(15, 30)), interval)
        bars = []
        for row in rows:
            timestamp = row["date"]
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=IST)
            bars.append({"time": int(timestamp.timestamp()), **{key: float(row[key]) for key in ("open", "high", "low", "close")}, "volume": None})
        return validate_bars(bars)
