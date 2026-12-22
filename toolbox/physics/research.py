"""
toolbox/physics/research.py

Small, honest demonstrations of PhD research areas from the study roadmap (stage 6). They compute real things -
textbook formulas at the frontier and small simulations - but they are windows into the fields, not research
tools. Each group name below is a roadmap group:

High-energy theory:              gauge_coupling_unification
High-energy experiment:          neutrino_oscillation, collider_events, dark_matter_recoil
Gravity and cosmology:           hawking_evaporation, slow_roll_inflation
Astrophysics:                    exoplanet_transit
Condensed matter:                ising_monte_carlo, hubbard_dimer, kitaev_chain
Atomic, molecular and optical:   atomic_clock_stability
Quantum science:                 surface_code_logical_error, bb84_key_rate
Statistical and nonlinear physics: kuramoto_sync, vicsek_flocking, kolmogorov_scales, kdv_soliton
Plasma and fusion:               tokamak_parameters
Soft and living matter:          worm_like_chain
Earth and environment:           climate_energy_balance, earthquake_energy
Applied and interdisciplinary:   shockley_queisser

ising_monte_carlo runs the Metropolis algorithm on a 2-D lattice; when the work is big (size² × sweeps ×
temperatures ≥ 20 million spin flips) the temperatures run in separate processes (toolbox.parallel.
map_processes), otherwise in one. Random results are repeatable with a seed.
"""

import math

from .. import parallel
from ..errors import ToolboxError
from ._base import integer, number, number_list, physics_operation, positive, tidy
from .constants import ASTRONOMY, value

PROCESS_MIN_FLIPS = 20_000_000


def _ev():
    """
    One electronvolt in joules.

    Inputs:
        None.

    Returns:
        float: 1.602176634e-19.
    """
    return value("e")


# ---------------------------------------------------------------------------- high-energy theory and experiment

# one-loop beta coefficients (GUT-normalised hypercharge) and 1/α at M_Z
SM_B = (41 / 10, -19 / 6, -7)
MSSM_B = (33 / 5, 1, -3)
INVERSE_ALPHA_MZ = (59.0, 29.6, 8.47)


@physics_operation("phd", "High-energy theory", 'gauge_coupling_unification(1e16)')
def gauge_coupling_unification(energy, supersymmetry=False):
    """
    Grand unification at one loop: the three Standard Model couplings run as 1/αᵢ(Q) = 1/αᵢ(M_Z) - (bᵢ/2π) ln(Q/M_Z).
    In the Standard Model they nearly - but not quite - meet near 10¹⁴⁻¹⁶ GeV; with supersymmetry (MSSM
    coefficients from 1 TeV, here from M_Z for simplicity) they meet at about 2 × 10¹⁶ GeV.

    Inputs:
        energy (float):       Q, GeV.
        supersymmetry (bool): Use the MSSM coefficients.

    Returns:
        dict: {"1/alpha_1", "1/alpha_2", "1/alpha_3", "spread", "closest meeting (GeV)", "smallest spread"}.
    """
    import numpy as np
    q = positive(energy, "energy")
    b = MSSM_B if supersymmetry else SM_B
    mz = 91.1876
    run = lambda e: [a - bi / (2 * math.pi) * math.log(e / mz) for a, bi in zip(INVERSE_ALPHA_MZ, b)]   # noqa: E731
    now = run(q)
    grid = np.logspace(3, 19, 1601)
    spreads = [max(run(e)) - min(run(e)) for e in grid]
    best = int(np.argmin(spreads))
    return tidy({"1/alpha_1": now[0], "1/alpha_2": now[1], "1/alpha_3": now[2], "spread": max(now) - min(now),
                 "closest meeting (GeV)": float(grid[best]), "smallest spread": float(spreads[best]),
                 "model": "MSSM" if supersymmetry else "Standard Model"})


@physics_operation("phd", "High-energy experiment", 'neutrino_oscillation(295, 0.6)')
def neutrino_oscillation(distance_km, energy_gev, delta_m2=2.51e-3, mixing_angle=45.0):
    """
    Two-flavour neutrino oscillation: P(ν_a → ν_b) = sin²(2θ) sin²(1.267 Δm²[eV²] L[km] / E[GeV]). Defaults are the
    atmospheric parameters (Δm²₃₂ ≈ 2.5 × 10⁻³ eV², θ₂₃ ≈ 45°, NuFIT); T2K (295 km, 0.6 GeV) sits near the first
    oscillation maximum.

    Inputs:
        distance_km (float): Baseline L, km.
        energy_gev (float):  Neutrino energy E, GeV.
        delta_m2 (float):    Δm², eV².
        mixing_angle (float): θ, degrees.

    Returns:
        dict: {"oscillation probability", "survival probability", "oscillation length (km)",
        "energy of first maximum (GeV)"}.
    """
    l_, e = positive(distance_km, "distance_km"), positive(energy_gev, "energy_gev")
    dm2 = positive(delta_m2, "delta_m2")
    s2 = math.sin(2 * math.radians(number(mixing_angle, "mixing_angle"))) ** 2
    p = s2 * math.sin(1.267 * dm2 * l_ / e) ** 2
    return tidy({"oscillation probability": p, "survival probability": 1 - p,
                 "oscillation length (km)": math.pi * e / (1.267 * dm2),
                 "energy of first maximum (GeV)": 1.267 * dm2 * l_ / (math.pi / 2)})


