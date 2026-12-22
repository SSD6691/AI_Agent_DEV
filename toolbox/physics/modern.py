"""
toolbox/physics/modern.py

Modern physics, electronics, astronomy and practical work at high-school level (the "Modern physics",
"Electronics", "Astronomy" and "Practical work" groups of the study roadmap).

Quantum:      photon_energy, photoelectric_effect, de_broglie_wavelength, bohr_atom, hydrogen_transition,
              xray_tube
Nuclear:      radioactive_decay, nuclear_binding_energy, nuclear_reaction_energy
Relativity:   special_relativity
Particles:    particle_info, conservation_check
Electronics:  logic_gate, diode_current, transistor_amplifier, amplitude_modulation, antenna_range
Astronomy:    parallax_distance, stellar_luminosity, distance_modulus, hubble_law
Practical:    measurement_summary, percent_error, weighted_linear_fit

Data: atomic masses from the AME2020 atomic mass evaluation (https://www-nds.iaea.org/amdc/), particle masses
from the Particle Data Group's 2024 Review of Particle Physics (https://pdg.lbl.gov), constants from CODATA 2022.
"""

import math
import re

from ..errors import ToolboxError
from ._base import integer, number, number_list, physics_operation, pick, positive, text, tidy
from .constants import ASTRONOMY, value

# Atomic masses in u (AME2020), for binding and reaction energies
ATOMIC_MASS = {
    "n": (0, 1, 1.00866491595), "H-1": (1, 1, 1.00782503223), "H-2": (1, 2, 2.01410177812),
    "H-3": (1, 3, 3.01604928132), "He-3": (2, 3, 3.01602932197), "He-4": (2, 4, 4.00260325413),
    "Li-6": (3, 6, 6.01512288742), "Li-7": (3, 7, 7.01600343426), "Be-9": (4, 9, 9.01218306),
    "B-10": (5, 10, 10.01293695), "C-12": (6, 12, 12.0), "C-14": (6, 14, 14.0032419884),
    "N-14": (7, 14, 14.00307400443), "O-16": (8, 16, 15.99491461957), "O-17": (8, 17, 16.99913175650),
    "F-19": (9, 19, 18.99840316273), "Na-23": (11, 23, 22.9897692820), "Al-27": (13, 27, 26.98153841),
    "Fe-56": (26, 56, 55.93493633), "Co-60": (27, 60, 59.93381554), "Ni-62": (28, 62, 61.92834537),
    "Kr-92": (36, 92, 91.92617309), "Sr-90": (38, 90, 89.90772787), "Ba-141": (56, 141, 140.91440340),
    "Pb-206": (82, 206, 205.97446520), "Pb-208": (82, 208, 207.97665248), "Po-210": (84, 210, 209.98287380),
    "Rn-222": (86, 222, 222.01757820), "Ra-226": (88, 226, 226.02540820), "Th-234": (90, 234, 234.04359850),
    "U-235": (92, 235, 235.04392815), "U-238": (92, 238, 238.05078840), "Pu-239": (94, 239, 239.05216360),
}

# name -> (symbol, mass MeV/c², charge in e, spin, baryon number, (Le, Lμ, Lτ), kind)
PARTICLES = {
    "electron": ("e⁻", 0.51099895069, -1, "1/2", 0, (1, 0, 0), "lepton"),
    "positron": ("e⁺", 0.51099895069, 1, "1/2", 0, (-1, 0, 0), "antilepton"),
    "muon": ("μ⁻", 105.6583755, -1, "1/2", 0, (0, 1, 0), "lepton"),
    "antimuon": ("μ⁺", 105.6583755, 1, "1/2", 0, (0, -1, 0), "antilepton"),
    "tau": ("τ⁻", 1776.93, -1, "1/2", 0, (0, 0, 1), "lepton"),
    "electron neutrino": ("νₑ", 0.0, 0, "1/2", 0, (1, 0, 0), "lepton"),
    "electron antineutrino": ("ν̄ₑ", 0.0, 0, "1/2", 0, (-1, 0, 0), "antilepton"),
    "muon neutrino": ("ν_μ", 0.0, 0, "1/2", 0, (0, 1, 0), "lepton"),
    "muon antineutrino": ("ν̄_μ", 0.0, 0, "1/2", 0, (0, -1, 0), "antilepton"),
    "proton": ("p", 938.27208943, 1, "1/2", 1, (0, 0, 0), "baryon (uud)"),
    "antiproton": ("p̄", 938.27208943, -1, "1/2", -1, (0, 0, 0), "antibaryon"),
    "neutron": ("n", 939.56542194, 0, "1/2", 1, (0, 0, 0), "baryon (udd)"),
    "antineutron": ("n̄", 939.56542194, 0, "1/2", -1, (0, 0, 0), "antibaryon"),
    "pion+": ("π⁺", 139.57039, 1, "0", 0, (0, 0, 0), "meson (ud̄)"),
    "pion-": ("π⁻", 139.57039, -1, "0", 0, (0, 0, 0), "meson (dū)"),
    "pion0": ("π⁰", 134.9768, 0, "0", 0, (0, 0, 0), "meson"),
    "kaon+": ("K⁺", 493.677, 1, "0", 0, (0, 0, 0), "meson (us̄)"),
    "photon": ("γ", 0.0, 0, "1", 0, (0, 0, 0), "gauge boson"),
    "gluon": ("g", 0.0, 0, "1", 0, (0, 0, 0), "gauge boson"),
    "W boson": ("W±", 80369.2, 1, "1", 0, (0, 0, 0), "gauge boson"),
    "Z boson": ("Z⁰", 91188.0, 0, "1", 0, (0, 0, 0), "gauge boson"),
    "Higgs boson": ("H", 125200.0, 0, "0", 0, (0, 0, 0), "scalar boson"),
    "up quark": ("u", 2.16, 2 / 3, "1/2", 1 / 3, (0, 0, 0), "quark"),
    "down quark": ("d", 4.70, -1 / 3, "1/2", 1 / 3, (0, 0, 0), "quark"),
    "strange quark": ("s", 93.5, -1 / 3, "1/2", 1 / 3, (0, 0, 0), "quark"),
    "charm quark": ("c", 1273.0, 2 / 3, "1/2", 1 / 3, (0, 0, 0), "quark"),
    "bottom quark": ("b", 4183.0, -1 / 3, "1/2", 1 / 3, (0, 0, 0), "quark"),
    "top quark": ("t", 172570.0, 2 / 3, "1/2", 1 / 3, (0, 0, 0), "quark"),
    "alpha": ("α", 3727.3794118, 2, "0", 4, (0, 0, 0), "helium-4 nucleus"),
    "deuteron": ("d", 1875.612945, 1, "1", 2, (0, 0, 0), "nucleus (pn)"),
}
PARTICLE_ALIASES = {"e-": "electron", "e": "electron", "e+": "positron", "mu-": "muon", "mu+": "antimuon",
                    "p": "proton", "n": "neutron", "pbar": "antiproton", "nu_e": "electron neutrino",
                    "antinu_e": "electron antineutrino", "nubar_e": "electron antineutrino",
                    "nu_mu": "muon neutrino", "antinu_mu": "muon antineutrino", "nubar_mu": "muon antineutrino",
                    "pi+": "pion+", "pi-": "pion-", "pi0": "pion0", "k+": "kaon+", "gamma": "photon",
                    "γ": "photon", "w": "W boson", "z": "Z boson", "h": "Higgs boson", "higgs": "Higgs boson",
                    "tau-": "tau", "alpha particle": "alpha", "d": "deuteron"}


