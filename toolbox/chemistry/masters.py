"""
toolbox/chemistry/masters.py

Master's-level chemistry (the study roadmap's stage 5). Each group name below is a roadmap group:

Advanced organic:     hammett_equation, enantiomeric_excess, kinetic_isotope_effect
Advanced inorganic:   term_symbol, effective_magnetic_moment, catalytic_turnover, wade_rules
Advanced physical:    eyring_equation, eyring_fit, molecular_partition_function, butler_volmer, marcus_theory
Computational:        hartree_fock_minimal (STO-3G restricted Hartree-Fock for H₂ and HeH⁺, the Szabo-Ostlund
                      textbook example), lennard_jones, lj_molecular_dynamics
Advanced analytical:  exact_mass, mass_accuracy, unit_cell_d_spacing
Chemical biology:     pharmacokinetics, binding_free_energy, cheng_prusoff
Materials:            flory_huggins, nanoparticle_surface_atoms
Sustainability:       green_metrics, battery_capacity

Data: Hammett σ values (Hansch, Leo and Taft, Chem. Rev. 1991); STO-3G contraction coefficients (Hehre,
Stewart and Pople 1969); isotope masses from the periodictable package; constants from CODATA 2022.
"""

import math

from ..errors import ToolboxError
from ._base import chemistry_operation, integer, number, number_list, pick, positive, text, tidy, vector
from .formula import formula_mass, parse_formula, pretty_text

R = 8.314462618
F = 96485.33212
KB = 1.380649e-23
H = 6.62607015e-34
C_CM = 2.99792458e10          # speed of light in cm/s (for wavenumbers)
NA = 6.02214076e23
HARTREE_EV = 27.211386245988

HAMMETT_SIGMA = {"H": 0.0, "p-NO2": 0.78, "m-NO2": 0.71, "p-CN": 0.66, "m-CN": 0.56, "p-CF3": 0.54, "m-CF3": 0.43,
                 "p-COOH": 0.45, "p-COMe": 0.50, "p-Cl": 0.23, "m-Cl": 0.37, "p-Br": 0.23, "m-Br": 0.39, "p-I": 0.18,
                 "p-F": 0.06, "m-F": 0.34, "p-CH3": -0.17, "m-CH3": -0.07, "p-OCH3": -0.27, "m-OCH3": 0.12,
                 "p-OH": -0.37, "m-OH": 0.12, "p-NH2": -0.66, "m-NH2": -0.16, "p-NMe2": -0.83}


# ---------------------------------------------------------------------------- advanced organic

@chemistry_operation("masters", "Advanced organic", 'hammett_equation(2.26, "p-NO2", k0=1.0)')
def hammett_equation(rho, substituent=None, sigma=None, k0=1.0):
    """
    The Hammett equation log(k/k₀) = ρσ: how a substituent on a benzene ring changes a rate or equilibrium constant.
    σ > 0 for electron-withdrawing groups (p-NO₂ 0.78), σ < 0 for donating ones (p-OCH₃ -0.27); ρ > 0 means
    negative charge builds up in the transition state (ester hydrolysis ρ ≈ 2.3).

    Inputs:
        rho (float):                The reaction constant ρ.
        substituent (str | None):   For example "p-NO2", "m-Cl", "p-OCH3" (or give sigma).
        sigma (float | None):       Your own σ.
        k0 (float):                 k (or K) of the unsubstituted compound (default 1).

    Returns:
        dict: {"sigma", "log(k/k0)", "k", "relative rate", "substituent effect"}.
    """
    r = number(rho, "rho")
    if sigma is not None:
        s = number(sigma, "sigma")
        name = "your σ"
    else:
        key = text(substituent or "", "substituent").replace(" ", "")
        match = next((k for k in HAMMETT_SIGMA if k.lower() == key.lower()), None)
        if match is None:
            raise ToolboxError(f"No σ for '{substituent}'. Known: {', '.join(HAMMETT_SIGMA)} - or give sigma.")
        s, name = HAMMETT_SIGMA[match], match
    log_ratio = r * s
    effect = "electron-withdrawing" if s > 0 else ("electron-donating" if s < 0 else "none")
    return tidy({"substituent": name, "sigma": s, "log(k/k0)": log_ratio, "relative rate": 10 ** log_ratio,
                 "k": positive(k0, "k0") * 10 ** log_ratio, "substituent effect": effect}, 6)


@chemistry_operation("masters", "Advanced organic", 'enantiomeric_excess(major=95, minor=5)')
def enantiomeric_excess(major=None, minor=None, ee=None, observed_rotation=None, pure_rotation=None):
    """
    Enantiomeric excess, the measure of an asymmetric synthesis: ee = (major - minor)/(major + minor) × 100%,
    the enantiomer ratio, and from optical rotation the optical purity [α]_observed / [α]_pure.

    Inputs:
        major, minor (float | None):          Amounts (or peak areas) of the two enantiomers.
        ee (float | None):                    Or the ee in %.
        observed_rotation (float | None):     Measured specific rotation.
        pure_rotation (float | None):         Specific rotation of the pure enantiomer.

    Returns:
        dict: {"ee (%)", "major (%)", "minor (%)", "enantiomer ratio"}.
    """
    if major is not None and minor is not None:
        a, b = positive(major, "major", allow_zero=True), positive(minor, "minor", allow_zero=True)
        if a + b == 0:
            raise ToolboxError("The amounts cannot both be zero.")
        value = (a - b) / (a + b) * 100
    elif ee is not None:
        value = number(ee, "ee")
    elif observed_rotation is not None and pure_rotation is not None:
        p = number(pure_rotation, "pure_rotation")
        if p == 0:
            raise ToolboxError("'pure_rotation' cannot be zero.")
        value = number(observed_rotation, "observed_rotation") / p * 100
    else:
        raise ToolboxError("Give the two amounts, the ee, or the observed and pure rotations.")
    if not -100 <= value <= 100:
        raise ToolboxError("An ee must lie between -100% and 100%.")
    big = (100 + abs(value)) / 2
    return tidy({"ee (%)": abs(value), "major (%)": big, "minor (%)": 100 - big,
                 "enantiomer ratio": f"{big:.1f} : {100 - big:.1f}", "racemic": abs(value) < 1e-9}, 6)


