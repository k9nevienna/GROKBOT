# MIT-licensed signal logic; see NOTICE.md and third_party/cryptobt/LICENSE.
import numpy as np
import pandas as pd
from freqtrade.strategy import IStrategy

def _direction(x: pd.Series, allow_short: bool) -> pd.Series:
    pos = np.sign(x)
    if not allow_short:
        pos = pos.clip(lower=0)
    return pos.where(x.notna())

def tsmom(close: pd.Series, lookback: int = 60, allow_short: bool = False) -> pd.Series:
    """Time-series momentum: long when the trailing ``lookback``-day return is positive."""
    if lookback < 1:
        raise ValueError("lookback must be >= 1")
    past_return = close / close.shift(lookback) - 1.0
    return _direction(past_return, allow_short).rename("position")

class K9Momentum(IStrategy):
    INTERFACE_VERSION = 3
    timeframe = '1d'
    can_short = False
    position_adjustment_enable = False
    startup_candle_count = 61
    minimal_roi = {}
    stoploss = -0.99  # Engine-required emergency floor, not the research exit.
    process_only_new_candles = True
    use_exit_signal = True

    def populate_indicators(self, dataframe, metadata):
        dataframe['target'] = tsmom(dataframe['close'], lookback=60)
        return dataframe

    def populate_entry_trend(self, dataframe, metadata):
        dataframe['enter_long'] = ((dataframe['target'] > 0) & (dataframe['volume'] > 0)).astype(int)
        return dataframe

    def populate_exit_trend(self, dataframe, metadata):
        dataframe['exit_long'] = (dataframe['target'] == 0).astype(int)
        return dataframe
