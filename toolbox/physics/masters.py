"""
toolbox/physics/masters.py

Master's-level physics (the study roadmap's stage 5). Each group name below is a roadmap group:

Advanced quantum mechanics:   density_matrix, coherent_state, rutherford_scattering, two_body_decay
Quantum field theory:         qed_running_coupling, qcd_running_coupling, ee_to_mumu_cross_section,
                              mandelstam_variables, electroweak_masses
General relativity:           clock_rates_in_orbit, light_deflection, perihelion_precession, gravitational_wave_binary,
                              cosmological_distances, kerr_black_hole
Advanced statistical physics: ising_mean_field, ising_2d_exact, critical_exponents, rg_ising_1d, stokes_einstein
Condensed matter:             bcs_gap, london_penetration_depth, quantum_hall, landau_levels, ssh_chain, curie_weiss
Atomic, molecular and optical physics: rabi_oscillation, laser_cooling_limits
Quantum information:          quantum_circuit, entanglement_entropy, chsh_inequality, grover_search, state_fidelity,
                              repetition_code
Astrophysics:                 eddington_luminosity, jeans_mass, main_sequence_star, rotation_curve_mass, lane_emden
Plasma physics:               plasma_parameters, lawson_criterion
Nuclear and particle physics: breit_wigner, nuclear_shell_model, nuclear_size
Methods:                      double_pendulum_chaos, spin_matrices
Applied fields:               photon_attenuation, seismic_wave_speeds, mosfet_current, quantum_dot_energy

Particle-physics inputs are in natural units (GeV, MeV; ħ = c = 1) where the docstring says so. Reference
values: PDG 2024 (α_s(M_Z) = 0.1180, M_Z = 91.1876 GeV), Planck 2018 cosmology, NIST/CODATA 2022 constants.
"""

import cmath
import math
import re

from ..errors import ToolboxError
from ..maths._core import sympy_number
from ._base import integer, number, number_list, physics_operation, pick, positive, text, tidy, vector
from .constants import ASTRONOMY, PLANETS, value

HBARC_MEV_FM = 197.3269804           # ħc in MeV fm (CODATA 2022)
GEV2_TO_NB = 0.3893793721e6          # (ħc)² in GeV² nb


def _ev():
    """
    One electronvolt in joules.

    Inputs:
        None.

    Returns:
        float: 1.602176634e-19.
    """
    return value("e")


def _complex_list(values, name, sizes=None):
    """
    Read a list of complex numbers given as numbers or text such as "1/sqrt(2)" or "I/2".

    Inputs:
        values (list):      The numbers.
        name (str):         Name used in error messages.
        sizes (set | None): Allowed lengths.

    Returns:
        list[complex]: The values.
    """
    if not isinstance(values, (list, tuple)) or not values:
        raise ToolboxError(f"'{name}' must be a list of numbers.")
    if sizes and len(values) not in sizes:
        raise ToolboxError(f"'{name}' has {len(values)} entries; allowed: {sorted(sizes)}.")
    return [complex(sympy_number(v, name)) for v in values]


def _state(values, name="state"):
    """
    Read and normalise a state vector whose length is a power of two (1 to 10 qubits).

    Inputs:
        values (list): Amplitudes.
        name (str):    Name used in error messages.

    Returns:
        tuple[numpy.ndarray, int]: The normalised state and the number of qubits.
    """
    import numpy as np
    amps = np.array(_complex_list(values, name, {2 ** k for k in range(1, 11)}))
    norm = np.linalg.norm(amps)
    if norm == 0:
        raise ToolboxError(f"'{name}' cannot be the zero vector.")
    return amps / norm, int(round(math.log2(len(amps))))


# ---------------------------------------------------------------------------- advanced quantum mechanics

@physics_operation("masters", "Advanced quantum mechanics", 'density_matrix([[0.5, 0], [0, 0.5]])')
def density_matrix(state=None, matrix=None):
    """
    Properties of a quantum state as a density matrix ρ: its eigenvalues, purity Tr ρ² (1 for a pure state,
    1/d for maximally mixed), von Neumann entropy -Tr ρ log₂ ρ, and for a qubit the Bloch vector.

    Inputs:
        state (list | None):  A pure state's amplitudes (ρ = |ψ⟩⟨ψ|).
        matrix (list[list] | None): A density matrix (Hermitian, trace 1 after normalising, positive).

    Returns:
        dict: {"eigenvalues", "purity", "entropy (bits)", "pure", "Bloch vector"}.
    """
    import numpy as np
    if (state is None) == (matrix is None):
        raise ToolboxError("Give a state vector or a density matrix (one of them).")
    if state is not None:
        psi, _ = _state(state)
        rho = np.outer(psi, psi.conj())
    else:
        if not isinstance(matrix, (list, tuple)) or not 2 <= len(matrix) <= 64:
            raise ToolboxError("'matrix' must be a square matrix of size 2-64.")
        rho = np.array([_complex_list(row, "matrix", {len(matrix)}) for row in matrix])
        if not np.allclose(rho, rho.conj().T, atol=1e-9):
            raise ToolboxError("A density matrix must be Hermitian.")
        trace = np.trace(rho).real
        if trace <= 0:
            raise ToolboxError("The trace must be positive.")
        rho = rho / trace
    eig = np.clip(np.linalg.eigvalsh(rho), 0, None)
    if np.min(np.linalg.eigvalsh(rho)) < -1e-9:
        raise ToolboxError("A density matrix cannot have negative eigenvalues.")
    nz = eig[eig > 1e-15]
    purity = float(np.real(np.trace(rho @ rho)))
    result = {"eigenvalues": sorted(eig.tolist(), reverse=True), "purity": purity,
              "entropy (bits)": float(-np.sum(nz * np.log2(nz))), "pure": purity > 1 - 1e-9}
    if rho.shape == (2, 2):
        result["Bloch vector"] = [float(2 * rho[0, 1].real), float(-2 * rho[0, 1].imag), float((rho[0, 0] - rho[1, 1]).real)]
    return tidy(result)


@physics_operation("masters", "Advanced quantum mechanics", 'coherent_state(2)')
def coherent_state(alpha, photons=10):
    """
    A coherent state |α⟩ of light (a laser, in second quantisation): the photon-number distribution is Poisson,
    P(n) = e^(-|α|²) |α|^(2n) / n!, with mean = variance = |α|² (shot noise).

    Inputs:
        alpha (float | str): α (complex allowed, e.g. "1 + I").
        photons (int):       Largest n listed (1-100).

    Returns:
        dict: {"mean photon number", "variance", "probabilities": [P(0) ...], "Mandel Q"}.
    """
    a = complex(sympy_number(alpha, "alpha"))
    nmax = integer(photons, "photons", minimum=1, maximum=100)
    mean = abs(a) ** 2
    probs, p = [], math.exp(-mean)
    for n in range(nmax + 1):
        probs.append(p)
        p *= mean / (n + 1)
    return tidy({"mean photon number": mean, "variance": mean, "probabilities": probs, "Mandel Q": 0.0})


@physics_operation("masters", "Advanced quantum mechanics", 'rutherford_scattering(2, 79, 5, 60)')
def rutherford_scattering(projectile_charge, target_charge, kinetic_energy, angle):
    """
    Rutherford scattering (the classical result, also the Born approximation for a Coulomb potential):
    dσ/dΩ = (Z₁Z₂e²/(4πε₀ · 4E))² / sin⁴(θ/2), and the distance of closest approach in a head-on collision.

    Inputs:
        projectile_charge (int): Z₁ (2 for an alpha particle).
        target_charge (int):     Z₂ (79 for gold).
        kinetic_energy (float):  E, MeV.
        angle (float):           Scattering angle θ, degrees (0-180, not 0).

    Returns:
        dict: {"cross section (fm²/sr)", "cross section (barn/sr)", "closest approach (fm)"}.
    """
    z1, z2 = integer(projectile_charge, "projectile_charge", minimum=1), integer(target_charge, "target_charge", minimum=1)
    e = positive(kinetic_energy, "kinetic_energy")
    theta = number(angle, "angle")
    if not 0 < theta <= 180:
        raise ToolboxError("'angle' must be above 0 and at most 180 degrees.")
    k = z1 * z2 * value("alpha") * HBARC_MEV_FM           # Z₁Z₂e²/4πε₀ in MeV fm
    sigma = (k / (4 * e)) ** 2 / math.sin(math.radians(theta) / 2) ** 4
    return tidy({"cross section (fm²/sr)": sigma, "cross section (barn/sr)": sigma / 100, "closest approach (fm)": k / e})


@physics_operation("masters", "Nuclear and particle physics", 'two_body_decay(139.57039, 105.6583755, 0)')
def two_body_decay(parent_mass, mass_1, mass_2):
    """
    A two-body decay at rest (M → 1 + 2): each daughter's momentum p = √[(M² - (m₁+m₂)²)(M² - (m₁-m₂)²)] / 2M
    and energy. π⁺ → μ⁺ ν gives p = 29.79 MeV/c.

    Inputs:
        parent_mass (float):  M, MeV/c².
        mass_1, mass_2 (float): MeV/c².

    Returns:
        dict: {"momentum (MeV/c)", "energy 1 (MeV)", "energy 2 (MeV)", "kinetic energy 1 (MeV)", "Q (MeV)"}.
    """
    big, m1, m2 = positive(parent_mass, "parent_mass"), positive(mass_1, "mass_1", allow_zero=True), \
        positive(mass_2, "mass_2", allow_zero=True)
    if big < m1 + m2:
        raise ToolboxError("The parent is lighter than the daughters: this decay cannot happen.")
    p = math.sqrt((big ** 2 - (m1 + m2) ** 2) * (big ** 2 - (m1 - m2) ** 2)) / (2 * big)
    e1, e2 = math.sqrt(m1 * m1 + p * p), math.sqrt(m2 * m2 + p * p)
    return tidy({"momentum (MeV/c)": p, "energy 1 (MeV)": e1, "energy 2 (MeV)": e2, "kinetic energy 1 (MeV)": e1 - m1,
                 "Q (MeV)": big - m1 - m2})


# ---------------------------------------------------------------------------- quantum field theory

LEPTONS_GEV = {"e": 0.000510999, "mu": 0.105658, "tau": 1.77693}


@physics_operation("masters", "Quantum field theory", 'qed_running_coupling(91.1876)')
def qed_running_coupling(energy):
    """
    The running of the fine-structure constant in QED (one loop, lepton loops only):
    1/α(Q) = 1/α - (2/3π) Σ ln(Q/m_ℓ) for leptons lighter than Q. Vacuum polarisation screens the charge, so α
    grows with energy; the measured 1/α(M_Z) ≈ 128.9 also includes quark loops (taken from data).

    Inputs:
        energy (float): Q, GeV.

    Returns:
        dict: {"1/alpha(Q) (leptons)", "alpha(Q) (leptons)", "1/alpha(0)", "measured 1/alpha(M_Z)"}.
    """
    q = positive(energy, "energy")
    inverse = 1 / value("alpha") - sum(2 / (3 * math.pi) * math.log(q / m) for m in LEPTONS_GEV.values() if q > m)
    return tidy({"1/alpha(Q) (leptons)": inverse, "alpha(Q) (leptons)": 1 / inverse, "1/alpha(0)": 1 / value("alpha"),
                 "measured 1/alpha(M_Z)": 127.95})