@physics_operation("phd", "High-energy experiment", 'collider_events(55, 140)')
def collider_events(cross_section_pb, luminosity_fb, efficiency=1.0, background=0.0):
    """
    Expected events at a collider N = σ × ∫L dt × efficiency (1 fb⁻¹ = 1000 pb⁻¹) and a simple significance
    s / √b. The LHC made about 55 pb × 140 fb⁻¹ ≈ 7.7 million Higgs bosons in Run 2.

    Inputs:
        cross_section_pb (float): σ, pb.
        luminosity_fb (float):    Integrated luminosity, fb⁻¹.
        efficiency (float):       Selection efficiency × acceptance, 0-1.
        background (float):       Expected background events after selection.

    Returns:
        dict: {"events produced", "events selected", "significance (s/√b)"}.
    """
    sigma, lumi = positive(cross_section_pb, "cross_section_pb"), positive(luminosity_fb, "luminosity_fb")
    eff = number(efficiency, "efficiency")
    if not 0 < eff <= 1:
        raise ToolboxError("'efficiency' must be above 0 and at most 1.")
    produced = sigma * lumi * 1000
    selected = produced * eff
    b = positive(background, "background", allow_zero=True)
    return tidy({"events produced": produced, "events selected": selected,
                 "significance (s/√b)": selected / math.sqrt(b) if b > 0 else None})


@physics_operation("phd", "High-energy experiment", 'dark_matter_recoil(100, 131)')
def dark_matter_recoil(wimp_mass_gev, target_mass_number, speed_km_s=544.0):
    """
    The largest nuclear recoil a dark-matter particle can give in a direct-detection experiment (elastic
    scattering): E_max = 2 μ² v² / m_N with μ the reduced mass. Xenon (A = 131) and a 100 GeV particle at a
    typical 220 km/s give at most about 27 keV (160 keV at the escape speed) - why detectors need keV thresholds.

    Inputs:
        wimp_mass_gev (float):    Dark-matter mass, GeV/c².
        target_mass_number (int): A of the target nucleus.
        speed_km_s (float):       Speed, km/s (default 544, the escape speed; typical 220).

    Returns:
        dict: {"reduced mass (GeV)", "maximum recoil energy (keV)"}.
    """
    m_chi = positive(wimp_mass_gev, "wimp_mass_gev")
    a = integer(target_mass_number, "target_mass_number", minimum=1, maximum=300)
    v = positive(speed_km_s, "speed_km_s") * 1000 / value("c")
    m_n = a * 0.93149410372
    mu = m_chi * m_n / (m_chi + m_n)
    return tidy({"reduced mass (GeV)": mu, "maximum recoil energy (keV)": 2 * mu * mu * v * v / m_n * 1e6})


# ---------------------------------------------------------------------------- gravity and cosmology

@physics_operation("phd", "Gravity and cosmology", 'hawking_evaporation(1e11)')
def hawking_evaporation(mass_kg):
    """
    Black-hole evaporation by Hawking radiation (photons only, Schwarzschild): temperature ħc³/(8πGMk),
    power ħc⁶/(15360πG²M²) and lifetime t = 5120πG²M³/(ħc⁴). A primordial black hole of about 1.7 × 10¹¹ kg
    would be finishing now, after 13.8 billion years (photons only - more particle species shorten this); a
    solar-mass one lasts about 10⁶⁷ years.

    Inputs:
        mass_kg (float): M, kg.

    Returns:
        dict: {"temperature (K)", "power (W)", "lifetime (s)", "lifetime (years)"}.
    """
    m = positive(mass_kg, "mass_kg")
    G, c, hbar, k = value("G"), value("c"), value("hbar"), value("k_B")
    life = 5120 * math.pi * G * G * m ** 3 / (hbar * c ** 4)
    return tidy({"temperature (K)": hbar * c ** 3 / (8 * math.pi * G * m * k),
                 "power (W)": hbar * c ** 6 / (15360 * math.pi * G * G * m * m), "lifetime (s)": life,
                 "lifetime (years)": life / ASTRONOMY["year"][0]})


@physics_operation("phd", "Gravity and cosmology", 'slow_roll_inflation(60)')
def slow_roll_inflation(efolds=60):
    """
    Predictions of slow-roll inflation N e-folds before the end, compared with Planck 2018 (n_s = 0.9649 ± 0.0042,
    r < 0.06): quadratic m²φ² gives n_s = 1 - 2/N, r = 8/N (now ruled out by r); Starobinsky R² inflation gives
    n_s = 1 - 2/N, r = 12/N² (fits well).

    Inputs:
        efolds (float): N, 40-80.

    Returns:
        dict: {"quadratic": {"n_s", "r", "allowed"}, "Starobinsky": {...}, "Planck 2018"}.
    """
    n = number(efolds, "efolds")
    if not 40 <= n <= 80:
        raise ToolboxError("'efolds' must be between 40 and 80.")
    ok = lambda ns, r: abs(ns - 0.9649) <= 2 * 0.0042 and r < 0.06   # noqa: E731
    quad = {"n_s": 1 - 2 / n, "r": 8 / n}
    star = {"n_s": 1 - 2 / n, "r": 12 / n ** 2}
    quad["allowed"], star["allowed"] = ok(quad["n_s"], quad["r"]), ok(star["n_s"], star["r"])
    return tidy({"quadratic": quad, "Starobinsky": star, "Planck 2018": {"n_s": 0.9649, "n_s error": 0.0042, "r below": 0.06}})


