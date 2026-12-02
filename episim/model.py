"""Readable agent-based SEIR model with spatially local contacts."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .numerics import grid_hashes, stochastic_infection


class ReproductionNumberError(ValueError):
    """Raised when transmission settings imply an invalid reproduction number."""


@dataclass
class Citizen:
    citizen_id: int
    household_id: int
    district: str


@dataclass
class Household:
    household_id: int
    district: str
    members: list[int]


@dataclass
class TransitHub:
    hub_id: int
    x: float
    y: float
    district: str


@dataclass
class PolicyIntervention:
    name: str
    mobility_multiplier: float = 1.0
    transmission_multiplier: float = 1.0


class SEIRSimulator:
    """Small spatial SEIR simulator with states S, E, I, and R."""

    STATES = {"S": 0, "E": 1, "I": 2, "R": 3}

    def __init__(self, population=500, days=30, seed=42, district_count=3,
                 transmission_probability=0.16, incubation_days=3,
                 infectious_days=6, hospital_capacity=35):
        if transmission_probability < 0 or transmission_probability > 1:
            raise ReproductionNumberError("transmission_probability must be between 0 and 1")
        if incubation_days < 1 or infectious_days < 1:
            raise ValueError("incubation_days and infectious_days must be at least 1")
        self.population = int(population)
        self.days = int(days)
        self.seed = seed
        self.rng = np.random.default_rng(seed)
        self.transmission_probability = transmission_probability
        self.incubation_days = incubation_days
        self.infectious_days = infectious_days
        self.hospital_capacity = hospital_capacity
        self.citizens = [Citizen(i, i // 4, f"District-{i % district_count + 1}")
                         for i in range(population)]
        self.households = [Household(h, f"District-{(h * 4) % district_count + 1}",
                                     list(range(h * 4, min(h * 4 + 4, population))))
                           for h in range((population + 3) // 4)]
        self.transit_hubs = [TransitHub(i, float(i * 20), float(i * 12), f"District-{i+1}")
                             for i in range(district_count)]
        self.positions = self.rng.uniform(0, 100, size=(population, 2))
        self.states = np.zeros(population, dtype=np.uint8)
        self.days_in_state = np.zeros(population, dtype=np.int16)
        self.states[:min(3, population)] = self.STATES["I"]
        self.districts = np.array([citizen.district for citizen in self.citizens])
        self.last_new_exposures = np.zeros(population, dtype=bool)

    @property
    def basic_reproduction_number(self):
        """Simple expected-contact approximation used for a validation check."""
        return self.transmission_probability * self.infectious_days * 2.0

    def check_reproduction_number(self, policy):
        estimate = self.basic_reproduction_number * policy.transmission_multiplier
        if not 0 <= estimate <= 10:
            raise ReproductionNumberError(f"implausible teaching-model R estimate: {estimate:.2f}")
        return estimate

    def _advance_one_day(self, policy, day):
        # A policy changes how far people move before contacts are sampled.
        self.positions += self.rng.normal(0, 1.3 * policy.mobility_multiplier,
                                          size=self.positions.shape)
        self.positions = np.clip(self.positions, 0, 100)
        infectious = self.states == self.STATES["I"]
        susceptible = self.states == self.STATES["S"]

        # Grid hashing limits contact candidates to people sharing a local cell.
        cell_width = 8.0
        grid_keys = grid_hashes(self.positions, cell_width)
        order = np.argsort(grid_keys)
        sorted_keys = grid_keys[order]
        contact_probability = min(1.0, self.transmission_probability *
                                  policy.transmission_multiplier)
        newly_exposed = np.zeros(self.population, dtype=bool)
        starts = np.r_[0, np.flatnonzero(np.diff(sorted_keys)) + 1]
        ends = np.r_[starts[1:], len(order)]
        for start, end in zip(starts, ends):
            group = order[start:end]
            infectious_people = group[infectious[group]]
            susceptible_people = group[susceptible[group]]
            if not len(infectious_people) or not len(susceptible_people):
                continue
            # Each susceptible samples one infectious neighbor from the cell.
            sources = self.rng.choice(infectious_people, size=len(susceptible_people))
            distances = np.linalg.norm(self.positions[susceptible_people] - self.positions[sources], axis=1)
            local_probability = contact_probability * np.exp(-distances / 8.0)
            draws = self.rng.random(len(susceptible_people))
            newly_exposed[susceptible_people] = stochastic_infection(
                local_probability, draws, np.ones(len(draws)))

        self.days_in_state += 1
        self.last_new_exposures = newly_exposed
        self.states[newly_exposed] = self.STATES["E"]
        self.days_in_state[newly_exposed] = 0
        became_infectious = ((self.states == self.STATES["E"]) &
                             (self.days_in_state >= self.incubation_days))
        recovered = ((self.states == self.STATES["I"]) &
                     (self.days_in_state >= self.infectious_days))
        self.states[became_infectious] = self.STATES["I"]
        self.days_in_state[became_infectious] = 0
        self.states[recovered] = self.STATES["R"]
        self.days_in_state[recovered] = 0

        return {"day": day, "policy": policy.name,
                "S": int(np.sum(self.states == self.STATES["S"])),
                "E": int(np.sum(self.states == self.STATES["E"])),
                "I": int(np.sum(self.states == self.STATES["I"])),
                "R": int(np.sum(self.states == self.STATES["R"])),
                "new_exposures": int(newly_exposed.sum()),
                "hospital_capacity": self.hospital_capacity,
                "R_estimate": self.check_reproduction_number(policy)}

    def run(self, policy=None, capture_states=False):
        """Run the scenario; reset state by creating a new simulator per policy."""
        policy = policy or PolicyIntervention("baseline")
        daily_rows = []
        snapshots = []
        for day in range(self.days):
            daily_rows.append(self._advance_one_day(policy, day))
            if capture_states:
                snapshots.append(self.state_snapshot(day))
        return pd.DataFrame(daily_rows), snapshots

    def state_snapshot(self, day):
        return pd.DataFrame({"day": day, "id": np.arange(self.population),
                             "x": self.positions[:, 0], "y": self.positions[:, 1],
                             "state": self.states, "days": self.days_in_state,
                             "new_exposed": self.last_new_exposures.astype(np.uint8),
                             "district": self.districts})
