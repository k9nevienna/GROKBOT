from __future__ import annotations

from dataclasses import dataclass

HORIZONS = (5, 10, 20, 30, 60, 90, 150, 250, 360)


@dataclass(frozen=True)
class UniverseConfig:
    breadth: int = 20
    min_age_days: int = 365
    formation_volume_window: int = 30
    formation_min_median_volume: float = 2_000_000.0
    # Formal Section 7.1 ranks by median daily volume during the formation calendar
    # month. Figure 5's caption instead says trailing 30-day volume. Preserve that
    # inconsistency as an explicit sensitivity rather than silently choosing ex post.
    ranking_volume_mode: str = "calendar_month"  # calendar_month | trailing_30d
    emergency_min_median_volume: float = 1_000_000.0
    emergency_min_median_abs_change: float = 0.005
    # Crypto trades 7d/week and the paper forms the universe at month-end. Require an
    # observation on the actual calendar month-end; do not resurrect yesterday's quote.
    formation_max_staleness_days: int = 0
    excluded_tags: tuple[str, ...] = (
        "stablecoin",
        "stablecoins",
        "wrapped",
        "wrapped-tokens",
        "collectibles-nfts",
        "collectibles & nfts",
    )

    def __post_init__(self) -> None:
        if self.breadth <= 0:
            raise ValueError("breadth must be > 0")
        if self.min_age_days < 0:
            raise ValueError("min_age_days must be >= 0")
        if self.formation_volume_window <= 1:
            raise ValueError("formation_volume_window must be > 1")
        if self.formation_max_staleness_days < 0:
            raise ValueError("formation_max_staleness_days must be >= 0")
        if self.ranking_volume_mode not in {"calendar_month", "trailing_30d"}:
            raise ValueError("ranking_volume_mode must be 'calendar_month' or 'trailing_30d'")
        if self.formation_min_median_volume < 0 or self.emergency_min_median_volume < 0:
            raise ValueError("volume thresholds must be >= 0")
        if self.emergency_min_median_abs_change < 0:
            raise ValueError("emergency_min_median_abs_change must be >= 0")


@dataclass(frozen=True)
class BacktestConfig:
    horizons: tuple[int, ...] = HORIZONS
    vol_window: int = 90
    target_vol: float = 0.25
    annualization_days: float = 365.0
    max_asset_exposure: float = 2.0
    rebalance_threshold: float = 0.20
    transaction_cost_bps: float = 10.0
    initial_aum: float = 1_000_000.0
    start_date: str = "2015-01-01"  # measurement window
    end_date: str | None = None
    # Optional earlier date used only to build portfolio state before measurement starts.
    # Essential for genuine subperiod/OOS evaluation without resetting positions mid-month.
    state_start_date: str | None = None
    threshold_mode: str = "relative"  # alternative: absolute percentage-point gap
    # The paper does not define what to do if a selected asset stops producing daily
    # observations altogether. We force a stale-data exit after this many consecutive
    # missing calendar days, at the last marked notional, and expose the count in output.
    missing_data_exit_after_days: int = 3
    # "paper_stream" follows Section 7 literally: each asset's independent Combo
    # return stream is capital-weighted monthly. "execution_sleeve" keeps no-trade
    # state inside the actually selected cross-sectional sleeve.
    accounting_mode: str = "paper_stream"
    # Section 7 shows independently compounded asset streams but does not state
    # unambiguously whether turnover created solely by the monthly Top-B universe
    # rotation is charged in addition to the per-asset strategy costs.  Keep the
    # conservative, executable interpretation as the default and expose the other
    # reading as a pre-declared sensitivity test.
    monthly_rotation_costs: bool = True

    def __post_init__(self) -> None:
        if not self.horizons or any(int(x) <= 1 for x in self.horizons):
            raise ValueError("all Donchian horizons must be > 1")
        if self.vol_window <= 1:
            raise ValueError("vol_window must be > 1")
        if self.target_vol < 0 or self.max_asset_exposure < 0:
            raise ValueError("target_vol and max_asset_exposure must be >= 0")
        if self.annualization_days <= 0 or self.initial_aum <= 0:
            raise ValueError("annualization_days and initial_aum must be > 0")
        if self.rebalance_threshold < 0:
            raise ValueError("rebalance_threshold must be >= 0")
        if self.transaction_cost_bps < 0:
            raise ValueError("transaction_cost_bps must be >= 0")
        if self.threshold_mode not in {"relative", "absolute"}:
            raise ValueError("threshold_mode must be 'relative' or 'absolute'")
        if self.missing_data_exit_after_days < 1:
            raise ValueError("missing_data_exit_after_days must be >= 1")
        if self.accounting_mode not in {"paper_stream", "execution_sleeve"}:
            raise ValueError("accounting_mode must be 'paper_stream' or 'execution_sleeve'")
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("end_date must be >= start_date")
        if self.state_start_date and self.start_date and self.state_start_date > self.start_date:
            raise ValueError("state_start_date must be <= start_date")
