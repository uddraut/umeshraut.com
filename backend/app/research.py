"""Single-index, long/flat point study. Not a futures/options P&L simulator."""
from decimal import Decimal, ROUND_HALF_UP

from .market_data import content_hash, validate_bars
from .strategy_engine import ENGINE_VERSION, REGISTRY, ema, rsi


def decimal(value):
    return Decimal(str(value))


def rounded(value):
    return str(decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def run_study(bars, config):
    validate_bars(bars)
    closes = [bar["close"] for bar in bars]
    indicators = {"fast": ema(closes, config["fast"]), "slow": ema(closes, config["slow"]), "rsi": rsi(closes, config["rsi_period"])}
    strategy = REGISTRY[config["kind"]]
    slip = decimal(config["slippage_points"])
    cost = decimal(config["round_trip_cost_points"])
    position = None
    pending = None
    trades, signals, equity = [], [], []
    realized = Decimal(0)
    peak = Decimal(0)
    max_drawdown = Decimal(0)

    def close(price, bar, reason, index):
        nonlocal position, realized
        exit_price = decimal(price)-slip
        gross = exit_price-position["price"]
        net = gross-cost
        # A next-open exit has no exposure to the rest of that exit candle.
        end = index+1 if reason.startswith("End-of-dataset") else index
        held = bars[position["index"]:end]
        highs = [decimal(x["high"])-position["price"] for x in held] + [exit_price-position["price"]]
        lows = [decimal(x["low"])-position["price"] for x in held] + [exit_price-position["price"]]
        trades.append({"entry_time": position["time"], "exit_time": bar["time"], "entry_price": rounded(position["price"]), "exit_price": rounded(exit_price), "gross_points": rounded(gross), "net_points": rounded(net), "cost_points": rounded(cost), "bars_held": index-position["index"], "reason": reason, "mfe_points": rounded(max(highs)), "mae_points": rounded(min(lows))})
        realized += net
        position = None

    for i, bar in enumerate(bars):
        # Only a previous closed bar can generate an order at this bar's open.
        if pending:
            action, reason = pending
            if action == "BUY" and position is None and i < len(bars)-1:
                position = {"price": decimal(bar["open"])+slip, "time": bar["time"], "index": i}
            elif action == "EXIT" and position:
                close(bar["open"], bar, reason, i)
            pending = None
        action, reason = strategy.decision(i, indicators, position is not None, config)
        if position:
            change = decimal(bar["close"])-position["price"]
            if config["stop_points"] > 0 and change <= -decimal(config["stop_points"]):
                action, reason = "EXIT", "Close-evaluated stop; fill at next open"
            elif config["target_points"] > 0 and change >= decimal(config["target_points"]):
                action, reason = "EXIT", "Close-evaluated target; fill at next open"
        if action:
            signals.append({"time": bar["time"], "action": action, "price": rounded(bar["close"]), "reason": reason, "indicators": {key: None if values[i] is None else round(values[i], 4) for key, values in indicators.items()}, "bar_index": i})
            pending = (action, reason)
        if i == len(bars)-1 and position:
            close(bar["close"], bar, "End-of-dataset liquidation at final close", i)
        marked = realized + (decimal(bar["close"])-position["price"]-slip-cost if position else Decimal(0))
        peak = max(peak, marked)
        max_drawdown = max(max_drawdown, peak-marked)
        equity.append({"time": bar["time"], "value": float(marked.quantize(Decimal("0.01")))})

    # Post-signal outcomes cannot influence strategy decisions or fills.
    horizon = config["forward_bars"]
    for signal in signals:
        index = signal.pop("bar_index")
        future = bars[index+1:index+1+horizon]
        complete = len(future) == horizon
        signal["forward_points"] = rounded(decimal(future[-1]["close"])-decimal(signal["price"])) if complete else None
        signal["mfe_points"] = rounded(max(decimal(x["high"])-decimal(signal["price"]) for x in future)) if complete else None
        signal["mae_points"] = rounded(min(decimal(x["low"])-decimal(signal["price"]) for x in future)) if complete else None

    wins = [decimal(x["net_points"]) for x in trades if decimal(x["net_points"]) > 0]
    losses = [decimal(x["net_points"]) for x in trades if decimal(x["net_points"]) < 0]
    return {
        "engine_version": ENGINE_VERSION, "timestamp_basis": "candle_open", "config_hash": content_hash(config), "data_hash": content_hash(bars),
        "metrics": {"net_points": rounded(realized), "gross_points": rounded(sum(decimal(x["gross_points"]) for x in trades)), "total_trades": len(trades), "winning_trades": len(wins), "losing_trades": len(losses), "win_rate": round(len(wins)/len(trades)*100, 2) if trades else None, "max_drawdown_points": rounded(max_drawdown), "profit_factor": rounded(sum(wins)/abs(sum(losses))) if losses else None, "expectancy_points": rounded(realized/len(trades)) if trades else None, "signal_count": len(signals)},
        "trades": trades, "signals": signals, "equity": equity,
        "indicators": {key: [{"time": bars[i]["time"], "value": round(value, 4)} for i, value in enumerate(values) if value is not None] for key, values in indicators.items()},
        "assumptions": ["NIFTY spot index point study, long/flat only. Not an executable instrument or account P&L.", "Signals use closed bars; fills occur at the next available bar open, including session gaps.", "Stops and targets are evaluated at close, filled at next open; they are not intrabar stop orders.", "Slippage is charged on each side; round-trip cost is a configurable point estimate, not a verified tax/brokerage model.", "Open positions are liquidated at the final dataset close. Overnight holdings are allowed.", "No volume, liquidity, margin, short positions, lot sizes, options, expiry or corporate-action model.", "CSV calendar/interval completeness is user-supplied and not exchange-certified."],
    }
