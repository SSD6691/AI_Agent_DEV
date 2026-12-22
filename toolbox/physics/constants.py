"""
toolbox/physics/constants.py

Physical constants and astronomical data for every physics calculator.

    CONSTANTS            about 50 constants from CODATA 2022 (the newest NIST set, shipped with SciPy as
                         scipy.constants.physical_constants; https://physics.nist.gov/cuu/Constants/), with their
                         symbol, unit, standard uncertainty and whether the value is exact in the 2019 SI. If SciPy
                         cannot be loaded, the same values typed in from CODATA 2022 are used.
    ASTRONOMY            the IAU 2012/2015 defined values (astronomical unit, light year, parsec, nominal solar
                         mass parameter, radius and luminosity) and Earth and Moon data
    PLANETS              NASA's planetary fact sheet (mass, mean radius, surface gravity, distance from the Sun,
                         orbital period) for the Sun, the eight planets, the Moon and Pluto
    value(key)           a constant's value in SI units, e.g. value("c") -> 299792458.0

Operations (registered for the physics subject):
    physical_constant(name)        look up a constant by key, symbol or plain name ("speed of light")
    list_physical_constants(search) every constant, optionally filtered by words
    planet_data(body)              the fact-sheet entry for a planet, the Sun, the Moon or Pluto
"""

import math
from functools import lru_cache

from ..errors import ToolboxError
from ._base import physics_operation, text, tidy

CODATA_EDITION = "CODATA 2022"

# key, symbol, the CODATA name, other names people use
_TABLE = [
    ("c", "c", "speed of light in vacuum", ["speed of light", "light speed"]),
    ("h", "h", "Planck constant", ["planck"]),
    ("hbar", "ħ", "reduced Planck constant", ["h bar", "dirac constant"]),
    ("e", "e", "elementary charge", ["electron charge", "charge of an electron", "proton charge"]),
    ("k_B", "k_B", "Boltzmann constant", ["boltzmann", "k"]),
    ("N_A", "N_A", "Avogadro constant", ["avogadro", "avogadro number"]),
    ("R", "R", "molar gas constant", ["gas constant", "universal gas constant"]),
    ("G", "G", "Newtonian constant of gravitation", ["gravitational constant", "big g", "newton constant"]),
    ("g_n", "g", "standard acceleration of gravity", ["g", "gravity", "acceleration due to gravity"]),
    ("epsilon_0", "ε₀", "vacuum electric permittivity", ["permittivity", "permittivity of free space", "eps0"]),
    ("mu_0", "μ₀", "vacuum mag. permeability", ["permeability", "permeability of free space", "mu0"]),
    ("Z_0", "Z₀", "characteristic impedance of vacuum", ["impedance of free space"]),
    ("m_e", "m_e", "electron mass", ["mass of electron"]),
    ("m_p", "m_p", "proton mass", ["mass of proton"]),
    ("m_n", "m_n", "neutron mass", ["mass of neutron"]),
    ("m_mu", "m_μ", "muon mass", ["mass of muon"]),
    ("m_d", "m_d", "deuteron mass", []),
    ("m_alpha", "m_α", "alpha particle mass", ["mass of alpha particle"]),
    ("u", "u", "atomic mass constant", ["atomic mass unit", "dalton", "amu", "unified atomic mass unit"]),
    ("m_e_c2", "m_e c²", "electron mass energy equivalent in MeV", ["electron rest energy"]),
    ("m_p_c2", "m_p c²", "proton mass energy equivalent in MeV", ["proton rest energy"]),
    ("m_n_c2", "m_n c²", "neutron mass energy equivalent in MeV", ["neutron rest energy"]),
    ("m_mu_c2", "m_μ c²", "muon mass energy equivalent in MeV", []),
    ("m_alpha_c2", "m_α c²", "alpha particle mass energy equivalent in MeV", []),
    ("m_d_c2", "m_d c²", "deuteron mass energy equivalent in MeV", []),
    ("u_c2", "u c²", "atomic mass constant energy equivalent in MeV", ["energy of one atomic mass unit"]),
    ("eV", "eV", "electron volt", ["electronvolt"]),
    ("sigma", "σ", "Stefan-Boltzmann constant", ["stefan boltzmann", "stefan's constant"]),
    ("b_wien", "b", "Wien wavelength displacement law constant", ["wien", "wien constant"]),
    ("b_wien_freq", "b′", "Wien frequency displacement law constant", []),
    ("c_1", "c₁", "first radiation constant", []),
    ("c_2", "c₂", "second radiation constant", []),
    ("R_inf", "R∞", "Rydberg constant", ["rydberg"]),
    ("Ry_eV", "R∞hc", "Rydberg constant times hc in eV", ["rydberg energy", "hydrogen ionisation energy"]),
    ("a_0", "a₀", "Bohr radius", ["bohr"]),
    ("alpha", "α", "fine-structure constant", ["fine structure"]),
    ("E_h", "E_h", "Hartree energy", ["hartree"]),
    ("lambda_C", "λ_C", "Compton wavelength", ["electron compton wavelength"]),
    ("r_e", "r_e", "classical electron radius", []),
    ("sigma_T", "σ_T", "Thomson cross section", []),
    ("F", "F", "Faraday constant", ["faraday"]),
    ("mu_B", "μ_B", "Bohr magneton", []),
    ("mu_N", "μ_N", "nuclear magneton", []),
    ("mu_e", "μ_e", "electron magn. moment", ["electron magnetic moment"]),
    ("mu_p", "μ_p", "proton magn. moment", ["proton magnetic moment"]),
    ("g_e", "g_e", "electron g factor", []),
    ("Phi_0", "Φ₀", "mag. flux quantum", ["flux quantum"]),
    ("K_J", "K_J", "Josephson constant", []),
    ("R_K", "R_K", "von Klitzing constant", []),
    ("V_m", "V_m", "molar volume of ideal gas (273.15 K, 101.325 kPa)", ["molar volume", "molar volume at stp"]),
    ("n_0", "n₀", "Loschmidt constant (273.15 K, 101.325 kPa)", ["loschmidt"]),
    ("atm", "atm", "standard atmosphere", ["atmosphere", "atmospheric pressure"]),
]