@chemistry_operation("masters", "Advanced organic", 'kinetic_isotope_effect(2900)')
def kinetic_isotope_effect(stretch_wavenumber, temperature=298.15, partner_mass=12.0):
    """
    The primary kinetic isotope effect from zero-point energies: breaking an X-H bond in the rate-determining step
    is faster than X-D because the C-H zero-point energy is higher; k_H/k_D ≈ exp(hc(ν̃_H - ν̃_D)/2kT) with
    ν̃_D = ν̃_H √(μ_H/μ_D). About 7 for C-H at room temperature - a classic test of mechanism.

    Inputs:
        stretch_wavenumber (float): The X-H stretch, cm⁻¹ (C-H about 2900).
        temperature (float):        K.
        partner_mass (float):       Mass of X in u (12 for carbon).

    Returns:
        dict: {"X-D wavenumber (cm⁻¹)", "kH/kD", "zero-point energy difference (kJ/mol)"}.
    """
    nu = positive(stretch_wavenumber, "stretch_wavenumber")
    t, m = positive(temperature, "temperature"), positive(partner_mass, "partner_mass")
    mu_h, mu_d = m * 1.00782503 / (m + 1.00782503), m * 2.01410178 / (m + 2.01410178)
    nu_d = nu * math.sqrt(mu_h / mu_d)
    dzpe = H * C_CM * (nu - nu_d) / 2
    return tidy({"X-D wavenumber (cm⁻¹)": nu_d, "kH/kD": math.exp(dzpe / (KB * t)),
                 "zero-point energy difference (kJ/mol)": dzpe * NA / 1000}, 6)


# ---------------------------------------------------------------------------- advanced inorganic

@chemistry_operation("masters", "Advanced inorganic", 'term_symbol("d", 2)')
def term_symbol(subshell, electrons):
    """
    The ground-state term symbol ²ˢ⁺¹L_J of an open subshell by Hund's rules: maximum S, then maximum L, then
    J = |L - S| when less than half full and L + S when more (d² ³F₂, d⁵ ⁶S₅/₂, p⁴ ³P₂, f⁷ ⁸S₇/₂).

    Inputs:
        subshell (str):  "s", "p", "d" or "f".
        electrons (int): Electrons in it.

    Returns:
        dict: {"term symbol", "S", "L", "J", "unpaired electrons", "multiplicity"}.
    """
    kind = pick(("s", "p", "d", "f"), subshell, "subshell")
    l_value = "spdf".index(kind)
    capacity = 2 * (2 * l_value + 1)
    n = integer(electrons, "electrons", minimum=0, maximum=capacity)
    mls = list(range(l_value, -l_value - 1, -1))
    up = min(n, len(mls))
    down = n - up
    ml_total = sum(mls[:up]) + sum(mls[:down])
    s = (up - down) / 2
    big_l = abs(ml_total)
    if n == 0 or n == capacity:
        j = 0.0
    elif n < capacity / 2:
        j = abs(big_l - s)
    elif n > capacity / 2:
        j = big_l + s
    else:
        j = s if big_l == 0 else abs(big_l - s)
    letters = "SPDFGHIKLMNOQ"
    j_text = str(int(j)) if j == int(j) else f"{int(2 * j)}/2"
    return {"term symbol": f"{int(2 * s + 1)}{letters[big_l]}{j_text}", "S": s, "L": big_l, "J": j_text,
            "unpaired electrons": up - down, "multiplicity": int(2 * s + 1)}


@chemistry_operation("masters", "Advanced inorganic", 'effective_magnetic_moment(0.0146, 298)')
def effective_magnetic_moment(molar_susceptibility, temperature):
    """
    Effective magnetic moment from a measured molar susceptibility (Evans or Gouy method, cgs units):
    μ_eff = 2.828 √(χ_M T) μ_B, and the number of unpaired electrons it suggests (spin-only √(n(n+2))).

    Inputs:
        molar_susceptibility (float): χ_M, cm³/mol (diamagnetic correction already applied).
        temperature (float):          K.

    Returns:
        dict: {"μ_eff (BM)", "unpaired electrons (nearest)", "spin-only moments (BM)"}.
    """
    chi, t = positive(molar_susceptibility, "molar_susceptibility"), positive(temperature, "temperature")
    mu = 2.828 * math.sqrt(chi * t)
    n = max(range(0, 8), key=lambda k: -abs(math.sqrt(k * (k + 2)) - mu))
    return tidy({"μ_eff (BM)": mu, "unpaired electrons (nearest)": n,
                 "spin-only moments (BM)": {k: math.sqrt(k * (k + 2)) for k in range(0, 6)}}, 5)


@chemistry_operation("masters", "Advanced inorganic", 'catalytic_turnover(0.05, 1e-5, 2)')
def catalytic_turnover(product_moles, catalyst_moles, time_hours):
    """
    How productive a catalyst is: turnover number TON = mol product / mol catalyst (how many times each site works
    before dying) and turnover frequency TOF = TON / time.

    Inputs:
        product_moles (float):  mol of product.
        catalyst_moles (float): mol of catalyst (active sites).
        time_hours (float):     Reaction time, h.

    Returns:
        dict: {"TON", "TOF (1/h)", "TOF (1/s)", "catalyst loading (mol%)"}.
    """
    p, c, t = positive(product_moles, "product_moles"), positive(catalyst_moles, "catalyst_moles"), positive(time_hours, "time_hours")
    ton = p / c
    return tidy({"TON": ton, "TOF (1/h)": ton / t, "TOF (1/s)": ton / t / 3600, "catalyst loading (mol%)": c / p * 100}, 6)


