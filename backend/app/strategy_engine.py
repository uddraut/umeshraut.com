"""Causal indicator/strategy registry. Plugins return decisions, never orders."""
from typing import Protocol


def ema(values, period):
    output = [None] * len(values)
    if len(values) < period:
        return output
    value = sum(values[:period]) / period
    output[period-1] = value
    alpha = 2 / (period+1)
    for index in range(period, len(values)):
        value = alpha * values[index] + (1-alpha) * value
        output[index] = value
    return output


def rsi(values, period):
    output = [None] * len(values)
    if len(values) <= period:
        return output
    changes = [values[i]-values[i-1] for i in range(1, period+1)]
    gain = sum(max(x, 0) for x in changes)/period
    loss = sum(max(-x, 0) for x in changes)/period
    def value():
        return 50.0 if gain == loss == 0 else 100.0 if loss == 0 else 100-100/(1+gain/loss)
    output[period] = value()
    for i in range(period+1, len(values)):
        delta = values[i]-values[i-1]
        gain = (gain*(period-1)+max(delta, 0))/period
        loss = (loss*(period-1)+max(-delta, 0))/period
        output[i] = value()
    return output


class Strategy(Protocol):
    def decision(self, index: int, values: dict, in_position: bool, config: dict) -> tuple[str | None, str]: ...


class EMACross:
    def decision(self, i, values, in_position, config):
        fast, slow = values["fast"], values["slow"]
        if i == 0 or slow[i-1] is None or fast[i-1] is None:
            return None, ""
        if not in_position and fast[i] > slow[i] and fast[i-1] <= slow[i-1]:
            return "BUY", "Fast EMA crossed above slow EMA"
        if in_position and fast[i] < slow[i] and fast[i-1] >= slow[i-1]:
            return "EXIT", "Fast EMA crossed below slow EMA"
        return None, ""


class RSIReversion:
    def decision(self, i, values, in_position, config):
        numbers = values["rsi"]
        if i == 0 or numbers[i-1] is None or numbers[i] is None:
            return None, ""
        if not in_position and numbers[i-1] < config["rsi_entry"] <= numbers[i]:
            return "BUY", "RSI recovered through the entry threshold"
        if in_position and numbers[i] >= config["rsi_exit"]:
            return "EXIT", "RSI reached the exit threshold"
        return None, ""


REGISTRY: dict[str, Strategy] = {"ema_cross": EMACross(), "rsi_reversion": RSIReversion()}
ENGINE_VERSION = "index-study-0.1.0"
