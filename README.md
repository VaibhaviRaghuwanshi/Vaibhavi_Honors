# Assignment 30 — SEIR Mobility & Policy Simulator

**Domain:** Public Health Modeling · **Marks:** 30 (6 per unit) · **Compendium estimate:** 5–7 hours

This beginner-oriented project uses a small, repeatable synthetic population. It demonstrates the required ideas without presenting synthetic results as real health evidence. The default run is deliberately small; the assignment's 500,000-agent scale can be requested separately, but takes more time and memory.

## Exact requirements from the compendium

| Unit | Requirement (as listed) | Project implementation |
|---|---|---|
| I · OOP, files, exceptions, Pandas | “Implement an OOP epidemiological simulation framework (Citizen, Household, TransitHub, PolicyIntervention) with custom ReproductionNumberError checks and Pandas chains aggregating daily district incidence and hospital capacity.” | `episim/model.py`: four classes and validation exception; `episim/analysis.py`: CSV input/output and chained daily summaries including capacity. |
| II · Patsy, statsmodels, scikit-learn | “Fit Patsy time-varying transmission rate models with mobility and policy interactions, estimate negative-binomial / ARIMA case trajectories in statsmodels, and validate forecasts in scikit-learn.” | `episim/statistical_models.py`: Patsy interaction design, statsmodels negative-binomial model, and a time-ordered sklearn forecast baseline. |
| III · NumPy, strides, Numba | “Simulate 500,000 agents using vectorized distance-matrix broadcasting, spatial grid hashing, and Numba @vectorize stochastic infection-transition ufuncs.” | `episim/numerics.py`: broadcasting distances, grid-cell hashing, and a Numba `@vectorize` kernel with a readable NumPy fallback. The demo uses 500 agents; use `--population 500000` for the target scale. |
| IV · structured arrays, `@njit`, storage, plots | “Persist daily simulation states in structured NumPy arrays (`id, x, y, state, days`) streamed to extensible HDF5 datasets, accelerate spatial contact tracing in `@njit(parallel=True)`, and plot multi-policy Seaborn facet grids.” | `episim/storage.py` and `episim/plots.py`: exact structured fields, appendable compressed HDF5, optional parallel Numba tracing, and a Seaborn policy facet plot. |
| V · Spark, wheel, deep learning | “Run distributed parameter-sweep Monte Carlo simulations across PySpark RDD partitions, wrap a custom epidemic-metrics wheel, and train a Physics-Informed Neural Network (PINN) in PyTorch fitting SEIR differential equations.” | `episim/spark_sweep.py`: RDD parameter sweep and metrics; package metadata builds a wheel. `episim/pinn.py`: actual PyTorch PINN with an SEIR residual loss. |

The compendium's shared rubric awards 6 marks per unit. It also names ABCs/factories, Pandas relational joins/reshape/groupby chaining, Patsy contrasts/interactions, OLS/ARIMA diagnostics, leak-free sklearn pipelines, stride/broadcast and ufunc methods, `@njit(parallel=True)`, memmap/HDF5, multi-panel plots, Spark RDD/DataFrame and Catalyst inspection, and distributable `.whl` packaging. This project focuses the assignment-specific requirements above; optional rubric extensions are identified below rather than claimed as completed.

## Build order

1. Run the core synthetic simulation and inspect its CSV outputs (Unit I).
2. Compare mobility/policy scenarios using the NumPy/Numba functions (Unit III).
3. Persist state snapshots and produce the policy plot (Unit IV).
4. Fit statistical models when the modeling dependencies are installed (Unit II).
5. Run Spark and PINN demonstrations in their own environments, then build the wheel (Unit V).

## Setup and run

Requires Python 3.10 or newer. From this folder:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python run_demo.py
```

Outputs are written under `outputs/`. The program creates reproducible synthetic people, runs a baseline and a reduced-mobility policy, and saves summaries, state snapshots, and a plot. To request the assignment's target population size:

```bash
python run_demo.py --population 500000 --days 30
```

Large runs may use substantial RAM and can take longer. For the Spark and PINN sections, install the corresponding extras and use the instructions in `docs/OPTIONAL_COMPONENTS.md`:

```bash
python -m pip install -r requirements-optional.txt
```

## Project map

```text
assignment30-seir/
  run_demo.py                 small end-to-end run
  episim/                     reusable project package
  data/                       generated synthetic input CSV
  outputs/                    run products (created by the program)
  docs/                       unit mapping and optional component guide
  requirements*.txt           lightweight core and optional libraries
  pyproject.toml               buildable wheel metadata
```

## Important limits

- The included population is synthetic and is only for learning. No real-world outbreak conclusions should be drawn from it.
- The default contact model uses local spatial cells and randomly selected nearby contacts. It is a teaching approximation, not a full transport-network or household transmission model.
- A laptop run with 500,000 agents is not the same as a distributed Monte Carlo sweep. The Spark module is a separate genuine parameter-sweep implementation and needs a working Java/Spark setup.
- `ARIMA` and more advanced diagnostic plots are discussed in the optional guide. The included primary case-trajectory model is Negative Binomial, matching the assignment's “negative-binomial / ARIMA” choice.
- PINN training is implemented in PyTorch but requires PyTorch, and takes longer than the core run.

## Files to present

Start with `run_demo.py`, then explain `episim/model.py`, `episim/numerics.py`, `episim/analysis.py`, and the unit guide. The code favors short functions and comments that explain the reason for each step.