@chemistry_operation("masters", "Advanced inorganic", 'wade_rules("B6H6^2-")')
def wade_rules(formula):
    """
    Wade's rules for borane and carborane clusters: count the skeletal electron pairs (each B-H gives 2 electrons,
    each C-H 3, each extra H 1, plus the negative charge); with n cluster atoms, n + 1 pairs is closo (a closed
    deltahedron), n + 2 nido, n + 3 arachno, n + 4 hypho. B₆H₆²⁻ closo octahedron, B₅H₉ nido, B₄H₁₀ arachno.

    Inputs:
        formula (str): A borane or carborane, e.g. "B6H6^2-", "B5H9", "B4H10", "C2B10H12".

    Returns:
        dict: {"cluster atoms", "skeletal electron pairs", "structure", "parent deltahedron vertices"}.
    """
    parsed = parse_formula(formula)
    counts, charge = parsed.counts, parsed.charge
    if set(counts) - {"B", "C", "H"} or "B" not in counts:
        raise ToolboxError("Give a borane or carborane made of B, C and H.")
    nb, nc, nh = counts.get("B", 0), counts.get("C", 0), counts.get("H", 0)
    n = nb + nc
    if nh < n:
        raise ToolboxError("Each cluster atom needs at least one hydrogen in this simple counting.")
    electrons = 2 * nb + 3 * nc + (nh - n) - charge
    if electrons % 2:
        raise ToolboxError("An odd number of skeletal electrons - check the formula and charge.")
    pairs = electrons // 2
    kinds = {n + 1: "closo", n + 2: "nido", n + 3: "arachno", n + 4: "hypho"}
    kind = kinds.get(pairs, "outside the closo-hypho series")
    return {"formula": pretty_text(formula), "cluster atoms": n, "skeletal electrons": electrons,
            "skeletal electron pairs": pairs, "structure": kind,
            "parent deltahedron vertices": pairs - 1 if kind != "outside the closo-hypho series" else None}


# ---------------------------------------------------------------------------- advanced physical

@chemistry_operation("masters", "Advanced physical", 'eyring_equation(80, -20, 298)')
def eyring_equation(activation_enthalpy, activation_entropy, temperature):
    """
    Transition-state theory (Eyring equation): k = (k_B T / h) e^(ΔS‡/R) e^(-ΔH‡/RT), with ΔG‡ = ΔH‡ - TΔS‡ and the
    half-life of a first-order reaction. A negative ΔS‡ points to an ordered, associative transition state.

    Inputs:
        activation_enthalpy (float): ΔH‡, kJ/mol.
        activation_entropy (float):  ΔS‡, J/(mol K).
        temperature (float):         K.

    Returns:
        dict: {"rate constant (1/s)", "ΔG‡ (kJ/mol)", "half-life (s)"}.
    """
    dh, ds, t = number(activation_enthalpy, "activation_enthalpy") * 1000, number(activation_entropy, "activation_entropy"), \
        positive(temperature, "temperature")
    k = KB * t / H * math.exp(ds / R) * math.exp(-dh / (R * t))
    return tidy({"rate constant (1/s)": k, "ΔG‡ (kJ/mol)": (dh - t * ds) / 1000, "half-life (s)": math.log(2) / k}, 6)


@chemistry_operation("masters", "Advanced physical", 'eyring_fit([298, 308, 318], [1.0e-4, 2.9e-4, 7.9e-4])')
def eyring_fit(temperatures, rate_constants):
    """
    Activation parameters from rate constants at several temperatures (Eyring plot): ln(k/T) = -ΔH‡/(RT) +
    ln(k_B/h) + ΔS‡/R, fitted as a straight line in 1/T.

    Inputs:
        temperatures (list[float]):   K (at least 2).
        rate_constants (list[float]): k at each temperature, 1/s.

    Returns:
        dict: {"ΔH‡ (kJ/mol)", "ΔS‡ (J/(mol K))", "ΔG‡ at 298 K (kJ/mol)", "R squared"}.
    """
    ts, ks = number_list(temperatures, "temperatures", minimum=2), number_list(rate_constants, "rate_constants", minimum=2)
    if len(ts) != len(ks) or any(v <= 0 for v in ts + ks):
        raise ToolboxError("Give matching lists of positive temperatures and rate constants.")
    x = [1 / t for t in ts]
    y = [math.log(k / t) for k, t in zip(ks, ts)]
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    if sxx == 0:
        raise ToolboxError("The temperatures must differ.")
    slope = sum((a - mx) * (b - my) for a, b in zip(x, y)) / sxx
    intercept = my - slope * mx
    ss_tot = sum((b - my) ** 2 for b in y)
    ss_res = sum((b - (slope * a + intercept)) ** 2 for a, b in zip(x, y))
    dh = -slope * R
    ds = (intercept - math.log(KB / H)) * R
    return tidy({"ΔH‡ (kJ/mol)": dh / 1000, "ΔS‡ (J/(mol K))": ds, "ΔG‡ at 298 K (kJ/mol)": (dh - 298.15 * ds) / 1000,
                 "R squared": 1 - ss_res / ss_tot if ss_tot else 1.0}, 6)


@chemistry_operation("masters", "Advanced physical", 'molecular_partition_function(28.0, 298.15, rotational_constant=1.998, '
                                                     'vibrations=[2358.6], symmetry=2)')