# ---------------------------------------------------------------------------- quantum

@physics_operation("high", "Modern physics", 'photon_energy(wavelength=500e-9)')
def photon_energy(wavelength=None, frequency=None, energy_ev=None):
    """
    A photon's energy E = h f = h c / λ and momentum p = h / λ, from its wavelength, frequency or energy.

    Inputs:
        wavelength (float | None): m.
        frequency (float | None):  Hz.
        energy_ev (float | None):  eV.

    Returns:
        dict: {"wavelength (m)", "frequency (Hz)", "energy (J)", "energy (eV)", "momentum (kg m/s)"}.
    """
    h, c, e = value("h"), value("c"), value("e")
    if sum(x is not None for x in (wavelength, frequency, energy_ev)) != 1:
        raise ToolboxError("Give exactly one of wavelength, frequency or energy_ev.")
    if wavelength is not None:
        lam = positive(wavelength, "wavelength")
    elif frequency is not None:
        lam = c / positive(frequency, "frequency")
    else:
        lam = h * c / (positive(energy_ev, "energy_ev") * e)
    energy = h * c / lam
    return tidy({"wavelength (m)": lam, "frequency (Hz)": c / lam, "energy (J)": energy, "energy (eV)": energy / e,
                 "momentum (kg m/s)": h / lam})


WORK_FUNCTIONS = {"caesium": 2.14, "potassium": 2.29, "sodium": 2.36, "lithium": 2.9, "calcium": 2.87,
                  "magnesium": 3.66, "aluminium": 4.06, "zinc": 4.3, "iron": 4.5, "copper": 4.7, "silver": 4.73,
                  "gold": 5.1, "platinum": 5.65}


@physics_operation("high", "Modern physics", 'photoelectric_effect(400e-9, metal="sodium")')
def photoelectric_effect(wavelength, work_function=None, metal=None):
    """
    Einstein's photoelectric equation: KE_max = h f - φ. Below the threshold frequency φ / h no electrons come
    out, however bright the light.

    Inputs:
        wavelength (float):           Light's wavelength, m.
        work_function (float | None): φ in eV (or give metal).
        metal (str | None):           caesium, potassium, sodium, lithium, calcium, magnesium, aluminium, zinc,
                                      iron, copper, silver, gold, platinum.

    Returns:
        dict: {"photon energy (eV)", "work function (eV)", "electrons emitted", "maximum kinetic energy (eV)",
        "stopping potential (V)", "maximum speed (m/s)", "threshold frequency (Hz)", "threshold wavelength (m)"}.
    """
    h, c, e, me = value("h"), value("c"), value("e"), value("m_e")
    lam = positive(wavelength, "wavelength")
    if work_function is not None:
        phi = positive(work_function, "work_function")
    else:
        key = text(metal or "", "metal").lower()
        if key not in WORK_FUNCTIONS:
            raise ToolboxError(f"Unknown metal '{metal}'. Known: {', '.join(WORK_FUNCTIONS)} - or give work_function.")
        phi = WORK_FUNCTIONS[key]
    photon = h * c / lam / e
    ke = photon - phi
    result = {"photon energy (eV)": photon, "work function (eV)": phi, "electrons emitted": ke > 0,
              "threshold frequency (Hz)": phi * e / h, "threshold wavelength (m)": h * c / (phi * e)}
    if ke > 0:
        result.update({"maximum kinetic energy (eV)": ke, "stopping potential (V)": ke,
                       "maximum speed (m/s)": math.sqrt(2 * ke * e / me)})
    return tidy(result)