@physics_operation("masters", "Quantum field theory", 'qcd_running_coupling(10)')
def qcd_running_coupling(energy, alpha_mz=0.1180, flavours=5):
    """
    Asymptotic freedom: the strong coupling at one loop, α_s(Q) = α_s(M_Z) / [1 + α_s(M_Z) b₀ ln(Q²/M_Z²) / 4π] with
    b₀ = 11 - 2n_f/3, falling at high energy; also the one-loop Λ_QCD where it blows up.

    Inputs:
        energy (float):    Q, GeV (above about 2 GeV for perturbation theory to make sense).
        alpha_mz (float):  α_s(M_Z) (default 0.1180, PDG 2024).
        flavours (int):    Active quark flavours n_f (default 5).

    Returns:
        dict: {"alpha_s(Q)", "b0", "Lambda_QCD one loop (GeV)", "perturbative"}.
    """
    q, a0 = positive(energy, "energy"), positive(alpha_mz, "alpha_mz")
    nf = integer(flavours, "flavours", minimum=0, maximum=6)
    b0 = 11 - 2 * nf / 3
    mz = 91.1876
    denominator = 1 + a0 * b0 / (4 * math.pi) * math.log(q * q / (mz * mz))
    lam = mz * math.exp(-2 * math.pi / (b0 * a0))
    if denominator <= 0:
        raise ToolboxError(f"Q is at or below Λ_QCD ≈ {lam:.3g} GeV: perturbative QCD does not apply.")
    alpha = a0 / denominator
    return tidy({"alpha_s(Q)": alpha, "b0": b0, "Lambda_QCD one loop (GeV)": lam, "perturbative": alpha < 0.4})


@physics_operation("masters", "Quantum field theory", 'ee_to_mumu_cross_section(10)')
def ee_to_mumu_cross_section(energy):
    """
    The textbook QED cross-section e⁺e⁻ → μ⁺μ⁻ (lowest order, photon exchange, far from the Z):
    σ = 4πα² / 3s ≈ 86.8 nb / s[GeV²].

    Inputs:
        energy (float): Centre-of-mass energy √s, GeV (above 2 m_μ ≈ 0.211 GeV).

    Returns:
        dict: {"cross section (nb)", "cross section (pb)", "R-ratio note"}.
    """
    rs = positive(energy, "energy")
    if rs <= 2 * LEPTONS_GEV["mu"]:
        raise ToolboxError("√s must be above the muon-pair threshold, 0.211 GeV.")
    sigma = 4 * math.pi * value("alpha") ** 2 / (3 * rs * rs) * GEV2_TO_NB
    return tidy({"cross section (nb)": sigma, "cross section (pb)": sigma * 1000,
                 "R-ratio note": "σ(e⁺e⁻ → hadrons) ≈ 3 Σ q_f² × this (R ≈ 11/3 above the b quark), evidence for colour"})


@physics_operation("masters", "Quantum field theory", 'mandelstam_variables([[10, 0, 0, 10], [10, 0, 0, -10], '
                                                       '[10, 10, 0, 0], [10, -10, 0, 0]])')
def mandelstam_variables(momenta):
    """
    Mandelstam variables of a 2 → 2 process p₁ + p₂ → p₃ + p₄: s = (p₁+p₂)², t = (p₁-p₃)², u = (p₁-p₄)², with the
    check s + t + u = Σ mᵢ². Four-vectors [E, px, py, pz], metric (+, -, -, -).

    Inputs:
        momenta (list[list[float]]): Four four-momenta (GeV), incoming first.

    Returns:
        dict: {"s", "t", "u", "sum", "sum of masses squared", "momentum conserved", "masses"}.
    """
    if not isinstance(momenta, (list, tuple)) or len(momenta) != 4:
        raise ToolboxError("Give four four-momenta [E, px, py, pz].")
    p = [vector(m, f"momenta[{i}]", sizes=(4,)) for i, m in enumerate(momenta)]
    dot = lambda a, b: a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3]          # noqa: E731
    add = lambda a, b, sign=1: [x + sign * y for x, y in zip(a, b)]                     # noqa: E731
    s, t, u = dot(add(p[0], p[1]), add(p[0], p[1])), dot(add(p[0], p[2], -1), add(p[0], p[2], -1)), \
        dot(add(p[0], p[3], -1), add(p[0], p[3], -1))
    masses2 = [dot(x, x) for x in p]
    conserved = all(abs(a - b) < 1e-9 * max(1.0, abs(a)) for a, b in zip(add(p[0], p[1]), add(p[2], p[3])))
    return tidy({"s": s, "t": t, "u": u, "sum": s + t + u, "sum of masses squared": sum(masses2),
                 "momentum conserved": conserved, "masses": [math.sqrt(max(m, 0.0)) for m in masses2]})


@physics_operation("masters", "Quantum field theory", 'electroweak_masses()')
def electroweak_masses(g=0.6528, g_prime=0.3500, vev=246.22):
    """
    The Higgs mechanism's predictions for the electroweak bosons: M_W = g v/2, M_Z = √(g² + g'²) v/2, the
    photon stays massless, the weak mixing angle sin²θ_W = g'²/(g² + g'²) and M_W = M_Z cos θ_W.

    Inputs:
        g (float):        SU(2) coupling (default 0.6528, which reproduces the measured M_W).
        g_prime (float):  U(1) hypercharge coupling (default 0.3500, which reproduces M_Z).
        vev (float):      Higgs vacuum expectation value v, GeV (default 246.22).

    Returns:
        dict: {"M_W (GeV)", "M_Z (GeV)", "sin^2 theta_W", "e = g sin theta_W", "measured M_W, M_Z (GeV)"}.
    """
    a, b, v = positive(g, "g"), positive(g_prime, "g_prime"), positive(vev, "vev")
    s2 = b * b / (a * a + b * b)
    return tidy({"M_W (GeV)": a * v / 2, "M_Z (GeV)": math.sqrt(a * a + b * b) * v / 2, "sin^2 theta_W": s2,
                 "e = g sin theta_W": a * math.sqrt(s2), "measured M_W, M_Z (GeV)": [80.369, 91.188]})


# ---------------------------------------------------------------------------- general relativity

@physics_operation("masters", "General relativity", 'clock_rates_in_orbit(2.656e7)')
def clock_rates_in_orbit(orbit_radius, body="earth", ground_radius=None):
    """
    How fast an orbiting clock runs compared with one on the ground (weak-field GR + special relativity): it
    gains (GM/c²)(1/R - 1/r) from weaker gravity and loses v²/2c² from its speed. GPS satellites
    (r = 26 560 km) gain about 38 μs a day - ignored, GPS positions would drift by kilometres.

    Inputs:
        orbit_radius (float):        r from the centre, m.
        body (str):                  The central body (default "earth").
        ground_radius (float | None): R of the ground clock, m (default the body's radius).

    Returns:
        dict: {"gravitational gain (μs/day)", "velocity loss (μs/day)", "net (μs/day)", "orbital speed (m/s)",
        "position error if ignored (km/day)"}.
    """
    key = text(body, "body").lower()
    if key not in PLANETS:
        raise ToolboxError(f"Unknown body '{body}'.")
    mass, radius = PLANETS[key][0], PLANETS[key][1]
    r = positive(orbit_radius, "orbit_radius")
    big_r = positive(ground_radius, "ground_radius") if ground_radius is not None else radius
    gm, c = value("G") * mass, value("c")
    v = math.sqrt(gm / r)
    day = 86400 * 1e6
    gain = gm / c ** 2 * (1 / big_r - 1 / r) * day
    loss = v * v / (2 * c * c) * day
    net = gain - loss
    return tidy({"gravitational gain (μs/day)": gain, "velocity loss (μs/day)": loss, "net (μs/day)": net,
                 "orbital speed (m/s)": v, "position error if ignored (km/day)": abs(net) * 1e-6 * c / 1000})


@physics_operation("masters", "General relativity", 'light_deflection(solar_masses=1, impact_parameter=6.957e8)')
def light_deflection(mass=None, solar_masses=None, impact_parameter=None):
    """
    Bending of light by a mass (Einstein 1915, confirmed in the 1919 eclipse): δ = 4GM / (c² b), twice the
    Newtonian value; 1.75 arcseconds for light grazing the Sun.

    Inputs:
        mass (float | None):          kg (or give solar_masses).
        solar_masses (float | None):  M in solar masses.
        impact_parameter (float):     b, closest distance of the ray, m.

    Returns:
        dict: {"deflection (rad)", "deflection (arcseconds)", "Newtonian value (arcseconds)"}.
    """
    if (mass is None) == (solar_masses is None):
        raise ToolboxError("Give the mass in kg or in solar masses (one of them).")
    m = positive(mass, "mass") if mass is not None else positive(solar_masses, "solar_masses") * ASTRONOMY["M_sun"][0]
    if impact_parameter is None:
        raise ToolboxError("Give the impact parameter (closest distance of the ray), m.")
    delta = 4 * value("G") * m / (value("c") ** 2 * positive(impact_parameter, "impact_parameter"))
    arcsec = math.degrees(delta) * 3600
    return tidy({"deflection (rad)": delta, "deflection (arcseconds)": arcsec, "Newtonian value (arcseconds)": arcsec / 2})


@physics_operation("masters", "General relativity", 'perihelion_precession(5.7909e10, 0.2056, 87.969)')
def perihelion_precession(semi_major_axis, eccentricity, period_days, central_solar_masses=1.0):
    """
    The relativistic advance of a planet's perihelion, Δφ = 6πGM / (c² a (1 - e²)) per orbit - 43 arcseconds a
    century for Mercury, the anomaly Newton's gravity could not explain.

    Inputs:
        semi_major_axis (float):      a, m.
        eccentricity (float):         e (0 ≤ e < 1).
        period_days (float):          The orbital period, days.
        central_solar_masses (float): The star's mass in solar masses (default 1).

    Returns:
        dict: {"per orbit (arcseconds)", "per century (arcseconds)"}.
    """
    a, e = positive(semi_major_axis, "semi_major_axis"), number(eccentricity, "eccentricity")
    if not 0 <= e < 1:
        raise ToolboxError("'eccentricity' must be from 0 up to (not including) 1.")
    period = positive(period_days, "period_days")
    m = positive(central_solar_masses, "central_solar_masses") * ASTRONOMY["M_sun"][0]
    per_orbit = 6 * math.pi * value("G") * m / (value("c") ** 2 * a * (1 - e * e))
    arcsec = math.degrees(per_orbit) * 3600
    return tidy({"per orbit (arcseconds)": arcsec, "per century (arcseconds)": arcsec * 36525 / period})


