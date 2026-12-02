"""Run a small reproducible end-to-end Assignment 30 demonstration."""

import argparse
from pathlib import Path

import pandas as pd

from episim import PolicyIntervention, SEIRSimulator
from episim.analysis import (district_daily_summary, make_synthetic_population,
                             save_daily_results)
from episim.plots import save_policy_plot
from episim.storage import append_hdf5_snapshots, write_memmap


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--population", type=int, default=500)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    data_dir, output_dir = root / "data", root / "outputs"
    people = make_synthetic_population(data_dir / "synthetic_population.csv",
                                       args.population, args.seed)
    scenarios = [PolicyIntervention("baseline"),
                 PolicyIntervention("reduced_mobility", mobility_multiplier=0.45,
                                    transmission_multiplier=0.7)]
    results, snapshots = [], []
    for scenario_index, policy in enumerate(scenarios):
        simulator = SEIRSimulator(population=args.population, days=args.days,
                                  seed=args.seed, hospital_capacity=max(10, args.population // 14))
        daily, state_days = simulator.run(policy, capture_states=(scenario_index == 0))
        daily["mobility_multiplier"] = policy.mobility_multiplier
        results.append(daily)
        snapshots = state_days if scenario_index == 0 else snapshots

    all_daily = pd.concat(results, ignore_index=True)
    save_daily_results(all_daily, output_dir / "daily_results.csv")
    all_daily.to_csv(output_dir / "daily_results.csv", index=False)
    district_summary = district_daily_summary(snapshots, people)
    district_summary.to_csv(output_dir / "district_daily_summary.csv", index=False)
    append_hdf5_snapshots(snapshots, output_dir / "state_snapshots.h5")
    if snapshots:
        write_memmap(snapshots[-1], output_dir / "final_state.dat")
    save_policy_plot(all_daily, output_dir / "policy_comparison.png")
    print(f"Created synthetic population with {len(people):,} people.")
    print(all_daily.groupby("policy").agg(peak_infectious=("I", "max"),
                                           total_exposures=("new_exposures", "sum")))
    print(f"Files saved in: {output_dir}")


if __name__ == "__main__":
    main()