# Typed-in CODATA 2022 values, used only if SciPy cannot be imported: value, unit, uncertainty
_FALLBACK = {
    "c": (299792458.0, "m s^-1", 0.0), "h": (6.62607015e-34, "J Hz^-1", 0.0),
    "hbar": (1.054571817e-34, "J s", 0.0), "e": (1.602176634e-19, "C", 0.0),
    "k_B": (1.380649e-23, "J K^-1", 0.0), "N_A": (6.02214076e23, "mol^-1", 0.0),
    "R": (8.314462618, "J mol^-1 K^-1", 0.0), "G": (6.6743e-11, "m^3 kg^-1 s^-2", 1.5e-15),
    "g_n": (9.80665, "m s^-2", 0.0), "epsilon_0": (8.8541878188e-12, "F m^-1", 1.4e-21),
    "mu_0": (1.25663706127e-6, "N A^-2", 2e-16), "Z_0": (376.730313412, "ohm", 5.9e-8),
    "m_e": (9.1093837139e-31, "kg", 2.8e-40), "m_p": (1.67262192595e-27, "kg", 5.2e-37),
    "m_n": (1.67492750056e-27, "kg", 8.5e-37), "m_mu": (1.883531627e-28, "kg", 4.2e-36),
    "m_d": (3.3435837768e-27, "kg", 1e-36), "m_alpha": (6.644657345e-27, "kg", 2.1e-36),
    "u": (1.66053906892e-27, "kg", 5.2e-37), "m_e_c2": (0.51099895069, "MeV", 1.6e-10),
    "m_p_c2": (938.27208943, "MeV", 2.9e-7), "m_n_c2": (939.56542194, "MeV", 4.8e-7),
    "m_mu_c2": (105.6583755, "MeV", 2.3e-6), "m_alpha_c2": (3727.3794118, "MeV", 1.2e-6),
    "m_d_c2": (1875.612945, "MeV", 5.8e-7), "u_c2": (931.49410372, "MeV", 2.9e-7),
    "eV": (1.602176634e-19, "J", 0.0), "sigma": (5.670374419e-8, "W m^-2 K^-4", 0.0),
    "b_wien": (2.897771955e-3, "m K", 0.0), "b_wien_freq": (5.878925757e10, "Hz K^-1", 0.0),
    "c_1": (3.741771852e-16, "W m^2", 0.0), "c_2": (1.438776877e-2, "m K", 0.0),
    "R_inf": (10973731.568157, "m^-1", 1.2e-5), "Ry_eV": (13.60569312299, "eV", 1.5e-11),
    "a_0": (5.29177210544e-11, "m", 8.2e-21), "alpha": (7.2973525643e-3, "", 1.1e-12),
    "E_h": (4.359744722206e-18, "J", 4.8e-30), "lambda_C": (2.42631023538e-12, "m", 7.6e-22),
    "r_e": (2.8179403205e-15, "m", 1.3e-24), "sigma_T": (6.6524587051e-29, "m^2", 6.2e-38),
    "F": (96485.33212, "C mol^-1", 0.0), "mu_B": (9.2740100657e-24, "J T^-1", 2.9e-33),
    "mu_N": (5.0507837393e-27, "J T^-1", 1.6e-36), "mu_e": (-9.28476412e-24, "J T^-1", 8e-31),
    "mu_p": (1.41060671e-26, "J T^-1", 1.2e-33), "g_e": (-2.00231930436092, "", 3.6e-13),
    "Phi_0": (2.067833848e-15, "Wb", 0.0), "K_J": (483597.8484e9, "Hz V^-1", 0.0),
    "R_K": (25812.80745, "ohm", 0.0), "V_m": (22.41396954e-3, "m^3 mol^-1", 0.0),
    "n_0": (2.686780111e25, "m^-3", 0.0), "atm": (101325.0, "Pa", 0.0),
}