@physics_operation("masters", "General relativity", 'gravitational_wave_binary(36, 29, 35, distance_mpc=410)')
def gravitational_wave_binary(mass_1, mass_2, frequency, distance_mpc=None):
    """
    A compact binary emitting gravitational waves (quadrupole formula): the chirp mass
    M_c = (m₁m₂)^(3/5)/(m₁+m₂)^(1/5), the time left to merge from a wave frequency f, and the strain amplitude
    h ≈ (4/d)(GM_c/c²)^(5/3)(πf/c)^(2/3). GW150914 (36 + 29 M☉ at 410 Mpc) gives h ≈ 10⁻²¹.

    Inputs:
        mass_1, mass_2 (float):        Solar masses.
        frequency (float):             Gravitational-wave frequency f (twice the orbital frequency), Hz.
        distance_mpc (float | None):   Distance, Mpc (for the strain).

    Returns:
        dict: {"chirp mass (solar masses)", "time to merger (s)", "orbital separation (km)", "strain amplitude"}.
    """
    m1, m2 = positive(mass_1, "mass_1"), positive(mass_2, "mass_2")
    f = positive(frequency, "frequency")
    msun, G, c = ASTRONOMY["M_sun"][0], value("G"), value("c")
    mc = (m1 * m2) ** 0.6 / (m1 + m2) ** 0.2
    gmc = G * mc * msun / c ** 3                                  # seconds
    tau = 5 / 256 * gmc ** (-5 / 3) * (math.pi * f) ** (-8 / 3)
    total = G * (m1 + m2) * msun
    separation = (total / (math.pi * f) ** 2) ** (1 / 3)
    result = {"chirp mass (solar masses)": mc, "time to merger (s)": tau, "orbital separation (km)": separation / 1000}
    if distance_mpc is not None:
        d = positive(distance_mpc, "distance_mpc") * ASTRONOMY["pc"][0] * 1e6
        result["strain amplitude"] = 4 / d * (G * mc * msun / c ** 2) ** (5 / 3) * (math.pi * f / c) ** (2 / 3)
    return tidy(result)


@physics_operation("masters", "General relativity", 'cosmological_distances(1.0)')
def cosmological_distances(redshift, hubble_constant=67.4, matter=0.315, dark_energy=None, radiation=9.1e-5):
    """
    Distances in an expanding universe (Friedmann equations, ΛCDM): comoving, luminosity and angular-diameter
    distances to a redshift, the lookback time and the age of the universe, by numerical integration of
    1/E(z), E = √(Ω_r(1+z)⁴ + Ω_m(1+z)³ + Ω_k(1+z)² + Ω_Λ). Planck 2018 values by default (age 13.8 Gyr).

    Inputs:
        redshift (float):         z.
        hubble_constant (float):  H₀, km/s/Mpc.
        matter (float):           Ω_m.
        dark_energy (float | None): Ω_Λ (default: whatever makes the universe flat, 1 - Ω_m - Ω_r).
        radiation (float):        Ω_r.

    Returns:
        dict: {"comoving distance (Mpc)", "luminosity distance (Mpc)", "angular diameter distance (Mpc)",
        "lookback time (Gyr)", "age of the universe (Gyr)", "age at that redshift (Gyr)", "curvature"}.
    """
    from scipy.integrate import quad
    z = positive(redshift, "redshift", allow_zero=True)
    h0 = positive(hubble_constant, "hubble_constant")
    om, orad = positive(matter, "matter", allow_zero=True), positive(radiation, "radiation", allow_zero=True)
    ol = 1 - om - orad if dark_energy is None else number(dark_energy, "dark_energy")
    ok = 1 - om - ol - orad
    E = lambda x: math.sqrt(orad * (1 + x) ** 4 + om * (1 + x) ** 3 + ok * (1 + x) ** 2 + ol)   # noqa: E731
    dh = value("c") / 1000 / h0                                   # Hubble distance, Mpc
    th = ASTRONOMY["pc"][0] * 1e6 / (h0 * 1000) / ASTRONOMY["year"][0] / 1e9   # Hubble time, Gyr
    dc = dh * quad(lambda x: 1 / E(x), 0, z, limit=200)[0]
    if abs(ok) < 1e-9:
        dm = dc
    elif ok > 0:
        dm = dh / math.sqrt(ok) * math.sinh(math.sqrt(ok) * dc / dh)
    else:
        dm = dh / math.sqrt(-ok) * math.sin(math.sqrt(-ok) * dc / dh)
    age_integrand = lambda x: 1 / ((1 + x) * E(x))                                              # noqa: E731
    age = th * quad(age_integrand, 0, math.inf, limit=400)[0]
    lookback = th * quad(age_integrand, 0, z, limit=200)[0]
    return tidy({"comoving distance (Mpc)": dc, "luminosity distance (Mpc)": (1 + z) * dm,
                 "angular diameter distance (Mpc)": dm / (1 + z), "lookback time (Gyr)": lookback,
                 "age of the universe (Gyr)": age, "age at that redshift (Gyr)": age - lookback,
                 "curvature": "flat" if abs(ok) < 1e-6 else ("open" if ok > 0 else "closed")})


@physics_operation("masters", "General relativity", 'kerr_black_hole(10, 0.9)')
def kerr_black_hole(solar_masses, spin):
    """
    A rotating (Kerr) black hole with dimensionless spin a* = cJ/GM²: outer and inner horizons
    r± = (GM/c²)(1 ± √(1 - a*²)), the prograde innermost stable circular orbit (Bardeen-Press-Teukolsky) and the
    efficiency of an accretion disc there (5.7% for no spin, 42% for maximal spin).

    Inputs:
        solar_masses (float): M in solar masses.
        spin (float):         a*, 0 to 1.

    Returns:
        dict: {"gravitational radius (km)", "outer horizon (km)", "inner horizon (km)",
        "ergosphere at the equator (km)", "prograde ISCO (km)", "retrograde ISCO (km)", "disc efficiency"}.
    """
    m = positive(solar_masses, "solar_masses") * ASTRONOMY["M_sun"][0]
    a = number(spin, "spin")
    if not 0 <= a <= 1:
        raise ToolboxError("'spin' must be between 0 and 1.")
    rg = value("G") * m / value("c") ** 2
    root = math.sqrt(1 - a * a)
    z1 = 1 + (1 - a * a) ** (1 / 3) * ((1 + a) ** (1 / 3) + (1 - a) ** (1 / 3))
    z2 = math.sqrt(3 * a * a + z1 * z1)
    pro = 3 + z2 - math.sqrt((3 - z1) * (3 + z1 + 2 * z2))
    retro = 3 + z2 + math.sqrt((3 - z1) * (3 + z1 + 2 * z2))
    efficiency = 1 - math.sqrt(1 - 2 / (3 * pro))
    return tidy({"gravitational radius (km)": rg / 1000, "outer horizon (km)": rg * (1 + root) / 1000,
                 "inner horizon (km)": rg * (1 - root) / 1000, "ergosphere at the equator (km)": 2 * rg / 1000,
                 "prograde ISCO (km)": pro * rg / 1000, "retrograde ISCO (km)": retro * rg / 1000,
                 "disc efficiency": efficiency})


# ---------------------------------------------------------------------------- advanced statistical physics

@physics_operation("masters", "Advanced statistical physics", 'ising_mean_field(1, 4, 3)')
def ising_mean_field(coupling, neighbours, temperature, field=0.0):
    """
    Mean-field (Weiss) theory of a ferromagnet: solve m = tanh((z J m + h)/kT) self-consistently; it predicts
    T_c = z J / k and β = 1/2 (real 3-D magnets have β ≈ 0.33).

    Inputs:
        coupling (float):    J (energy units with k = 1).
        neighbours (int):    z, nearest neighbours (4 for a square lattice).
        temperature (float): T (same units, k = 1).
        field (float):       h (default 0).

    Returns:
        dict: {"magnetisation", "critical temperature", "ordered"}.
    """
    from scipy.optimize import brentq
    j, z = positive(coupling, "coupling"), integer(neighbours, "neighbours", minimum=1, maximum=100)
    t, h = positive(temperature, "temperature"), number(field, "field")
    tc = z * j
    f = lambda m: m - math.tanh((tc * m + h) / t)                 # noqa: E731
    if h == 0 and t >= tc:
        m = 0.0
    else:
        lo, hi = (1e-12, 1.0) if h >= 0 else (-1.0, -1e-12)
        m = brentq(f, lo, hi, xtol=1e-14) if f(lo) * f(hi) < 0 else (math.tanh(h / t) if h else 0.0)
    return tidy({"magnetisation": m, "critical temperature": tc, "ordered": abs(m) > 1e-9 and h == 0})


@physics_operation("masters", "Advanced statistical physics", 'ising_2d_exact(2.0)')
def ising_2d_exact(temperature, coupling=1.0):
    """
    Onsager's exact solution of the 2-D square-lattice Ising model: T_c = 2J / ln(1 + √2) ≈ 2.269 J/k and the
    spontaneous magnetisation M = (1 - sinh⁻⁴(2J/kT))^(1/8) below T_c (Yang 1952) - the benchmark for every
    approximation and simulation.

    Inputs:
        temperature (float): T in units of J/k.
        coupling (float):    J (default 1).

    Returns:
        dict: {"critical temperature", "magnetisation", "phase"}.
    """
    t, j = positive(temperature, "temperature"), positive(coupling, "coupling")
    tc = 2 * j / math.log(1 + math.sqrt(2))
    m = (1 - math.sinh(2 * j / t) ** -4) ** 0.125 if t < tc else 0.0
    return tidy({"critical temperature": tc, "magnetisation": m, "phase": "ordered" if t < tc else "disordered"})


EXPONENTS = {
    "mean field": (0.0, 0.5, 1.0, 3.0, 0.5, 0.0, 4),
    "2d ising": (0.0, 0.125, 1.75, 15.0, 1.0, 0.25, 2),
    "3d ising": (0.110, 0.3265, 1.2372, 4.789, 0.6300, 0.0364, 3),
    "3d xy": (-0.0151, 0.3486, 1.3178, 4.780, 0.6717, 0.0381, 3),
    "3d heisenberg": (-0.1336, 0.3689, 1.3960, 4.783, 0.7112, 0.0375, 3),
}