@physics_operation("high", "Modern physics", 'de_broglie_wavelength(particle="electron", voltage=100)')
def de_broglie_wavelength(mass=None, speed=None, particle=None, voltage=None, kinetic_energy_ev=None):
    """
    The de Broglie wavelength of matter λ = h / p. Give a mass and speed, or a particle accelerated through a
    voltage, or its kinetic energy (non-relativistic p = √(2 m KE); a relativistic value is also given).

    Inputs:
        mass (float | None):              kg (or give particle).
        speed (float | None):             m/s.
        particle (str | None):            "electron", "proton", "neutron" or "alpha".
        voltage (float | None):           Accelerating voltage, V (for a charged particle).
        kinetic_energy_ev (float | None): eV.

    Returns:
        dict: {"momentum (kg m/s)", "wavelength (m)", "relativistic wavelength (m)"}.
    """
    h, c, e = value("h"), value("c"), value("e")
    charges = {"electron": 1, "proton": 1, "neutron": 0, "alpha": 2}
    masses = {"electron": value("m_e"), "proton": value("m_p"), "neutron": value("m_n"), "alpha": value("m_alpha")}
    if particle is not None:
        key = text(particle, "particle").lower()
        if key not in masses:
            raise ToolboxError("'particle' must be electron, proton, neutron or alpha.")
        m = masses[key]
    else:
        key = None
        m = positive(mass, "mass") if mass is not None else None
    if m is None:
        raise ToolboxError("Give a mass or a particle.")
    if speed is not None:
        v = positive(speed, "speed")
        if v >= c:
            raise ToolboxError("Nothing with mass moves at or above the speed of light.")
        gamma = 1 / math.sqrt(1 - (v / c) ** 2)
        p_classic, p_rel = m * v, gamma * m * v
    else:
        if voltage is not None:
            if key is None or charges[key] == 0:
                raise ToolboxError("A voltage only accelerates a charged particle (electron, proton or alpha).")
            ke = charges[key] * e * positive(voltage, "voltage")
        elif kinetic_energy_ev is not None:
            ke = positive(kinetic_energy_ev, "kinetic_energy_ev") * e
        else:
            raise ToolboxError("Give the speed, the accelerating voltage or the kinetic energy.")
        p_classic = math.sqrt(2 * m * ke)
        p_rel = math.sqrt(ke * ke + 2 * ke * m * c * c) / c
    return tidy({"momentum (kg m/s)": p_rel, "wavelength (m)": h / p_classic, "relativistic wavelength (m)": h / p_rel})


@physics_operation("high", "Modern physics", 'bohr_atom(2)')
def bohr_atom(n, z=1):
    """
    The Bohr model of a hydrogen-like atom (one electron, nuclear charge Z): radius rₙ = a₀ n² / Z, energy
    Eₙ = -13.6 eV Z² / n², speed vₙ = α c Z / n.

    Inputs:
        n (int): The level, 1, 2, 3 ...
        z (int): Atomic number (1 hydrogen, 2 for He⁺, 3 for Li²⁺).

    Returns:
        dict: {"radius (m)", "energy (eV)", "speed (m/s)", "ionisation energy from this level (eV)"}.
    """
    level, charge = integer(n, "n", minimum=1, maximum=10_000), integer(z, "z", minimum=1, maximum=118)
    energy = -value("Ry_eV") * charge ** 2 / level ** 2
    return tidy({"radius (m)": value("a_0") * level ** 2 / charge, "energy (eV)": energy,
                 "speed (m/s)": value("alpha") * value("c") * charge / level,
                 "ionisation energy from this level (eV)": -energy})


SERIES = {1: "Lyman (ultraviolet)", 2: "Balmer (visible)", 3: "Paschen (infrared)", 4: "Brackett (infrared)",
          5: "Pfund (infrared)", 6: "Humphreys (infrared)"}


@physics_operation("high", "Modern physics", 'hydrogen_transition(3, 2)')
def hydrogen_transition(n_initial, n_final, z=1):
    """
    A spectral line of hydrogen (or a hydrogen-like ion): 1/λ = R Z² (1/n_f² - 1/n_i²), with the series name
    (Lyman, Balmer, Paschen ...). n_initial > n_final is an emission line, the other way round absorption.

    Inputs:
        n_initial (int): Starting level.
        n_final (int):   Final level.
        z (int):         Atomic number (default 1).

    Returns:
        dict: {"wavelength (m)", "wavelength (nm)", "photon energy (eV)", "series", "kind", "colour"}.
    """
    ni, nf = integer(n_initial, "n_initial", minimum=1), integer(n_final, "n_final", minimum=1)
    charge = integer(z, "z", minimum=1, maximum=118)
    if ni == nf:
        raise ToolboxError("The two levels must be different.")
    # reduced-mass Rydberg constant for hydrogen gives the measured lines (e.g. H-alpha 656.3 nm)
    rydberg = value("R_inf") / (1 + value("m_e") / value("m_p")) if charge == 1 else value("R_inf")
    low, high = min(ni, nf), max(ni, nf)
    inverse = rydberg * charge ** 2 * (1 / low ** 2 - 1 / high ** 2)
    lam = 1 / inverse
    from .waves_optics import electromagnetic_spectrum
    band = electromagnetic_spectrum(wavelength=lam)
    return tidy({"wavelength (m)": lam, "wavelength (nm)": lam * 1e9, "photon energy (eV)": band["photon energy (eV)"],
                 "series": SERIES.get(low, f"ending at n = {low}") if charge == 1 else None,
                 "kind": "emission" if ni > nf else "absorption", "colour": band["colour"], "band": band["band"]})


@physics_operation("high", "Modern physics", 'xray_tube(30000, target_z=29)')
def xray_tube(voltage, target_z=None):
    """
    An X-ray tube: the shortest wavelength λ_min = h c / e V (Duane-Hunt law); with the target's atomic number,
    the Kα line from Moseley's law f = (3/4) R c (Z - 1)².

    Inputs:
        voltage (float):        Accelerating voltage, V.
        target_z (int | None):  Atomic number of the target (copper 29, molybdenum 42, tungsten 74).

    Returns:
        dict: {"minimum wavelength (m)", "maximum photon energy (keV)", "K-alpha wavelength (m)",
        "K-alpha energy (keV)"}.
    """
    h, c, e = value("h"), value("c"), value("e")
    v = positive(voltage, "voltage")
    result = {"minimum wavelength (m)": h * c / (e * v), "maximum photon energy (keV)": v / 1000}
    if target_z is not None:
        z = integer(target_z, "target_z", minimum=2, maximum=118)
        f = 0.75 * value("R_inf") * c * (z - 1) ** 2
        result.update({"K-alpha wavelength (m)": c / f, "K-alpha energy (keV)": h * f / e / 1000,
                       "K-alpha emitted": h * f / e <= v})
    return tidy(result)