def molecular_partition_function(molar_mass, temperature, rotational_constant=None, vibrations=None, symmetry=1,
                                 pressure=1.0e5):
    """
    Molecular partition functions of an ideal gas (statistical thermodynamics): translational q_t = V/Λ³ at the
    standard pressure, rotational q_r = kT/(σ h c B) for a linear molecule, vibrational q_v = Π 1/(1 - e^(-hcν̃/kT)),
    and the translational entropy from the Sackur-Tetrode equation. N₂ at 298 K: q_r ≈ 52, q_v ≈ 1.

    Inputs:
        molar_mass (float):                 g/mol.
        temperature (float):                K.
        rotational_constant (float | None): B, cm⁻¹ (linear molecules).
        vibrations (list[float] | None):    Vibrational wavenumbers, cm⁻¹.
        symmetry (int):                     Symmetry number σ (2 for homonuclear diatomics).
        pressure (float):                   Pa (default 1 bar).

    Returns:
        dict: {"thermal wavelength (m)", "translational q", "rotational q", "vibrational q", "molar translational
        entropy (J/(mol K))", "molar rotational entropy (J/(mol K))"}.
    """
    m = positive(molar_mass, "molar_mass") / 1000 / NA
    t, p = positive(temperature, "temperature"), positive(pressure, "pressure")
    lam = H / math.sqrt(2 * math.pi * m * KB * t)
    volume = KB * t / p
    qt = volume / lam ** 3
    result = {"thermal wavelength (m)": lam, "translational q": qt,
              "molar translational entropy (J/(mol K))": R * (math.log(qt) + 2.5)}
    if rotational_constant is not None:
        sigma = integer(symmetry, "symmetry", minimum=1, maximum=24)
        qr = KB * t / (sigma * H * C_CM * positive(rotational_constant, "rotational_constant"))
        result.update({"rotational q": qr, "molar rotational entropy (J/(mol K))": R * (math.log(qr) + 1)})
    if vibrations:
        qv = 1.0
        for nu in number_list(vibrations, "vibrations", maximum=300):
            x = H * C_CM * positive(nu, "vibration") / (KB * t)
            qv *= 1 / (1 - math.exp(-x))
        result["vibrational q"] = qv
    return tidy(result, 6)


@chemistry_operation("masters", "Advanced physical", 'butler_volmer(1e-3, 0.1)')
def butler_volmer(exchange_current, overpotential, alpha=0.5, temperature=298.15, electrons=1):
    """
    Electrode kinetics (Butler-Volmer): j = j₀[e^(α_a n F η/RT) - e^(-α_c n F η/RT)] with α_c = 1 - α_a; at large
    overpotentials it becomes the Tafel line, slope 2.303RT/(αnF) ≈ 118 mV per decade for α = 0.5.

    Inputs:
        exchange_current (float): j₀ (A/cm², or any unit - j comes out in the same).
        overpotential (float):    η, V.
        alpha (float):            Anodic transfer coefficient α_a (0-1, default 0.5).
        temperature (float):      K.
        electrons (int):          n (default 1).

    Returns:
        dict: {"current density", "anodic part", "cathodic part", "Tafel slope (mV/decade)"}.
    """
    j0, eta = positive(exchange_current, "exchange_current"), number(overpotential, "overpotential")
    a = number(alpha, "alpha")
    if not 0 < a < 1:
        raise ToolboxError("'alpha' must be between 0 and 1.")
    t = positive(temperature, "temperature")
    n = integer(electrons, "electrons", minimum=1, maximum=10)
    f = n * F / (R * t)
    if abs(f * eta) > 600:
        raise ToolboxError("That overpotential is too large for this model.")
    anodic, cathodic = j0 * math.exp(a * f * eta), j0 * math.exp(-(1 - a) * f * eta)
    return tidy({"current density": anodic - cathodic, "anodic part": anodic, "cathodic part": -cathodic,
                 "Tafel slope (mV/decade)": 2.303 * R * t / (a * n * F) * 1000}, 6)


@chemistry_operation("masters", "Advanced physical", 'marcus_theory(1.0, -0.5)')
def marcus_theory(reorganisation_energy, driving_force, temperature=298.15):
    """
    Marcus theory of electron transfer: the activation energy ΔG‡ = (λ + ΔG°)²/4λ. Making the reaction more downhill
    speeds it up until -ΔG° = λ (activationless); beyond that it slows again - the Marcus inverted region.

    Inputs:
        reorganisation_energy (float): λ, eV.
        driving_force (float):         ΔG°, eV (negative = downhill).
        temperature (float):           K.

    Returns:
        dict: {"activation energy (eV)", "relative rate", "region"}.
    """
    lam, dg = positive(reorganisation_energy, "reorganisation_energy"), number(driving_force, "driving_force")
    t = positive(temperature, "temperature")
    act = (lam + dg) ** 2 / (4 * lam)
    kt = KB * t / 1.602176634e-19
    region = "normal" if -dg < lam else ("activationless" if math.isclose(-dg, lam) else "inverted")
    return tidy({"activation energy (eV)": act, "relative rate": math.exp(-act / kt), "region": region}, 6)


# ---------------------------------------------------------------------------- computational

STO3G_ALPHA = [0.109818, 0.405771, 2.22766]
STO3G_D = [0.444635, 0.535328, 0.154329]


def _boys0(t):
    """
    The Boys function F₀(t) used in Gaussian integrals.

    Inputs:
        t (float): The argument (≥ 0).

    Returns:
        float: F₀(t).
    """
    return 1.0 if t < 1e-10 else 0.5 * math.sqrt(math.pi / t) * math.erf(math.sqrt(t))