@physics_operation("masters", "Advanced statistical physics", 'critical_exponents("3d ising")')
def critical_exponents(model):
    """
    Critical exponents of a universality class (α, β, γ, δ, ν, η) and checks of the scaling laws: Rushbrooke
    α + 2β + γ = 2, Widom γ = β(δ - 1), Fisher γ = ν(2 - η) and hyperscaling 2 - α = dν (which mean-field theory
    obeys only at d = 4). 3-D values from the conformal bootstrap and Monte Carlo.

    Inputs:
        model (str): "mean field", "2d ising", "3d ising", "3d xy" or "3d heisenberg".

    Returns:
        dict: {"exponents", "dimension", "Rushbrooke", "Widom", "Fisher", "hyperscaling"} - each law as its
        left and right sides.
    """
    key = text(model, "model").lower().replace("-", " ").replace("_", " ")
    if key not in EXPONENTS:
        raise ToolboxError(f"Unknown model '{model}'. Choose one of: {', '.join(EXPONENTS)}.")
    a, b, g, d, nu, eta, dim = EXPONENTS[key]
    return tidy({"exponents": {"alpha": a, "beta": b, "gamma": g, "delta": d, "nu": nu, "eta": eta}, "dimension": dim,
                 "Rushbrooke": [a + 2 * b + g, 2.0], "Widom": [g, b * (d - 1)], "Fisher": [g, nu * (2 - eta)],
                 "hyperscaling": [2 - a, dim * nu]}, 4)


@physics_operation("masters", "Advanced statistical physics", 'rg_ising_1d(1.0, steps=8)')
def rg_ising_1d(coupling, steps=10):
    """
    The renormalisation group in its simplest form: decimating every other spin of the 1-D Ising chain gives the
    exact flow K' = ½ ln cosh(2K) (K = J/kT). Every K flows to 0 - no phase transition in 1-D - while the
    correlation length halves at each step.

    Inputs:
        coupling (float): Starting K = J/kT.
        steps (int):      RG steps (1-50).

    Returns:
        dict: {"flow": [K₀, K₁, ...], "correlation length (sites)": exact ξ = -1/ln tanh K, "fixed points"}.
    """
    k = positive(coupling, "coupling")
    n = integer(steps, "steps", minimum=1, maximum=50)
    flow = [k]
    for _ in range(n):
        flow.append(0.5 * math.log(math.cosh(2 * flow[-1])))
    xi = -1 / math.log(math.tanh(k)) if k < 18 else math.inf
    return tidy({"flow": flow, "correlation length (sites)": xi,
                 "fixed points": "K = 0 (stable, high temperature) and K = ∞ (unstable, T = 0)"})


@physics_operation("masters", "Advanced statistical physics", 'stokes_einstein(1e-6, 300)')
def stokes_einstein(radius, temperature, viscosity=1.0e-3, time=1.0):
    """
    Brownian motion of a sphere in a fluid: the Stokes-Einstein diffusion coefficient D = kT / (6πηr) and the
    mean-square displacement ⟨x²⟩ = 2Dt in one direction (6Dt in 3-D) - how Perrin measured Avogadro's number.

    Inputs:
        radius (float):      m.
        temperature (float): K.
        viscosity (float):   Pa s (default water).
        time (float):        s (default 1).

    Returns:
        dict: {"diffusion coefficient (m²/s)", "rms displacement in one direction (m)", "rms displacement 3-D (m)"}.
    """
    d = value("k_B") * positive(temperature, "temperature") / (6 * math.pi * positive(viscosity, "viscosity")
                                                                * positive(radius, "radius"))
    t = positive(time, "time")
    return tidy({"diffusion coefficient (m²/s)": d, "rms displacement in one direction (m)": math.sqrt(2 * d * t),
                 "rms displacement 3-D (m)": math.sqrt(6 * d * t)})


# ---------------------------------------------------------------------------- condensed matter

@physics_operation("masters", "Condensed matter", 'bcs_gap(9.25, temperature=4.2)')
def bcs_gap(critical_temperature, temperature=0.0):
    """
    BCS theory of superconductivity: the zero-temperature gap Δ(0) = 1.764 k T_c, the gap 2Δ(0) = 3.53 k T_c seen in
    tunnelling, and Δ(T) ≈ Δ(0) tanh(1.74 √(T_c/T - 1)) (a close fit to the BCS gap equation).

    Inputs:
        critical_temperature (float): T_c, K (niobium 9.25, aluminium 1.18, lead 7.2).
        temperature (float):          T, K (default 0).

    Returns:
        dict: {"gap at 0 K (meV)", "gap at T (meV)", "2Δ(0)/kTc", "photon frequency to break pairs (GHz)"}.
    """
    tc = positive(critical_temperature, "critical_temperature")
    t = positive(temperature, "temperature", allow_zero=True)
    d0 = 1.764 * value("k_B") * tc
    dt = 0.0 if t >= tc else (d0 if t == 0 else d0 * math.tanh(1.74 * math.sqrt(tc / t - 1)))
    return tidy({"gap at 0 K (meV)": d0 / _ev() * 1000, "gap at T (meV)": dt / _ev() * 1000, "2Δ(0)/kTc": 3.528,
                 "photon frequency to break pairs (GHz)": 2 * dt / value("h") / 1e9})


@physics_operation("masters", "Condensed matter", 'london_penetration_depth(1e28)')
def london_penetration_depth(superfluid_density, effective_mass=1.0):
    """
    London penetration depth λ = √(m / μ₀ n_s e²): how far a magnetic field gets into a superconductor
    (Meissner effect), typically 10-100 nm.

    Inputs:
        superfluid_density (float): n_s, superconducting electrons per m³.
        effective_mass (float):     m*, in electron masses (default 1).

    Returns:
        dict: {"penetration depth (m)"}.
    """
    m = positive(effective_mass, "effective_mass") * value("m_e")
    n = positive(superfluid_density, "superfluid_density")
    return tidy({"penetration depth (m)": math.sqrt(m / (value("mu_0") * n * value("e") ** 2))})


@physics_operation("masters", "Condensed matter", 'quantum_hall(10, electron_density=4.836e15)')
def quantum_hall(field, filling=None, electron_density=None):
    """
    The quantum Hall effect: a 2-D electron gas in a field B has filling factor ν = n h / (e B); on a plateau the
    Hall resistance is exactly R_K / ν with R_K = h/e² = 25 812.807 Ω (the von Klitzing constant, now an exact
    resistance standard).

    Inputs:
        field (float):                    B, T.
        filling (float | None):           ν (or give the density).
        electron_density (float | None):  n, per m².

    Returns:
        dict: {"filling factor", "nearest plateau", "Hall resistance on the plateau (Ω)", "flux quanta per m²"}.
    """
    b = positive(field, "field")
    h, e = value("h"), value("e")
    if (filling is None) == (electron_density is None):
        raise ToolboxError("Give the filling factor or the electron density (one of them).")
    nu = positive(filling, "filling") if filling is not None else positive(electron_density, "electron_density") * h / (e * b)
    plateau = max(1, round(nu))
    return tidy({"filling factor": nu, "nearest plateau": plateau, "Hall resistance on the plateau (Ω)": h / e ** 2 / plateau,
                 "flux quanta per m²": e * b / h})


@physics_operation("masters", "Condensed matter", 'landau_levels(5, effective_mass=0.067)')
def landau_levels(field, effective_mass=1.0, levels=5):
    """
    Landau levels of an electron in a magnetic field: E_n = ħω_c (n + ½) with ω_c = eB/m*, each holding eB/h
    states per m² (per spin), and the magnetic length √(ħ/eB). GaAs electrons have m* = 0.067 m_e.

    Inputs:
        field (float):          B, T.
        effective_mass (float): m* in electron masses.
        levels (int):           How many (1-30).

    Returns:
        dict: {"cyclotron energy (meV)", "levels (meV)", "magnetic length (m)", "states per level per m²"}.
    """
    b = positive(field, "field")
    m = positive(effective_mass, "effective_mass") * value("m_e")
    n = integer(levels, "levels", minimum=1, maximum=30)
    hw = value("hbar") * value("e") * b / m
    return tidy({"cyclotron energy (meV)": hw / _ev() * 1000, "levels (meV)": [hw * (k + 0.5) / _ev() * 1000 for k in range(n)],
                 "magnetic length (m)": math.sqrt(value("hbar") / (value("e") * b)),
                 "states per level per m²": value("e") * b / value("h")})


@physics_operation("masters", "Condensed matter", 'ssh_chain(0.5, 1.0)')
def ssh_chain(intra_hopping, inter_hopping, cells=20):
    """
    The Su-Schrieffer-Heeger chain, the simplest topological insulator: hoppings v (inside a cell) and w (between
    cells). The bulk gap is 2|v - w|; the winding number is 1 when w > v (topological - zero-energy states sit at
    the ends of a finite chain) and 0 when w < v. The finite chain is diagonalised to show the edge states.

    Inputs:
        intra_hopping (float): v.
        inter_hopping (float): w.
        cells (int):           Unit cells of the finite chain (2-200).

    Returns:
        dict: {"winding number", "phase", "bulk gap", "energies nearest zero (finite chain)", "edge states"}.
    """
    import numpy as np
    v, w = positive(intra_hopping, "intra_hopping", allow_zero=True), positive(inter_hopping, "inter_hopping", allow_zero=True)
    n = integer(cells, "cells", minimum=2, maximum=200)
    h = np.zeros((2 * n, 2 * n))
    for i in range(n):
        h[2 * i, 2 * i + 1] = h[2 * i + 1, 2 * i] = v
        if i < n - 1:
            h[2 * i + 1, 2 * i + 2] = h[2 * i + 2, 2 * i + 1] = w
    energies = np.sort(np.abs(np.linalg.eigvalsh(h)))
    winding = 1 if w > v else 0
    edge = int(np.sum(energies < 1e-3 * max(v, w, 1e-12))) // 2 * 2
    return tidy({"winding number": winding, "phase": "topological" if winding else "trivial",
                 "bulk gap": 2 * abs(v - w), "energies nearest zero (finite chain)": energies[:4].tolist(),
                 "edge states": edge})


@physics_operation("masters", "Condensed matter", 'curie_weiss(1.5, 300, 600)')
def curie_weiss(curie_constant, weiss_temperature, temperature):
    """
    Magnetic susceptibility above an ordering temperature, the Curie-Weiss law χ = C / (T - θ): θ > 0 for a
    ferromagnet (T_c ≈ θ), θ < 0 for an antiferromagnet, θ = 0 is the plain Curie law of a paramagnet.

    Inputs:
        curie_constant (float):    C (K, in the susceptibility unit you use).
        weiss_temperature (float): θ, K.
        temperature (float):       T, K (> θ).

    Returns:
        dict: {"susceptibility", "kind"}.
    """
    c, theta, t = positive(curie_constant, "curie_constant"), number(weiss_temperature, "weiss_temperature"), \
        positive(temperature, "temperature")
    if t <= theta:
        raise ToolboxError("The Curie-Weiss law holds only above θ (the material is ordered below it).")
    kind = "ferromagnetic interactions" if theta > 0 else ("antiferromagnetic interactions" if theta < 0 else "a paramagnet")
    return tidy({"susceptibility": c / (t - theta), "kind": kind})


