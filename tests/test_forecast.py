"""Forecast evaluation: metric functions, no leakage in the backtest, campaign projection."""
import numpy as np
import pandas as pd
import pytest

from forecast import add_future_campaigns, build_features, mae, mape, predict_month


def test_mae():
    assert mae([100, 200, 300], [110, 190, 300]) == pytest.approx(20 / 3)


def test_mape():
    assert mape([100, 200], [110, 150]) == pytest.approx(17.5)  # (10% + 25%) / 2


def test_mape_rejects_zero_actual():
    with pytest.raises(ValueError):
        mape([0, 100], [1, 100])


def test_perfect_prediction_scores_zero():
    assert mae([5, 6], [5, 6]) == 0 and mape([5, 6], [5, 6]) == 0


@pytest.fixture
def features():
    months = pd.date_range("2023-12-01", periods=36, freq="MS")
    rng = np.random.default_rng(0)
    rev = pd.DataFrame({"month_start": months, "revenue": 2e6 + 5e5 * np.sin(np.arange(36) / 12 * 2 * np.pi)
                        + rng.normal(0, 5e4, 36)})
    camps = pd.DataFrame({"campaign_id": ["BF-2024"], "discount_pct": [0.2],
                          "start_date": pd.to_datetime(["2024-11-29"]), "end_date": pd.to_datetime(["2024-12-02"])})
    return rev, camps


def test_prediction_ignores_target_and_future_months(features):
    rev, camps = features
    i = 30
    before, _, _ = predict_month(build_features(rev, camps), i)
    leaked = rev.copy()
    leaked.loc[i:, "revenue"] *= 10  # change the month being predicted and everything after it
    after, _, _ = predict_month(build_features(leaked, camps), i)
    assert after == pytest.approx(before)


def test_seasonal_naive_is_last_year(features):
    rev, camps = features
    out, _, _ = predict_month(build_features(rev, camps), 30)
    assert out["seasonal_naive"] == pytest.approx(rev.revenue[18])


def test_future_campaigns_skip_family_already_run_that_year():
    camps = pd.DataFrame({"campaign_id": ["BF-2025", "VAL-2026"], "discount_pct": [0.2, 0.1],
                          "start_date": pd.to_datetime(["2025-11-28", "2026-02-07"]),
                          "end_date": pd.to_datetime(["2025-12-01", "2026-02-14"])})
    # Projecting BF-2025 a year ahead lands it in Nov-Dec 2026 -> overlaps Dec 2026
    out = add_future_campaigns(camps, pd.Timestamp("2026-11-01"))
    assert list(out.campaign_id) == ["BF-2025", "VAL-2026", "BF-2025 (projected)"]
    # ...but not if a BF run already exists in 2026
    camps2 = pd.concat([camps, pd.DataFrame({"campaign_id": ["BF-2026"], "discount_pct": [0.2],
                        "start_date": pd.to_datetime(["2026-11-27"]), "end_date": pd.to_datetime(["2026-11-30"])})])
    out2 = add_future_campaigns(camps2, pd.Timestamp("2026-11-01"))
    assert not out2.campaign_id.str.endswith("(projected)").any()