# ---------------------------------------------------------------------------- nuclear

@physics_operation("high", "Modern physics", 'radioactive_decay(half_life=5730, time=11460, amount=100)')
def radioactive_decay(half_life=None, decay_constant=None, time=None, amount=1.0, remaining=None, molar_mass=None):
    """
    Radioactive decay N = N₀ e^(-λt) = N₀ (½)^(t / T½) with λ = ln 2 / T½. Give the time to find what is left, or
    the amount left to find the time (radiocarbon dating). With a molar mass (and the amount in grams) the
    activity A = λ N is given in becquerels.

    Inputs:
        half_life (float | None):       In any time unit (or give decay_constant in the inverse unit).
        decay_constant (float | None):  λ.
        time (float | None):            Elapsed time, same unit.
        amount (float):                 N₀ - atoms, grams, a percentage... (default 1).
        remaining (float | None):       The amount left, same unit (to find the time).
        molar_mass (float | None):      g/mol, for the activity (time unit must then be seconds).

    Returns:
        dict: {"half-life", "decay constant", "time", "remaining", "fraction remaining", "half-lives passed",
        "activity (Bq)"}.
    """
    if (half_life is None) == (decay_constant is None):
        raise ToolboxError("Give the half-life or the decay constant (one of them).")
    lam = math.log(2) / positive(half_life, "half_life") if half_life is not None else positive(decay_constant, "decay_constant")
    n0 = positive(amount, "amount")
    if (time is None) == (remaining is None):
        raise ToolboxError("Give the time (to find what remains) or the amount remaining (to find the time).")
    if time is not None:
        t = positive(time, "time", allow_zero=True)
        left = n0 * math.exp(-lam * t)
    else:
        left = positive(remaining, "remaining")
        if left > n0:
            raise ToolboxError("The amount remaining cannot be more than the starting amount.")
        t = math.log(n0 / left) / lam
    result = {"half-life": math.log(2) / lam, "decay constant": lam, "time": t, "remaining": left,
              "fraction remaining": left / n0, "half-lives passed": t * lam / math.log(2)}
    if molar_mass is not None:
        atoms = left / positive(molar_mass, "molar_mass") * value("N_A")
        result["activity (Bq)"] = lam * atoms
    return tidy(result)


def _nuclide(name):
    """
    Read a nuclide name like "U-235", "u235", "He4", "n" from the AME2020 table.

    Inputs:
        name (str): The nuclide.

    Returns:
        tuple[str, tuple]: The table key and (Z, A, mass in u).

    Raises:
        ToolboxError: If the nuclide is not in the table.
    """
    raw = text(name, "nuclide").replace(" ", "")
    if raw.lower() in ("n", "neutron"):
        return "n", ATOMIC_MASS["n"]
    if raw.lower() in ("p", "proton"):
        return "H-1", ATOMIC_MASS["H-1"]
    match = re.fullmatch(r"([A-Za-z]{1,2})-?(\d{1,3})", raw) or re.fullmatch(r"(\d{1,3})-?([A-Za-z]{1,2})", raw)
    if match:
        a, b = match.groups()
        symbol, mass_number = (a, b) if a.isalpha() else (b, a)
        key = f"{symbol.capitalize()}-{int(mass_number)}"
        if key in ATOMIC_MASS:
            return key, ATOMIC_MASS[key]
    raise ToolboxError(f"No atomic mass for '{name}'. Known: {', '.join(ATOMIC_MASS)}.")


@physics_operation("high", "Modern physics", 'nuclear_binding_energy("Fe-56")')
def nuclear_binding_energy(nuclide):
    """
    Mass defect and binding energy of a nucleus: Δm = Z m(¹H) + N m(n) - m(atom), E = Δm c² (931.494 MeV per u).
    Iron-56 and nickel-62 are the most tightly bound, which is why fusion of light nuclei and fission of heavy
    ones both release energy.

    Inputs:
        nuclide (str): For example "He-4", "Fe-56", "U-235" (AME2020 masses).

    Returns:
        dict: {"nuclide", "protons", "neutrons", "mass defect (u)", "binding energy (MeV)",
        "binding energy per nucleon (MeV)"}.
    """
    key, (z, a, mass) = _nuclide(nuclide)
    if key == "n":
        raise ToolboxError("A single neutron has no binding energy.")
    defect = z * ATOMIC_MASS["H-1"][2] + (a - z) * ATOMIC_MASS["n"][2] - mass
    energy = defect * value("u_c2")
    return tidy({"nuclide": key, "protons": z, "neutrons": a - z, "mass defect (u)": defect,
                 "binding energy (MeV)": energy, "binding energy per nucleon (MeV)": energy / a})


def _side(items, name):
    """
    Read one side of a nuclear reaction: a list of nuclide names (repeat a name or write "3 n" for several).

    Inputs:
        items (list[str]): Nuclides.
        name (str):        Name used in error messages.

    Returns:
        list[tuple[str, tuple]]: The nuclides.
    """
    if not isinstance(items, (list, tuple)) or not items:
        raise ToolboxError(f"'{name}' must be a list of nuclides, e.g. [\"U-235\", \"n\"].")
    out = []
    for item in items:
        word = text(item, name)
        count_match = re.fullmatch(r"(\d+)\s*[x×*]?\s*(.+)", word)
        count, nuclide = (int(count_match.group(1)), count_match.group(2)) if count_match and not \
            re.fullmatch(r"\d+-?[A-Za-z]{1,2}", word) else (1, word)
        out += [_nuclide(nuclide)] * count
    return out


