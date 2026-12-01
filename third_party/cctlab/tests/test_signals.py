import numpy as np
import pandas as pd

from cctlab.signals import apply_rebalance_band, choose_rebalanced_weight, donchian_state


def test_donchian_enters_on_new_close_high_and_stop_never_decreases():
    close = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 7.5, 7, 6.5, 6])
    out = donchian_state(close, 3)
    assert out["pos_3"].iloc[2] == 1
    stops = out.loc[out["pos_3"] == 1, "trail_3"].dropna().to_numpy()
    assert np.all(np.diff(stops) >= -1e-12)


def test_rebalance_band_signal_change_is_immediate():
    target = np.array([1.0, 0.95, 0.90, 0.5])
    sig = np.array(["1", "1", "1", "0"])
    out = apply_rebalance_band(target, sig, 0.20, "relative")
    assert out[1] == 1.0
    assert out[-1] == 0.5


def test_rebalance_band_tracks_drift_inside_no_trade_band():
    # Desired weight remains 50%, signal is unchanged.  A +10% asset day moves a
    # 50/50 risky/cash sleeve to 52.38095%.  Because the relative deviation from the
    # 50% target is <20%, no order should be placed and the drifted weight must persist.
    target = np.array([0.5, 0.5])
    sig = np.array(["100", "100"])
    rets = np.array([0.0, 0.10])
    out = apply_rebalance_band(target, sig, 0.20, "relative", asset_returns=rets)
    assert np.isclose(out[1], 0.5 * 1.10 / (1.0 + 0.5 * 0.10))


def test_rebalance_band_does_not_trade_when_aggregate_signal_is_unchanged():
    # The Combo is an aggregated position. If two submodels swap while the number of
    # active models stays unchanged, the signal-driven aggregate target is unchanged.
    # A small volatility-only target move remains subject to the 20% no-trade band.
    target = np.array([0.5, 0.45])
    aggregate_signal = np.array([1, 1])
    out = apply_rebalance_band(target, aggregate_signal, 0.20, "relative")
    assert np.isclose(out[1], 0.5)


def test_relative_rebalance_threshold_is_measured_from_current_holding():
    # The cited Zarattini rebalance rule defines the percentage adjustment relative
    # to the CURRENT holding.  Moving 0.80 -> 1.00 is a 25% adjustment and must trade
    # through a 20% threshold.  A target-denominator implementation would call it 20%
    # and incorrectly suppress the trade because the rule is strictly "exceeds".
    assert choose_rebalanced_weight(
        1.0, 0.8, signal_changed=False, threshold=0.20, mode="relative"
    ) == 1.0


def test_relative_rebalance_threshold_exact_20pct_does_not_trade():
    # 1.00 -> 0.80 is exactly a 20% current-holding adjustment; the paper says
    # rebalance only when the difference EXCEEDS the threshold.
    assert choose_rebalanced_weight(
        0.8, 1.0, signal_changed=False, threshold=0.20, mode="relative"
    ) == 1.0