def _rhf_two_centre(zeta_a, zeta_b, charge_a, charge_b, distance, max_iterations=100):
    """
    Restricted Hartree-Fock for two electrons on two atoms, each with one STO-3G 1s function.

    Inputs:
        zeta_a, zeta_b (float):   Slater exponents.
        charge_a, charge_b (int): Nuclear charges.
        distance (float):         Bond length, bohr.
        max_iterations (int):     SCF iterations allowed.

    Returns:
        dict: Energies, orbital energies and iterations.
    """
    import numpy as np
    centres = [0.0, distance]
    zetas = [zeta_a, zeta_b]
    charges = [charge_a, charge_b]
    basis = []
    for c, z in zip(centres, zetas):
        prims = [(a * z * z, d * (2 * a * z * z / math.pi) ** 0.75) for a, d in zip(STO3G_ALPHA, STO3G_D)]
        basis.append((c, prims))
    n = 2
    S, T, V = np.zeros((n, n)), np.zeros((n, n)), np.zeros((n, n))
    for i, (ci, pi) in enumerate(basis):
        for j, (cj, pj) in enumerate(basis):
            for a, da in pi:
                for b, db in pj:
                    p = a + b
                    rab2 = (ci - cj) ** 2
                    pref = da * db * (math.pi / p) ** 1.5 * math.exp(-a * b / p * rab2)
                    S[i, j] += pref
                    T[i, j] += pref * a * b / p * (3 - 2 * a * b / p * rab2)
                    centre_p = (a * ci + b * cj) / p
                    for cc, zc in zip(centres, charges):
                        V[i, j] += -da * db * 2 * math.pi / p * zc * math.exp(-a * b / p * rab2) * _boys0(p * (centre_p - cc) ** 2)
    eri = np.zeros((n, n, n, n))
    for i in range(n):
        for j in range(n):
            for k in range(n):
                for l_ in range(n):
                    total = 0.0
                    for a, da in basis[i][1]:
                        for b, db in basis[j][1]:
                            for c, dc in basis[k][1]:
                                for d, dd in basis[l_][1]:
                                    p, q = a + b, c + d
                                    pc = (a * basis[i][0] + b * basis[j][0]) / p
                                    qc = (c * basis[k][0] + d * basis[l_][0]) / q
                                    total += da * db * dc * dd * 2 * math.pi ** 2.5 / (p * q * math.sqrt(p + q)) * math.exp(
                                        -a * b / p * (basis[i][0] - basis[j][0]) ** 2 - c * d / q * (basis[k][0] - basis[l_][0]) ** 2) \
                                        * _boys0(p * q / (p + q) * (pc - qc) ** 2)
                    eri[i, j, k, l_] = total
    hcore = T + V
    vals, vecs = np.linalg.eigh(S)
    X = vecs @ np.diag(vals ** -0.5) @ vecs.T
    P = np.zeros((n, n))
    energy_old = 0.0
    for iteration in range(1, max_iterations + 1):
        # G_ij = Σ_kl P_kl [(ij|lk) - ½(ik|lj)]  (chemists' notation: eri[i, j, k, l] = (ij|kl))
        G = np.einsum("kl,ijlk->ij", P, eri) - 0.5 * np.einsum("kl,iklj->ij", P, eri)
        Fm = hcore + G
        e_orb, Cp = np.linalg.eigh(X.T @ Fm @ X)
        Cm = X @ Cp
        P = 2 * np.outer(Cm[:, 0], Cm[:, 0])
        energy = 0.5 * np.sum(P * (hcore + Fm))
        if abs(energy - energy_old) < 1e-11 and iteration > 1:
            break
        energy_old = energy
    nuclear = charge_a * charge_b / distance
    return {"electronic energy (hartree)": float(energy), "nuclear repulsion (hartree)": nuclear,
            "total energy (hartree)": float(energy) + nuclear, "orbital energies (hartree)": e_orb.tolist(),
            "SCF iterations": iteration, "overlap": float(S[0, 1])}


@chemistry_operation("masters", "Computational", 'hartree_fock_minimal("H2")')
def hartree_fock_minimal(molecule="H2", bond_length=None):
    """
    A real Hartree-Fock calculation: restricted HF with a minimal STO-3G basis (one contracted Gaussian 1s function
    per atom), all integrals worked out analytically and the Roothaan equations iterated to self-consistency - the
    textbook example of Szabo and Ostlund. H₂ at 1.4 bohr: -1.1167 hartree; HeH⁺ at 1.4632 bohr: -2.8607.

    Inputs:
        molecule (str):             "H2" or "HeH+".
        bond_length (float | None): bohr (default 1.4 for H₂, 1.4632 for HeH⁺).

    Returns:
        dict: {"total energy (hartree)", "total energy (eV)", "electronic energy (hartree)", "nuclear repulsion
        (hartree)", "orbital energies (hartree)", "SCF iterations", "basis"}.
    """
    key = text(molecule, "molecule").replace(" ", "")
    if key in ("H2", "h2"):
        za, zb, qa, qb, default = 1.24, 1.24, 1, 1, 1.4
    elif key in ("HeH+", "heh+", "HeH^+"):
        za, zb, qa, qb, default = 2.0925, 1.24, 2, 1, 1.4632
    else:
        raise ToolboxError("This minimal Hartree-Fock handles two-electron molecules: H2 or HeH+.")
    r = positive(bond_length, "bond_length") if bond_length is not None else default
    if r > 20:
        raise ToolboxError("Keep the bond length below 20 bohr.")
    result = _rhf_two_centre(za, zb, qa, qb, r)
    result.update({"molecule": key, "bond length (bohr)": r, "total energy (eV)": result["total energy (hartree)"] * HARTREE_EV,
                   "basis": "STO-3G (Slater exponents 1.24 for H, 2.0925 for He)"})
    return tidy(result, 8)


@chemistry_operation("masters", "Computational", 'lennard_jones(3.4e-10, 0.997, 3.82e-10)')
def lennard_jones(sigma, epsilon, distance):
    """
    The Lennard-Jones potential of molecular mechanics, V(r) = 4ε[(σ/r)¹² - (σ/r)⁶]: the energy and force between two
    atoms, with the minimum at r = 2^(1/6) σ where V = -ε. Argon: σ = 3.40 Å, ε = 0.997 kJ/mol.

    Inputs:
        sigma (float):    σ (any length unit).
        epsilon (float):  ε (any energy unit).
        distance (float): r (same unit as σ).

    Returns:
        dict: {"energy", "force", "minimum distance", "attractive"}.
    """
    s, e, r = positive(sigma, "sigma"), positive(epsilon, "epsilon"), positive(distance, "distance")
    x = (s / r) ** 6
    return tidy({"energy": 4 * e * (x * x - x), "force": 24 * e / r * (2 * x * x - x), "minimum distance": 2 ** (1 / 6) * s,
                 "attractive": r > 2 ** (1 / 6) * s}, 6)


