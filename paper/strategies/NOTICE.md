# Third-party strategy
Unmodified HLHB from https://github.com/freqtrade/freqtrade-strategies/blob/f3340ce11f5bdf62f598522e64d1f5638eaa13f5/user_data/strategies/hlhb.py (blob 5164cda889e37759d86252f02e7d9a3bfc648fb1). Distributed under upstream GPL-3.0; see LICENSE. HyperGrok's original MIT license and attribution remain in the repository root. No profitability claim.

## MIT signal adapters

K9Momentum and K9SmaCross embed the original `cryptobt.signals` directional functions at fd210a38e4786b31acd06bc081dca9d79ecd3ff4 (Pouria Golestani, MIT). K9Donchian embeds `cctlab.signals.donchian_state` at 2a882b79be8fd1c60c2ee49bfc3c4cc83023a353 (MIT). Licenses and original files are in ../../third_party. These are execution adapters of existing signals, not reproductions of portfolio-level published returns. Defaults 60-day momentum and 20/100 SMA are upstream defaults; 20-day Donchian is one published submodel, not the nine-horizon volatility-targeted ensemble. Binary full available stake, no resizing, emergency engine stop -99%, next eligible candle execution. No strategy has passed historical validation.

## BL888M hypothesis
K9BL888MSqueeze is an original provisional volatility-compression breakout adapter inspired by the screenshot's anomaly list, not copied from an upstream implementation. See ../../bot-by-bl888m/strategies/K9BL888MSqueeze.md. No validated edge.