# IAU defined values (resolutions B2 2012 and B3 2015) and Earth / Moon data (NASA fact sheets)
ASTRONOMY = {
    "AU": (149597870700.0, "m", "astronomical unit (IAU 2012, exact)"),
    "ly": (9460730472580800.0, "m", "light year (Julian year × c, exact)"),
    "pc": (149597870700.0 * 648000 / math.pi, "m", "parsec (648000/π au, exact)"),
    "GM_sun": (1.3271244e20, "m^3 s^-2", "nominal solar mass parameter (IAU 2015)"),
    "M_sun": (1.3271244e20 / 6.6743e-11, "kg", "solar mass, GM_sun / G"),
    "R_sun": (6.957e8, "m", "nominal solar radius (IAU 2015)"),
    "L_sun": (3.828e26, "W", "nominal solar luminosity (IAU 2015)"),
    "M_earth": (5.9722e24, "kg", "Earth mass"),
    "R_earth": (6.371e6, "m", "Earth mean radius"),
    "R_earth_eq": (6.3781e6, "m", "Earth equatorial radius (IAU nominal)"),
    "M_moon": (7.346e22, "kg", "Moon mass"),
    "R_moon": (1.7374e6, "m", "Moon mean radius"),
    "d_moon": (3.844e8, "m", "mean Earth-Moon distance"),
    "year": (31557600.0, "s", "Julian year (365.25 days)"),
}

# NASA planetary fact sheet: mass (kg), mean radius (m), surface gravity (m/s²), mean distance from the Sun (m),
# orbital period (days). The Moon's distance and period are around the Earth.
PLANETS = {
    "sun": (1.989e30, 6.957e8, 274.0, 0.0, None),
    "mercury": (0.330e24, 2.4397e6, 3.7, 57.9e9, 88.0),
    "venus": (4.87e24, 6.0518e6, 8.9, 108.2e9, 224.7),
    "earth": (5.9722e24, 6.371e6, 9.8, 149.6e9, 365.2),
    "moon": (7.346e22, 1.7374e6, 1.6, 0.3844e9, 27.3),
    "mars": (0.642e24, 3.3895e6, 3.7, 228.0e9, 687.0),
    "jupiter": (1898e24, 69.911e6, 23.1, 778.5e9, 4331.0),
    "saturn": (568e24, 58.232e6, 9.0, 1432.0e9, 10747.0),
    "uranus": (86.8e24, 25.362e6, 8.7, 2867.0e9, 30589.0),
    "neptune": (102e24, 24.622e6, 11.0, 4515.0e9, 59800.0),
    "pluto": (0.0130e24, 1.188e6, 0.7, 5906.4e9, 90560.0),
}


@lru_cache(maxsize=1)
def table():
    """
    Build the constants table once, from SciPy's CODATA data or the typed-in fallback.

    Inputs:
        None.

    Returns:
        dict[str, dict]: key -> {"key", "symbol", "name", "value", "unit", "uncertainty", "exact", "aliases"}.
    """
    try:
        from scipy.constants import physical_constants
    except ImportError:                                # SciPy missing: the typed-in values are the same set
        physical_constants = {}
    rows = {}
    for key, symbol, name, aliases in _TABLE:
        value, unit, uncertainty = physical_constants.get(name, _FALLBACK[key])
        rows[key] = {"key": key, "symbol": symbol, "name": name, "value": float(value), "unit": unit,
                     "uncertainty": float(uncertainty), "exact": uncertainty == 0, "aliases": aliases}
    return rows


def value(key):
    """
    A constant's value in SI units (or in the unit the table gives, e.g. MeV for rest energies).

    Inputs:
        key (str): A key of the table, e.g. "c", "h", "m_e", or an ASTRONOMY key such as "AU".

    Returns:
        float: The value.

    Raises:
        ToolboxError: If the key is unknown.
    """
    rows = table()
    if key in rows:
        return rows[key]["value"]
    if key in ASTRONOMY:
        return ASTRONOMY[key][0]
    raise ToolboxError(f"Unknown constant '{key}'.")


def _normal(words):
    """
    Lower-case text with punctuation removed, for matching names.

    Inputs:
        words (str): Any text.

    Returns:
        str: The normalised text.
    """
    return " ".join("".join(ch if ch.isalnum() or ch in "_₀∞" else " " for ch in words.lower()).split())