@chemistry_operation("masters", "Computational", 'lj_molecular_dynamics(4, density=0.8, temperature=1.0, steps=500, seed=1)')
def lj_molecular_dynamics(cells=4, density=0.8, temperature=1.0, steps=1000, time_step=0.004, seed=None):
    """
    Molecular dynamics of a Lennard-Jones fluid (argon-like, reduced units σ = ε = m = 1): atoms start on a cubic
    lattice with random velocities, move by velocity Verlet with periodic boundaries and a 2.5σ cut-off; reports the
    temperature, pressure (virial) and how well total energy is conserved - the heart of every MD code.

    Inputs:
        cells (int):          The lattice is cells³ atoms (2-6, so 8-216 atoms).
        density (float):      Reduced density ρσ³ (0.05-1.2).
        temperature (float):  Starting reduced temperature kT/ε.
        steps (int):          Time steps (10-20 000).
        time_step (float):    Reduced time step (default 0.004).
        seed (int | None):    Random seed.

    Returns:
        dict: {"atoms", "box length", "mean temperature", "mean pressure", "mean potential energy per atom",
        "energy drift per atom", "argon units"}.
    """
    import numpy as np
    k = integer(cells, "cells", minimum=2, maximum=6)
    rho = number(density, "density")
    if not 0.05 <= rho <= 1.2:
        raise ToolboxError("'density' must be between 0.05 and 1.2.")
    t0 = positive(temperature, "temperature")
    n_steps = integer(steps, "steps", minimum=10, maximum=20_000)
    dt = positive(time_step, "time_step")
    if dt > 0.02:
        raise ToolboxError("'time_step' must be at most 0.02.")
    n = k ** 3
    box = (n / rho) ** (1 / 3)
    grid = np.array([[i, j, l_] for i in range(k) for j in range(k) for l_ in range(k)], dtype=float)
    pos = (grid + 0.5) * box / k
    rng = np.random.default_rng(seed)
    vel = rng.normal(0, math.sqrt(t0), (n, 3))
    vel -= vel.mean(axis=0)
    rc = min(2.5, box / 2)
    shift = 4 * (rc ** -12 - rc ** -6)

    def forces(r):
        """
        Lennard-Jones forces, potential energy and virial with minimum image and a shifted cut-off.

        Inputs:
            r (numpy array): Positions (n, 3).

        Returns:
            tuple: (forces, potential energy, virial).
        """
        d = r[:, None, :] - r[None, :, :]
        d -= box * np.round(d / box)
        r2 = (d ** 2).sum(axis=2)
        np.fill_diagonal(r2, np.inf)
        inside = r2 < rc * rc
        inv6 = np.where(inside, 1 / r2 ** 3, 0.0)
        pot = np.where(inside, 4 * (inv6 ** 2 - inv6) - shift, 0.0).sum() / 2
        fmag = np.where(inside, 24 * (2 * inv6 ** 2 - inv6) / r2, 0.0)
        f = (fmag[:, :, None] * d).sum(axis=1)
        virial = (fmag * np.where(inside, r2, 0.0)).sum() / 2      # r2 is inf on the diagonal: 0 * inf would be NaN
        return f, pot, virial

    f, pot, vir = forces(pos)
    energies, temps, pressures, pots = [], [], [], []
    for step in range(n_steps):
        vel += 0.5 * dt * f
        pos = (pos + dt * vel) % box
        f, pot, vir = forces(pos)
        vel += 0.5 * dt * f
        kin = 0.5 * (vel ** 2).sum()
        temp = 2 * kin / (3 * (n - 1))
        energies.append((kin + pot) / n)
        temps.append(temp)
        pots.append(pot / n)
        pressures.append(rho * temp + vir / (3 * box ** 3))
    half = n_steps // 2
    return tidy({"atoms": n, "box length": box, "mean temperature": float(np.mean(temps[half:])),
                 "mean pressure": float(np.mean(pressures[half:])), "mean potential energy per atom": float(np.mean(pots[half:])),
                 "energy drift per atom": float(abs(energies[-1] - energies[0])),
                 "argon units": "σ = 3.40 Å, ε/k = 120 K, time unit 2.16 ps"}, 6)


# ---------------------------------------------------------------------------- advanced analytical

ADDUCTS = {"M": 0.0, "[M+H]+": 1.007276467, "[M+Na]+": 22.989218, "[M+K]+": 38.963158, "[M+NH4]+": 18.033823,
           "[M-H]-": -1.007276467, "[M+Cl]-": 34.969402, "M+.": -0.000548580, "M-.": 0.000548580}


@chemistry_operation("masters", "Advanced analytical", 'exact_mass("C6H12O6", "[M+Na]+")')
def exact_mass(formula, adduct="M"):
    """
    The monoisotopic (exact) mass of a molecule from its most abundant isotopes, and the m/z of a common ion
    in high-resolution mass spectrometry ([M+H]⁺, [M+Na]⁺, [M-H]⁻ ...). Glucose: 180.0634; [M+Na]⁺ 203.0526.

    Inputs:
        formula (str): The neutral molecule.
        adduct (str):  "M", "[M+H]+", "[M+Na]+", "[M+K]+", "[M+NH4]+", "[M-H]-", "[M+Cl]-", "M+.", "M-.".

    Returns:
        dict: {"formula", "monoisotopic mass", "ion", "m/z", "average molar mass"}.
    """
    from .elements import _periodictable
    pt = _periodictable()
    if pt is None:
        raise ToolboxError("Exact masses need the 'periodictable' package.")
    counts = parse_formula(formula).counts
    key = text(adduct, "adduct").replace(" ", "")
    if key not in ADDUCTS:
        raise ToolboxError(f"Unknown adduct '{adduct}'. Known: {', '.join(ADDUCTS)}.")
    mono = 0.0
    for el, n in counts.items():
        isotopes = [(float(i.abundance), float(i.mass)) for i in getattr(pt, el) if i.abundance]
        if not isotopes:
            raise ToolboxError(f"{el} has no stable isotope.")
        mono += max(isotopes)[1] * n
    return tidy({"formula": pretty_text(formula), "monoisotopic mass": mono, "ion": key, "m/z": mono + ADDUCTS[key],
                 "average molar mass": formula_mass(counts)}, 9)


@chemistry_operation("masters", "Advanced analytical", 'mass_accuracy(203.0524, 203.05261)')
def mass_accuracy(measured, theoretical):
    """
    Mass accuracy of a high-resolution measurement in parts per million, (measured - theoretical)/theoretical × 10⁶;
    within about 5 ppm usually confirms an elemental formula.

    Inputs:
        measured (float):    m/z measured.
        theoretical (float): m/z calculated.

    Returns:
        dict: {"error (ppm)", "error (mDa)", "within 5 ppm"}.
    """
    m, t = positive(measured, "measured"), positive(theoretical, "theoretical")
    ppm = (m - t) / t * 1e6
    return tidy({"error (ppm)": ppm, "error (mDa)": (m - t) * 1000, "within 5 ppm": abs(ppm) <= 5}, 6)


