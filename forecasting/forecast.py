"""Monthly net-revenue forecast: seasonal-naive baseline vs. two scikit-learn Ridge models.

Evaluation is an expanding-window, one-step-ahead backtest over the last 12 months: for each test
month, every model is fitted only on months before it, then predicts that month. Features use
only information available before the month starts (lags >= 1, the calendar, and the planned
campaign calendar), so there is no leakage.

Models (fixed up front; nothing is tuned on the test months):
  seasonal_naive  revenue(t) = revenue(t-12)
  ridge_level     Ridge on [lag_12, lag_1, trend, fri_sun_days, promo_intensity, n_days]
  ridge_yoy       revenue(t-12) * exp(Ridge prediction of log YoY growth), Ridge on
                  [trend, Δfri_sun_days, Δpromo_intensity, Δn_days vs. last year, recent log YoY growth]

Writes forecast.monthly_revenue and forecast.model_metrics to Postgres (for Power BI).
Run: python forecasting/forecast.py
"""
import logging
import os
import sys

import numpy as np
import pandas as pd
import psycopg
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

BACKTEST_MONTHS = 12
RIDGE_ALPHA = 1.0
LEVEL_FEATURES = ["lag_12", "lag_1", "trend", "fri_sun_days", "promo_intensity", "n_days"]
YOY_FEATURES = ["trend", "d_fri_sun_days", "d_promo_intensity", "d_n_days", "recent_log_yoy"]
log = logging.getLogger("forecast")


def mae(actual, predicted):
    """Mean absolute error."""
    return float(np.mean(np.abs(np.asarray(actual, float) - np.asarray(predicted, float))))


def mape(actual, predicted):
    """Mean absolute percentage error, in percent. Actuals must be non-zero."""
    a = np.asarray(actual, float)
    if np.any(a == 0):
        raise ValueError("MAPE is undefined when an actual value is 0")
    return float(np.mean(np.abs((a - np.asarray(predicted, float)) / a)) * 100)


def connect():
    e = os.environ
    return psycopg.connect(host=e.get("POSTGRES_HOST", "localhost"), port=e.get("POSTGRES_PORT", "5433"),
                           user=e["POSTGRES_USER"], password=e["POSTGRES_PASSWORD"], dbname=e["POSTGRES_DB"])


def load(conn):
    rev = pd.DataFrame(conn.execute(
        "select date_trunc('month', order_date)::date, sum(net_revenue)::float8 "
        "from marts.fact_sales group by 1 order by 1").fetchall(), columns=["month_start", "revenue"])
    camps = pd.DataFrame(conn.execute(
        "select campaign_id, discount_pct::float8, start_date, end_date from marts.dim_discount_campaign "
        "where start_date is not null").fetchall(), columns=["campaign_id", "discount_pct", "start_date", "end_date"])
    rev["month_start"] = pd.to_datetime(rev.month_start)
    for c in ("start_date", "end_date"):
        camps[c] = pd.to_datetime(camps[c])
    return rev, camps


def add_future_campaigns(camps, last_actual_month):
    """Campaigns recur yearly: project last year's campaigns into the next month (the forecast month)."""
    nxt = last_actual_month + pd.offsets.MonthBegin(1)
    shifted = camps.assign(start_date=camps.start_date + pd.DateOffset(years=1),
                           end_date=camps.end_date + pd.DateOffset(years=1))
    in_next = shifted[(shifted.start_date <= nxt + pd.offsets.MonthEnd(0)) & (shifted.end_date >= nxt)]
    # skip a campaign family (e.g. "BF") that already has a real run in that year
    key = lambda d: d.campaign_id.str.split("-").str[0] + d.start_date.dt.year.astype(str)
    in_next = in_next[~key(in_next).isin(set(key(camps)))]
    return pd.concat([camps, in_next.assign(campaign_id=in_next.campaign_id + " (projected)")], ignore_index=True)


def build_features(rev, camps):
    """One row per month (all actual months plus the next month), with calendar, promo and lag features."""
    months = pd.date_range(rev.month_start.min(), rev.month_start.max() + pd.offsets.MonthBegin(1), freq="MS")
    rows = []
    for m in months:
        days = pd.date_range(m, m + pd.offsets.MonthEnd(0), freq="D")
        # promo intensity = sum over days of the deepest active campaign discount (discount-days)
        promo = sum(camps.loc[(camps.start_date <= d) & (camps.end_date >= d), "discount_pct"].max()
                    if ((camps.start_date <= d) & (camps.end_date >= d)).any() else 0.0 for d in days)
        rows.append(dict(month_start=m, n_days=len(days), fri_sun_days=int((days.day_of_week >= 4).sum()),
                         promo_intensity=promo))
    f = pd.DataFrame(rows).merge(rev, on="month_start", how="left")
    f["trend"] = np.arange(len(f))
    f["lag_1"] = f.revenue.shift(1)
    f["lag_12"] = f.revenue.shift(12)
    for c in ("fri_sun_days", "promo_intensity", "n_days"):
        f[f"d_{c}"] = f[c] - f[c].shift(12)
    f["recent_log_yoy"] = np.log(f.lag_1 / f.revenue.shift(13))
    f["log_yoy"] = np.log(f.revenue / f.lag_12)
    return f


def ridge():
    return make_pipeline(StandardScaler(), Ridge(alpha=RIDGE_ALPHA))


