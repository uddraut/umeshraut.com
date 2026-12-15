# Strategy SDK design

## Implemented local plugin contract

`backend/app/strategy_engine.py` defines a Strategy protocol with `decision(index, values, in_position, config) -> (action, reason)`. The registry currently supplies EMA crossover and RSI recovery. The study engine invokes the registry; it has no broker credentials or placement calls. Add trusted developer code to the registry and extend the validated parameter schema/client selector for a new plugin. Arbitrary user uploads and eval are not supported.

`backend/app/research.py` processes closed bars and fills a pending action on the following open, applying decimal point costs. Stop/target checks use close prices, not intrabar assumptions. Positions may span sessions; the final open position is liquidated at the dataset's final close. NIFTY spot is an index-point study, not an executable asset model.

Saved configurations are immutable rows with a family/version number and hash. Runs retain their complete config, data hash, engine version and result. Signals' timestamps anchor the source candle opening; their decisions occur only after that candle closes. Forward MFE/MAE and returns are calculated separately after decision generation.

EMA uses an SMA warm-up seed; RSI uses Wilder smoothing, with flat markets returning 50. Tests check reference values, future-data independence, next-open fills and reproducibility. Persisted plugin runtime state, independent scanners and mode-port parity are not implemented yet.

## Future full SDK contract

A strategy plugin declares ID, immutable version, description, instrument universe, timeframe, parameter schema, indicator requirements and capability constraints. Registration maps an approved identifier to an implementation; the execution engine does not contain strategy-specific branches.

Lifecycle: initialize(context), on_closed_event(event, context), snapshot_state(), restore_state(state). Context exposes causal data, injected clock, indicator registry, portfolio state and a signal publisher. It does not expose broker credentials or direct order placement.

Signal output carries direction/action, instrument, event timestamp, version, indicator snapshot, reason, stop/target/trailing intent, sizing policy and dedupe key. Portfolio/risk/execution layers validate actionable quantity and capital independently.

The JSON builder produces a versioned, validated AST. Nodes include typed indicator/price/time references, whitelisted comparisons/crossings and bounded AND/OR groups. Multi-timeframe references use only finalized bars known at the current clock. Missing values yield no action with a diagnostic reason. Entry, exit, re-entry, session, option strike/expiry and sizing rules are explicit schema fields.

Example research plugin for eventual implementation: fast/slow moving-average crossing on closed bars, with configurable periods and explicit long/flat behavior. This is a test fixture, not investment advice or a strategy performance claim.

SDK acceptance: equivalent event streams produce equivalent decisions in backtest/replay/paper modes; future-bar mutations cannot change earlier decisions; persisted state restores deterministically; duplicate events cannot create duplicate signals. Test insufficient history, gaps, session boundaries, multi-timeframe synchronization and parameter validation.

Backtests execute a closed-bar decision no earlier than the next eligible event. Without intrabar evidence, document conservative stop/target ordering, spread/slippage, partial-fill assumptions, liquidity constraints and rejected orders. Mark Sharpe/Sortino/CAGR unavailable when data duration or return frequency does not support the calculation. Record data/calendar/cost/runtime versions and random seeds.

Optimization uses temporal train/validation/test partitions, walk-forward windows and fixed held-out periods. Rank stability, drawdown, sample size and costs alongside return. Research outcomes such as MFE/MAE and future return never feed the strategy's causal context.