# ---------------------------------------------------------------------------- atomic, molecular and optical

@physics_operation("masters", "Atomic, molecular and optical physics", 'rabi_oscillation(1.0, 0.0, 3.14159)')
def rabi_oscillation(rabi_frequency, detuning, time):
    """
    A two-level atom driven by light: the chance of finding it excited, P = (Ω²/Ω'²) sin²(Ω' t / 2) with the
    generalised Rabi frequency Ω' = √(Ω² + Δ²). A π-pulse (Ω t = π, Δ = 0) flips the atom completely.

    Inputs:
        rabi_frequency (float): Ω, rad/s (any unit, consistent with time).
        detuning (float):       Δ = ω_laser - ω_atom, same unit.
        time (float):           t.

    Returns:
        dict: {"excited probability", "generalised Rabi frequency", "maximum probability", "pulse area (π units)"}.
    """
    om, de, t = positive(rabi_frequency, "rabi_frequency"), number(detuning, "detuning"), positive(time, "time", allow_zero=True)
    gen = math.hypot(om, de)
    return tidy({"excited probability": (om / gen) ** 2 * math.sin(gen * t / 2) ** 2, "generalised Rabi frequency": gen,
                 "maximum probability": (om / gen) ** 2, "pulse area (π units)": om * t / math.pi})


@physics_operation("masters", "Atomic, molecular and optical physics", 'laser_cooling_limits(6.0666e6, 780.24e-9, 87)')
def laser_cooling_limits(linewidth_hz, wavelength, mass_u):
    """
    Limits of laser cooling: the Doppler limit T_D = ħΓ / 2k (Γ = 2π × linewidth), the recoil temperature
    T_r = ħ²k² / (m k_B) and the recoil velocity ħk/m. Rubidium-87 on its 780 nm line: T_D ≈ 146 μK, T_r ≈ 362 nK.

    Inputs:
        linewidth_hz (float): Natural linewidth Γ/2π, Hz.
        wavelength (float):   m.
        mass_u (float):       Atomic mass, u.

    Returns:
        dict: {"Doppler limit (K)", "recoil temperature (K)", "recoil velocity (m/s)"}.
    """
    gamma = 2 * math.pi * positive(linewidth_hz, "linewidth_hz")
    k = 2 * math.pi / positive(wavelength, "wavelength")
    m = positive(mass_u, "mass_u") * value("u")
    hbar, kb = value("hbar"), value("k_B")
    return tidy({"Doppler limit (K)": hbar * gamma / (2 * kb), "recoil temperature (K)": (hbar * k) ** 2 / (m * kb),
                 "recoil velocity (m/s)": hbar * k / m})


# ---------------------------------------------------------------------------- quantum information

GATE_ALIASES = {"CX": "CNOT", "NOT": "X", "PHASE": "S", "SDG": "SDAG", "TDG": "TDAG"}


def _gate_matrix(name, angle=None):
    """
    The 2 × 2 matrix of a one-qubit gate.

    Inputs:
        name (str):            H, X, Y, Z, S, T, SDAG, TDAG, RX, RY, RZ, I.
        angle (float | None):  The rotation angle for RX, RY, RZ (radians).

    Returns:
        numpy.ndarray: The matrix.
    """
    import numpy as np
    r = 1 / math.sqrt(2)
    fixed = {"I": [[1, 0], [0, 1]], "H": [[r, r], [r, -r]], "X": [[0, 1], [1, 0]], "Y": [[0, -1j], [1j, 0]],
             "Z": [[1, 0], [0, -1]], "S": [[1, 0], [0, 1j]], "SDAG": [[1, 0], [0, -1j]],
             "T": [[1, 0], [0, cmath.exp(1j * math.pi / 4)]], "TDAG": [[1, 0], [0, cmath.exp(-1j * math.pi / 4)]]}
    if name in fixed:
        return np.array(fixed[name], dtype=complex)
    if angle is None:
        raise ToolboxError(f"Gate {name} needs an angle, e.g. \"{name} 0 pi/2\".")
    c, s = math.cos(angle / 2), math.sin(angle / 2)
    return np.array({"RX": [[c, -1j * s], [-1j * s, c]], "RY": [[c, -s], [s, c]],
                     "RZ": [[cmath.exp(-1j * angle / 2), 0], [0, cmath.exp(1j * angle / 2)]]}[name], dtype=complex)


def _run_circuit(n, gates, start=None):
    """
    Apply a list of gates to n qubits (state-vector simulation; qubit 0 is the leftmost in a ket label).

    Inputs:
        n (int):            Number of qubits (1-10).
        gates (list):       Gate texts such as "H 0", "CNOT 0 1", "RY 1 pi/3", or lists like ["H", 0].
        start (array|None): The starting state (default |00...0⟩).

    Returns:
        numpy.ndarray: The final state.
    """
    import numpy as np
    state = np.zeros(2 ** n, dtype=complex) if start is None else start.astype(complex).copy()
    if start is None:
        state[0] = 1
    if not isinstance(gates, (list, tuple)) or len(gates) > 2000:
        raise ToolboxError("'gates' must be a list of at most 2000 gates.")
    psi = state.reshape([2] * n)
    for i, gate in enumerate(gates):
        parts = gate.split() if isinstance(gate, str) else [str(p) for p in gate] if isinstance(gate, (list, tuple)) else None
        if not parts:
            raise ToolboxError(f"Gate {i + 1} is empty or not text.")
        name = GATE_ALIASES.get(parts[0].upper(), parts[0].upper())
        two = name in ("CNOT", "CZ", "SWAP")
        need = 3 if two else 2
        if len(parts) < need:
            raise ToolboxError(f"Gate {i + 1} ('{gate}') needs {'two qubits' if two else 'a qubit'}.")
        try:
            qubits = [int(p) for p in parts[1:need]]
        except ValueError:
            raise ToolboxError(f"Gate {i + 1} ('{gate}'): qubits must be whole numbers.")
        if any(not 0 <= q < n for q in qubits) or len(set(qubits)) != len(qubits):
            raise ToolboxError(f"Gate {i + 1} ('{gate}'): qubits must be different and between 0 and {n - 1}.")
        if two:
            a, b = qubits
            if name == "SWAP":
                psi = np.swapaxes(psi, a, b)
                continue
            target = _gate_matrix("X" if name == "CNOT" else "Z")
            idx = [slice(None)] * n
            idx[a] = 1
            sub = psi[tuple(idx)]
            axis = b if b < a else b - 1
            sub = np.moveaxis(np.tensordot(target, sub, axes=([1], [axis])), 0, axis)
            psi = psi.copy()
            psi[tuple(idx)] = sub
        else:
            if name not in ("I", "H", "X", "Y", "Z", "S", "T", "SDAG", "TDAG", "RX", "RY", "RZ"):
                raise ToolboxError(f"Unknown gate '{parts[0]}'. Use H, X, Y, Z, S, T, SDAG, TDAG, RX, RY, RZ, CNOT, CZ, SWAP.")
            angle = float(sympy_number(parts[2], "angle")) if len(parts) > 2 else None
            psi = np.moveaxis(np.tensordot(_gate_matrix(name, angle), psi, axes=([1], [qubits[0]])), 0, qubits[0])
    return psi.reshape(-1)


@physics_operation("masters", "Quantum information", 'quantum_circuit(2, ["H 0", "CNOT 0 1"])')
def quantum_circuit(qubits, gates, shots=None, seed=None):
    """
    Simulate a quantum circuit exactly (state vector): one-qubit gates H, X, Y, Z, S, T, S†, T†, RX/RY/RZ(angle)
    and two-qubit CNOT, CZ, SWAP. "H 0" then "CNOT 0 1" makes the Bell state (|00⟩ + |11⟩)/√2. Optionally samples
    measurement outcomes.

    Inputs:
        qubits (int):        1-10 (qubit 0 is the leftmost in the labels).
        gates (list[str]):   In order, e.g. ["H 0", "CNOT 0 1", "RZ 1 pi/4"].
        shots (int | None):  Measurements to sample (1-100 000).
        seed (int | None):   Random seed for the samples.

    Returns:
        dict: {"amplitudes": {basis: [re, im]}, "probabilities": {basis: p}, "counts": {basis: n}}.
    """
    import numpy as np
    n = integer(qubits, "qubits", minimum=1, maximum=10)
    state = _run_circuit(n, gates)
    labels = [format(i, f"0{n}b") for i in range(2 ** n)]
    amps = {lab: [a.real, a.imag] for lab, a in zip(labels, state) if abs(a) > 1e-12}
    probs = {lab: abs(a) ** 2 for lab, a in zip(labels, state) if abs(a) ** 2 > 1e-12}
    result = {"amplitudes": amps, "probabilities": probs}
    if shots is not None:
        count = integer(shots, "shots", minimum=1, maximum=100_000)
        rng = np.random.default_rng(seed)
        p = np.abs(state) ** 2
        draws = rng.choice(len(state), size=count, p=p / p.sum())
        values, numbers = np.unique(draws, return_counts=True)
        result["counts"] = {labels[v]: int(c) for v, c in zip(values, numbers)}
    return tidy(result)


@physics_operation("masters", "Quantum information", 'entanglement_entropy(["1/sqrt(2)", 0, 0, "1/sqrt(2)"], [0])')
def entanglement_entropy(state, subsystem):
    """
    Entanglement of a pure state of several qubits: the von Neumann entropy of the reduced state of a subsystem,
    S = -Tr ρ_A log₂ ρ_A (0 for a product state, 1 bit for a Bell pair), with the Schmidt coefficients.

    Inputs:
        state (list):           Amplitudes of 2-10 qubits (2ⁿ entries; text like "1/sqrt(2)" allowed).
        subsystem (list[int]):  The qubits in part A, e.g. [0].

    Returns:
        dict: {"entropy (bits)", "Schmidt coefficients", "entangled", "maximal possible (bits)"}.
    """
    import numpy as np
    psi, n = _state(state)
    if n < 2:
        raise ToolboxError("Entanglement needs at least two qubits.")
    part = sorted({integer(q, "subsystem", minimum=0, maximum=n - 1) for q in (subsystem if isinstance(subsystem, (list, tuple)) else [subsystem])})
    if not part or len(part) == n:
        raise ToolboxError("The subsystem must contain some but not all of the qubits.")
    rest = [q for q in range(n) if q not in part]
    matrix = np.transpose(psi.reshape([2] * n), part + rest).reshape(2 ** len(part), -1)
    schmidt = np.linalg.svd(matrix, compute_uv=False)
    p = schmidt ** 2
    p = p[p > 1e-15]
    s = float(-np.sum(p * np.log2(p)))
    return tidy({"entropy (bits)": s, "Schmidt coefficients": schmidt[schmidt > 1e-12].tolist(), "entangled": s > 1e-9,
                 "maximal possible (bits)": min(len(part), len(rest))})


