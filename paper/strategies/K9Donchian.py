# MIT-licensed signal logic; see NOTICE.md and third_party/cctlab/LICENSE.
import numpy as np
import pandas as pd
from freqtrade.strategy import IStrategy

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

class K9Donchian(IStrategy):
    INTERFACE_VERSION = 3
    timeframe = '1d'
    can_short = False
    position_adjustment_enable = False
    startup_candle_count = 20
    minimal_roi = {}
    stoploss = -0.99  # Engine-required emergency floor, not the research exit.
    process_only_new_candles = True
    use_exit_signal = True

    def populate_indicators(self, dataframe, metadata):
        dataframe['target'] = donchian_state(dataframe['close'], 20)['pos_20']
        return dataframe

    def populate_entry_trend(self, dataframe, metadata):
        dataframe['enter_long'] = ((dataframe['target'] > 0) & (dataframe['volume'] > 0)).astype(int)
        return dataframe

    def populate_exit_trend(self, dataframe, metadata):
        dataframe['exit_long'] = (dataframe['target'] == 0).astype(int)
        return dataframe