@physics_operation("high", "Modern physics", 'nuclear_reaction_energy(["U-235", "n"], ["Ba-141", "Kr-92", "3 n"])')
def nuclear_reaction_energy(reactants, products):
    """
    Energy released (Q value) in a nuclear reaction, from the masses: Q = (Σ m_before - Σ m_after) c². Checks
    that the nucleon number A and the charge Z balance (atomic masses already include the electrons).

    Inputs:
        reactants (list[str]): For example ["U-235", "n"] or ["H-2", "H-3"].
        products (list[str]):  For example ["Ba-141", "Kr-92", "3 n"] or ["He-4", "n"].

    Returns:
        dict: {"Q (MeV)", "Q (J)", "kind", "A balances", "Z balances"}.
    """
    before, after = _side(reactants, "reactants"), _side(products, "products")
    a_ok = sum(x[1][1] for x in before) == sum(x[1][1] for x in after)
    z_ok = sum(x[1][0] for x in before) == sum(x[1][0] for x in after)
    q = (sum(x[1][2] for x in before) - sum(x[1][2] for x in after)) * value("u_c2")
    return tidy({"Q (MeV)": q, "Q (J)": q * 1e6 * value("e"), "kind": "releases energy (exothermic)" if q > 0 else
                 "needs energy (endothermic)", "A balances": a_ok, "Z balances": z_ok})


# ---------------------------------------------------------------------------- relativity

@physics_operation("high", "Modern physics", 'special_relativity(0.8, mass=1)')
def special_relativity(speed, mass=None, proper_time=None, proper_length=None):
    """
    Introductory special relativity at a speed v: the Lorentz factor γ = 1/√(1 - v²/c²), time dilation
    t = γ t₀, length contraction L = L₀ / γ, and (with a mass) the momentum γ m v, total energy γ m c² and
    kinetic energy (γ - 1) m c².

    Inputs:
        speed (float):                v as a fraction of c if below 1 (0.8), otherwise in m/s.
        mass (float | None):          Rest mass, kg.
        proper_time (float | None):   Time measured in the moving frame, s.
        proper_length (float | None): Length at rest, m.

    Returns:
        dict: {"speed (m/s)", "beta", "gamma", "dilated time (s)", "contracted length (m)", "momentum (kg m/s)",
        "rest energy (J)", "total energy (J)", "kinetic energy (J)"}.
    """
    c = value("c")
    v = positive(speed, "speed")
    v = v * c if v < 1 else v
    if v >= c:
        raise ToolboxError("The speed must be below the speed of light.")
    beta = v / c
    gamma = 1 / math.sqrt(1 - beta * beta)
    result = {"speed (m/s)": v, "beta": beta, "gamma": gamma}
    if proper_time is not None:
        result["dilated time (s)"] = gamma * positive(proper_time, "proper_time")
    if proper_length is not None:
        result["contracted length (m)"] = positive(proper_length, "proper_length") / gamma
    if mass is not None:
        m = positive(mass, "mass")
        result.update({"momentum (kg m/s)": gamma * m * v, "rest energy (J)": m * c * c,
                       "total energy (J)": gamma * m * c * c, "kinetic energy (J)": (gamma - 1) * m * c * c,
                       "classical kinetic energy (J)": 0.5 * m * v * v})
    return tidy(result)


# ---------------------------------------------------------------------------- particles

def _particle(name):
    """
    Find a particle by name or symbol.

    Inputs:
        name (str): For example "proton", "e+", "antinu_e", "pi0", "muon".

    Returns:
        tuple[str, tuple]: The name and its PARTICLES row.

    Raises:
        ToolboxError: If the particle is unknown.
    """
    key = text(name, "particle").strip()
    lowered = key.lower()
    if lowered in PARTICLE_ALIASES:
        lowered = PARTICLE_ALIASES[lowered].lower()
    for pname, row in PARTICLES.items():
        if lowered in (pname.lower(), row[0].lower()):
            return pname, row
    raise ToolboxError(f"Unknown particle '{name}'. Known: {', '.join(PARTICLES)} (or e-, e+, p, n, nu_e, "
                       f"antinu_e, pi+, gamma, ...).")


@physics_operation("high", "Modern physics", 'particle_info("muon")')
def particle_info(name):
    """
    Properties of an elementary or composite particle (PDG 2024): mass, charge, spin, baryon and lepton numbers.

    Inputs:
        name (str): For example "electron", "muon", "proton", "neutron", "pion+", "photon", "Higgs boson",
                    "top quark", or a symbol like "e+", "nu_e".

    Returns:
        dict: {"name", "symbol", "kind", "mass (MeV/c²)", "charge (e)", "spin", "baryon number",
        "lepton numbers (e, μ, τ)", "source"}.
    """
    pname, (symbol, mass, charge, spin, baryon, leptons, kind) = _particle(name)
    return tidy({"name": pname, "symbol": symbol, "kind": kind, "mass (MeV/c²)": mass, "charge (e)": charge,
                 "spin": spin, "baryon number": baryon, "lepton numbers (e, μ, τ)": list(leptons),
                 "source": "Particle Data Group, Review of Particle Physics 2024 (quark masses are scheme-dependent)"})


@physics_operation("high", "Modern physics", 'conservation_check("n -> p + e- + antinu_e")')
def conservation_check(reaction):
    """
    Check a particle reaction or decay against the conservation laws: electric charge, baryon number, each
    lepton number and (for a decay of one particle at rest) energy - is the starting particle heavy enough?

    Inputs:
        reaction (str): Particles separated by "+", sides by "->" or "→", e.g. "n -> p + e- + antinu_e" or
                        "p + p -> p + p + pi0".

    Returns:
        dict: {"allowed", "charge", "baryon number", "electron number", "muon number", "tau number",
        "energy", "released energy (MeV)"}.
    """
    source = text(reaction, "reaction").replace("→", "->")
    if source.count("->") != 1:
        raise ToolboxError("Write the reaction with one arrow, e.g. \"n -> p + e- + antinu_e\".")
    left, right = source.split("->")
    sides = []
    for side in (left, right):
        names = [part.strip() for part in re.split(r"\s\+\s|^\+\s|\s\+$", " " + side.strip() + " ") if part.strip()]
        if not names:
            raise ToolboxError("Each side needs at least one particle.")
        sides.append([_particle(name)[1] for name in names])

    def totals(rows):
        """
        Sum the conserved quantities of a list of particles.

        Inputs:
            rows (list[tuple]): PARTICLES rows.

        Returns:
            dict: charge, baryon, three lepton numbers and total mass.
        """
        return {"charge": round(sum(r[2] for r in rows), 6), "baryon number": round(sum(r[4] for r in rows), 6),
                "electron number": sum(r[5][0] for r in rows), "muon number": sum(r[5][1] for r in rows),
                "tau number": sum(r[5][2] for r in rows), "mass": sum(r[1] for r in rows)}

    a, b = totals(sides[0]), totals(sides[1])
    result = {key: {"before": a[key], "after": b[key], "conserved": a[key] == b[key]}
              for key in ("charge", "baryon number", "electron number", "muon number", "tau number")}
    allowed = all(v["conserved"] for v in result.values())
    released = a["mass"] - b["mass"]
    if len(sides[0]) == 1:
        result["energy"] = {"conserved": released >= 0,
                            "note": "a particle at rest can only decay into lighter things" if released < 0 else "ok"}
        allowed = allowed and released >= 0
    result["released energy (MeV)"] = released
    result["allowed"] = allowed
    return tidy(result)