# ---------------------------------------------------------------------------- astrophysics

@physics_operation("phd", "Astrophysics", 'exoplanet_transit(1, 1, 365.25, planet_mass_earth=1)')
def exoplanet_transit(planet_radius_earth, star_radius_solar, period_days, star_mass_solar=1.0, planet_mass_earth=None):
    """
    Finding exoplanets: the transit depth (R_p/R_*)², the transit duration (central, circular orbit), the orbit's
    size from Kepler's third law, and the star's radial-velocity wobble K. An Earth around the Sun dims it by 84
    ppm for 13 hours and moves it 9 cm/s.

    Inputs:
        planet_radius_earth (float):  R_p in Earth radii.
        star_radius_solar (float):    R_* in solar radii.
        period_days (float):          P, days.
        star_mass_solar (float):      M_* in solar masses.
        planet_mass_earth (float | None): M_p in Earth masses (for the wobble).

    Returns:
        dict: {"transit depth (ppm)", "transit duration (hours)", "semi-major axis (au)",
        "radial-velocity amplitude (m/s)", "transit probability"}.
    """
    rp = positive(planet_radius_earth, "planet_radius_earth") * ASTRONOMY["R_earth"][0]
    rs = positive(star_radius_solar, "star_radius_solar") * ASTRONOMY["R_sun"][0]
    p = positive(period_days, "period_days") * 86400
    ms = positive(star_mass_solar, "star_mass_solar") * ASTRONOMY["M_sun"][0]
    G = value("G")
    a = (G * ms * p * p / (4 * math.pi ** 2)) ** (1 / 3)
    result = {"transit depth (ppm)": (rp / rs) ** 2 * 1e6, "transit duration (hours)": p / math.pi * math.asin(min(1.0, (rs + rp) / a)) / 3600,
              "semi-major axis (au)": a / ASTRONOMY["AU"][0], "transit probability": rs / a}
    if planet_mass_earth is not None:
        mp = positive(planet_mass_earth, "planet_mass_earth") * ASTRONOMY["M_earth"][0]
        result["radial-velocity amplitude (m/s)"] = (2 * math.pi * G / p) ** (1 / 3) * mp / (ms + mp) ** (2 / 3)
    return tidy(result)


# ---------------------------------------------------------------------------- condensed matter

def _ising_run(job):
    """
    One Metropolis run of the 2-D Ising model (checkerboard updates, periodic edges, J = k = 1). Top-level so a
    process pool can pickle it.

    Inputs:
        job (tuple): (size, temperature, sweeps, seed).

    Returns:
        dict: {"temperature", "magnetisation", "energy per spin", "specific heat", "susceptibility"}.
    """
    import numpy as np
    size, t, sweeps, seed = job
    rng = np.random.default_rng(seed)
    spins = np.ones((size, size), dtype=np.int8)
    ii, jj = np.indices((size, size))
    masks = [(ii + jj) % 2 == 0, (ii + jj) % 2 == 1]
    burn = sweeps // 2
    mags, energies = [], []
    for sweep in range(sweeps):
        for mask in masks:
            neighbours = (np.roll(spins, 1, 0) + np.roll(spins, -1, 0) + np.roll(spins, 1, 1) + np.roll(spins, -1, 1))
            delta = 2 * spins * neighbours
            flip = mask & (rng.random((size, size)) < np.exp(-delta / t))
            spins = np.where(flip, -spins, spins).astype(np.int8)
        if sweep >= burn:
            neighbours = np.roll(spins, 1, 0) + np.roll(spins, 1, 1)
            mags.append(abs(spins.mean()))
            energies.append(-float((spins * neighbours).sum()) / size ** 2)
    m, e = np.array(mags), np.array(energies)
    n = size * size
    return {"temperature": t, "magnetisation": float(m.mean()), "energy per spin": float(e.mean()),
            "specific heat": float(e.var() * n / t ** 2), "susceptibility": float(m.var() * n / t)}