@physics_operation("high", "Foundations", 'physical_constant("speed of light")')
def physical_constant(name):
    """
    Look up a physical constant (CODATA 2022) or an astronomical value (IAU) by key, symbol or plain name.

    Inputs:
        name (str): For example "c", "h", "planck", "speed of light", "electron mass", "AU", "parsec".

    Returns:
        dict: {"name", "symbol", "value", "unit", "uncertainty", "exact", "source"}.

    Raises:
        ToolboxError: If nothing matches (with suggestions).
    """
    wanted = text(name, "name")
    rows = table()
    for key, row in rows.items():
        if wanted in (key, row["symbol"]):
            return _show(row)
    for key, (amount, unit, about) in ASTRONOMY.items():
        if wanted.lower() == key.lower():
            return tidy({"name": about, "symbol": key, "value": amount, "unit": unit, "uncertainty": 0.0,
                         "exact": "exact" in about, "source": "IAU / NASA"})
    plain = _normal(wanted)
    for row in rows.values():
        if plain in [_normal(row["name"])] + [_normal(a) for a in row["aliases"]]:
            return _show(row)
    for key, (amount, unit, about) in ASTRONOMY.items():
        if plain and plain in _normal(about):
            return tidy({"name": about, "symbol": key, "value": amount, "unit": unit, "uncertainty": 0.0,
                         "exact": "exact" in about, "source": "IAU / NASA"})
    close = [row for row in rows.values() if plain and plain in _normal(row["name"] + " " + " ".join(row["aliases"]))]
    if len(close) == 1:
        return _show(close[0])
    hint = ", ".join(row["name"] for row in close[:6]) or "try list_physical_constants()"
    raise ToolboxError(f"No constant called '{wanted}'. Did you mean: {hint}?")


def _show(row):
    """
    The public form of one table row.

    Inputs:
        row (dict): A row of table().

    Returns:
        dict: {"name", "symbol", "value", "unit", "uncertainty", "exact", "source"}.
    """
    return tidy({"name": row["name"], "symbol": row["symbol"], "value": row["value"], "unit": row["unit"],
                 "uncertainty": row["uncertainty"], "exact": row["exact"], "source": CODATA_EDITION + " (NIST)"}, 15)


@physics_operation("high", "Foundations", 'list_physical_constants("mass")')
def list_physical_constants(search=None):
    """
    List the physical constants (CODATA 2022) and astronomical values, optionally only those matching words.

    Inputs:
        search (str | None): Words to look for in the names, e.g. "mass" or "magneton" (None = all).

    Returns:
        list[dict]: [{"key", "symbol", "name", "value", "unit", "exact"}] in table order.
    """
    plain = _normal(search) if isinstance(search, str) and search.strip() else ""
    rows = [{"key": row["key"], "symbol": row["symbol"], "name": row["name"], "value": row["value"],
             "unit": row["unit"], "exact": row["exact"]} for row in table().values()]
    rows += [{"key": key, "symbol": key, "name": about, "value": amount, "unit": unit, "exact": "exact" in about}
             for key, (amount, unit, about) in ASTRONOMY.items()]
    if plain:
        rows = [row for row in rows if all(word in _normal(row["name"] + " " + row["key"]) for word in plain.split())]
    return tidy(rows, 15)


@physics_operation("primary", "Earth and space", 'planet_data("mars")')
def planet_data(body):
    """
    NASA fact-sheet data for a planet, the Sun, the Moon or Pluto.

    Inputs:
        body (str): "sun", "mercury", "venus", "earth", "moon", "mars", "jupiter", "saturn", "uranus",
                    "neptune" or "pluto".

    Returns:
        dict: {"body", "mass (kg)", "radius (km)", "surface gravity (m/s²)", "gravity compared with Earth",
        "distance from the Sun (million km)", "orbital period (days)", "source"}.

    Raises:
        ToolboxError: If the body is unknown.
    """
    key = text(body, "body").lower()
    if key not in PLANETS:
        raise ToolboxError(f"Unknown body '{body}'. Choose one of: {', '.join(PLANETS)}.")
    mass, radius, gravity, distance, period = PLANETS[key]
    info = {"body": key.title(), "mass (kg)": mass, "radius (km)": radius / 1000, "surface gravity (m/s²)": gravity,
            "gravity compared with Earth": gravity / PLANETS["earth"][2]}
    if key == "moon":
        info["distance from the Earth (thousand km)"] = distance / 1e6
        info["orbital period around the Earth (days)"] = period
    elif key != "sun":
        info["distance from the Sun (million km)"] = distance / 1e9
        info["orbital period (days)"] = period
    info["source"] = "NASA planetary fact sheet"
    return tidy(info, 6)