# ---------------------------------------------------------------------------- electronics

GATES = {"and": lambda a: all(a), "or": lambda a: any(a), "not": lambda a: not a[0], "nand": lambda a: not all(a),
         "nor": lambda a: not any(a), "xor": lambda a: sum(a) % 2 == 1, "xnor": lambda a: sum(a) % 2 == 0,
         "buffer": lambda a: a[0]}


@physics_operation("high", "Electronics", 'logic_gate("nand")')
def logic_gate(gate, inputs=None, count=2):
    """
    A logic gate's output for given inputs, or its whole truth table (AND, OR, NOT, NAND, NOR, XOR, XNOR).

    Inputs:
        gate (str):                  The gate's name.
        inputs (list[int] | None):   0/1 values (None for the truth table).
        count (int):                 Number of inputs for the truth table (1-4; NOT and buffer use 1).

    Returns:
        dict: {"gate", "output"} or {"gate", "truth table": [[inputs..., output]], "universal"}.
    """
    key = text(gate, "gate").lower()
    if key not in GATES:
        raise ToolboxError(f"Unknown gate '{gate}'. Choose one of: {', '.join(GATES)}.")
    one_input = key in ("not", "buffer")
    if inputs is not None:
        values = number_list(inputs, "inputs", maximum=8)
        if any(v not in (0, 1) for v in values):
            raise ToolboxError("Inputs must be 0 or 1.")
        if one_input and len(values) != 1:
            raise ToolboxError(f"A {key.upper()} gate has one input.")
        return {"gate": key.upper(), "inputs": values, "output": int(GATES[key](values))}
    n = 1 if one_input else integer(count, "count", minimum=2, maximum=4)
    table = []
    for i in range(2 ** n):
        bits = [(i >> (n - 1 - k)) & 1 for k in range(n)]
        table.append(bits + [int(GATES[key](bits))])
    return {"gate": key.upper(), "truth table": table, "universal": key in ("nand", "nor")}


@physics_operation("high", "Electronics", 'diode_current(0.65)')
def diode_current(voltage, saturation_current=1e-12, ideality=1.0, temperature=300.0):
    """
    The Shockley diode equation I = I_s (e^(V / n V_T) - 1), V_T = k T / e ≈ 25.9 mV at 300 K: tiny current in
    reverse bias, rising steeply once forward bias passes about 0.6 V for silicon.

    Inputs:
        voltage (float):            V across the diode (negative = reverse bias).
        saturation_current (float): I_s, A (default 1e-12).
        ideality (float):           n, 1-2 (default 1).
        temperature (float):        K (default 300).

    Returns:
        dict: {"current (A)", "thermal voltage (V)", "bias"}.
    """
    v = number(voltage, "voltage")
    vt = value("k_B") * positive(temperature, "temperature") / value("e")
    n = positive(ideality, "ideality")
    exponent = v / (n * vt)
    if exponent > 700:
        raise ToolboxError("That voltage is far too high for this model (the current would overflow).")
    current = positive(saturation_current, "saturation_current") * (math.exp(exponent) - 1)
    return tidy({"current (A)": current, "thermal voltage (V)": vt, "bias": "forward" if v > 0 else
                 ("reverse" if v < 0 else "none")})


@physics_operation("high", "Electronics", 'transistor_amplifier(100, base_current=20e-6, collector_resistance=2000, '
                                          'input_resistance=1000)')
def transistor_amplifier(current_gain, base_current, collector_resistance=None, input_resistance=None):
    """
    A common-emitter transistor: I_C = β I_B, I_E = I_B + I_C, and the voltage gain ≈ -β R_C / R_in (the minus
    sign: the output is inverted).

    Inputs:
        current_gain (float):                β (h_FE), e.g. 100.
        base_current (float):                I_B, A.
        collector_resistance (float | None): R_C, Ω.
        input_resistance (float | None):     R_in, Ω.

    Returns:
        dict: {"collector current (A)", "emitter current (A)", "alpha", "voltage gain", "power gain"}.
    """
    beta, ib = positive(current_gain, "current_gain"), positive(base_current, "base_current")
    ic = beta * ib
    result = {"collector current (A)": ic, "emitter current (A)": ib + ic, "alpha": beta / (1 + beta)}
    if collector_resistance is not None and input_resistance is not None:
        gain = -beta * positive(collector_resistance, "collector_resistance") / positive(input_resistance, "input_resistance")
        result.update({"voltage gain": gain, "power gain": beta * abs(gain)})
    return tidy(result)


