"""CSV input helpers and Pandas method-chained incidence summaries."""

from pathlib import Path

import numpy as np
import pandas as pd


def make_synthetic_population(path, population=500, seed=42):
    """Create a small CSV of fictional residents and household/district labels."""
    rng = np.random.default_rng(seed)
    frame = pd.DataFrame({
        "id": np.arange(population),
        "household_id": np.arange(population) // 4,
        "district": [f"District-{i % 3 + 1}" for i in range(population)],
        "age": rng.integers(1, 90, size=population),
    })
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)
    return frame


def load_population(path):
    """Load a population CSV and check the small schema the demo needs."""
    try:
        people = pd.read_csv(path)
    except (OSError, pd.errors.ParserError) as error:
        raise ValueError(f"could not read population file {path}: {error}") from error
    required = {"id", "household_id", "district", "age"}
    missing = required - set(people.columns)
    if missing:
        raise ValueError(f"population CSV is missing columns: {sorted(missing)}")
    return people


def district_daily_summary(state_snapshots, population, capacity_by_district=None):
    """Join district sizes and calculate incidence and simple capacity pressure."""
    district_sizes = (population.groupby("district", as_index=False)
                      .agg(population=("id", "count")))
    if not state_snapshots:
        return pd.DataFrame(columns=["day", "district", "new_exposures", "active_cases"])
    state_rows = pd.concat(state_snapshots, ignore_index=True)
    district_cases = (state_rows.assign(is_infectious=lambda data: data.state == 2)
                      .groupby(["day", "district"], as_index=False)
                      .agg(new_exposures=("new_exposed", "sum"),
                           active_cases=("is_infectious", "sum")))
    if capacity_by_district is None:
        capacity_by_district = district_sizes.assign(hospital_capacity=35)
    summary = (district_cases
               .merge(district_sizes, on="district", how="left")
               .merge(capacity_by_district[["district", "hospital_capacity"]],
                      on="district", how="left")
               .assign(incidence_per_1000=lambda data:
                       1000 * data.new_exposures.astype(float) / data.population,
                       capacity_used=lambda data:
                       data.active_cases / data.hospital_capacity))
    return summary


def save_daily_results(daily, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    daily.to_csv(path, index=False)