@physics_operation("masters", "Quantum information", 'chsh_inequality()')
def chsh_inequality(state=None, angles=(0, 90, 45, 135)):
    """
    The CHSH Bell test on two qubits: S = E(a, b) - E(a, b') + E(a', b) + E(a', b') for spin measurements in the
    x-z plane at angles a, a' (Alice) and b, b' (Bob). Local hidden variables give |S| ≤ 2; quantum mechanics
    reaches 2√2 ≈ 2.83 (Tsirelson's bound) for the Bell state with the default angles.

    Inputs:
        state (list | None):   Four amplitudes (default the Bell state (|00⟩ + |11⟩)/√2).
        angles (list[float]):  [a, a', b, b'] in degrees (default 0, 90, 45, 135).

    Returns:
        dict: {"S", "classical bound", "Tsirelson bound", "violates Bell inequality", "correlations"}.
    """
    import numpy as np
    psi, n = _state(state if state is not None else ["1/sqrt(2)", 0, 0, "1/sqrt(2)"])
    if n != 2:
        raise ToolboxError("The CHSH test needs a two-qubit state (4 amplitudes).")
    a, a2, b, b2 = [math.radians(x) for x in number_list(list(angles), "angles", minimum=4, maximum=4)]
    Z, X = np.array([[1, 0], [0, -1]]), np.array([[0, 1], [1, 0]])
    op = lambda t: math.cos(t) * Z + math.sin(t) * X                         # noqa: E731
    E = lambda s, t: float(np.real(np.vdot(psi, np.kron(op(s), op(t)) @ psi)))  # noqa: E731
    corr = {"E(a,b)": E(a, b), "E(a,b')": E(a, b2), "E(a',b)": E(a2, b), "E(a',b')": E(a2, b2)}
    s_value = corr["E(a,b)"] - corr["E(a,b')"] + corr["E(a',b)"] + corr["E(a',b')"]
    return tidy({"S": s_value, "classical bound": 2, "Tsirelson bound": 2 * math.sqrt(2),
                 "violates Bell inequality": abs(s_value) > 2 + 1e-9, "correlations": corr})


@physics_operation("masters", "Quantum information", 'grover_search(4, 11)')
def grover_search(qubits, marked, iterations=None):
    """
    Grover's search algorithm, simulated: finding one marked item among N = 2ⁿ takes about (π/4)√N oracle calls
    instead of N/2, with a success probability sin²((2k + 1)θ), sin θ = 1/√N.

    Inputs:
        qubits (int):              n, 1-10.
        marked (int):              The marked item, 0 to 2ⁿ - 1.
        iterations (int | None):   Grover steps (default the optimum ⌊(π/4)√N⌋).

    Returns:
        dict: {"items", "iterations", "success probability", "classical average queries", "most likely"}.
    """
    import numpy as np
    n = integer(qubits, "qubits", minimum=1, maximum=10)
    size = 2 ** n
    target = integer(marked, "marked", minimum=0, maximum=size - 1)
    k = integer(iterations, "iterations", minimum=0, maximum=10_000) if iterations is not None else \
        int(math.floor(math.pi / 4 * math.sqrt(size)))
    psi = np.full(size, 1 / math.sqrt(size))
    for _ in range(k):
        psi[target] *= -1                         # oracle
        psi = 2 * psi.mean() - psi                # inversion about the mean
    probs = psi ** 2
    return tidy({"items": size, "iterations": k, "success probability": float(probs[target]),
                 "classical average queries": size / 2, "most likely": format(int(np.argmax(probs)), f"0{n}b")})


@physics_operation("masters", "Quantum information", 'state_fidelity([1, 0], ["1/sqrt(2)", "1/sqrt(2)"])')
def state_fidelity(state_1, state_2):
    """
    Fidelity of two pure states F = |⟨ψ|φ⟩|² (1 = identical, 0 = orthogonal) and the trace distance √(1 - F).

    Inputs:
        state_1, state_2 (list): Amplitudes of the same length (normalised for you).

    Returns:
        dict: {"fidelity", "trace distance", "orthogonal"}.
    """
    import numpy as np
    a, n1 = _state(state_1, "state_1")
    b, n2 = _state(state_2, "state_2")
    if n1 != n2:
        raise ToolboxError("The two states must have the same number of qubits.")
    f = float(abs(np.vdot(a, b)) ** 2)
    return tidy({"fidelity": f, "trace distance": math.sqrt(max(1 - f, 0.0)), "orthogonal": f < 1e-12})