def predict_month(f, i):
    """Predict row i with every model, fitting only on rows before i."""
    past = f.iloc[:i]
    row = f.iloc[[i]]
    out = {"seasonal_naive": float(row.lag_12.iloc[0])}
    lvl = past.dropna(subset=LEVEL_FEATURES + ["revenue"])
    out["ridge_level"] = float(ridge().fit(lvl[LEVEL_FEATURES], lvl.revenue).predict(row[LEVEL_FEATURES])[0])
    yoy = past.dropna(subset=YOY_FEATURES + ["log_yoy"])
    growth = ridge().fit(yoy[YOY_FEATURES], yoy.log_yoy).predict(row[YOY_FEATURES])[0]
    out["ridge_yoy"] = float(row.lag_12.iloc[0] * np.exp(growth))
    return out, len(lvl), len(yoy)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    with connect() as conn:
        rev, camps = load(conn)
        n = len(rev)
        if n < BACKTEST_MONTHS + 14:
            log.error("Need at least %d months of history, got %d", BACKTEST_MONTHS + 14, n)
            return 1
        camps = add_future_campaigns(camps, rev.month_start.max())
        f = build_features(rev, camps)

        preds = []
        for i in range(n - BACKTEST_MONTHS, n + 1):  # last 12 actual months, then the next month
            out, n_lvl, n_yoy = predict_month(f, i)
            kind = "backtest" if i < n else "forecast"
            for model, p in out.items():
                preds.append(dict(month_start=f.month_start[i], model=model, kind=kind,
                                  actual=f.revenue[i] if i < n else None, predicted=p,
                                  train_rows=n_lvl if model == "ridge_level" else n_yoy if model == "ridge_yoy" else None))
        preds = pd.DataFrame(preds)
        bt = preds[preds.kind == "backtest"]
        metrics = (bt.groupby("model").apply(lambda g: pd.Series(dict(
                       mae=mae(g.actual, g.predicted), mape=mape(g.actual, g.predicted), n_test_months=len(g))),
                       include_groups=False).reset_index())
        base_mae = metrics.loc[metrics.model == "seasonal_naive", "mae"].iloc[0]
        metrics["beats_baseline_mae"] = pd.array(
            [None if m == "seasonal_naive" else bool(x < base_mae) for m, x in zip(metrics.model, metrics.mae)],
            dtype="boolean")

        actuals = f.loc[f.revenue.notna(), ["month_start", "revenue"]].assign(
            model="actual", kind="actual", actual=lambda d: d.revenue, predicted=None, train_rows=None)
        table = pd.concat([actuals.drop(columns="revenue"), preds], ignore_index=True)
        table["abs_error"] = (table.actual - table.predicted).abs()
        table["pct_error"] = table.abs_error / table.actual * 100

        # idempotent write: replace both tables in one transaction
        conn.execute("create schema if not exists forecast")
        conn.execute("drop table if exists forecast.monthly_revenue, forecast.model_metrics")
        conn.execute("""create table forecast.monthly_revenue (
            month_start date, model text, kind text, actual numeric(14,2), predicted numeric(14,2),
            abs_error numeric(14,2), pct_error numeric(8,3), train_rows int)""")
        conn.execute("""create table forecast.model_metrics (
            model text, mae numeric(14,2), mape numeric(8,3), n_test_months int, beats_baseline_mae boolean)""")
        cols = ["month_start", "model", "kind", "actual", "predicted", "abs_error", "pct_error", "train_rows"]
        with conn.cursor() as cur:
            cur.executemany("insert into forecast.monthly_revenue values (%s,%s,%s,%s,%s,%s,%s,%s)",
                            [tuple(None if pd.isna(v) else (v.date() if isinstance(v, pd.Timestamp) else v)
                                   for v in r) for r in table[cols].itertuples(index=False)])
            cur.executemany("insert into forecast.model_metrics values (%s,%s,%s,%s,%s)",
                            [tuple(None if pd.isna(v) else v for v in r) for r in metrics.itertuples(index=False)])

    pd.set_option("display.width", 200)
    print(f"\nBacktest: {BACKTEST_MONTHS} months, {bt.month_start.min():%Y-%m} .. {bt.month_start.max():%Y-%m}, "
          f"expanding window, one step ahead")
    print(metrics.assign(mae=metrics.mae.round(0), mape=metrics.mape.round(2)).to_string(index=False))
    print("\nBacktest predictions (CAD):")
    wide = bt.pivot(index="month_start", columns="model", values="predicted").round(0)
    wide.insert(0, "actual", bt.groupby("month_start").actual.first().round(0))
    print(wide.to_string())
    fc = preds[preds.kind == "forecast"]
    print(f"\nForecast for {fc.month_start.iloc[0]:%Y-%m} (CAD):")
    print(fc[["model", "predicted", "train_rows"]].round(0).to_string(index=False))
    projected = camps[camps.campaign_id.str.endswith("(projected)")]
    print("Projected campaigns used for the forecast month:",
          ", ".join(f"{r.campaign_id} {r.start_date:%Y-%m-%d}..{r.end_date:%Y-%m-%d} @ {r.discount_pct:.0%}"
                    for r in projected.itertuples()) or "none")
    return 0


if __name__ == "__main__":
    sys.exit(main())