@chemistry_operation("masters", "Advanced analytical", 'unit_cell_d_spacing("tetragonal", 1, 1, 0, a=4.59, c=2.96)')
def unit_cell_d_spacing(system, h, k, l, a, b=None, c=None):
    """
    Spacing of the (hkl) planes in X-ray crystallography for cubic 1/d² = (h²+k²+l²)/a², tetragonal
    (h²+k²)/a² + l²/c², orthorhombic h²/a² + k²/b² + l²/c² and hexagonal (4/3)(h²+hk+k²)/a² + l²/c² cells.

    Inputs:
        system (str):     "cubic", "tetragonal", "orthorhombic" or "hexagonal".
        h, k, l (int):    Miller indices.
        a, b, c (float):  Cell lengths (Å or any unit; b for orthorhombic, c for the non-cubic systems).

    Returns:
        dict: {"d spacing", "1/d²"}.
    """
    kind = pick(("cubic", "tetragonal", "orthorhombic", "hexagonal"), system, "system")
    hh, kk, ll = integer(h, "h"), integer(k, "k"), integer(l, "l")
    if hh == kk == ll == 0:
        raise ToolboxError("Miller indices cannot all be zero.")
    aa = positive(a, "a")
    if kind == "cubic":
        inv = (hh * hh + kk * kk + ll * ll) / aa ** 2
    elif kind == "tetragonal":
        inv = (hh * hh + kk * kk) / aa ** 2 + ll * ll / positive(c, "c") ** 2
    elif kind == "orthorhombic":
        inv = hh * hh / aa ** 2 + kk * kk / positive(b, "b") ** 2 + ll * ll / positive(c, "c") ** 2
    else:
        inv = 4 / 3 * (hh * hh + hh * kk + kk * kk) / aa ** 2 + ll * ll / positive(c, "c") ** 2
    return tidy({"d spacing": 1 / math.sqrt(inv), "1/d²": inv}, 7)


# ---------------------------------------------------------------------------- chemical biology

