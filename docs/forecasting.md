# Monthly Revenue Forecast

Script: [forecasting/forecast.py](../forecasting/forecast.py). Run it with `make forecast`.
Target: monthly **net revenue** (`marts.fact_sales.net_revenue`, CAD, before returns).
History: 36 months, Dec 2023 – Nov 2026.

## Method

- **Backtest:** expanding-window, one step ahead, over the last 12 months (Dec 2025 – Nov 2026). For each test month, every model is fitted only on the months before it and then predicts that month. With 36 months, a single train/test split would leave 12 training rows, because the first 12 months only supply lag-12 values. The rolling backtest uses every row that's available at each point in time.
- **No leakage:** features use lags of at least 1 month, the calendar, and the planned campaign calendar, all known before the month starts.
- **Models were fixed before any results were seen.** Nothing was tuned on the test months: Ridge `alpha = 1.0`, standardized features.

| Model | Definition |
|---|---|
| `seasonal_naive` (baseline) | revenue(t) = revenue(t − 12) |
| `ridge_level` | Ridge on `lag_12`, `lag_1`, `trend`, `fri_sun_days`, `promo_intensity`, `n_days` |
| `ridge_yoy` | revenue(t − 12) × exp(Ridge prediction of log YoY growth). Features: `trend`, the change vs. last year in `fri_sun_days`, `promo_intensity` and `n_days`, and recent log YoY growth (lag 1 vs. lag 13) |

- **`promo_intensity`:** discount-days in the month. Each day counts the deepest active campaign discount (for example, a 20% campaign running 4 days = 0.8).
- **Forecast month (Dec 2026):** the campaign table ends on 2026-11-30. December's campaign calendar is projected from the previous year, which here means only Boxing Week (Dec 26–31, 25%). A campaign family that already has a real run in the target year is never projected, so Black Friday 2026 isn't duplicated.

## Results (backtest Dec 2025 – Nov 2026, from `make forecast`)

| Model | MAE (CAD) | MAPE | Beats baseline? | Mean error | Months under-forecast |
|---|---|---|---|---|---|
| seasonal_naive | 229,711 | 8.23% | (baseline) | −188,080 (−7.13%) | 9 of 12 |
| ridge_level | 301,412 | 10.60% | **No** | +53,090 (+1.62%) | 5 of 12 |
| ridge_yoy | 332,553 | 11.79% | **No** | +193,545 (+6.27%) | 5 of 12 |

**Neither scikit-learn model beats the seasonal-naive baseline.** The baseline is biased low: it under-forecast 9 of 12 months, by −7.13% on average, which is about the business's annual growth (+7.1% in FY2026). The Ridge models are less biased but much noisier. Fitted on only 12–23 rows, they swing too far, for example overshooting December 2025 by $0.69M–$0.92M.

**Forecast for December 2026:** seasonal_naive $4,638,529; ridge_level $4,629,189; ridge_yoy $4,637,395. The three agree within about $9k. Given the baseline's measured low bias, the true December figure is more likely above this range than below it. That's an inference from the backtest, not a tested claim.

Predictions and metrics are written to Postgres for Power BI:
- **`forecast.monthly_revenue`:** `kind` is `actual`, `backtest` or `forecast`, with predicted, actual and error columns.
- **`forecast.model_metrics`:** MAE, MAPE and whether each model beats the baseline.

## Limitations
- **Tiny sample:** there are only 12 test months and 12–23 training rows per fit. The metric differences come from 12 points and carry wide uncertainty.
- **Promotions:** the feature is nearly identical every year, because campaigns recur on similar dates. Most of its effect is already captured by `lag_12`.
- **No prediction intervals.**
- **Synthetic data:** revenue growth (6%/yr) and seasonality were built into the generator. A model that knew those rules would do better, but the models only see the data.

## Future work (not built, to avoid tuning on the test set)
- Seasonal naive × trailing YoY growth (a "drift" baseline) directly targets the measured −7% bias. It should be judged on months after Nov 2026, because choosing it now would be fitting to these 12 test months.
- Residual-based prediction intervals.
- Re-evaluate the models on a longer history.
