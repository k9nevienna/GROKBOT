"""Original BL888M-inspired hypothesis; not a validated edge."""
from freqtrade.strategy import IStrategy

class K9BL888MSqueeze(IStrategy):
    INTERFACE_VERSION = 3
    timeframe = "4h"
    can_short = False
    position_adjustment_enable = False
    startup_candle_count = 125
    minimal_roi = {"0": 0.16}
    stoploss = -0.08
    process_only_new_candles = True
    use_exit_signal = True

    def populate_indicators(self, dataframe, metadata):
        hi = dataframe["high"].rolling(20).max().shift(1)
        lo = dataframe["low"].rolling(20).min().shift(1)
        width = (hi - lo) / dataframe["close"].shift(1)
        normal = width.rolling(100).median().shift(1)
        dataframe["target"] = ((width < 0.5 * normal) &
                               (dataframe["close"] > hi)).astype(int)
        dataframe["exit_floor"] = dataframe["low"].rolling(10).min().shift(1)
        return dataframe

    def populate_entry_trend(self, dataframe, metadata):
        dataframe["enter_long"] = ((dataframe["target"] == 1) &
                                   (dataframe["volume"] > 0)).astype(int)
        return dataframe

    def populate_exit_trend(self, dataframe, metadata):
        dataframe["exit_long"] = ((dataframe["close"] < dataframe["exit_floor"]) &
                                  (dataframe["volume"] > 0)).astype(int)
        return dataframe
