from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


class Credentials(StrictModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=12, max_length=128)

    @field_validator("email")
    @classmethod
    def email_valid(cls, value):
        if "@" not in value or "." not in value.rsplit("@", 1)[1] or any(c.isspace() for c in value):
            raise ValueError("Enter a valid email address")
        return value.lower()


class Setup(Credentials):
    name: str = Field(min_length=2, max_length=100)


class Invite(StrictModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=254)
    role: Literal["research", "trading", "readonly"] = "research"
    _email = field_validator("email")(Credentials.email_valid.__func__)


class AcceptInvite(StrictModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=12, max_length=128)


class BrokerKeys(StrictModel):
    api_key: str = Field(min_length=6, max_length=100, pattern=r"^[A-Za-z0-9_-]+$")
    api_secret: str = Field(min_length=6, max_length=200)


class HistoryRequest(StrictModel):
    start: date
    end: date
    interval: Literal["minute", "3minute", "5minute", "10minute", "15minute", "30minute", "60minute", "day"] = "5minute"

    @model_validator(mode="after")
    def date_range(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        max_days = 1999 if self.interval == "day" else 30
        if self.end < self.start or (self.end-self.start).days > max_days:
            raise ValueError(f"Select a date range of at most {max_days+1} calendar days for this interval")
        if self.end >= datetime.now(ZoneInfo("Asia/Kolkata")).date():
            raise ValueError("Use completed historical sessions, ending before today")
        return self


class CSVImport(StrictModel):
    name: str = Field(min_length=2, max_length=100)
    csv: str = Field(min_length=30, max_length=3_000_000)
    interval: Literal["minute", "3minute", "5minute", "10minute", "15minute", "30minute", "60minute", "day"] = "5minute"


class StrategyConfig(StrictModel):
    kind: Literal["ema_cross", "rsi_reversion"] = "ema_cross"
    fast: int = Field(default=9, ge=2, le=100)
    slow: int = Field(default=21, ge=3, le=200)
    rsi_period: int = Field(default=14, ge=2, le=100)
    rsi_entry: int = Field(default=30, ge=5, le=45)
    rsi_exit: int = Field(default=60, ge=50, le=95)
    slippage_points: float = Field(default=0.5, ge=0, le=100)
    round_trip_cost_points: float = Field(default=1, ge=0, le=100)
    stop_points: float = Field(default=80, ge=0, le=5000)
    target_points: float = Field(default=160, ge=0, le=10000)
    forward_bars: int = Field(default=5, ge=1, le=50)

    @model_validator(mode="after")
    def validate_periods(self):
        if self.fast >= self.slow:
            raise ValueError("Fast EMA must be shorter than slow EMA")
        return self


class SaveStrategy(StrictModel):
    name: str = Field(min_length=2, max_length=100)
    config: StrategyConfig
    parent_id: str | None = None


class RunRequest(StrictModel):
    dataset_id: str
    config: StrategyConfig
    strategy_version_id: str | None = None
