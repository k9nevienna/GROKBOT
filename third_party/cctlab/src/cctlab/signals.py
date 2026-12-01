from __future__ import annotations

import numpy as np
import pandas as pd

from .config import BacktestConfig


def donchian_state(close: pd.Series, window: int) -> pd.DataFrame:
    """Paper-style close-based Donchian state machine with a non-decreasing midpoint stop.

    The signal observed at the end of day ``t`` is tradable for day ``t+1``.  The
    trailing stop tested on day ``t`` was fixed no later than day ``t-1``; only after
    surviving the day is it raised to ``max(old_stop, DonchianMid_t)`` for tomorrow.
    """
    upper = close.rolling(window, min_periods=window).max()
    lower = close.rolling(window, min_periods=window).min()
    middle = 0.5 * (upper + lower)

    c = close.to_numpy(float)
    up = upper.to_numpy(float)
    mid = middle.to_numpy(float)
    pos = np.zeros(len(close), dtype=np.int8)
    trail = np.full(len(close), np.nan)
    event = np.zeros(len(close), dtype=np.int8)  # +1 entry, -1 exit

    active = False
    stop = np.nan
    for i in range(len(c)):
        if not np.isfinite(c[i]) or not np.isfinite(up[i]) or not np.isfinite(mid[i]):
            continue
        if not active:
            # Upper channel includes today's close, matching the paper's formula
            # Close_t == DonchianUp_t.
            if c[i] >= up[i]:
                active = True
                stop = mid[i]
                pos[i] = 1
                trail[i] = stop
                event[i] = 1
            continue

        # Stop used today was fixed no later than yesterday.
        if c[i] <= stop:
            active = False
            pos[i] = 0
            trail[i] = stop
            event[i] = -1
            stop = np.nan
            continue

        pos[i] = 1
        trail[i] = stop
        stop = max(stop, mid[i])

    return pd.DataFrame({
        f"upper_{window}": upper,
        f"lower_{window}": lower,
        f"mid_{window}": middle,
        f"pos_{window}": pos,
        f"trail_{window}": trail,
        f"event_{window}": event,
    }, index=close.index)


def _drift_weight(previous_weight: float, asset_return: float) -> float:
    """Weight immediately before rebalancing after one asset return.

    For a sleeve with risky-asset weight ``w`` and the remainder in zero-return cash,
    after an asset return ``r`` the actual weight is::

        w * (1 + r) / (1 + w * r)

    This matters for the paper's 20% no-trade band: "current allocation" drifts even
    when no order was placed yesterday.  The old implementation compared today's target
    only with yesterday's *target*, which silently ignored this drift.
    """
    w = float(previous_weight) if np.isfinite(previous_weight) else 0.0
    r = float(asset_return) if np.isfinite(asset_return) else 0.0
    denom = 1.0 + w * r
    if denom <= 1e-12:
        # A levered sleeve has effectively been wiped out.  Returning zero avoids an
        # explosive/infinite weight; the portfolio engine can still record the loss.
        return 0.0
    return w * (1.0 + r) / denom


def choose_rebalanced_weight(
    desired: float,
    current: float,
    *,
    signal_changed: bool,
    threshold: float,
    mode: str = "relative",
) -> float:
    """Return the end-of-day risky weight after applying the paper's no-trade band."""
    desired = 0.0 if not np.isfinite(desired) else max(float(desired), 0.0)
    current = 0.0 if not np.isfinite(current) else max(float(current), 0.0)
    if signal_changed:
        return desired
    if mode == "absolute":
        gap = abs(desired - current)
    elif mode == "relative":
        # The paper says this rule is inspired by Zarattini et al. (2025), where the
        # rebalance threshold is defined as the percentage adjustment relative to the
        # CURRENT holding (e.g. 1,000 -> 970 shares = 3%).  Use current allocation as
        # the denominator.  A zero current allocation with a positive target is a fresh
        # entry and must trade immediately.
        if current <= 1e-12:
            gap = 0.0 if desired <= 1e-12 else float("inf")
        else:
            gap = abs(desired - current) / abs(current)
    else:
        raise ValueError("threshold mode must be 'relative' or 'absolute'")
    return desired if gap > threshold else current