@physics_operation("phd", "Condensed matter", 'ising_monte_carlo(32, [1.5, 2.0, 2.27, 2.5, 3.0], sweeps=400, seed=1)')
def ising_monte_carlo(size=32, temperatures=(1.5, 2.0, 2.27, 2.5, 3.0), sweeps=400, seed=None):
    """
    Metropolis Monte Carlo of the 2-D Ising ferromagnet (J = k = 1): magnetisation, energy, specific heat and
    susceptibility at each temperature, compared with Onsager's exact T_c = 2.269. The magnetisation drops and
    the fluctuations peak near T_c; a finite lattice smooths the transition. Big runs use several processes.

    Inputs:
        size (int):                 Lattice side L (8-256).
        temperatures (list[float]): 1-40 temperatures (0.5-10).
        sweeps (int):               Monte Carlo sweeps per temperature (50-20 000; the first half equilibrates).
        seed (int | None):          Random seed (repeatable).

    Returns:
        dict: {"results": [{"temperature", "magnetisation", "energy per spin", "specific heat", "susceptibility"}],
        "exact critical temperature", "peak specific heat at", "processes"}.
    """
    n = integer(size, "size", minimum=8, maximum=256)
    temps = number_list(list(temperatures), "temperatures", maximum=40)
    if any(not 0.5 <= t <= 10 for t in temps):
        raise ToolboxError("Temperatures must be between 0.5 and 10 (units of J/k).")
    steps = integer(sweeps, "sweeps", minimum=50, maximum=20_000)
    base = 0 if seed is None else integer(seed, "seed", minimum=0)
    jobs = [(n, float(t), steps, (base * 1000 + i) if seed is not None else None) for i, t in enumerate(temps)]
    big = n * n * steps * len(temps) >= PROCESS_MIN_FLIPS and len(temps) > 1
    processes = 1
    if big:
        outcome = parallel.map_processes(_ising_run, jobs)
        if all(status == "ok" for status, _ in outcome):
            rows = [value_ for _, value_ in outcome]
            processes = min(len(jobs), parallel.worker_count(len(jobs)))
        else:
            rows = [_ising_run(job) for job in jobs]
    else:
        rows = [_ising_run(job) for job in jobs]
    peak = max(rows, key=lambda r: r["specific heat"])["temperature"]
    return tidy({"results": rows, "exact critical temperature": 2 / math.log(1 + math.sqrt(2)),
                 "peak specific heat at": peak, "processes": processes}, 6)


@physics_operation("phd", "Condensed matter", 'hubbard_dimer(1.0, 8.0)')
def hubbard_dimer(hopping, interaction):
    """
    The Hubbard model on two sites with two electrons, solved exactly - the smallest strongly correlated system:
    the ground-state energy E₀ = (U - √(U² + 16t²))/2, the double occupancy, and for large U the effective
    antiferromagnetic exchange J = 4t²/U (the origin of Mott-insulator magnetism).

    Inputs:
        hopping (float):     t.
        interaction (float): U ≥ 0 (on-site repulsion).

    Returns:
        dict: {"ground-state energy", "singlet-triplet gap", "double occupancy", "exchange 4t²/U", "spectrum"}.
    """
    import numpy as np
    t, u = positive(hopping, "hopping"), positive(interaction, "interaction", allow_zero=True)
    # singlet sector basis: |↑↓,0⟩, |0,↑↓⟩, (|↑,↓⟩ - |↓,↑⟩)/√2
    h = np.array([[u, 0, -math.sqrt(2) * t], [0, u, -math.sqrt(2) * t], [-math.sqrt(2) * t, -math.sqrt(2) * t, 0]])
    vals, vecs = np.linalg.eigh(h)
    ground = vecs[:, 0]
    spectrum = sorted(list(vals) + [0.0, 0.0, 0.0])
    return tidy({"ground-state energy": float(vals[0]), "singlet-triplet gap": float(-vals[0]),
                 "double occupancy": float((ground[0] ** 2 + ground[1] ** 2) / 2),
                 "exchange 4t²/U": 4 * t * t / u if u else "∞", "spectrum": [float(x) for x in spectrum]})


@physics_operation("phd", "Condensed matter", 'kitaev_chain(0.5, 1.0, 1.0)')
def kitaev_chain(chemical_potential, hopping, pairing, sites=40):
    """
    Kitaev's chain, the toy model of a topological superconductor: the bulk is topological when |μ| < 2|t|
    (with pairing Δ ≠ 0), and a finite chain then has two Majorana zero modes at its ends. The Bogoliubov-de Gennes
    matrix of a finite chain is diagonalised to show them.

    Inputs:
        chemical_potential (float): μ.
        hopping (float):            t.
        pairing (float):            Δ.
        sites (int):                Chain length (4-200).

    Returns:
        dict: {"phase", "bulk gap", "smallest energies (finite chain)", "Majorana zero modes"}.
    """
    import numpy as np
    mu, t, d = number(chemical_potential, "chemical_potential"), number(hopping, "hopping"), number(pairing, "pairing")
    n = integer(sites, "sites", minimum=4, maximum=200)
    h = np.zeros((2 * n, 2 * n))
    for i in range(n):
        h[i, i], h[n + i, n + i] = -mu, mu
        if i < n - 1:
            h[i, i + 1] = h[i + 1, i] = -t
            h[n + i, n + i + 1] = h[n + i + 1, n + i] = t
            h[i, n + i + 1], h[i + 1, n + i] = d, -d
            h[n + i + 1, i], h[n + i, i + 1] = d, -d
    energies = np.sort(np.abs(np.linalg.eigvalsh(h)))
    topological = abs(mu) < 2 * abs(t) and d != 0
    ks = np.linspace(-math.pi, math.pi, 801)
    gap = float(np.min(np.sqrt((2 * t * np.cos(ks) + mu) ** 2 + (2 * d * np.sin(ks)) ** 2)))
    zero = int(np.sum(energies < 1e-6 * max(abs(t), abs(d), 1e-12)))
    return tidy({"phase": "topological" if topological else "trivial", "bulk gap": 2 * gap,
                 "smallest energies (finite chain)": energies[:4].tolist(), "Majorana zero modes": zero})