@physics_operation("high", "Electronics", 'amplitude_modulation(10, 5, 1e6, 5e3)')
def amplitude_modulation(carrier_amplitude, message_amplitude, carrier_frequency, message_frequency):
    """
    Amplitude modulation (AM radio): modulation index μ = A_m / A_c (should be ≤ 1), sidebands at f_c ± f_m,
    bandwidth 2 f_m and the share of power carried by the sidebands μ² / (2 + μ²).

    Inputs:
        carrier_amplitude (float):  V.
        message_amplitude (float):  V.
        carrier_frequency (float):  Hz.
        message_frequency (float):  Hz.

    Returns:
        dict: {"modulation index", "sidebands (Hz)", "bandwidth (Hz)", "sideband power share", "over-modulated"}.
    """
    ac, am = positive(carrier_amplitude, "carrier_amplitude"), positive(message_amplitude, "message_amplitude")
    fc, fm = positive(carrier_frequency, "carrier_frequency"), positive(message_frequency, "message_frequency")
    mu = am / ac
    return tidy({"modulation index": mu, "sidebands (Hz)": [fc - fm, fc + fm], "bandwidth (Hz)": 2 * fm,
                 "sideband power share": mu * mu / (2 + mu * mu), "over-modulated": mu > 1})


@physics_operation("high", "Electronics", 'antenna_range(100, receiver_height=20)')
def antenna_range(transmitter_height, receiver_height=0.0, earth_radius=None):
    """
    Line-of-sight range of a tall antenna over the curved Earth: d = √(2 R h_T) + √(2 R h_R).

    Inputs:
        transmitter_height (float): m.
        receiver_height (float):    m (default 0).
        earth_radius (float | None): m (default 6.371 × 10⁶).

    Returns:
        dict: {"range (km)", "range (m)"}.
    """
    r = positive(earth_radius, "earth_radius") if earth_radius is not None else ASTRONOMY["R_earth"][0]
    d = math.sqrt(2 * r * positive(transmitter_height, "transmitter_height")) + \
        math.sqrt(2 * r * positive(receiver_height, "receiver_height", allow_zero=True))
    return tidy({"range (m)": d, "range (km)": d / 1000})


# ---------------------------------------------------------------------------- astronomy

@physics_operation("high", "Astronomy", 'parallax_distance(0.7687)')
def parallax_distance(parallax_arcsec):
    """
    Distance to a star from its parallax: d (parsecs) = 1 / p (arcseconds).

    Inputs:
        parallax_arcsec (float): Parallax angle, arcseconds (Proxima Centauri 0.7687).

    Returns:
        dict: {"distance (pc)", "distance (light years)", "distance (m)"}.
    """
    pc = 1 / positive(parallax_arcsec, "parallax_arcsec")
    return tidy({"distance (pc)": pc, "distance (light years)": pc * ASTRONOMY["pc"][0] / ASTRONOMY["ly"][0],
                 "distance (m)": pc * ASTRONOMY["pc"][0]})


@physics_operation("high", "Astronomy", 'stellar_luminosity(1, 5772)')
def stellar_luminosity(radius_solar, temperature):
    """
    A star's luminosity from the Stefan-Boltzmann law L = 4π R² σ T⁴ (the Sun: R = 1, T = 5772 K gives 1 L☉).

    Inputs:
        radius_solar (float): Radius in solar radii.
        temperature (float):  Surface temperature, K.

    Returns:
        dict: {"luminosity (W)", "luminosity (solar)", "peak wavelength (nm)"}.
    """
    r = positive(radius_solar, "radius_solar") * ASTRONOMY["R_sun"][0]
    t = positive(temperature, "temperature")
    lum = 4 * math.pi * r * r * value("sigma") * t ** 4
    return tidy({"luminosity (W)": lum, "luminosity (solar)": lum / ASTRONOMY["L_sun"][0],
                 "peak wavelength (nm)": value("b_wien") / t * 1e9})


@physics_operation("high", "Astronomy", 'distance_modulus(apparent=1.25, absolute=-8.38)')
def distance_modulus(apparent=None, absolute=None, distance_pc=None):
    """
    Magnitudes and distance: m - M = 5 log₁₀(d / 10 pc). Give two of apparent magnitude, absolute magnitude and
    distance.

    Inputs:
        apparent (float | None):    m.
        absolute (float | None):    M.
        distance_pc (float | None): d, parsecs.

    Returns:
        dict: {"apparent magnitude", "absolute magnitude", "distance (pc)", "distance (light years)"}.
    """
    if sum(x is not None for x in (apparent, absolute, distance_pc)) != 2:
        raise ToolboxError("Give exactly two of apparent, absolute and distance_pc.")
    if distance_pc is None:
        d = 10 ** ((number(apparent, "apparent") - number(absolute, "absolute") + 5) / 5)
        m, big_m = apparent, absolute
    else:
        d = positive(distance_pc, "distance_pc")
        if apparent is None:
            big_m = number(absolute, "absolute")
            m = big_m + 5 * math.log10(d / 10)
        else:
            m = number(apparent, "apparent")
            big_m = m - 5 * math.log10(d / 10)
    return tidy({"apparent magnitude": m, "absolute magnitude": big_m, "distance (pc)": d,
                 "distance (light years)": d * ASTRONOMY["pc"][0] / ASTRONOMY["ly"][0]})


@physics_operation("high", "Astronomy", 'hubble_law(redshift=0.05)')
def hubble_law(velocity=None, distance_mpc=None, redshift=None, hubble_constant=67.4):
    """
    The expanding universe: v = H₀ d (Hubble-Lemaître law); for small redshifts v ≈ c z. Also the Hubble time
    1/H₀, a rough age of the universe.

    Inputs:
        velocity (float | None):     Recession speed, km/s.
        distance_mpc (float | None): Mpc.
        redshift (float | None):     z (below about 0.1 for this simple law).
        hubble_constant (float):     H₀ in km/s per Mpc (default 67.4, Planck 2018; distance-ladder measurements
                                     give about 73 - the "Hubble tension").

    Returns:
        dict: {"velocity (km/s)", "distance (Mpc)", "distance (light years)", "Hubble time (billion years)"}.
    """
    h0 = positive(hubble_constant, "hubble_constant")
    c_km = value("c") / 1000
    if sum(x is not None for x in (velocity, distance_mpc, redshift)) != 1:
        raise ToolboxError("Give exactly one of velocity, distance_mpc or redshift.")
    if redshift is not None:
        v = positive(redshift, "redshift") * c_km
    elif velocity is not None:
        v = positive(velocity, "velocity")
    else:
        v = h0 * positive(distance_mpc, "distance_mpc")
    d = v / h0
    hubble_time = ASTRONOMY["pc"][0] * 1e6 / (h0 * 1000) / ASTRONOMY["year"][0] / 1e9
    result = {"velocity (km/s)": v, "distance (Mpc)": d,
              "distance (light years)": d * 1e6 * ASTRONOMY["pc"][0] / ASTRONOMY["ly"][0],
              "Hubble time (billion years)": hubble_time}
    if redshift is not None and redshift > 0.1:
        result["note"] = "for z above about 0.1 use a cosmological model; v = cz is only the small-z limit"
    return tidy(result)


