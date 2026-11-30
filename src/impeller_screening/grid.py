"""Grid carbon intensity over time.

The pathway is linear from the 2023 value down to zero in `zero_year`
(None = the 2023 value stays constant). The heat pump runs from install_year
for `lifetime` years, so its electricity sees the average of the pathway over
that window. The factory uses the value in install_year.
"""

from __future__ import annotations

import numpy as np

BASE_YEAR = 2023.0


def intensity(year, ef0, zero_year=None):
    """kg CO2e/kWh in a given year."""
    year = np.asarray(year, dtype=float)
    if zero_year is None:
        return ef0 + 0.0 * year
    frac = 1.0 - (year - BASE_YEAR) / (zero_year - BASE_YEAR)
    return ef0 * np.clip(frac, 0.0, None)


def average_intensity(start, years, ef0, zero_year=None):
    """Exact time-average of the pathway over [start, start + years]."""
    start = np.asarray(start, dtype=float)
    years = np.asarray(years, dtype=float)
    if zero_year is None:
        return ef0 + 0.0 * start * years
    end = start + years
    z = float(zero_year)
    a = np.minimum(start, z)
    b = np.minimum(end, z)
    span = z - BASE_YEAR
    # integral of ef0 * (1 - (t - t0)/span) dt from a to b (zero after z)
    integral = ef0 * ((b - a) - ((b - BASE_YEAR) ** 2 - (a - BASE_YEAR) ** 2) / (2.0 * span))
    return integral / years


PATHWAYS = {
    "constant": None,
    "zero by 2050": 2050,
    "zero by 2040": 2040,
}
