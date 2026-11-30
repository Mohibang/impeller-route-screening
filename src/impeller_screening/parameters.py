"""Load the parameter table and draw samples from it.

Every parameter lives in data/parameters.csv with its unit, distribution,
source and a note. Nothing in the model is hard-coded except the unit
conversion MJ -> kWh.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import stats

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "parameters.csv"


@dataclass(frozen=True)
class Parameter:
    name: str
    unit: str
    dist: str
    a: float
    b: float | None
    c: float | None
    group: str
    source: str
    note: str

    @property
    def is_uncertain(self) -> bool:
        return self.dist != "const"

    def nominal(self) -> float:
        """Central value: mode for triangular, mean otherwise."""
        if self.dist == "const":
            return self.a
        if self.dist == "uniform":
            return 0.5 * (self.a + self.b)
        if self.dist == "triangular":
            return self.b
        if self.dist == "normal":
            return self.a
        raise ValueError(f"unknown distribution {self.dist!r}")

    def ppf(self, u: np.ndarray) -> np.ndarray:
        """Map uniform [0, 1) draws to this parameter's distribution."""
        if self.dist == "const":
            return np.full_like(u, self.a, dtype=float)
        if self.dist == "uniform":
            return self.a + u * (self.b - self.a)
        if self.dist == "triangular":
            lo, mode, hi = self.a, self.b, self.c
            return stats.triang.ppf(u, (mode - lo) / (hi - lo), loc=lo, scale=hi - lo)
        if self.dist == "normal":
            return stats.norm.ppf(u, loc=self.a, scale=self.b)
        raise ValueError(f"unknown distribution {self.dist!r}")


def _num(x: str) -> float | None:
    return float(x) if x.strip() else None


def load_parameters(path: Path = DATA_FILE) -> dict[str, Parameter]:
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return {
        r["name"]: Parameter(
            name=r["name"],
            unit=r["unit"],
            dist=r["dist"],
            a=float(r["a"]),
            b=_num(r["b"]),
            c=_num(r["c"]),
            group=r["group"],
            source=r["source"],
            note=r["note"],
        )
        for r in rows
    }


def nominal_values(params: dict[str, Parameter]) -> dict[str, float]:
    return {k: p.nominal() for k, p in params.items()}


def sample(params: dict[str, Parameter], n: int, rng: np.random.Generator,
           fixed: dict[str, float] | None = None) -> dict[str, np.ndarray]:
    """Independent Monte Carlo draws for every parameter.

    `fixed` overrides chosen parameters with a constant (used for scenarios).
    """
    fixed = fixed or {}
    out = {}
    for name, p in params.items():
        if name in fixed:
            out[name] = np.full(n, float(fixed[name]))
        else:
            out[name] = p.ppf(rng.random(n))
    return out
