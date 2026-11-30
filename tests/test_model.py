"""Checks on the inventory, life-cycle model, grid pathway, Sobol code and parameter table."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from impeller_screening import grid, lifecycle as lc, sobol  # noqa: E402
from impeller_screening.inventory import ROUTES, mass_balance_error  # noqa: E402
from impeller_screening.parameters import load_parameters, nominal_values, sample  # noqa: E402

PARAMS = load_parameters()


@pytest.fixture
def nom():
    return nominal_values(PARAMS)


@pytest.fixture
def mc():
    return sample(PARAMS, 5000, np.random.default_rng(0))


# ------------------------------------------------------------------ parameters
def test_every_parameter_has_unit_and_source():
    for p in PARAMS.values():
        assert p.unit.strip() and p.source.strip() and p.note.strip(), p.name


def test_ranges_are_ordered():
    for p in PARAMS.values():
        if p.dist == "uniform":
            assert p.a < p.b, p.name
        if p.dist == "triangular":
            assert p.a <= p.b <= p.c, p.name


# ------------------------------------------------------------------- inventory
@pytest.mark.parametrize("route", ROUTES)
def test_mass_balance(route, mc):
    assert np.allclose(mass_balance_error(route, mc), 0.0)


def test_milled_ghg_by_hand(nom):
    p = nom
    m_bar = p["buy_to_fly"] * p["part_mass"]
    removed = m_bar - p["part_mass"]
    rc = p["recycled_content"]
    ef = grid.intensity(p["install_year"], p["ef_grid_2023"], 2050)
    expected = (m_bar * ((1 - rc) * p["ef_al_primary"] + rc * p["ef_al_recycled"])
                + (m_bar * p["sec_extrusion"] + removed * p["sec_machining"]) / 3.6 * ef)
    assert lc.manufacturing_ghg("milled", p, "cut-off", 2050)["total"] == pytest.approx(expected)


def test_methods_agree_without_recycling(nom):
    p = dict(nom, recycled_content=0.0, chip_recovery=0.0)
    for route in ROUTES:
        a = lc.manufacturing_ghg(route, p, "cut-off")["total"]
        b = lc.manufacturing_ghg(route, p, "avoided burden")["total"]
        assert a == pytest.approx(b)


# -------------------------------------------------------------------- use phase
def test_no_penalty_for_equal_roughness(nom):
    p = dict(nom, ra_polished=nom["ra_milled"])
    assert lc.efficiency_penalty("polished", p) == pytest.approx(0.0)


def test_smoother_surface_is_more_efficient(nom):
    p = dict(nom, ra_polished=nom["ra_milled"] / 2)
    assert lc.efficiency_penalty("polished", p) < 0
    assert lc.use_energy("polished", p) < lc.use_energy("milled", p)


def test_annuity_factor():
    assert lc.annuity_factor({"discount_rate": 0.0, "lifetime": 15.0}) == pytest.approx(15.0)
    d, n = 0.03, 15
    assert lc.annuity_factor({"discount_rate": d, "lifetime": float(n)}) == pytest.approx(
        sum((1 + d) ** -t for t in range(1, n + 1)))


@pytest.mark.parametrize("metric", ["ghg", "ced", "cost"])
def test_break_even_gives_a_tie(nom, metric):
    d = lc.break_even_penalty("as_built", nom, metric)
    e_ref = lc.reference_energy(nom)
    unit = lc.use_unit_values(nom)[metric]
    mfg = (lc.evaluate("as_built", nom)[f"{metric}_mfg"] - lc.evaluate("milled", nom)[f"{metric}_mfg"])
    assert mfg + e_ref * (lc.energy_factor(d, nom) - 1) * unit == pytest.approx(0.0, abs=1e-6)


# ------------------------------------------------------------------------- grid
def test_grid_constant_pathway():
    assert grid.average_intensity(2027, 17, 0.205, None) == pytest.approx(0.205)


@pytest.mark.parametrize("zero_year", [2040, 2050])
def test_grid_average_matches_numerical_integral(zero_year):
    t = np.linspace(2027, 2027 + 17.5, 200_001)
    numeric = np.trapezoid(grid.intensity(t, 0.205, zero_year), t) / 17.5
    assert grid.average_intensity(2027, 17.5, 0.205, zero_year) == pytest.approx(numeric, rel=1e-6)


def test_grid_is_zero_after_zero_year():
    assert grid.intensity(2045, 0.205, 2040) == 0.0


# ------------------------------------------------------------------------ Sobol
def test_sobol_on_ishigami():
    """Ishigami function (a=7, b=0.1) has known analytical indices."""
    def ishigami(u):
        x = -np.pi + 2 * np.pi * u
        return np.sin(x[:, 0]) + 7 * np.sin(x[:, 1]) ** 2 + 0.1 * x[:, 2] ** 4 * np.sin(x[:, 0])

    res = sobol.analyse(ishigami, 3, 2**15, np.random.default_rng(1), n_boot=50)
    assert res["S1"] == pytest.approx([0.3139, 0.4424, 0.0], abs=0.03)
    assert res["ST"] == pytest.approx([0.5576, 0.4424, 0.2437], abs=0.03)


def test_sampling_is_reproducible():
    a = sample(PARAMS, 100, np.random.default_rng(5))
    b = sample(PARAMS, 100, np.random.default_rng(5))
    assert all(np.array_equal(a[k], b[k]) for k in a)