# ---------------------------------------------------------------------------- AMO and quantum science

@physics_operation("phd", "Atomic, molecular and optical", 'atomic_clock_stability(429228004229873, 1, 10000, 1)')
def atomic_clock_stability(frequency_hz, linewidth_hz, atoms, cycle_time, averaging_time=1.0):
    """
    The quantum-projection-noise limit of an atomic clock: fractional instability σ(τ) ≈ (Δν/ν) / √(N τ / T_c).
    An optical lattice clock (strontium, 429 THz, 1 Hz line, 10⁴ atoms) reaches about 10⁻¹⁷ in 1 s - it would
    lose a second in billions of years.

    Inputs:
        frequency_hz (float):   ν, Hz.
        linewidth_hz (float):   Δν, Hz.
        atoms (int):            N per cycle.
        cycle_time (float):     T_c, s.
        averaging_time (float): τ, s.

    Returns:
        dict: {"fractional instability", "quality factor", "seconds lost per age of the universe"}.
    """
    nu, dnu = positive(frequency_hz, "frequency_hz"), positive(linewidth_hz, "linewidth_hz")
    n = integer(atoms, "atoms", minimum=1, maximum=10 ** 9)
    tc, tau = positive(cycle_time, "cycle_time"), positive(averaging_time, "averaging_time")
    sigma = dnu / nu / math.sqrt(n * tau / tc)
    return tidy({"fractional instability": sigma, "quality factor": nu / dnu,
                 "seconds lost per age of the universe": sigma * 13.8e9 * ASTRONOMY["year"][0]})


@physics_operation("phd", "Quantum science", 'surface_code_logical_error(0.001, 7)')
def surface_code_logical_error(physical_error, distance, threshold=0.01):
    """
    Fault-tolerant quantum computing: below threshold, a distance-d surface code suppresses errors as
    p_L ≈ 0.1 (p / p_th)^((d+1)/2) (p_th ≈ 1%), using about 2d² physical qubits per logical qubit.

    Inputs:
        physical_error (float): p per operation.
        distance (int):         d, odd (3-51).
        threshold (float):      p_th (default 0.01).

    Returns:
        dict: {"logical error rate", "physical qubits per logical qubit", "below threshold", "distance for 1e-12"}.
    """
    p, pth = positive(physical_error, "physical_error"), positive(threshold, "threshold")
    d = integer(distance, "distance", minimum=3, maximum=51)
    if d % 2 == 0:
        raise ToolboxError("'distance' must be odd.")
    ratio = p / pth
    logical = 0.1 * ratio ** ((d + 1) / 2)
    need = None
    if ratio < 1:
        need = 3
        while 0.1 * ratio ** ((need + 1) / 2) > 1e-12 and need < 501:
            need += 2
    return tidy({"logical error rate": min(logical, 1.0), "physical qubits per logical qubit": 2 * d * d - 1,
                 "below threshold": ratio < 1, "distance for 1e-12": need})


@physics_operation("phd", "Quantum science", 'bb84_key_rate(0.03)')
def bb84_key_rate(error_rate):
    """
    Quantum key distribution (BB84, ideal single photons): the secret key per sifted bit is 1 - 2h(Q), with h the
    binary entropy and Q the quantum bit error rate; no key can be made above Q ≈ 11% - an eavesdropper shows
    up as errors.

    Inputs:
        error_rate (float): Q, 0-0.5.

    Returns:
        dict: {"secret key fraction", "binary entropy", "secure"}.
    """
    q = number(error_rate, "error_rate")
    if not 0 <= q <= 0.5:
        raise ToolboxError("'error_rate' must be between 0 and 0.5.")
    h = 0.0 if q in (0, 1) else -q * math.log2(q) - (1 - q) * math.log2(1 - q)
    rate = 1 - 2 * h
    return tidy({"secret key fraction": max(rate, 0.0), "binary entropy": h, "secure": rate > 0,
                 "threshold error rate": 0.110028})


# ---------------------------------------------------------------------------- statistical and nonlinear physics