# ---------------------------------------------------------------------------- practical work

@physics_operation("high", "Practical work", 'measurement_summary([9.78, 9.82, 9.81, 9.79, 9.85])')
def measurement_summary(readings, instrument_resolution=None):
    """
    Summarise repeated readings the way a lab report does: mean, standard deviation, standard error of the mean
    (σ/√n), the half-range uncertainty, and the result rounded to its uncertainty.

    Inputs:
        readings (list[float]):              At least two readings.
        instrument_resolution (float | None): The smallest scale division; half of it is added as a reading
                                              uncertainty when bigger than the statistical one.

    Returns:
        dict: {"mean", "standard deviation", "standard error", "half range", "uncertainty", "result",
        "percentage uncertainty"}.
    """
    xs = number_list(readings, "readings", minimum=2, maximum=100_000)
    n = len(xs)
    mean = sum(xs) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in xs) / (n - 1))
    se = sd / math.sqrt(n)
    uncertainty = se
    if instrument_resolution is not None:
        uncertainty = max(se, positive(instrument_resolution, "instrument_resolution") / 2)
    if uncertainty > 0:
        digits = -int(math.floor(math.log10(uncertainty)))
        leading = round(uncertainty, digits)
        if str(leading).lstrip("0.").startswith("1"):
            digits += 1                                   # keep two figures when the uncertainty starts with 1
        shown = f"{round(mean, digits):.{max(digits, 0)}f} ± {round(uncertainty, digits):.{max(digits, 0)}f}"
    else:
        shown = f"{mean} ± 0"
    return tidy({"mean": mean, "standard deviation": sd, "standard error": se, "half range": (max(xs) - min(xs)) / 2,
                 "uncertainty": uncertainty, "result": shown,
                 "percentage uncertainty": uncertainty / abs(mean) * 100 if mean else None})


@physics_operation("high", "Practical work", 'percent_error(9.72, 9.81)')
def percent_error(measured, accepted):
    """
    Percentage error of a measurement against the accepted value: |measured - accepted| / |accepted| × 100.

    Inputs:
        measured (float): Your value.
        accepted (float): The accepted (true) value, not zero.

    Returns:
        dict: {"percentage error", "absolute error", "too high"}.
    """
    m, a = number(measured, "measured"), number(accepted, "accepted")
    if a == 0:
        raise ToolboxError("'accepted' must not be zero.")
    return tidy({"percentage error": abs(m - a) / abs(a) * 100, "absolute error": abs(m - a), "too high": m > a})


@physics_operation("high", "Practical work", 'weighted_linear_fit([1, 2, 3, 4], [2.1, 3.9, 6.2, 7.8], '
                                             '[0.1, 0.1, 0.2, 0.2])')
def weighted_linear_fit(x, y, y_errors=None):
    """
    A straight-line fit y = m x + c with error bars (weighted least squares, weights 1/σ²): the gradient and
    intercept with their uncertainties and the reduced chi-squared (about 1 for a good fit with honest error
    bars).

    Inputs:
        x (list[float]):               At least three x values.
        y (list[float]):               The y values.
        y_errors (list[float] | None): σ of each y (None = equal weights; then the scatter sets the errors).

    Returns:
        dict: {"gradient", "gradient uncertainty", "intercept", "intercept uncertainty", "chi squared",
        "reduced chi squared", "degrees of freedom"}.
    """
    xs, ys = number_list(x, "x", minimum=3), number_list(y, "y", minimum=3)
    if len(xs) != len(ys):
        raise ToolboxError("x and y need the same number of values.")
    if y_errors is None:
        sigma = [1.0] * len(xs)
    else:
        sigma = number_list(y_errors, "y_errors", minimum=len(xs), maximum=len(xs))
        if any(s <= 0 for s in sigma):
            raise ToolboxError("Every error bar must be greater than zero.")
    w = [1 / s ** 2 for s in sigma]
    s_, sx, sy = sum(w), sum(wi * xi for wi, xi in zip(w, xs)), sum(wi * yi for wi, yi in zip(w, ys))
    sxx, sxy = sum(wi * xi * xi for wi, xi in zip(w, xs)), sum(wi * xi * yi for wi, xi, yi in zip(w, xs, ys))
    delta = s_ * sxx - sx * sx
    if delta == 0:
        raise ToolboxError("All the x values are the same; no line can be fitted.")
    m = (s_ * sxy - sx * sy) / delta
    c = (sxx * sy - sx * sxy) / delta
    sm, sc = math.sqrt(s_ / delta), math.sqrt(sxx / delta)
    chi2 = sum(wi * (yi - m * xi - c) ** 2 for wi, xi, yi in zip(w, xs, ys))
    dof = len(xs) - 2
    if y_errors is None:                                   # no error bars: scale by the scatter
        scale = math.sqrt(chi2 / dof) if dof else 0.0
        sm, sc = sm * scale, sc * scale
    return tidy({"gradient": m, "gradient uncertainty": sm, "intercept": c, "intercept uncertainty": sc,
                 "chi squared": chi2 if y_errors is not None else None,
                 "reduced chi squared": chi2 / dof if (y_errors is not None and dof) else None,
                 "degrees of freedom": dof})