@chemistry_operation("masters", "Chemical biology", 'pharmacokinetics(500, 40, half_life=6, time=24, interval=8)')
def pharmacokinetics(dose, volume, half_life=None, elimination_rate=None, time=0.0, interval=None, doses=None):
    """
    One-compartment pharmacokinetics after intravenous doses: C(t) = (Dose/V) e^(-kt) with k = ln 2 / t½, clearance
    k V, the area under the curve Dose/(kV), and for repeated doses every τ hours the concentration by superposition
    and the steady-state peak and trough (Dose/V)/(1 - e^(-kτ)) and that × e^(-kτ).

    Inputs:
        dose (float):                    mg per dose.
        volume (float):                  Volume of distribution, L.
        half_life (float | None):        h (or elimination_rate).
        elimination_rate (float | None): k, 1/h.
        time (float):                    h after the first dose.
        interval (float | None):         τ, h between doses.
        doses (int | None):              Number of doses given so far (default: all doses due by that time).

    Returns:
        dict: {"concentration (mg/L)", "elimination rate (1/h)", "clearance (L/h)", "AUC per dose (mg h/L)",
        "steady-state peak (mg/L)", "steady-state trough (mg/L)", "time to steady state (h)"}.
    """
    d, v = positive(dose, "dose"), positive(volume, "volume")
    if (half_life is None) == (elimination_rate is None):
        raise ToolboxError("Give the half-life or the elimination rate (one of them).")
    k = math.log(2) / positive(half_life, "half_life") if half_life is not None else positive(elimination_rate, "elimination_rate")
    t = positive(time, "time", allow_zero=True)
    c0 = d / v
    result = {"elimination rate (1/h)": k, "clearance (L/h)": k * v, "AUC per dose (mg h/L)": d / (k * v)}
    if interval is None:
        result["concentration (mg/L)"] = c0 * math.exp(-k * t)
    else:
        tau = positive(interval, "interval")
        given = integer(doses, "doses", minimum=1) if doses is not None else int(t // tau) + 1
        conc = sum(c0 * math.exp(-k * (t - i * tau)) for i in range(given) if t >= i * tau)
        peak = c0 / (1 - math.exp(-k * tau))
        result.update({"concentration (mg/L)": conc, "doses given": given, "steady-state peak (mg/L)": peak,
                       "steady-state trough (mg/L)": peak * math.exp(-k * tau),
                       "time to steady state (h)": 5 * math.log(2) / k})
    return tidy(result, 6)


@chemistry_operation("masters", "Chemical biology", 'binding_free_energy(kd=1e-9)')
def binding_free_energy(kd=None, delta_g=None, temperature=298.15):
    """
    Binding strength in drug design: ΔG = RT ln K_d (more negative = tighter); every 1.36 kcal/mol (5.7 kJ/mol) is a
    tenfold change in K_d at 25 °C. Give K_d or ΔG.

    Inputs:
        kd (float | None):       Dissociation constant, mol/L.
        delta_g (float | None):  ΔG of binding, kJ/mol.
        temperature (float):     K.

    Returns:
        dict: {"Kd (M)", "ΔG (kJ/mol)", "ΔG (kcal/mol)", "pKd"}.
    """
    t = positive(temperature, "temperature")
    if (kd is None) == (delta_g is None):
        raise ToolboxError("Give Kd or ΔG (one of them).")
    if kd is not None:
        k = positive(kd, "kd")
        g = R * t * math.log(k) / 1000
    else:
        g = number(delta_g, "delta_g")
        k = math.exp(g * 1000 / (R * t))
    return tidy({"Kd (M)": k, "ΔG (kJ/mol)": g, "ΔG (kcal/mol)": g / 4.184, "pKd": -math.log10(k)}, 6)


@chemistry_operation("masters", "Chemical biology", 'cheng_prusoff(50e-9, 10e-6, 5e-6)')
def cheng_prusoff(ic50, substrate, km):
    """
    The Cheng-Prusoff equation turns an IC₅₀ measured for a competitive inhibitor into its inhibition constant:
    K_i = IC₅₀ / (1 + [S]/K_m) - IC₅₀ depends on the assay, K_i does not.

    Inputs:
        ic50 (float):      IC₅₀, mol/L.
        substrate (float): [S] in the assay, mol/L.
        km (float):        K_m of the substrate, mol/L.

    Returns:
        dict: {"Ki (M)", "pKi"}.
    """
    ki = positive(ic50, "ic50") / (1 + positive(substrate, "substrate", allow_zero=True) / positive(km, "km"))
    return tidy({"Ki (M)": ki, "pKi": -math.log10(ki)}, 6)


# ---------------------------------------------------------------------------- materials

@chemistry_operation("masters", "Materials", 'flory_huggins(0.5, 0.01, 1000, 1000)')
def flory_huggins(chi, volume_fraction, length_1=1, length_2=1):
    """
    Flory-Huggins theory of polymer mixtures: free energy of mixing per lattice site
    ΔG/RT = (φ₁/N₁) ln φ₁ + (φ₂/N₂) ln φ₂ + χ φ₁ φ₂, the critical χ_c = ½(1/√N₁ + 1/√N₂)² and whether the mixture is
    stable (∂²ΔG/∂φ² > 0) - long chains mix only if χ is tiny.

    Inputs:
        chi (float):              Interaction parameter χ.
        volume_fraction (float):  φ of component 2 (0-1, exclusive).
        length_1, length_2 (int): Chain lengths N₁, N₂ (1 for a small-molecule solvent).

    Returns:
        dict: {"ΔG_mix/RT per site", "critical chi", "stable", "miscible at every composition"}.
    """
    x = number(chi, "chi")
    phi = number(volume_fraction, "volume_fraction")
    if not 0 < phi < 1:
        raise ToolboxError("'volume_fraction' must be between 0 and 1.")
    n1, n2 = integer(length_1, "length_1", minimum=1), integer(length_2, "length_2", minimum=1)
    p1, p2 = 1 - phi, phi
    g = p1 / n1 * math.log(p1) + p2 / n2 * math.log(p2) + x * p1 * p2
    second = 1 / (n1 * p1) + 1 / (n2 * p2) - 2 * x
    chi_c = 0.5 * (1 / math.sqrt(n1) + 1 / math.sqrt(n2)) ** 2
    return tidy({"ΔG_mix/RT per site": g, "critical chi": chi_c, "stable": second > 0,
                 "miscible at every composition": x < chi_c}, 6)


@chemistry_operation("masters", "Materials", 'nanoparticle_surface_atoms(3, 0.288)')
def nanoparticle_surface_atoms(diameter, atom_diameter):
    """
    Why nanoparticles are special: the share of atoms at the surface of a sphere of diameter d, about
    1 - (1 - 2a/d)³ for atoms of size a, and the number of atoms (close packing, 74% filled). A 3 nm gold particle
    has roughly 40% of its atoms on the surface.

    Inputs:
        diameter (float):      Particle diameter, nm.
        atom_diameter (float): Atom diameter, nm (gold 0.288).

    Returns:
        dict: {"atoms", "surface fraction", "surface atoms"}.
    """
    d, a = positive(diameter, "diameter"), positive(atom_diameter, "atom_diameter")
    if d < 2 * a:
        raise ToolboxError("The particle must be at least two atoms across.")
    atoms = 0.74 * (d / a) ** 3
    frac = 1 - (1 - 2 * a / d) ** 3
    return tidy({"atoms": atoms, "surface fraction": frac, "surface atoms": atoms * frac}, 4)


# ---------------------------------------------------------------------------- sustainability

@chemistry_operation("masters", "Sustainability", 'green_metrics(80, 1000, reactant_mass=120)')
def green_metrics(product_mass, total_input_mass, reactant_mass=None):
    """
    Green-chemistry metrics of a process: E-factor = waste / product (fine chemicals 5-50, pharmaceuticals 25-100+),
    process mass intensity PMI = all inputs / product (= E + 1), and with the reactants' mass the reaction mass
    efficiency product / reactants.

    Inputs:
        product_mass (float):        kg (or g) of product.
        total_input_mass (float):    Everything used: reactants, solvents, reagents, water (same unit).
        reactant_mass (float | None): Mass of the reactants only.

    Returns:
        dict: {"E-factor", "PMI", "reaction mass efficiency (%)"}.
    """
    p, total = positive(product_mass, "product_mass"), positive(total_input_mass, "total_input_mass")
    if p > total:
        raise ToolboxError("The product cannot weigh more than everything that went in.")
    result = {"E-factor": (total - p) / p, "PMI": total / p}
    if reactant_mass is not None:
        result["reaction mass efficiency (%)"] = p / positive(reactant_mass, "reactant_mass") * 100
    return tidy(result, 6)


@chemistry_operation("masters", "Sustainability", 'battery_capacity("LiFePO4", 1, voltage=3.4)')
def battery_capacity(formula, electrons=1, voltage=None):
    """
    Theoretical capacity of a battery electrode material: Q = nF / (3.6 M) mAh/g for n electrons per formula unit
    (LiCoO₂ 274, LiFePO₄ 170, graphite as LiC₆ 372 per gram of C₆), and with the voltage the specific energy in Wh/kg.

    Inputs:
        formula (str):           The active material, e.g. "LiFePO4", "LiCoO2", "C6".
        electrons (int):         Electrons (lithium ions) per formula unit (default 1).
        voltage (float | None):  Average cell voltage, V.

    Returns:
        dict: {"molar mass (g/mol)", "capacity (mAh/g)", "specific energy (Wh/kg)"}.
    """
    m = formula_mass(parse_formula(formula).counts)
    n = integer(electrons, "electrons", minimum=1, maximum=10)
    q = n * F / (3.6 * m)
    result = {"molar mass (g/mol)": m, "capacity (mAh/g)": q}
    if voltage is not None:
        result["specific energy (Wh/kg)"] = q * positive(voltage, "voltage")
    return tidy(result, 6)