@physics_operation("phd", "Statistical and nonlinear physics", 'kuramoto_sync(2.0, oscillators=200, seed=1)')
def kuramoto_sync(coupling, oscillators=200, frequency_spread=1.0, duration=50.0, seed=None):
    """
    Synchronisation in the Kuramoto model dθᵢ/dt = ωᵢ + (K/N) Σ sin(θⱼ - θᵢ) (fireflies, power grids, neurons):
    with Lorentzian frequencies of width γ, the oscillators lock together when K > K_c = 2γ, and the order
    parameter r = |⟨e^(iθ)⟩| approaches √(1 - K_c/K).

    Inputs:
        coupling (float):          K.
        oscillators (int):         N (10-2000).
        frequency_spread (float):  γ, the half-width of the frequency distribution.
        duration (float):          Simulated time (5-500).
        seed (int | None):         Random seed.

    Returns:
        dict: {"order parameter", "critical coupling", "theory (large N)", "synchronised"}.
    """
    import numpy as np
    k = positive(coupling, "coupling", allow_zero=True)
    n = integer(oscillators, "oscillators", minimum=10, maximum=2000)
    gamma = positive(frequency_spread, "frequency_spread")
    t_end = number(duration, "duration")
    if not 5 <= t_end <= 500:
        raise ToolboxError("'duration' must be between 5 and 500.")
    rng = np.random.default_rng(seed)
    quantiles = (np.arange(n) + 0.5) / n
    omega = gamma * np.tan(np.pi * (quantiles - 0.5))          # evenly spread Lorentzian frequencies
    theta = rng.uniform(0, 2 * np.pi, n)
    dt = 0.01
    steps = int(t_end / dt)
    rs = []
    for step in range(steps):
        z = np.exp(1j * theta).mean()
        theta = theta + dt * (omega + k * np.abs(z) * np.sin(np.angle(z) - theta))
        if step > steps // 2:
            rs.append(abs(z))
    kc = 2 * gamma
    return tidy({"order parameter": float(np.mean(rs)), "critical coupling": kc,
                 "theory (large N)": math.sqrt(1 - kc / k) if k > kc else 0.0, "synchronised": k > kc}, 6)


@physics_operation("phd", "Statistical and nonlinear physics", 'vicsek_flocking(0.5, birds=300, seed=1)')
def vicsek_flocking(noise, birds=300, density=4.0, speed=0.03, steps=300, seed=None):
    """
    Active matter: the Vicsek model of flocking. Self-propelled particles align with neighbours within radius 1,
    plus random angular noise η; low noise gives a moving flock (order parameter near 1), high noise disorder.

    Inputs:
        noise (float):   η, 0 to 2π.
        birds (int):     N (20-2000).
        density (float): Particles per unit area.
        speed (float):   Step length per time step.
        steps (int):     Time steps (10-2000).
        seed (int | None): Random seed.

    Returns:
        dict: {"order parameter", "box size", "phase"}.
    """
    import numpy as np
    eta = number(noise, "noise")
    if not 0 <= eta <= 2 * math.pi:
        raise ToolboxError("'noise' must be between 0 and 2π.")
    n = integer(birds, "birds", minimum=20, maximum=2000)
    rho, v = positive(density, "density"), positive(speed, "speed")
    count = integer(steps, "steps", minimum=10, maximum=2000)
    box = math.sqrt(n / rho)
    rng = np.random.default_rng(seed)
    pos = rng.uniform(0, box, (n, 2))
    ang = rng.uniform(-np.pi, np.pi, n)
    order = []
    for step in range(count):
        diff = pos[:, None, :] - pos[None, :, :]
        diff -= box * np.round(diff / box)
        near = (diff ** 2).sum(axis=2) < 1.0
        mean = np.angle((near * np.exp(1j * ang)[None, :]).sum(axis=1))
        ang = mean + eta * (rng.random(n) - 0.5)
        pos = (pos + v * np.column_stack([np.cos(ang), np.sin(ang)])) % box
        if step >= count // 2:
            order.append(abs(np.exp(1j * ang).mean()))
    r = float(np.mean(order))
    return tidy({"order parameter": r, "box size": box, "phase": "flocking" if r > 0.5 else "disordered"}, 6)


@physics_operation("phd", "Statistical and nonlinear physics", 'kolmogorov_scales(1e-3, 1e-6, 0.1)')
def kolmogorov_scales(dissipation, viscosity, large_scale):
    """
    Turbulence (Kolmogorov 1941): energy cascades from the large eddies of size L to the dissipation scale
    η = (ν³/ε)^(1/4), with time scale (ν/ε)^(1/2) and velocity (νε)^(1/4); L/η ∝ Re^(3/4), so a direct simulation needs
    (L/η)³ grid points.

    Inputs:
        dissipation (float): ε, energy dissipation rate, W/kg (m²/s³).
        viscosity (float):   ν, kinematic viscosity, m²/s (water 1e-6, air 1.5e-5).
        large_scale (float): L, m.

    Returns:
        dict: {"Kolmogorov length (m)", "Kolmogorov time (s)", "Kolmogorov velocity (m/s)", "scale ratio L/eta",
        "Reynolds number", "grid points for a direct simulation"}.
    """
    eps, nu, big = positive(dissipation, "dissipation"), positive(viscosity, "viscosity"), positive(large_scale, "large_scale")
    eta = (nu ** 3 / eps) ** 0.25
    u = (eps * big) ** (1 / 3)
    return tidy({"Kolmogorov length (m)": eta, "Kolmogorov time (s)": math.sqrt(nu / eps),
                 "Kolmogorov velocity (m/s)": (nu * eps) ** 0.25, "scale ratio L/eta": big / eta,
                 "Reynolds number": u * big / nu, "grid points for a direct simulation": (big / eta) ** 3})