def apply_rebalance_band(
    target: np.ndarray,
    signal_state: np.ndarray,
    threshold: float,
    mode: str = "relative",
    asset_returns: np.ndarray | None = None,
) -> np.ndarray:
    """Apply the paper's 20% band to volatility-only resizing.

    Signal changes are immediate.  When the trend state is unchanged, the comparison is
    between today's desired allocation and the *current drifted allocation* after the
    day's return, not simply yesterday's requested target.

    The paper itself says only "difference ... exceeds 20%".  Its cited source defines
    the threshold as a percentage adjustment relative to the current holding, so that is
    the primary ``relative`` interpretation.  ``absolute`` remains a pre-declared
    20-percentage-point sensitivity.
    """
    target = np.asarray(target, dtype=float)
    signal_state = np.asarray(signal_state)
    if asset_returns is None:
        asset_returns = np.zeros_like(target, dtype=float)
    else:
        asset_returns = np.asarray(asset_returns, dtype=float)
    if len(target) != len(signal_state) or len(target) != len(asset_returns):
        raise ValueError("target, signal_state and asset_returns must have the same length")

    executed = np.zeros_like(target, dtype=float)
    if len(target) == 0:
        return executed

    previous_eod_weight = 0.0
    previous_signal = None

    for i, desired_raw in enumerate(target):
        desired = 0.0 if not np.isfinite(desired_raw) else max(float(desired_raw), 0.0)
        current = _drift_weight(previous_eod_weight, asset_returns[i]) if i > 0 else 0.0
        signal_changed = i == 0 or signal_state[i] != previous_signal

        end_weight = choose_rebalanced_weight(
            desired, current, signal_changed=signal_changed, threshold=threshold, mode=mode
        )

        executed[i] = end_weight
        previous_eod_weight = end_weight
        previous_signal = signal_state[i]

    return executed


def compute_asset_model(asset: pd.DataFrame, cfg: BacktestConfig) -> pd.DataFrame:
    a = asset.sort_values("date").copy().reset_index(drop=True)
    # Full-panel research features are calendar-aware. Preserve them when supplied;
    # standalone callers fall back to the same consecutive-day convention.
    gap = a["date"].diff().dt.days
    if "mark_return" not in a.columns:
        a["mark_return"] = a["close"].pct_change(fill_method=None)
    if "ret_1d" not in a.columns:
        a["ret_1d"] = a["mark_return"].where(gap.eq(1))
    if "ann_vol_90" in a.columns and cfg.vol_window == 90 and cfg.annualization_days == 365.0:
        a["ann_vol"] = a["ann_vol_90"]
    else:
        raw_vol = (
            a["ret_1d"].rolling(cfg.vol_window, min_periods=cfg.vol_window).std()
            * np.sqrt(cfg.annualization_days)
        )
        complete = (a["date"] - a["date"].shift(cfg.vol_window - 1)).dt.days.eq(cfg.vol_window - 1)
        a["ann_vol"] = raw_vol.where(complete)

    pos_cols = []
    for n in cfg.horizons:
        state = donchian_state(a["close"], n)
        a = pd.concat([a, state.reset_index(drop=True)], axis=1)
        pos_cols.append(f"pos_{n}")

    a["signal_count"] = a[pos_cols].sum(axis=1).astype(int)
    # Keep the full nine-state key for diagnostics, but transaction logic operates on
    # the aggregate Combo allocation. If one submodel exits while another enters on the
    # same close, signal_count (and therefore Combo target before volatility scaling) is
    # unchanged, so an aggregated position has no signal-driven resize to execute.
    a["signal_key"] = a[pos_cols].astype(str).agg("".join, axis=1)
    a["signal_changed"] = a["signal_count"].ne(a["signal_count"].shift(1))
    a["combo_fraction"] = a["signal_count"] / len(cfg.horizons)

    scalar = (cfg.target_vol / a["ann_vol"].replace(0, np.nan)).clip(
        lower=0, upper=cfg.max_asset_exposure
    )
    a["ideal_weight"] = (scalar * a["combo_fraction"]).fillna(0.0)
    a["executed_weight"] = apply_rebalance_band(
        a["ideal_weight"].to_numpy(float),
        a["signal_count"].to_numpy(),
        cfg.rebalance_threshold,
        cfg.threshold_mode,
        asset_returns=a["mark_return"].fillna(0.0).to_numpy(float),
    )
    return a
