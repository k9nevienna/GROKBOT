# MIT-licensed signal logic; see NOTICE.md and third_party/cryptobt/LICENSE.
import numpy as np
import pandas as pd
from freqtrade.strategy import IStrategy

def _direction(x: pd.Series, allow_short: bool) -> pd.Series:
    pos = np.sign(x)
    if not allow_short:
        pos = pos.clip(lower=0)
    return pos.where(x.notna())

def ma_crossover(close: pd.Series, fast: int = 20, slow: int = 100, allow_short: bool = False) -> pd.Series:
    """Moving-average crossover: long when the fast SMA is above the slow SMA."""
    if not 1 <= fast < slow:
        raise ValueError("need 1 <= fast < slow")
    spread = close.rolling(fast).mean() - close.rolling(slow).mean()
    return _direction(spread, allow_short).rename("position")

class K9SmaCross(IStrategy):
    INTERFACE_VERSION = 3
    timeframe = '1d'
    can_short = False
    position_adjustment_enable = False
    startup_candle_count = 100
    minimal_roi = {}
    stoploss = -0.99  # Engine-required emergency floor, not the research exit.
    process_only_new_candles = True
    use_exit_signal = True

    def populate_indicators(self, dataframe, metadata):
        dataframe['target'] = ma_crossover(dataframe['close'], fast=20, slow=100)
        return dataframe

    def populate_entry_trend(self, dataframe, metadata):
        dataframe['enter_long'] = ((dataframe['target'] > 0) & (dataframe['volume'] > 0)).astype(int)
        return dataframe

    def populate_exit_trend(self, dataframe, metadata):
        dataframe['exit_long'] = (dataframe['target'] == 0).astype(int)
        return dataframe