@physics_operation("phd", "Statistical and nonlinear physics", 'kdv_soliton(2.0, 1.0, 0.5)')
def kdv_soliton(speed, position, time, start=0.0):
    """
    A soliton of the Korteweg-de Vries equation u_t + 6 u u_x + u_xxx = 0 (shallow-water waves, Russell's 1834
    "wave of translation"): u = (c/2) sech²(√c (x - ct - x₀)/2). Taller solitons are narrower and faster, and they
    keep their shape.

    Inputs:
        speed (float):    c > 0.
        position (float): x.
        time (float):     t.
        start (float):    x₀ (default 0).

    Returns:
        dict: {"height u(x, t)", "peak height", "width", "peak position"}.
    """
    c = positive(speed, "speed")
    x, t, x0 = number(position, "position"), number(time, "time"), number(start, "start")
    arg = math.sqrt(c) * (x - c * t - x0) / 2
    return tidy({"height u(x, t)": c / 2 / math.cosh(arg) ** 2 if abs(arg) < 350 else 0.0, "peak height": c / 2,
                 "width": 2 / math.sqrt(c), "peak position": x0 + c * t})


# ---------------------------------------------------------------------------- plasma, soft matter, Earth

@physics_operation("phd", "Plasma and fusion", 'tokamak_parameters(6.2, 2.0, 5.3, 15, 1.0e20)')
def tokamak_parameters(major_radius, minor_radius, field, current_ma, density, temperature_kev=10.0, elongation=1.7):
    """
    Operating limits of a tokamak (ITER: R = 6.2 m, a = 2 m, B = 5.3 T, I = 15 MA): the edge safety factor
    q ≈ (5a²B/RI)(1 + κ²)/2 (kink-stable above about 2), the Greenwald density limit n_G = I/(πa²) × 10²⁰ m⁻³,
    and the plasma beta.

    Inputs:
        major_radius (float):   R, m.
        minor_radius (float):   a, m.
        field (float):          Toroidal field B, T.
        current_ma (float):     Plasma current I, MA.
        density (float):        n, per m³.
        temperature_kev (float): T, keV (default 10).
        elongation (float):     κ (default 1.7).

    Returns:
        dict: {"safety factor q", "Greenwald limit (1/m³)", "fraction of Greenwald", "beta (%)", "aspect ratio"}.
    """
    r, a, b = positive(major_radius, "major_radius"), positive(minor_radius, "minor_radius"), positive(field, "field")
    i, n = positive(current_ma, "current_ma"), positive(density, "density")
    t, k = positive(temperature_kev, "temperature_kev"), positive(elongation, "elongation")
    if a >= r:
        raise ToolboxError("The minor radius must be smaller than the major radius.")
    q = 5 * a * a * b / (r * i) * (1 + k * k) / 2
    ng = i / (math.pi * a * a) * 1e20
    beta = 2 * n * t * 1e3 * _ev() / (b * b / (2 * value("mu_0")))
    return tidy({"safety factor q": q, "Greenwald limit (1/m³)": ng, "fraction of Greenwald": n / ng, "beta (%)": beta * 100,
                 "aspect ratio": r / a, "kink stable (q > 2)": q > 2})


@physics_operation("phd", "Soft and living matter", 'worm_like_chain(16e-6, 50e-9, force=1e-12)')
def worm_like_chain(contour_length, persistence_length, force=None, temperature=300.0):
    """
    The worm-like-chain model of a stiff polymer (DNA: persistence length about 50 nm): mean-square end-to-end
    distance ⟨R²⟩ = 2PL[1 - (P/L)(1 - e^(-L/P))], and the Marko-Siggia force-extension curve
    F P/kT = 1/(4(1 - x/L)²) - 1/4 + x/L solved for the extension at a force (optical-tweezer experiments).

    Inputs:
        contour_length (float):       L, m (λ-DNA: 16.5 μm).
        persistence_length (float):   P, m.
        force (float | None):         F, N.
        temperature (float):          K.

    Returns:
        dict: {"rms end-to-end distance (m)", "Kuhn length (m)", "extension at the force (m)", "relative extension"}.
    """
    from scipy.optimize import brentq
    l_, p = positive(contour_length, "contour_length"), positive(persistence_length, "persistence_length")
    r2 = 2 * p * l_ * (1 - p / l_ * (1 - math.exp(-l_ / p)))
    result = {"rms end-to-end distance (m)": math.sqrt(r2), "Kuhn length (m)": 2 * p}
    if force is not None:
        f = positive(force, "force") * p / (value("k_B") * positive(temperature, "temperature"))
        g = lambda z: 1 / (4 * (1 - z) ** 2) - 0.25 + z - f                 # noqa: E731
        z = brentq(g, 0.0, 1 - 1e-12)
        result.update({"extension at the force (m)": z * l_, "relative extension": z})
    return tidy(result)


