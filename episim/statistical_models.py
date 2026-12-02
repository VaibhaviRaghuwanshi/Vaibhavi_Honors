"""Patsy, statsmodels, and leak-aware sklearn examples for Unit II."""

import numpy as np
import pandas as pd


def fit_transmission_model(daily):
    """Fit a count model with a Patsy mobility-by-policy interaction."""
    try:
        import patsy
        import statsmodels.api as sm
    except ImportError as error:
        raise RuntimeError("Install requirements-optional.txt for Unit II") from error

    frame = daily.copy()
    frame["mobility"] = frame["mobility_multiplier"]
    outcome, design = patsy.dmatrices(
        "new_exposures ~ day + mobility * C(policy)", frame, return_type="dataframe")
    result = sm.GLM(outcome, design, family=sm.families.NegativeBinomial()).fit()
    return result


def forecast_cases(daily, forecast_days=5):
    """Evaluate a chronological sklearn baseline; test days never enter training."""
    try:
        from sklearn.linear_model import PoissonRegressor
        from sklearn.metrics import mean_absolute_error
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
    except ImportError as error:
        raise RuntimeError("Install requirements-optional.txt for Unit II") from error

    rows = daily.groupby("day", as_index=False).new_exposures.sum()
    features = rows[["day"]].to_numpy()
    target = rows["new_exposures"].to_numpy()
    split = max(2, len(rows) - forecast_days)
    model = make_pipeline(StandardScaler(), PoissonRegressor(alpha=0.1, max_iter=500))
    model.fit(features[:split], target[:split])
    prediction = np.maximum(0, model.predict(features[split:]))
    report = pd.DataFrame({"day": rows.day.iloc[split:].to_numpy(),
                           "actual": target[split:], "predicted": prediction})
    return model, report, mean_absolute_error(target[split:], prediction)