@physics_operation("masters", "Quantum information", 'repetition_code(0.01, 3)')
def repetition_code(error_probability, copies=3):
    """
    The simplest error-correcting code: store a bit as n copies and take a majority vote. The logical error rate
    Σ_{k > n/2} C(n, k) pᵏ (1-p)^(n-k) beats p when p < ½ (3 copies: 3p² - 2p³). The quantum version of this idea
    protects qubits against bit flips.

    Inputs:
        error_probability (float): p for each copy, 0 to 1.
        copies (int):              n, odd, 1-101.

    Returns:
        dict: {"logical error probability", "improvement factor", "helps"}.
    """
    p = number(error_probability, "error_probability")
    if not 0 <= p <= 1:
        raise ToolboxError("'error_probability' must be between 0 and 1.")
    n = integer(copies, "copies", minimum=1, maximum=101)
    if n % 2 == 0:
        raise ToolboxError("Use an odd number of copies so the vote cannot tie.")
    logical = sum(math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(n // 2 + 1, n + 1))
    return tidy({"logical error probability": logical, "improvement factor": p / logical if logical else "∞",
                 "helps": logical < p})


# ---------------------------------------------------------------------------- astrophysics

@physics_operation("masters", "Astrophysics", 'eddington_luminosity(10)')
def eddington_luminosity(solar_masses, opacity=None):
    """
    The Eddington luminosity L_E = 4πGMm_p c / σ_T (fully ionised hydrogen): brighter than this, radiation pressure
    blows away infalling gas - the limit on how fast stars and black holes can shine and grow.

    Inputs:
        solar_masses (float):    M in solar masses.
        opacity (float | None):  κ in m²/kg (default electron scattering σ_T/m_p ≈ 0.04).

    Returns:
        dict: {"Eddington luminosity (W)", "in solar luminosities"}.
    """
    m = positive(solar_masses, "solar_masses") * ASTRONOMY["M_sun"][0]
    kappa = positive(opacity, "opacity") if opacity is not None else value("sigma_T") / value("m_p")
    lum = 4 * math.pi * value("G") * m * value("c") / kappa
    return tidy({"Eddington luminosity (W)": lum, "in solar luminosities": lum / ASTRONOMY["L_sun"][0]})


@physics_operation("masters", "Astrophysics", 'jeans_mass(10, 1e10)')
def jeans_mass(temperature, number_density, mean_molecular_weight=2.33):
    """
    The Jeans mass M_J = (5kT/Gμm_H)^(3/2) (3/4πρ)^(1/2): a gas cloud heavier than this collapses under its own
    gravity to form stars (cold molecular clouds: tens of solar masses).

    Inputs:
        temperature (float):           K.
        number_density (float):        Particles per m³ (10¹⁰ m⁻³ = 10⁴ cm⁻³ in a dense core).
        mean_molecular_weight (float): μ (2.33 for molecular gas).

    Returns:
        dict: {"Jeans mass (kg)", "Jeans mass (solar masses)", "Jeans length (pc)", "free-fall time (years)"}.
    """
    t, n = positive(temperature, "temperature"), positive(number_density, "number_density")
    mu = positive(mean_molecular_weight, "mean_molecular_weight")
    G, kb, mh = value("G"), value("k_B"), value("m_p")
    rho = n * mu * mh
    mj = (5 * kb * t / (G * mu * mh)) ** 1.5 * (3 / (4 * math.pi * rho)) ** 0.5
    lj = math.sqrt(15 * kb * t / (4 * math.pi * G * mu * mh * rho))
    tff = math.sqrt(3 * math.pi / (32 * G * rho))
    return tidy({"Jeans mass (kg)": mj, "Jeans mass (solar masses)": mj / ASTRONOMY["M_sun"][0],
                 "Jeans length (pc)": lj / ASTRONOMY["pc"][0], "free-fall time (years)": tff / ASTRONOMY["year"][0]})


@physics_operation("masters", "Astrophysics", 'main_sequence_star(2)')
def main_sequence_star(solar_masses):
    """
    Rough scaling laws for main-sequence stars (good to a factor of about 2 between 0.5 and 20 M☉):
    L ≈ M^3.5, R ≈ M^0.8, lifetime ≈ 10 Gyr × M / L, surface temperature from L = 4πR²σT⁴.

    Inputs:
        solar_masses (float): M in solar masses.

    Returns:
        dict: {"luminosity (solar)", "radius (solar)", "lifetime (Gyr)", "surface temperature (K)", "colour"}.
    """
    m = positive(solar_masses, "solar_masses")
    lum, rad = m ** 3.5, m ** 0.8
    t = (lum * ASTRONOMY["L_sun"][0] / (4 * math.pi * (rad * ASTRONOMY["R_sun"][0]) ** 2 * value("sigma"))) ** 0.25
    colour = "blue" if t > 10000 else ("white" if t > 7500 else ("yellow-white" if t > 6000 else
                                                                  ("yellow" if t > 5200 else ("orange" if t > 3700 else "red"))))
    result = {"luminosity (solar)": lum, "radius (solar)": rad, "lifetime (Gyr)": 10 * m / lum,
              "surface temperature (K)": t, "colour": colour}
    if not 0.5 <= m <= 20:
        result["note"] = "outside 0.5-20 solar masses these simple power laws are poor"
    return tidy(result)


@physics_operation("masters", "Astrophysics", 'rotation_curve_mass(220, 8.2)')
def rotation_curve_mass(speed_km_s, radius_kpc):
    """
    Mass inside an orbit from a galaxy's rotation speed, M(<r) = v² r / G. Flat rotation curves (v constant far
    out) mean the enclosed mass keeps growing with r - the classic evidence for dark matter.

    Inputs:
        speed_km_s (float): Circular speed, km/s (the Sun: about 220-230).
        radius_kpc (float): Radius, kpc (the Sun: about 8.2).

    Returns:
        dict: {"enclosed mass (kg)", "enclosed mass (solar masses)", "orbital period (million years)"}.
    """
    v = positive(speed_km_s, "speed_km_s") * 1000
    r = positive(radius_kpc, "radius_kpc") * 1000 * ASTRONOMY["pc"][0]
    m = v * v * r / value("G")
    return tidy({"enclosed mass (kg)": m, "enclosed mass (solar masses)": m / ASTRONOMY["M_sun"][0],
                 "orbital period (million years)": 2 * math.pi * r / v / ASTRONOMY["year"][0] / 1e6})


@physics_operation("masters", "Astrophysics", 'lane_emden(3)')
def lane_emden(index):
    """
    The Lane-Emden equation of a polytropic star (P ∝ ρ^(1 + 1/n)), θ'' + (2/ξ)θ' + θⁿ = 0, solved numerically: the
    surface ξ₁, the mass constant -ξ₁²θ'(ξ₁) and the central-to-mean density ratio. n = 3 is the Eddington
    standard model of the Sun (ξ₁ = 6.897, ρ_c/ρ̄ = 54.2); n = 1.5 a fully convective star.

    Inputs:
        index (float): n, 0 ≤ n < 5.

    Returns:
        dict: {"surface xi1", "mass constant", "central / mean density"}.
    """
    from scipy.integrate import solve_ivp
    n = number(index, "index")
    if not 0 <= n < 5:
        raise ToolboxError("'index' must be from 0 up to (not including) 5 (n ≥ 5 has no surface).")
    start = 1e-6
    y0 = [1 - start ** 2 / 6, -start / 3]

    def rhs(xi, y):
        """
        The Lane-Emden equation as a first-order system.

        Inputs:
            xi (float):   ξ.
            y (list):     [θ, θ'].

        Returns:
            list[float]: [θ', θ''].
        """
        theta = max(y[0], 0.0)
        return [y[1], -theta ** n - 2 / xi * y[1]]

    surface = lambda xi, y: y[0]                                    # noqa: E731
    surface.terminal, surface.direction = True, -1
    sol = solve_ivp(rhs, (start, 50), y0, events=surface, rtol=1e-10, atol=1e-12, max_step=0.01)
    if not sol.t_events[0].size:
        raise ToolboxError("No surface found for this index.")
    xi1 = float(sol.t_events[0][0])
    dtheta = float(sol.y_events[0][0][1])
    return tidy({"surface xi1": xi1, "mass constant": -xi1 ** 2 * dtheta, "central / mean density": -xi1 / (3 * dtheta)}, 6)


# ---------------------------------------------------------------------------- plasma physics

@physics_operation("masters", "Plasma physics", 'plasma_parameters(1e20, 10000, magnetic_field=5)')
def plasma_parameters(electron_density, electron_temperature_ev, magnetic_field=None, ion_mass_u=2.014,
                      ion_temperature_ev=None):
    """
    The basic scales of a plasma: Debye length, electron plasma frequency, the plasma parameter (electrons in a
    Debye sphere - a plasma needs ≫ 1), and with a magnetic field the gyrofrequencies, Larmor radii, the beta
    ratio and the Alfvén speed. Default ions: deuterium.

    Inputs:
        electron_density (float):         n_e, per m³.
        electron_temperature_ev (float):  T_e, eV.
        magnetic_field (float | None):    B, T.
        ion_mass_u (float):               Ion mass, u (default 2.014, deuterium).
        ion_temperature_ev (float | None): T_i, eV (default T_e).

    Returns:
        dict: {"Debye length (m)", "plasma frequency (Hz)", "plasma parameter", "electron gyrofrequency (Hz)",
        "ion gyrofrequency (Hz)", "electron Larmor radius (m)", "ion Larmor radius (m)", "beta", "Alfvén speed (m/s)"}.
    """
    n, te = positive(electron_density, "electron_density"), positive(electron_temperature_ev, "electron_temperature_ev")
    ti = positive(ion_temperature_ev, "ion_temperature_ev") if ion_temperature_ev is not None else te
    e, me, eps = value("e"), value("m_e"), value("epsilon_0")
    mi = positive(ion_mass_u, "ion_mass_u") * value("u")
    debye = math.sqrt(eps * te * e / (n * e * e))
    result = {"Debye length (m)": debye, "plasma frequency (Hz)": math.sqrt(n * e * e / (eps * me)) / (2 * math.pi),
              "plasma parameter": 4 / 3 * math.pi * n * debye ** 3}
    if magnetic_field is not None:
        b = positive(magnetic_field, "magnetic_field")
        mu0 = value("mu_0")
        result.update({"electron gyrofrequency (Hz)": e * b / me / (2 * math.pi), "ion gyrofrequency (Hz)": e * b / mi / (2 * math.pi),
                       "electron Larmor radius (m)": math.sqrt(me * te * e) / (e * b),
                       "ion Larmor radius (m)": math.sqrt(mi * ti * e) / (e * b),
                       "beta": n * (te + ti) * e / (b * b / (2 * mu0)), "Alfvén speed (m/s)": b / math.sqrt(mu0 * n * mi)})
    return tidy(result)


@physics_operation("masters", "Plasma physics", 'lawson_criterion(1e20, 15, 3)')
def lawson_criterion(density, temperature_kev, confinement_time):
    """
    Lawson's criterion for deuterium-tritium fusion: ignition needs the triple product n T τ_E ≳ 3 × 10²¹ keV s/m³
    (near T ≈ 15 keV). Compares your plasma with that target.

    Inputs:
        density (float):          n, ions per m³.
        temperature_kev (float):  T, keV.
        confinement_time (float): τ_E, s.

    Returns:
        dict: {"triple product (keV s/m³)", "ignition target (keV s/m³)", "fraction of ignition", "ignites"}.
    """
    triple = positive(density, "density") * positive(temperature_kev, "temperature_kev") * positive(confinement_time,
                                                                                                    "confinement_time")
    target = 3e21
    return tidy({"triple product (keV s/m³)": triple, "ignition target (keV s/m³)": target,
                 "fraction of ignition": triple / target, "ignites": triple >= target})


# ---------------------------------------------------------------------------- nuclear and particle

@physics_operation("masters", "Nuclear and particle physics", 'breit_wigner(91.0, 91.1876, 2.4955)')
def breit_wigner(energy, mass, width, peak=1.0):
    """
    The relativistic Breit-Wigner shape of a resonance (an unstable particle such as the Z boson):
    σ(E) ∝ (M²Γ²) / ((E² - M²)² + M²Γ²), with the lifetime τ = ħ / Γ.

    Inputs:
        energy (float): E (or √s), GeV.
        mass (float):   M, GeV (Z: 91.1876).
        width (float):  Γ, GeV (Z: 2.4955).
        peak (float):   Height at E = M (default 1).

    Returns:
        dict: {"relative cross section", "lifetime (s)", "half-maximum range (GeV)"}.
    """
    e, m, g = positive(energy, "energy"), positive(mass, "mass"), positive(width, "width")
    shape = (m * g) ** 2 / ((e * e - m * m) ** 2 + (m * g) ** 2)
    return tidy({"relative cross section": positive(peak, "peak") * shape,
                 "lifetime (s)": value("hbar") / (g * 1e9 * _ev()), "half-maximum range (GeV)": [m - g / 2, m + g / 2]})


SHELL_ORDER = ["1s1/2", "1p3/2", "1p1/2", "1d5/2", "2s1/2", "1d3/2", "1f7/2", "2p3/2", "1f5/2", "2p1/2", "1g9/2",
               "1g7/2", "2d5/2", "2d3/2", "3s1/2", "1h11/2", "1h9/2", "2f7/2", "2f5/2", "3p3/2", "3p1/2", "1i13/2"]
MAGIC = [2, 8, 20, 28, 50, 82, 126]


@physics_operation("masters", "Nuclear and particle physics", 'nuclear_shell_model(9)')
def nuclear_shell_model(nucleons):
    """
    The nuclear shell model with spin-orbit coupling (Mayer and Jensen): fill the levels 1s½, 1p3/2, 1p½, 1d5/2 ...
    with protons (or neutrons). Gives the magic numbers 2, 8, 20, 28, 50, 82, 126, the level holding the last
    nucleon, and the predicted ground-state spin and parity of a nucleus with one odd nucleon (¹⁷O has 9
    neutrons: 5/2⁺; ²⁰⁹Bi has 83 protons: 9/2⁻).

    Inputs:
        nucleons (int): The number of protons or of neutrons (1-126).

    Returns:
        dict: {"last level", "spin", "parity", "magic", "filled levels"}.
    """
    count = integer(nucleons, "nucleons", minimum=1, maximum=126)
    filled, left, last = [], count, None
    for level in SHELL_ORDER:
        j = level.split("/")[0][2:]
        capacity = int(j) + 1
        take = min(capacity, left)
        last = level
        filled.append(f"{level}({take}/{capacity})")
        left -= take
        if left == 0:
            break
    l_letter = last[1]
    l_value = "spdfghi".index(l_letter)
    parity = "+" if l_value % 2 == 0 else "-"
    return {"last level": last, "spin": last[2:], "parity": parity, "magic": count in MAGIC, "filled levels": filled,
            "note": "the spin is the ground-state prediction when this number is odd (pairs couple to 0)"}


@physics_operation("masters", "Nuclear and particle physics", 'nuclear_size(208, 82)')
def nuclear_size(mass_number, charge=None, projectile_charge=2):
    """
    Size of a nucleus R = r₀ A^(1/3) (r₀ = 1.2 fm), its density (about 2.3 × 10¹⁷ kg/m³ for every nucleus) and the
    Coulomb barrier a charged projectile must climb to touch it.

    Inputs:
        mass_number (int):       A.
        charge (int | None):     Z of the nucleus (for the barrier).
        projectile_charge (int): z of the projectile (2 for alpha, 1 for a proton).

    Returns:
        dict: {"radius (fm)", "density (kg/m³)", "Coulomb barrier (MeV)"}.
    """
    a = integer(mass_number, "mass_number", minimum=1, maximum=300)
    r = 1.2 * a ** (1 / 3)
    density = a * value("u") / (4 / 3 * math.pi * (r * 1e-15) ** 3)
    result = {"radius (fm)": r, "density (kg/m³)": density}
    if charge is not None:
        z = integer(charge, "charge", minimum=1, maximum=a)
        zp = integer(projectile_charge, "projectile_charge", minimum=1, maximum=100)
        ap = {1: 1, 2: 4}.get(zp, 2 * zp)
        touch = r + 1.2 * ap ** (1 / 3)
        result["Coulomb barrier (MeV)"] = z * zp * value("alpha") * HBARC_MEV_FM / touch
    return tidy(result)


# ---------------------------------------------------------------------------- methods

@physics_operation("masters", "Methods", 'double_pendulum_chaos(120, 0, duration=20)')
def double_pendulum_chaos(angle_1, angle_2, duration=20.0, perturbation=1e-9, length=1.0, g=9.81):
    """
    Chaos in a double pendulum (equal masses and lengths): two runs whose starting angles differ by a tiny
    amount are integrated (RK45); their separation grows exponentially, e^(λt), for large swings - the estimate of
    the largest Lyapunov exponent λ - and stays small for gentle ones.

    Inputs:
        angle_1, angle_2 (float): Starting angles from the vertical, degrees.
        duration (float):         s (1-200).
        perturbation (float):     Difference in angle_1, radians (default 1e-9).
        length (float):           m.
        g (float):                m/s².

    Returns:
        dict: {"final separation (rad)", "Lyapunov estimate (1/s)", "chaotic", "energy drift"} - the drift is in
        units of m g l (a check of the integration).
    """
    import numpy as np
    from scipy.integrate import solve_ivp
    t_end = number(duration, "duration")
    if not 1 <= t_end <= 200:
        raise ToolboxError("'duration' must be between 1 and 200 s.")
    l_, gg, eps = positive(length, "length"), positive(g, "g"), positive(perturbation, "perturbation")

    def rhs(t, y):
        """
        Equations of motion of the equal-mass double pendulum.

        Inputs:
            t (float):  Time (unused).
            y (list):   [θ₁, θ₂, ω₁, ω₂].

        Returns:
            list[float]: The derivatives.
        """
        t1, t2, w1, w2 = y
        d = t1 - t2
        den = 3 - math.cos(2 * d)
        a1 = (-3 * gg * math.sin(t1) - gg * math.sin(t1 - 2 * t2) - 2 * math.sin(d) * (w2 * w2 * l_ + w1 * w1 * l_ * math.cos(d))) / (l_ * den)
        a2 = 2 * math.sin(d) * (2 * w1 * w1 * l_ + 2 * gg * math.cos(t1) + w2 * w2 * l_ * math.cos(d)) / (l_ * den)
        return [w1, w2, a1, a2]

    def energy(y):
        """
        Total energy per unit mass.

        Inputs:
            y (list): The state.

        Returns:
            float: Energy.
        """
        t1, t2, w1, w2 = y
        kinetic = 0.5 * l_ * l_ * (2 * w1 * w1 + w2 * w2 + 2 * w1 * w2 * math.cos(t1 - t2))
        return kinetic - gg * l_ * (2 * math.cos(t1) + math.cos(t2))

    start = [math.radians(number(angle_1, "angle_1")), math.radians(number(angle_2, "angle_2")), 0.0, 0.0]
    other = [start[0] + eps] + start[1:]
    times = np.linspace(0, t_end, 400)
    a = solve_ivp(rhs, (0, t_end), start, t_eval=times, rtol=1e-10, atol=1e-12)
    b = solve_ivp(rhs, (0, t_end), other, t_eval=times, rtol=1e-10, atol=1e-12)
    sep = np.sqrt(np.sum((a.y - b.y) ** 2, axis=0))
    grow = sep[sep < 1e-2]
    lam = float(np.log(grow[-1] / eps) / times[len(grow) - 1]) if len(grow) > 10 else float(np.log(sep[10] / eps) / times[10])
    drift = abs(energy(a.y[:, -1]) - energy(start)) / (gg * l_)          # relative to the energy scale m g l
    return tidy({"final separation (rad)": float(sep[-1]), "Lyapunov estimate (1/s)": lam, "chaotic": lam > 0.5,
                 "energy drift": drift}, 6)


@physics_operation("masters", "Methods", 'spin_matrices("3/2")')
def spin_matrices(spin):
    """
    The angular-momentum matrices J_x, J_y, J_z (units of ħ) of the spin-j representation of SU(2) - the group
    theory behind spin - with checks of [J_x, J_y] = i J_z and the Casimir J² = j(j+1).

    Inputs:
        spin (float | str): j = 1/2, 1, 3/2, ... (up to 10).

    Returns:
        dict: {"dimension", "Jz eigenvalues", "Jx", "Jy (imaginary part)", "commutator holds", "Casimir"}.
    """
    import numpy as np
    from fractions import Fraction
    j = Fraction(str(spin)) if isinstance(spin, str) else Fraction(spin).limit_denominator(2)
    if j <= 0 or (2 * j).denominator != 1 or j > 10:
        raise ToolboxError("'spin' must be a positive whole or half-integer up to 10.")
    jf = float(j)
    ms = [jf - k for k in range(int(2 * j) + 1)]
    dim = len(ms)
    jp = np.zeros((dim, dim))
    for k in range(1, dim):
        m = ms[k]
        jp[k - 1, k] = math.sqrt(jf * (jf + 1) - m * (m + 1))
    jx, jy, jz = (jp + jp.T) / 2, (jp - jp.T) / 2j, np.diag(ms)
    commutator = np.allclose(jx @ jy - jy @ jx, 1j * jz)
    casimir = jx @ jx + jy @ jy + jz @ jz
    return tidy({"dimension": dim, "Jz eigenvalues": ms, "Jx": jx.tolist(), "Jy (imaginary part)": np.imag(jy).tolist(),
                 "commutator holds": bool(commutator), "Casimir": float(np.real(casimir[0, 0])),
                 "j(j+1)": jf * (jf + 1)})


# ---------------------------------------------------------------------------- applied fields

@physics_operation("masters", "Applied fields", 'photon_attenuation(0.2, 5)')
def photon_attenuation(attenuation_coefficient, thickness, intensity=1.0):
    """
    X-ray and gamma-ray shielding (medical physics, radiation protection): I = I₀ e^(-μx), half-value layer
    ln 2 / μ and tenth-value layer ln 10 / μ.

    Inputs:
        attenuation_coefficient (float): μ, per cm (lead at 1 MeV about 0.77; water about 0.07).
        thickness (float):               x, cm.
        intensity (float):               I₀ (default 1).

    Returns:
        dict: {"transmitted intensity", "fraction transmitted", "half-value layer (cm)", "tenth-value layer (cm)"}.
    """
    mu, x = positive(attenuation_coefficient, "attenuation_coefficient"), positive(thickness, "thickness", allow_zero=True)
    frac = math.exp(-mu * x)
    return tidy({"transmitted intensity": positive(intensity, "intensity") * frac, "fraction transmitted": frac,
                 "half-value layer (cm)": math.log(2) / mu, "tenth-value layer (cm)": math.log(10) / mu})


@physics_operation("masters", "Applied fields", 'seismic_wave_speeds(50e9, 30e9, 2700)')
def seismic_wave_speeds(bulk_modulus, shear_modulus, density):
    """
    Seismic body waves (geophysics): P waves v_p = √((K + 4G/3)/ρ), S waves v_s = √(G/ρ) (none in a liquid - how
    the Earth's liquid outer core was found), their ratio, and the S-P time-to-distance factor for locating quakes.

    Inputs:
        bulk_modulus (float):  K, Pa.
        shear_modulus (float): G, Pa (0 for a liquid).
        density (float):       ρ, kg/m³.

    Returns:
        dict: {"P speed (m/s)", "S speed (m/s)", "vp/vs", "Poisson ratio", "distance per second of S-P delay (km)"}.
    """
    k, g, rho = positive(bulk_modulus, "bulk_modulus"), positive(shear_modulus, "shear_modulus", allow_zero=True), \
        positive(density, "density")
    vp, vs = math.sqrt((k + 4 * g / 3) / rho), math.sqrt(g / rho)
    result = {"P speed (m/s)": vp, "S speed (m/s)": vs}
    if vs > 0:
        result.update({"vp/vs": vp / vs, "Poisson ratio": (3 * k - 2 * g) / (2 * (3 * k + g)),
                       "distance per second of S-P delay (km)": vp * vs / (vp - vs) / 1000})
    else:
        result["note"] = "no S waves: a liquid has no shear strength"
    return tidy(result)


@physics_operation("masters", "Applied fields", 'mosfet_current(2.0, 0.7, 1.5, 2e-3)')
def mosfet_current(gate_voltage, threshold_voltage, drain_voltage, gain_factor):
    """
    An n-channel MOSFET (square-law model, semiconductor devices): off below threshold; triode region
    I_D = k[(V_GS - V_T)V_DS - V_DS²/2]; saturation I_D = (k/2)(V_GS - V_T)² once V_DS ≥ V_GS - V_T.

    Inputs:
        gate_voltage (float):      V_GS, V.
        threshold_voltage (float): V_T, V.
        drain_voltage (float):     V_DS, V (≥ 0).
        gain_factor (float):       k = μ C_ox W/L, A/V².

    Returns:
        dict: {"region", "drain current (A)", "transconductance (S)"}.
    """
    vgs, vt = number(gate_voltage, "gate_voltage"), number(threshold_voltage, "threshold_voltage")
    vds, k = positive(drain_voltage, "drain_voltage", allow_zero=True), positive(gain_factor, "gain_factor")
    over = vgs - vt
    if over <= 0:
        return {"region": "cut-off", "drain current (A)": 0.0, "transconductance (S)": 0.0}
    if vds < over:
        return tidy({"region": "triode (linear)", "drain current (A)": k * (over * vds - vds * vds / 2),
                     "transconductance (S)": k * vds})
    return tidy({"region": "saturation", "drain current (A)": k / 2 * over * over, "transconductance (S)": k * over})


@physics_operation("masters", "Applied fields", 'quantum_dot_energy(2.5e-9, 1.74, 0.13, 0.45, 10.6)')
def quantum_dot_energy(radius, band_gap, electron_mass, hole_mass, relative_permittivity):
    """
    Colour of a semiconductor quantum dot (Brus equation): E = E_g + (ħ²π²/2R²)(1/m_e* + 1/m_h*) - 1.786 e²/(4πε₀εᵣR).
    Smaller dots have bigger gaps and glow bluer. CdSe defaults: E_g 1.74 eV, m_e* 0.13, m_h* 0.45, εᵣ 10.6.

    Inputs:
        radius (float):                R, m.
        band_gap (float):              Bulk gap, eV.
        electron_mass (float):         m_e* in electron masses.
        hole_mass (float):             m_h* in electron masses.
        relative_permittivity (float): εᵣ.

    Returns:
        dict: {"gap (eV)", "confinement shift (eV)", "emission wavelength (nm)"}.
    """
    r, eg = positive(radius, "radius"), positive(band_gap, "band_gap")
    me, mh = positive(electron_mass, "electron_mass") * value("m_e"), positive(hole_mass, "hole_mass") * value("m_e")
    er = positive(relative_permittivity, "relative_permittivity")
    conf = value("hbar") ** 2 * math.pi ** 2 / (2 * r * r) * (1 / me + 1 / mh) / _ev()
    coulomb = 1.786 * value("e") ** 2 / (4 * math.pi * value("epsilon_0") * er * r) / _ev()
    gap = eg + conf - coulomb
    return tidy({"gap (eV)": gap, "confinement shift (eV)": conf, "emission wavelength (nm)": value("h") * value("c") / (gap * _ev()) * 1e9})
