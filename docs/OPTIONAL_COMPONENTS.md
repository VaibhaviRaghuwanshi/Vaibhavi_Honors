# Optional and larger components

The core demo intentionally runs on a few hundred synthetic people. The items here are real implementations, but need extra libraries or machine resources and are kept separate so a beginner can get the main project running first.

## Unit II: model fitting

Install `requirements-optional.txt`, then in Python import `fit_transmission_model` and `forecast_cases` from `episim.statistical_models`. The first uses a Patsy formula with a mobility × policy interaction and fits a Negative Binomial GLM in statsmodels. The second uses a chronological train/test split and a scikit-learn Pipeline. It does not shuffle future days into training. The assignment says “negative-binomial / ARIMA”; Negative Binomial is the selected implementation. For an ARIMA extension, fit `statsmodels.tsa.arima.model.ARIMA` to daily `new_exposures` and report residual diagnostics.

## Unit III: target population

`run_demo.py --population 500000` creates the required population scale. The simulation avoids a 500,000-by-500,000 distance matrix: a grid hash groups nearby people, then NumPy broadcasting computes distances among local infectious/susceptible candidates. This keeps memory use practical. Numba's vectorized transition kernel is used when Numba imports successfully; a NumPy fallback is included. The helper `pairwise_distances` shows the direct broadcast formulation for small point sets. A full all-pairs matrix at 500,000 agents would be far too large for a normal laptop.

## Unit IV: tracing and storage

Each daily state is appended to an extensible, gzip-compressed HDF5 structured dataset with fields `id, x, y, state, days`. `final_state.dat` demonstrates a structured `np.memmap`. `parallel_contact_counts` provides a Numba `@njit(parallel=True)` spatial contact count for a modest population; its pairwise fallback is intentionally for small examples, not 500,000 agents. HDF5 and plots are written by the demo.

## Unit V: Spark wheel and PINN

Spark needs Java and an installed PySpark runtime. Start Spark from a Python environment where this package is installed, then:

```python
from episim.spark_sweep import run_spark_sweep, inspect_metrics_plan

parameter_sets = [(0.12, 0.8, seed) for seed in range(8)]
rows = run_spark_sweep(spark.sparkContext, parameter_sets)
summary = inspect_metrics_plan(spark, rows)  # prints explain(True) plan
```

Build the distributable wheel from this folder with `python -m pip install build` then `python -m build --wheel`. Use the resulting file with Spark's `--py-files` option so workers receive the `episim` package. The `spark_sweep` module executes a real RDD parameter sweep; its DataFrame aggregation exposes the Catalyst plan. Local Spark testing still requires Java.

PyTorch is also optional. To train the PINN, run:

```python
from episim.pinn import train_seir_pinn

model, losses = train_seir_pinn(epochs=1500)
print(losses)
```

The network predicts four population fractions and trains against both an Euler reference trajectory and residuals of the SEIR differential equations. It is deliberately small and educational, not a clinical forecasting tool.