@physics_operation("phd", "Earth and environment", 'climate_energy_balance(co2_ppm=560)')
def climate_energy_balance(solar_constant=1361.0, albedo=0.30, emissivity=0.612, co2_ppm=None, sensitivity=0.8):
    """
    A zero-dimensional climate model: absorbed sunlight S(1 - α)/4 = ε σ T⁴ gives the Earth's temperature
    (255 K with no greenhouse, about 288 K with the effective emissivity 0.612). With a CO₂ level, the forcing
    ΔF = 5.35 ln(C/280) W/m² (Myhre 1998) and a climate sensitivity λ (K per W/m²) give the warming.

    Inputs:
        solar_constant (float): S, W/m².
        albedo (float):         α, 0-1.
        emissivity (float):     Effective ε, 0-1 (1 = no greenhouse effect).
        co2_ppm (float | None): CO₂ concentration, ppm (pre-industrial 280).
        sensitivity (float):    λ, K per W/m² (about 0.8: 3 K for doubled CO₂).

    Returns:
        dict: {"temperature (K)", "temperature (°C)", "no-greenhouse temperature (K)", "forcing (W/m²)", "warming (K)"}.
    """
    s = positive(solar_constant, "solar_constant")
    a, e = number(albedo, "albedo"), number(emissivity, "emissivity")
    if not 0 <= a < 1 or not 0 < e <= 1:
        raise ToolboxError("Albedo must be in [0, 1) and emissivity in (0, 1].")
    sigma = value("sigma")
    absorbed = s * (1 - a) / 4
    t = (absorbed / (e * sigma)) ** 0.25
    result = {"temperature (K)": t, "temperature (°C)": t - 273.15, "no-greenhouse temperature (K)": (absorbed / sigma) ** 0.25}
    if co2_ppm is not None:
        forcing = 5.35 * math.log(positive(co2_ppm, "co2_ppm") / 280)
        result.update({"forcing (W/m²)": forcing, "warming (K)": positive(sensitivity, "sensitivity") * forcing})
    return tidy(result)


@physics_operation("phd", "Earth and environment", 'earthquake_energy(7.0)')
def earthquake_energy(magnitude):
    """
    Energy of an earthquake from its moment magnitude: log₁₀ E[J] = 1.5 M + 4.8 (Gutenberg-Richter), the seismic
    moment M₀ = 10^(1.5M + 9.1) N m - each step of 1 in magnitude is about 32 times the energy.

    Inputs:
        magnitude (float): M_w (0-10).

    Returns:
        dict: {"energy (J)", "TNT equivalent (tonnes)", "seismic moment (N m)", "times a magnitude-1-smaller quake"}.
    """
    m = number(magnitude, "magnitude")
    if not 0 <= m <= 10:
        raise ToolboxError("'magnitude' must be between 0 and 10.")
    energy = 10 ** (1.5 * m + 4.8)
    return tidy({"energy (J)": energy, "TNT equivalent (tonnes)": energy / 4.184e9, "seismic moment (N m)": 10 ** (1.5 * m + 9.1),
                 "times a magnitude-1-smaller quake": 10 ** 1.5})


# ---------------------------------------------------------------------------- applied and interdisciplinary

@physics_operation("phd", "Applied and interdisciplinary", 'shockley_queisser(1.34)')
def shockley_queisser(band_gap, sun_temperature=5772.0, cell_temperature=300.0):
    """
    The Shockley-Queisser detailed-balance limit of a single-junction solar cell under black-body sunlight:
    photons above the gap make one electron each, the cell radiates like a black body, and the best operating
    voltage is found numerically. The optimum (about 31% for a 5772 K sun, 33.7% for the AM1.5 spectrum) is near
    1.1-1.4 eV - silicon's 1.12 eV is close.

    Inputs:
        band_gap (float):          E_g, eV (0.3-3).
        sun_temperature (float):   K.
        cell_temperature (float):  K.

    Returns:
        dict: {"efficiency", "open-circuit voltage (V)", "best voltage (V)", "short-circuit current (A/m²)"}.
    """
    import numpy as np
    from scipy.integrate import quad
    eg = number(band_gap, "band_gap")
    if not 0.3 <= eg <= 3:
        raise ToolboxError("'band_gap' must be between 0.3 and 3 eV.")
    ts, tc = positive(sun_temperature, "sun_temperature"), positive(cell_temperature, "cell_temperature")
    h, c, k, e = value("h"), value("c"), value("k_B"), _ev()
    dilution = (ASTRONOMY["R_sun"][0] / ASTRONOMY["AU"][0]) ** 2       # solid-angle factor of the Sun

    def flux(t, low, mu=0.0):
        """
        Photon flux per m² above an energy from a black body (with a chemical potential for the cell).

        Inputs:
            t (float):   Temperature, K.
            low (float): Lowest photon energy, J.
            mu (float):  Chemical potential qV, J.

        Returns:
            float: Photons per m² per s (hemisphere).
        """
        f = lambda en: en * en / math.expm1(min((en - mu) / (k * t), 700)) if en - mu > 0 else 0.0    # noqa: E731
        return 2 * math.pi / (h ** 3 * c ** 2) * quad(f, low, 40 * k * t + low, limit=200)[0]

    g = eg * e
    sun = dilution * flux(ts, g)
    sun_power = dilution * value("sigma") * ts ** 4
    voltages = np.linspace(0, eg, 400)
    best = (0.0, 0.0)
    voc = 0.0
    for v in voltages:
        current = e * (sun - flux(tc, g, v * e))
        if current <= 0:
            voc = v
            break
        if current * v > best[0]:
            best = (current * v, v)
    return tidy({"efficiency": best[0] / sun_power, "open-circuit voltage (V)": voc, "best voltage (V)": best[1],
                 "short-circuit current (A/m²)": e * sun}, 6)
