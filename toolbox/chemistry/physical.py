"""
toolbox/chemistry/physical.py

Physical chemistry at high-school level and the start of university (the "Quantities", "States and solutions",
"Energy", "Equilibrium", "Redox and electrochemistry" and "Kinetics and surfaces" groups of the study roadmap,
and "Physical" at university).

Solutions:      solution_concentration, dilution, concentration_units, colligative_properties,
                molar_mass_from_freezing_point, raoults_law
Gases:          van_der_waals
Energy:         thermochemistry (ΔH°, ΔS°, ΔG°, K from a table of standard values at 298 K), hess_law, gibbs_energy
Equilibrium:    equilibrium_ice, reaction_quotient, le_chatelier, ph_solution, buffer_ph, titration_curve,
                solubility_product
Electrochem.:   cell_potential, nernst_equation, electrolysis
Kinetics:       integrated_rate_law, rate_law_from_data, arrhenius, langmuir_isotherm
Phases:         antoine_vapour_pressure, clausius_clapeyron

Data: standard thermodynamic values at 298.15 K from the NBS tables as printed in Atkins' Physical Chemistry;
Ka, Kb and Ksp values at 25 °C and standard electrode potentials from the CRC Handbook; van der Waals constants
(bar L² mol⁻², L mol⁻¹) and Antoine constants (mmHg, °C) from standard tables. Each operation also takes your own
constants.
"""

import math
import re

from ..errors import ToolboxError
from ._base import chemistry_operation, integer, number, number_list, pick, positive, solve_missing, text, tidy
from .equations import balance, parse_equation_sides
from .formula import formula_mass, parse_formula, pretty_text

R = 8.314462618           # J/(mol K)
F = 96485.33212           # C/mol
KW = 1.0e-14              # water at 25 °C

# formula(state) -> (ΔfH° kJ/mol, S° J/(mol K), ΔfG° kJ/mol)
THERMO = {
    "H2O(l)": (-285.83, 69.91, -237.13), "H2O(g)": (-241.82, 188.83, -228.57), "H2O2(l)": (-187.78, 109.6, -120.35),
    "H2(g)": (0, 130.68, 0), "O2(g)": (0, 205.14, 0), "O3(g)": (142.7, 238.93, 163.2), "N2(g)": (0, 191.61, 0),
    "Cl2(g)": (0, 223.07, 0), "Br2(l)": (0, 152.23, 0), "I2(s)": (0, 116.14, 0), "C(s)": (0, 5.740, 0),
    "C(diamond)": (1.895, 2.377, 2.900), "S(s)": (0, 31.80, 0), "CO(g)": (-110.53, 197.67, -137.17),
    "CO2(g)": (-393.51, 213.74, -394.36), "CH4(g)": (-74.81, 186.26, -50.72), "C2H6(g)": (-84.68, 229.60, -32.82),
    "C2H4(g)": (52.26, 219.56, 68.15), "C2H2(g)": (226.73, 200.94, 209.20), "C3H8(g)": (-103.85, 269.91, -23.49),
    "C4H10(g)": (-126.15, 310.23, -17.03), "C8H18(l)": (-249.9, 361.1, 6.4), "C6H6(l)": (49.0, 173.3, 124.3),
    "CH3OH(l)": (-238.66, 126.8, -166.27), "C2H5OH(l)": (-277.69, 160.7, -174.78), "CH3COOH(l)": (-484.5, 159.8, -389.9),
    "C6H12O6(s)": (-1268, 212, -910), "C12H22O11(s)": (-2222, 360.2, -1543), "NH3(g)": (-46.11, 192.45, -16.45),
    "NO(g)": (90.25, 210.76, 86.55), "NO2(g)": (33.18, 240.06, 51.31), "N2O4(g)": (9.16, 304.29, 97.89),
    "N2O(g)": (82.05, 219.85, 104.20), "HNO3(l)": (-174.10, 155.60, -80.71), "NH4NO3(s)": (-365.56, 151.08, -183.87),
    "NH4Cl(s)": (-314.43, 94.6, -202.87), "SO2(g)": (-296.83, 248.22, -300.19), "SO3(g)": (-395.72, 256.76, -371.06),
    "H2S(g)": (-20.63, 205.79, -33.56), "H2SO4(l)": (-813.99, 156.90, -690.00), "HCl(g)": (-92.31, 186.91, -95.30),
    "HF(g)": (-271.1, 173.78, -273.2), "HBr(g)": (-36.40, 198.70, -53.45), "HI(g)": (26.48, 206.59, 1.70),
    "NaCl(s)": (-411.15, 72.13, -384.14), "NaOH(s)": (-425.61, 64.46, -379.49), "Na2CO3(s)": (-1130.68, 134.98, -1044.44),
    "NaHCO3(s)": (-950.81, 101.7, -851.0), "KCl(s)": (-436.75, 82.59, -409.14), "KClO3(s)": (-397.73, 143.1, -296.25),
    "CaCO3(s)": (-1206.9, 92.9, -1128.8), "CaO(s)": (-635.09, 39.75, -604.03), "Ca(OH)2(s)": (-986.09, 83.39, -898.49),
    "MgO(s)": (-601.70, 26.94, -569.43), "Fe2O3(s)": (-824.2, 87.40, -742.2), "Fe3O4(s)": (-1118.4, 146.4, -1015.4),
    "Al2O3(s)": (-1675.7, 50.92, -1582.3), "CuO(s)": (-157.3, 42.63, -129.7), "ZnO(s)": (-348.28, 43.64, -318.30),
    "SiO2(s)": (-910.94, 41.84, -856.64), "AgCl(s)": (-127.07, 96.2, -109.79), "PbO(s)": (-217.32, 68.70, -187.89),
    "Na(s)": (0, 51.21, 0), "K(s)": (0, 64.18, 0), "Li(s)": (0, 29.12, 0), "Mg(s)": (0, 32.68, 0), "Ca(s)": (0, 41.42, 0),
    "Al(s)": (0, 28.33, 0), "Fe(s)": (0, 27.28, 0), "Cu(s)": (0, 33.15, 0), "Zn(s)": (0, 41.63, 0), "Ag(s)": (0, 42.55, 0),
    "Pb(s)": (0, 64.81, 0), "Si(s)": (0, 18.83, 0), "H+(aq)": (0, 0, 0), "OH-(aq)": (-229.99, -10.75, -157.24),
    "Na+(aq)": (-240.12, 59.0, -261.91), "K+(aq)": (-252.38, 102.5, -283.27), "Cl-(aq)": (-167.16, 56.5, -131.23),
    "Ag+(aq)": (105.58, 72.68, 77.11), "Ca2+(aq)": (-542.83, -53.1, -553.58), "CO3^2-(aq)": (-677.14, -56.9, -527.81),
    "Cu2+(aq)": (64.77, -99.6, 65.49), "Zn2+(aq)": (-153.89, -112.1, -147.06),
}
DEFAULT_STATE = {"H2O": "l", "C": "s", "Br2": "l", "I2": "s", "S": "s", "CH3OH": "l", "C2H5OH": "l", "CH3COOH": "l",
                 "C8H18": "l", "C6H6": "l", "H2O2": "l", "HNO3": "l", "H2SO4": "l"}

KA = {"acetic": 1.75e-5, "ethanoic": 1.75e-5, "formic": 1.8e-4, "methanoic": 1.8e-4, "hydrofluoric": 6.8e-4,
      "hf": 6.8e-4, "hcn": 6.2e-10, "hydrocyanic": 6.2e-10, "benzoic": 6.3e-5, "nitrous": 5.6e-4,
      "hypochlorous": 3.0e-8, "carbonic": 4.5e-7, "phosphoric": 6.9e-3, "lactic": 1.4e-4, "ammonium": 5.6e-10,
      "citric": 7.4e-4}
KB = {"ammonia": 1.8e-5, "methylamine": 4.4e-4, "pyridine": 1.7e-9, "aniline": 4.3e-10}

# salt -> (Ksp at 25 °C, cations per formula, anions per formula)
KSP = {"AgCl": (1.77e-10, 1, 1), "AgBr": (5.35e-13, 1, 1), "AgI": (8.52e-17, 1, 1), "BaSO4": (1.08e-10, 1, 1),
       "CaCO3": (3.36e-9, 1, 1), "CaSO4": (4.93e-5, 1, 1), "PbSO4": (2.53e-8, 1, 1), "CaF2": (3.45e-11, 1, 2),
       "PbI2": (9.8e-9, 1, 2), "PbCl2": (1.70e-5, 1, 2), "Mg(OH)2": (5.61e-12, 1, 2), "Ca(OH)2": (5.02e-6, 1, 2),
       "Ag2CrO4": (1.12e-12, 2, 1), "Ag2SO4": (1.20e-5, 2, 1), "Fe(OH)3": (2.79e-39, 1, 3), "Al(OH)3": (3e-34, 1, 3),
       "Cu(OH)2": (2.2e-20, 1, 2), "Zn(OH)2": (3e-17, 1, 2), "BaCO3": (2.58e-9, 1, 1)}

# couple -> (standard reduction potential V, electrons, half-equation)
POTENTIALS = {
    "Li": (-3.04, 1, "Li+ + e- -> Li"), "K": (-2.93, 1, "K+ + e- -> K"), "Ca": (-2.87, 2, "Ca2+ + 2e- -> Ca"),
    "Na": (-2.71, 1, "Na+ + e- -> Na"), "Mg": (-2.37, 2, "Mg2+ + 2e- -> Mg"), "Al": (-1.66, 3, "Al3+ + 3e- -> Al"),
    "H2O/H2": (-0.83, 2, "2H2O + 2e- -> H2 + 2OH-"), "Zn": (-0.76, 2, "Zn2+ + 2e- -> Zn"),
    "Cr": (-0.74, 3, "Cr3+ + 3e- -> Cr"), "Fe": (-0.44, 2, "Fe2+ + 2e- -> Fe"), "Cd": (-0.40, 2, "Cd2+ + 2e- -> Cd"),
    "Co": (-0.28, 2, "Co2+ + 2e- -> Co"), "Ni": (-0.26, 2, "Ni2+ + 2e- -> Ni"), "Sn": (-0.14, 2, "Sn2+ + 2e- -> Sn"),
    "Pb": (-0.13, 2, "Pb2+ + 2e- -> Pb"), "H2": (0.00, 2, "2H+ + 2e- -> H2"), "Cu": (0.34, 2, "Cu2+ + 2e- -> Cu"),
    "O2/OH-": (0.40, 4, "O2 + 2H2O + 4e- -> 4OH-"), "I2": (0.54, 2, "I2 + 2e- -> 2I-"),
    "Fe3+/Fe2+": (0.77, 1, "Fe3+ + e- -> Fe2+"), "Ag": (0.80, 1, "Ag+ + e- -> Ag"), "Hg": (0.85, 2, "Hg2+ + 2e- -> Hg"),
    "Br2": (1.07, 2, "Br2 + 2e- -> 2Br-"), "Pt": (1.18, 2, "Pt2+ + 2e- -> Pt"), "O2": (1.23, 4, "O2 + 4H+ + 4e- -> 2H2O"),
    "Cr2O7": (1.33, 6, "Cr2O7^2- + 14H+ + 6e- -> 2Cr3+ + 7H2O"), "Cl2": (1.36, 2, "Cl2 + 2e- -> 2Cl-"),
    "Au": (1.50, 3, "Au3+ + 3e- -> Au"), "MnO4": (1.51, 5, "MnO4- + 8H+ + 5e- -> Mn2+ + 4H2O"),
    "F2": (2.87, 2, "F2 + 2e- -> 2F-"),
}
COUPLE_ALIASES = {"lithium": "Li", "potassium": "K", "calcium": "Ca", "sodium": "Na", "magnesium": "Mg",
                  "aluminium": "Al", "aluminum": "Al", "zinc": "Zn", "iron": "Fe", "nickel": "Ni", "tin": "Sn",
                  "lead": "Pb", "hydrogen": "H2", "copper": "Cu", "silver": "Ag", "gold": "Au", "chlorine": "Cl2",
                  "bromine": "Br2", "iodine": "I2", "fluorine": "F2", "oxygen": "O2", "permanganate": "MnO4",
                  "dichromate": "Cr2O7", "cadmium": "Cd", "cobalt": "Co", "chromium": "Cr", "mercury": "Hg",
                  "platinum": "Pt", "she": "H2"}

VDW = {"He": (0.0346, 0.0238), "H2": (0.2476, 0.02661), "N2": (1.370, 0.0387), "O2": (1.382, 0.03186),
       "Ar": (1.355, 0.03201), "CO2": (3.640, 0.04267), "CH4": (2.283, 0.04278), "NH3": (4.225, 0.0371),
       "H2O": (5.536, 0.03049), "Cl2": (6.579, 0.05622), "CO": (1.505, 0.03985), "C2H6": (5.562, 0.0638)}

# solvent -> (Kb, Kf in K kg/mol, normal boiling point °C, freezing point °C)
SOLVENTS = {"water": (0.512, 1.86, 100.0, 0.0), "benzene": (2.53, 5.12, 80.1, 5.5), "ethanol": (1.22, 1.99, 78.4, -114.1),
            "acetic acid": (3.07, 3.90, 118.1, 16.6), "cyclohexane": (2.79, 20.0, 80.7, 6.5), "camphor": (5.95, 37.7, 207.4, 178.8),
            "chloroform": (3.63, 4.68, 61.2, -63.5)}

# Antoine constants (log10 P[mmHg] = A - B / (C + T[°C])) and their temperature range
ANTOINE = {"water": (8.07131, 1730.63, 233.426, 1, 100), "ethanol": (8.20417, 1642.89, 230.300, -57, 80),
           "methanol": (8.08097, 1582.271, 239.726, 15, 84), "acetone": (7.02447, 1161.0, 224.0, -32, 77),
           "benzene": (6.90565, 1211.033, 220.790, 8, 103), "toluene": (6.95464, 1344.8, 219.482, 6, 137),
           "chloroform": (6.95465, 1170.966, 226.232, -10, 60), "hexane": (6.87601, 1171.17, 224.41, -25, 92)}


# ---------------------------------------------------------------------------- solutions

@chemistry_operation("high", "Quantities", 'solution_concentration(formula="NaCl", mass=5.85, volume=0.5)')
def solution_concentration(concentration=None, moles=None, volume=None, formula=None, mass=None):
    """
    Molar concentration c = n / V (mol/L); give any two of concentration, moles and volume - or the formula and the
    mass of solute instead of the moles.

    Inputs:
        concentration (float | None): mol/L.
        moles (float | None):         mol of solute.
        volume (float | None):        L of solution.
        formula (str | None):         The solute (with mass).
        mass (float | None):          g of solute.

    Returns:
        dict: {"solved_for", "concentration (mol/L)", "moles (mol)", "volume (L)", "mass (g)"}.
    """
    m_molar = None
    if formula is not None:
        m_molar = formula_mass(parse_formula(formula).counts)
        if mass is not None:
            if moles is not None:
                raise ToolboxError("Give the mass or the moles, not both.")
            moles = positive(mass, "mass") / m_molar
    result = solve_missing({"concentration": concentration, "moles": moles, "volume": volume},
                           lambda s: s["concentration"] * s["volume"] - s["moles"],
                           {"concentration": "mol/L", "moles": "mol", "volume": "L"})
    if m_molar:
        result["mass (g)"] = tidy(result["moles (mol)"] * m_molar)
    return result


@chemistry_operation("high", "Quantities", 'dilution(c1=2.0, v1=0.05, c2=0.5)')
def dilution(c1=None, v1=None, c2=None, v2=None):
    """
    Diluting a solution keeps the moles of solute: c₁V₁ = c₂V₂. Give three and get the fourth (and the water to
    add, V₂ - V₁).

    Inputs:
        c1, v1 (float | None): Starting concentration and volume.
        c2, v2 (float | None): Final concentration and volume (same units).

    Returns:
        dict: {"solved_for", "c1", "v1", "c2", "v2", "solvent to add"}.
    """
    result = solve_missing({"c1": c1, "v1": v1, "c2": c2, "v2": v2}, lambda s: s["c1"] * s["v1"] - s["c2"] * s["v2"],
                           {"c1": "", "v1": "", "c2": "", "v2": ""})
    if result["c2"] > result["c1"]:
        raise ToolboxError("Dilution cannot make a solution more concentrated (c2 > c1).")
    result["solvent to add"] = tidy(result["v2"] - result["v1"])
    return result


@chemistry_operation("high", "States and solutions", 'concentration_units("NaCl", 58.44, 1000, density=1.04)')
def concentration_units(solute, solute_mass, solvent_mass, density=None, solvent="H2O"):
    """
    One solution in every unit: molality (mol/kg solvent), mass percentage, mole fraction, ppm and, with the
    solution's density, molarity (mol/L).

    Inputs:
        solute (str):            The solute's formula.
        solute_mass (float):     g.
        solvent_mass (float):    g.
        density (float | None):  g/mL of the solution.
        solvent (str):           The solvent's formula (default water).

    Returns:
        dict: {"molality (mol/kg)", "mass percent", "mole fraction of solute", "ppm by mass", "molarity (mol/L)"}.
    """
    ms, mv = positive(solute_mass, "solute_mass"), positive(solvent_mass, "solvent_mass")
    n_solute = ms / formula_mass(parse_formula(solute).counts)
    n_solvent = mv / formula_mass(parse_formula(solvent).counts)
    result = {"molality (mol/kg)": n_solute / (mv / 1000), "mass percent": ms / (ms + mv) * 100,
              "mole fraction of solute": n_solute / (n_solute + n_solvent), "ppm by mass": ms / (ms + mv) * 1e6}
    if density is not None:
        volume = (ms + mv) / positive(density, "density") / 1000
        result["molarity (mol/L)"] = n_solute / volume
    return tidy(result, 6)


def _solvent(name):
    """
    Colligative constants of a solvent.

    Inputs:
        name (str): The solvent.

    Returns:
        tuple: (Kb, Kf, boiling point, freezing point).
    """
    key = text(name, "solvent").lower()
    if key not in SOLVENTS:
        raise ToolboxError(f"Unknown solvent '{name}'. Known: {', '.join(SOLVENTS)}.")
    return SOLVENTS[key]


@chemistry_operation("high", "States and solutions", 'colligative_properties(0.5, 1.0, vant_hoff=2)')
def colligative_properties(solute_moles, solvent_kg, solvent="water", vant_hoff=1.0, volume=None, temperature=298.15):
    """
    Colligative properties depend only on how many particles are dissolved: boiling-point elevation ΔT_b = i K_b m,
    freezing-point depression ΔT_f = i K_f m, the vapour-pressure lowering (Raoult) and, with the solution volume,
    the osmotic pressure Π = i c R T. NaCl gives i ≈ 2, CaCl₂ i ≈ 3.

    Inputs:
        solute_moles (float):  mol of solute.
        solvent_kg (float):    kg of solvent.
        solvent (str):         water, benzene, ethanol, acetic acid, cyclohexane, camphor, chloroform.
        vant_hoff (float):     i, particles per formula unit (default 1).
        volume (float | None): L of solution (for the osmotic pressure).
        temperature (float):   K (default 298.15).

    Returns:
        dict: {"molality (mol/kg)", "boiling point rise (K)", "new boiling point (°C)", "freezing point drop (K)",
        "new freezing point (°C)", "osmotic pressure (atm)"}.
    """
    n, kg = positive(solute_moles, "solute_moles"), positive(solvent_kg, "solvent_kg")
    i = positive(vant_hoff, "vant_hoff")
    kb, kf, bp, fp = _solvent(solvent)
    m = n / kg
    result = {"molality (mol/kg)": m, "boiling point rise (K)": i * kb * m, "new boiling point (°C)": bp + i * kb * m,
              "freezing point drop (K)": i * kf * m, "new freezing point (°C)": fp - i * kf * m}
    if volume is not None:
        c = n / positive(volume, "volume")
        result["osmotic pressure (atm)"] = i * c * 0.082057366 * positive(temperature, "temperature")
    return tidy(result, 6)


@chemistry_operation("high", "States and solutions", 'molar_mass_from_freezing_point(2.0, 0.1, 0.62)')
def molar_mass_from_freezing_point(solute_grams, solvent_kg, depression, solvent="water", vant_hoff=1.0):
    """
    Find an unknown solute's molar mass from the freezing-point depression it causes: M = i K_f g / (ΔT_f × kg).

    Inputs:
        solute_grams (float): g of solute.
        solvent_kg (float):   kg of solvent.
        depression (float):   ΔT_f, K.
        solvent (str):        The solvent (default water).
        vant_hoff (float):    i (default 1).

    Returns:
        dict: {"molar mass (g/mol)", "molality (mol/kg)"}.
    """
    g, kg, dt = positive(solute_grams, "solute_grams"), positive(solvent_kg, "solvent_kg"), positive(depression, "depression")
    _, kf, _, _ = _solvent(solvent)
    molality = dt / (kf * positive(vant_hoff, "vant_hoff"))
    return tidy({"molar mass (g/mol)": g / (molality * kg), "molality (mol/kg)": molality}, 6)


@chemistry_operation("high", "States and solutions", 'raoults_law(0.4, 95.1, 28.4)')
def raoults_law(mole_fraction_a, pressure_a, pressure_b):
    """
    An ideal mixture of two volatile liquids (Raoult's law): pᵢ = xᵢ pᵢ*, total pressure p_A + p_B, and the vapour is
    richer in the more volatile liquid (Dalton), y_A = p_A / p - the basis of fractional distillation.

    Inputs:
        mole_fraction_a (float): x_A in the liquid (0-1).
        pressure_a (float):      Vapour pressure of pure A (any unit).
        pressure_b (float):      Vapour pressure of pure B (same unit).

    Returns:
        dict: {"partial pressure A", "partial pressure B", "total pressure", "vapour mole fraction A"}.
    """
    xa = number(mole_fraction_a, "mole_fraction_a")
    if not 0 <= xa <= 1:
        raise ToolboxError("'mole_fraction_a' must be between 0 and 1.")
    pa, pb = positive(pressure_a, "pressure_a"), positive(pressure_b, "pressure_b")
    a, b = xa * pa, (1 - xa) * pb
    return tidy({"partial pressure A": a, "partial pressure B": b, "total pressure": a + b, "vapour mole fraction A": a / (a + b)}, 6)


@chemistry_operation("high", "States and solutions", 'van_der_waals("CO2", 1, 0.5, 300)')
def van_der_waals(gas, moles, volume, temperature, a=None, b=None):
    """
    A real gas: the van der Waals equation (p + a n²/V²)(V - n b) = n R T, compared with the ideal gas; the
    compressibility Z = pV/nRT shows how far from ideal it is (a: attraction, b: molecular volume).

    Inputs:
        gas (str):           He, H2, N2, O2, Ar, CO2, CH4, NH3, H2O, Cl2, CO, C2H6 (or any name with a and b).
        moles (float):       mol.
        volume (float):      L.
        temperature (float): K.
        a (float | None):    bar L² mol⁻².
        b (float | None):    L mol⁻¹.

    Returns:
        dict: {"real pressure (bar)", "ideal pressure (bar)", "compressibility Z", "deviation (%)"}.
    """
    if a is None or b is None:
        key = text(gas, "gas")
        if key not in VDW:
            raise ToolboxError(f"No van der Waals constants for '{gas}'. Known: {', '.join(VDW)} - or give a and b.")
        a, b = VDW[key]
    n, v, t = positive(moles, "moles"), positive(volume, "volume"), positive(temperature, "temperature")
    a, b = positive(a, "a", allow_zero=True), positive(b, "b", allow_zero=True)
    if v <= n * b:
        raise ToolboxError("The volume is smaller than the molecules themselves take up (V ≤ n b).")
    r_bar = 0.08314462618
    real = n * r_bar * t / (v - n * b) - a * n * n / (v * v)
    ideal = n * r_bar * t / v
    return tidy({"real pressure (bar)": real, "ideal pressure (bar)": ideal, "compressibility Z": real * v / (n * r_bar * t),
                 "deviation (%)": (real / ideal - 1) * 100}, 6)


# ---------------------------------------------------------------------------- energy

def _thermo_key(formula):
    """
    Find a substance in the thermodynamic table, adding its usual state if none was written.

    Inputs:
        formula (str): For example "H2O(l)", "CO2", "Na+(aq)".

    Returns:
        str: The table key.
    """
    raw = formula.replace(" ", "")
    candidates = [raw]
    if not re.search(r"\((s|l|g|aq|diamond)\)$", raw):
        parsed = parse_formula(raw)
        state = DEFAULT_STATE.get(raw, "aq" if parsed.charge else None)
        candidates = [f"{raw}({state})"] if state else [f"{raw}({s})" for s in ("g", "s", "l", "aq")]
    for key in candidates:
        if key in THERMO:
            return key
        for alias in (key.replace("^", "").replace("{", "").replace("}", ""),):
            for table_key in THERMO:
                if table_key.replace("^", "") == alias:
                    return table_key
    raise ToolboxError(f"No standard thermodynamic data for '{formula}'. Known: {', '.join(sorted(THERMO))}.")


@chemistry_operation("high", "Energy", 'thermochemistry("CH4 + O2 -> CO2 + H2O(l)")')
def thermochemistry(equation, temperature=298.15):
    """
    Standard reaction enthalpy, entropy and Gibbs energy from tabulated values (Hess's law with formation
    values): ΔH° = Σν ΔfH°(products) - Σν ΔfH°(reactants), and the same for S° and ΔfG°; then K = e^(-ΔG°/RT) and
    the temperature where the reaction changes from spontaneous to not (ΔG = 0). Write a state such as (l) or (g)
    where it matters (H2O defaults to liquid).

    Inputs:
        equation (str):       The reaction (balanced for you), e.g. "CH4 + O2 -> CO2 + H2O(l)".
        temperature (float):  K for ΔG = ΔH - TΔS (default 298.15).

    Returns:
        dict: {"balanced", "ΔH° (kJ/mol)", "ΔS° (J/(mol K))", "ΔG° at 298 K (kJ/mol)", "ΔG at T (kJ/mol)", "K at T",
        "exothermic", "spontaneous at T", "crossover temperature (K)"}.
    """
    reactants, products = parse_equation_sides(equation)
    plain = [re.sub(r"\((s|l|g|aq|diamond)\)$", "", f) for f in reactants + products]
    rc, pc, _ = balance(plain[:len(reactants)], plain[len(reactants):])
    keys = [_thermo_key(f) for f in reactants + products]
    coefs = [-c for c in rc] + pc
    dh = sum(c * THERMO[k][0] for c, k in zip(coefs, keys))
    ds = sum(c * THERMO[k][1] for c, k in zip(coefs, keys))
    dg298 = sum(c * THERMO[k][2] for c, k in zip(coefs, keys))
    t = positive(temperature, "temperature")
    dg = dh - t * ds / 1000 if t != 298.15 else dg298
    side = lambda fs, cs: " + ".join(f"{c} {pretty_text(f)}" if c != 1 else pretty_text(f) for f, c in zip(fs, cs))  # noqa: E731
    cross = dh * 1000 / ds if ds and dh * ds > 0 else None
    exponent = -dg * 1000 / (R * t)
    return tidy({"balanced": f"{side(keys[:len(reactants)], rc)} → {side(keys[len(reactants):], pc)}",
                 "ΔH° (kJ/mol)": dh, "ΔS° (J/(mol K))": ds, "ΔG° at 298 K (kJ/mol)": dg298, "ΔG at T (kJ/mol)": dg,
                 "K at T": math.exp(exponent) if exponent < 700 else f"e^{exponent:.4g}", "exothermic": dh < 0,
                 "spontaneous at T": dg < 0, "crossover temperature (K)": cross}, 6)


@chemistry_operation("high", "Energy", 'hess_law("C + 2 H2 -> CH4", [["C + O2 -> CO2", -393.5], '
                                       '["H2 + 0.5 O2 -> H2O", -285.8], ["CH4 + 2 O2 -> CO2 + 2 H2O", -890.3]])')
def hess_law(target, steps):
    """
    Hess's law: the enthalpy of a reaction is the same whatever the route. Finds the multiples of known reactions
    that add up to the target (solving a linear system) and adds their ΔH values.

    Inputs:
        target (str):  The reaction wanted, as written (coefficients matter here), e.g. "C + 2 H2 -> CH4".
        steps (list):  [[equation, ΔH], ...] with their own coefficients.

    Returns:
        dict: {"ΔH (kJ/mol)", "multiples": [{"equation", "times", "ΔH contribution"}]}.
    """
    from ._base import sympy as _sympy
    sp = _sympy()

    def vector(equation):
        """
        Net amounts of each substance in an equation (products positive), with the written coefficients.

        Inputs:
            equation (str): The equation.

        Returns:
            dict: formula -> net coefficient.
        """
        source = text(equation, "equation")
        sides = re.split(r"\s*(?:<=>|⇌|→|->|=)\s*", source)
        if len(sides) != 2:
            raise ToolboxError(f"'{equation}' needs one arrow.")
        net = {}
        for sign, side in ((-1, sides[0]), (1, sides[1])):
            for term in re.split(r"\s\+\s", f" {side.strip()} "):
                term = term.strip()
                if not term:
                    continue
                match = re.match(r"^(\d+(?:\.\d+)?(?:/\d+)?)\s*", term)
                coef = sp.nsimplify(match.group(1)) if match else 1
                name = term[match.end():] if match else term
                key = re.sub(r"\s", "", name)
                net[key] = net.get(key, 0) + sign * coef
        return net

    goal = vector(target)
    if not isinstance(steps, (list, tuple)) or not steps:
        raise ToolboxError("'steps' must be a list of [equation, ΔH].")
    known = []
    for i, step in enumerate(steps):
        if not isinstance(step, (list, tuple)) or len(step) != 2:
            raise ToolboxError(f"'steps[{i}]' must be [equation, ΔH].")
        known.append((step[0], vector(step[0]), number(step[1], f"steps[{i}] ΔH")))
    species = sorted(set(goal) | {s for _, v, _ in known for s in v})
    xs = sp.symbols(f"x0:{len(known)}")
    eqs = [sum(x * v.get(s, 0) for x, (_, v, _) in zip(xs, known)) - goal.get(s, 0) for s in species]
    solution = sp.solve(eqs, xs, dict=True)
    if not solution:
        raise ToolboxError("These reactions cannot be combined into the target.")
    times = [sp.sympify(solution[0].get(x, 0)).subs({y: 0 for y in xs}) for x in xs]
    check = {s_: sum(t * v.get(s_, 0) for t, (_, v, _) in zip(times, known)) for s_ in species}
    if any(sp.simplify(check[s_] - goal.get(s_, 0)) != 0 for s_ in species):
        raise ToolboxError("These reactions cannot be combined into the target.")
    total = sum(float(t) * dh for t, (_, _, dh) in zip(times, known))
    return tidy({"ΔH (kJ/mol)": total, "multiples": [{"equation": eq, "times": float(t), "ΔH contribution": float(t) * dh}
                                                     for t, (eq, _, dh) in zip(times, known)]}, 7)


@chemistry_operation("high", "Energy", 'gibbs_energy(-92.2, -198.7, 298)')
def gibbs_energy(enthalpy, entropy, temperature):
    """
    Gibbs energy ΔG = ΔH - TΔS (spontaneous when negative), the equilibrium constant K = e^(-ΔG/RT), and the
    temperature where the sign changes: below it the Haber process (ΔH < 0, ΔS < 0) is favourable.

    Inputs:
        enthalpy (float):    ΔH, kJ/mol.
        entropy (float):     ΔS, J/(mol K).
        temperature (float): T, K.

    Returns:
        dict: {"ΔG (kJ/mol)", "K", "spontaneous", "crossover temperature (K)", "favoured at"}.
    """
    dh, ds, t = number(enthalpy, "enthalpy"), number(entropy, "entropy"), positive(temperature, "temperature")
    dg = dh - t * ds / 1000
    exponent = -dg * 1000 / (R * t)
    cross = dh * 1000 / ds if ds and dh * ds > 0 else None
    favoured = {(True, True): "high temperatures", (False, False): "low temperatures", (False, True): "all temperatures",
                (True, False): "no temperature"}[(dh > 0, ds > 0)]
    return tidy({"ΔG (kJ/mol)": dg, "K": math.exp(exponent) if exponent < 700 else f"e^{exponent:.4g}", "spontaneous": dg < 0,
                 "crossover temperature (K)": cross, "favoured at": favoured}, 6)


# ---------------------------------------------------------------------------- equilibrium

def _gas_or_solution(formula):
    """
    Whether a species appears in K (gases and dissolved species do; pure solids and liquids do not).

    Inputs:
        formula (str): The species, perhaps with a state.

    Returns:
        bool: True if it is in the expression.
    """
    return not re.search(r"\((s|l)\)$", formula.replace(" ", ""))


@chemistry_operation("high", "Equilibrium", 'equilibrium_ice("N2O4 -> NO2", {"N2O4": 0.1, "NO2": 0}, 4.6e-3)')
def equilibrium_ice(equation, initial, k):
    """
    An ICE table (Initial, Change, Equilibrium): from starting concentrations and K, the equilibrium
    concentrations, solving K = Π[products]^ν / Π[reactants]^ν exactly for the extent x (pure solids and liquids,
    marked (s) or (l), are left out of K).

    Inputs:
        equation (str):   The reaction (balanced for you), e.g. "H2 + I2 -> HI".
        initial (dict):   Starting concentrations (or partial pressures) of each species, e.g. {"H2": 1, "I2": 1}.
        k (float):        The equilibrium constant.

    Returns:
        dict: {"balanced", "extent x", "equilibrium": {species: value}, "K check", "direction"}.
    """
    from scipy.optimize import brentq
    reactants, products = parse_equation_sides(equation)
    plain = [re.sub(r"\((s|l|g|aq)\)$", "", f) for f in reactants + products]
    rc, pc, _ = balance(plain[:len(reactants)], plain[len(reactants):])
    species = reactants + products
    nu = [-c for c in rc] + pc
    kk = positive(k, "k")
    if not isinstance(initial, dict):
        raise ToolboxError("'initial' must map species to starting concentrations.")
    lookup = {re.sub(r"\((s|l|g|aq)\)$", "", key.replace(" ", "")): positive(v, f"initial[{key}]", allow_zero=True)
              for key, v in initial.items()}
    c0 = [lookup.get(p.replace(" ", ""), 0.0) for p in plain]
    active = [_gas_or_solution(f) for f in species]

    def q_minus_k(x):
        """
        log Q(x) - log K for the extent x.

        Inputs:
            x (float): The extent.

        Returns:
            float: The difference (large positive / negative at the limits).
        """
        log_q = 0.0
        for c, n, on in zip(c0, nu, active):
            if not on:
                continue
            value_ = c + n * x
            if value_ <= 0:
                return -1e300 if n > 0 else 1e300
            log_q += n * math.log(value_)
        return log_q - math.log(kk)

    lo = max([-c / n for c, n, on in zip(c0, nu, active) if on and n > 0] + [-1e12])
    hi = min([-c / n for c, n, on in zip(c0, nu, active) if on and n < 0] + [1e12])
    if lo >= hi:
        raise ToolboxError("These starting amounts cannot reach equilibrium (check them).")
    eps = (hi - lo) * 1e-15 + 1e-300
    x = brentq(q_minus_k, lo + eps, hi - eps, xtol=1e-16, rtol=1e-14, maxiter=500)
    final = {pretty_text(f): (c + n * x if on else "pure solid/liquid") for f, c, n, on in zip(species, c0, nu, active)}
    q = math.exp(q_minus_k(x) + math.log(kk))
    side = lambda fs, cs: " + ".join(f"{c} {pretty_text(f)}" if c != 1 else pretty_text(f) for f, c in zip(fs, cs))  # noqa: E731
    return tidy({"balanced": f"{side(reactants, rc)} ⇌ {side(products, pc)}", "extent x": x, "equilibrium": final,
                 "K check": q, "direction": "forward (to the right)" if x > 0 else ("backward (to the left)" if x < 0 else "none")}, 7)


@chemistry_operation("high", "Equilibrium", 'reaction_quotient("N2 + H2 -> NH3", {"N2": 1, "H2": 3, "NH3": 0.5}, 6.0e-2)')
def reaction_quotient(equation, concentrations, k):
    """
    The reaction quotient Q (the K expression with the present concentrations): if Q < K the reaction goes forward,
    if Q > K it goes backward, if Q = K it is at equilibrium.

    Inputs:
        equation (str):         The reaction (balanced for you).
        concentrations (dict):  Present concentrations of every species in K.
        k (float):              The equilibrium constant.

    Returns:
        dict: {"Q", "K", "direction"}.
    """
    reactants, products = parse_equation_sides(equation)
    plain = [re.sub(r"\((s|l|g|aq)\)$", "", f) for f in reactants + products]
    rc, pc, _ = balance(plain[:len(reactants)], plain[len(reactants):])
    nu = [-c for c in rc] + pc
    kk = positive(k, "k")
    lookup = {key.replace(" ", ""): positive(v, f"concentrations[{key}]", allow_zero=True) for key, v in concentrations.items()}
    q = 1.0
    for f, p, n in zip(reactants + products, plain, nu):
        if not _gas_or_solution(f):
            continue
        if p not in lookup:
            raise ToolboxError(f"Give the concentration of {p}.")
        if lookup[p] == 0:
            q = 0.0 if n > 0 else math.inf
            break
        q *= lookup[p] ** n
    direction = "at equilibrium" if math.isclose(q, kk, rel_tol=1e-9) else ("forward (Q < K)" if q < kk else "backward (Q > K)")
    return tidy({"Q": q, "K": kk, "direction": direction})


@chemistry_operation("high", "Equilibrium", 'le_chatelier("N2(g) + 3 H2(g) -> 2 NH3(g)", "increase pressure", '
                                            'enthalpy=-92)')
def le_chatelier(equation, change, enthalpy=None):
    """
    Le Chatelier's principle: an equilibrium shifts to oppose a change. Adding a substance shifts away from it;
    higher pressure shifts to the side with fewer gas moles; heating shifts in the endothermic direction; a
    catalyst or an inert gas at constant volume changes nothing.

    Inputs:
        equation (str):           The reaction with states, e.g. "N2(g) + 3 H2(g) -> 2 NH3(g)".
        change (str):             "add X", "remove X", "increase pressure", "decrease pressure",
                                  "increase temperature", "decrease temperature", "add catalyst", "add inert gas".
        enthalpy (float | None):  ΔH of the forward reaction, kJ/mol (needed for temperature changes).

    Returns:
        dict: {"shift", "reason", "K changes"}.
    """
    reactants, products = parse_equation_sides(equation)
    plain = [re.sub(r"\((s|l|g|aq)\)$", "", f) for f in reactants + products]
    rc, pc, _ = balance(plain[:len(reactants)], plain[len(reactants):])
    gas = lambda forms, coefs: sum(c for f, c in zip(forms, coefs) if f.replace(" ", "").endswith("(g)"))   # noqa: E731
    g_left, g_right = gas(reactants, rc), gas(products, pc)
    what = text(change, "change").lower().strip()
    if what.startswith(("add ", "remove ", "increase concentration of ", "decrease concentration of ")):
        if "catalyst" in what:
            return {"shift": "none", "reason": "a catalyst speeds up both directions equally", "K changes": False}
        if "inert" in what:
            return {"shift": "none (at constant volume)", "reason": "partial pressures of the reacting gases do not change",
                    "K changes": False}
        target = what.split()[-1]
        named = next((p for p in plain if p.replace(" ", "").lower() == target), None)
        if named is None:
            raise ToolboxError(f"'{target}' is not in the equation.")
        side = "left" if named in plain[:len(reactants)] else "right"
        target = pretty_text(named)
        adding = what.startswith(("add", "increase"))
        shift = ("right (forward)" if side == "left" else "left (backward)") if adding else \
            ("left (backward)" if side == "left" else "right (forward)")
        return {"shift": shift, "reason": f"the equilibrium moves to {'use up' if adding else 'replace'} the {target}",
                "K changes": False}
    if "pressure" in what or "volume" in what:
        up = ("increase pressure" in what) or ("decrease volume" in what)
        if g_left == g_right:
            return {"shift": "none", "reason": "both sides have the same number of gas moles", "K changes": False}
        fewer = "right (forward)" if g_right < g_left else "left (backward)"
        more = "left (backward)" if g_right < g_left else "right (forward)"
        return {"shift": fewer if up else more, "reason": f"gas moles: {g_left} on the left, {g_right} on the right; higher "
                "pressure favours fewer moles", "K changes": False}
    if "temperature" in what or "heat" in what or "cool" in what:
        if enthalpy is None:
            raise ToolboxError("Give the reaction's enthalpy change to predict the effect of temperature.")
        dh = number(enthalpy, "enthalpy")
        up = "increase" in what or what.startswith("heat")
        endo_forward = dh > 0
        shift = "right (forward)" if up == endo_forward else "left (backward)"
        return {"shift": shift, "reason": "heating favours the endothermic direction, cooling the exothermic one",
                "K changes": True}
    raise ToolboxError("Describe the change: add X, remove X, increase/decrease pressure, increase/decrease temperature, "
                       "add catalyst, add inert gas.")


def _acid_constant(name, table):
    """
    Read Ka or Kb as a number or a name from a table.

    Inputs:
        name (float | str): The constant or the acid/base name.
        table (dict):       KA or KB.

    Returns:
        float: The constant.
    """
    if isinstance(name, (int, float)) and not isinstance(name, bool):
        return positive(name, "constant")
    word = text(name, "acid").lower().replace(" acid", "").strip()
    if word in table:
        return table[word]
    raise ToolboxError(f"Unknown acid or base '{name}'. Known: {', '.join(table)} - or give the number.")


@chemistry_operation("high", "Equilibrium", 'ph_solution("weak acid", 0.1, constant="acetic")')
def ph_solution(kind, concentration, constant=None):
    """
    pH of a solution of one acid or base at 25 °C: strong acids and bases dissociate fully; weak ones are solved
    exactly from Ka (or Kb), [H⁺] = (-Ka + √(Ka² + 4KaC))/2, including water's own ions for very dilute solutions.

    Inputs:
        kind (str):                "strong acid", "strong base", "weak acid" or "weak base".
        concentration (float):     mol/L.
        constant (float | str):    Ka or Kb (number), or a name: acetic, formic, hydrofluoric, HCN, benzoic,
                                   nitrous, hypochlorous, carbonic, ammonia, methylamine, pyridine, aniline.

    Returns:
        dict: {"pH", "pOH", "[H+] (mol/L)", "[OH-] (mol/L)", "percent ionised"}.
    """
    k = pick(("strong_acid", "strong_base", "weak_acid", "weak_base"), kind, "kind")
    c = positive(concentration, "concentration")
    if k == "strong_acid":
        h = (c + math.sqrt(c * c + 4 * KW)) / 2
        ionised = 100.0
    elif k == "strong_base":
        oh = (c + math.sqrt(c * c + 4 * KW)) / 2
        h = KW / oh
        ionised = 100.0
    else:
        from scipy.optimize import brentq
        table = KA if k == "weak_acid" else KB
        if constant is None:
            raise ToolboxError(f"A {k.replace('_', ' ')} needs {'Ka' if k == 'weak_acid' else 'Kb'} (or its name).")
        kk = _acid_constant(constant, table)
        # exact charge balance: [H+] = [A-] + [OH-] (acid) or [OH-] = [BH+] + [H+] (base)
        if k == "weak_acid":
            f = lambda lh: 10 ** lh - c * kk / (kk + 10 ** lh) - KW / 10 ** lh          # noqa: E731
            h = 10 ** brentq(f, -14, 1, xtol=1e-14)
            ionised = c * kk / (kk + h) / c * 100
        else:
            f = lambda lo: 10 ** lo - c * kk / (kk + 10 ** lo) - KW / 10 ** lo          # noqa: E731
            oh = 10 ** brentq(f, -14, 1, xtol=1e-14)
            h = KW / oh
            ionised = c * kk / (kk + oh) / c * 100
    ph = -math.log10(h)
    return tidy({"pH": ph, "pOH": 14 - ph, "[H+] (mol/L)": h, "[OH-] (mol/L)": KW / h, "percent ionised": min(ionised, 100.0)}, 6)


@chemistry_operation("high", "Equilibrium", 'buffer_ph(0.1, 0.1, constant="acetic")')
def buffer_ph(acid_concentration, base_concentration, constant=None, pka=None, added_strong_acid=0.0,
              added_strong_base=0.0, volume=1.0):
    """
    pH of a buffer (a weak acid and its conjugate base) by the Henderson-Hasselbalch equation
    pH = pKa + log([A⁻]/[HA]), optionally after adding a strong acid or base (moles), which converts one partner
    into the other - the buffer resists the change.

    Inputs:
        acid_concentration (float):  [HA], mol/L.
        base_concentration (float):  [A⁻], mol/L.
        constant (float | str | None): Ka or an acid name.
        pka (float | None):          Or the pKa.
        added_strong_acid (float):   mol of H⁺ added.
        added_strong_base (float):   mol of OH⁻ added.
        volume (float):              L of buffer (default 1).

    Returns:
        dict: {"pKa", "pH", "pH before additions", "buffer still works"}.
    """
    if pka is not None:
        p = number(pka, "pka")
    elif constant is not None:
        p = -math.log10(_acid_constant(constant, KA))
    else:
        raise ToolboxError("Give the pKa or Ka (or the acid's name).")
    v = positive(volume, "volume")
    ha, a = positive(acid_concentration, "acid_concentration") * v, positive(base_concentration, "base_concentration") * v
    before = p + math.log10(a / ha) if ha and a else None
    h_add, oh_add = positive(added_strong_acid, "added_strong_acid", allow_zero=True), positive(added_strong_base, "added_strong_base", allow_zero=True)
    ha2, a2 = ha + h_add - oh_add, a - h_add + oh_add
    if ha2 <= 0 or a2 <= 0:
        return tidy({"pKa": p, "pH before additions": before, "pH": None, "buffer still works": False,
                     "note": "the addition used up one partner completely; the buffer is exhausted"})
    return tidy({"pKa": p, "pH": p + math.log10(a2 / ha2), "pH before additions": before, "buffer still works": 0.1 <= a2 / ha2 <= 10}, 6)


@chemistry_operation("high", "Practical work", 'titration_curve(0.1, 25, 0.1, "weak acid", constant="acetic")')
def titration_curve(analyte_concentration, analyte_volume, titrant_concentration, analyte="strong acid", constant=None,
                    points=11):
    """
    A titration curve: the pH as titrant is added, from the exact charge balance (no approximations), with the
    equivalence volume, the pH at equivalence and, for a weak acid or base, the half-equivalence point where
    pH = pKa. The titrant is a strong base for acids and a strong acid for bases.

    Inputs:
        analyte_concentration (float): mol/L in the flask.
        analyte_volume (float):        mL in the flask.
        titrant_concentration (float): mol/L in the burette.
        analyte (str):                 "strong acid", "weak acid", "strong base" or "weak base".
        constant (float | str | None): Ka (weak acid) or Kb (weak base), or a name.
        points (int):                  Points from 0 to twice the equivalence volume (3-101).

    Returns:
        dict: {"equivalence volume (mL)", "pH at equivalence", "half-equivalence pH", "curve": [[mL, pH]],
        "suitable indicator"}.
    """
    from scipy.optimize import brentq
    ca, va, ct = positive(analyte_concentration, "analyte_concentration"), positive(analyte_volume, "analyte_volume"), \
        positive(titrant_concentration, "titrant_concentration")
    kind = pick(("strong_acid", "weak_acid", "strong_base", "weak_base"), analyte, "analyte")
    n = integer(points, "points", minimum=3, maximum=101)
    acid = kind.endswith("acid")
    weak = kind.startswith("weak")
    k = _acid_constant(constant, KA if acid else KB) if weak else None
    if weak and k is None:
        raise ToolboxError("A weak analyte needs its Ka or Kb.")
    v_eq = ca * va / ct

    def ph_at(v_added):
        """
        pH after adding a volume of titrant (charge balance solved for [H⁺]).

        Inputs:
            v_added (float): mL of titrant.

        Returns:
            float: pH.
        """
        total = (va + v_added) / 1000
        c_analyte = ca * va / 1000 / total
        c_titrant = ct * v_added / 1000 / total

        def balance_(log_h):
            """
            Charge balance residual at log10[H⁺].

            Inputs:
                log_h (float): log10 [H⁺].

            Returns:
                float: positive minus negative charge.
            """
            h = 10 ** log_h
            oh = KW / h
            if acid:
                anion = c_analyte if not weak else c_analyte * k / (k + h)
                return h + c_titrant - oh - anion
            ka_conj = KW / k if weak else None
            cation = c_analyte if not weak else c_analyte * h / (h + ka_conj)
            return h + cation - oh - c_titrant

        return -brentq(balance_, -15, 2, xtol=1e-12)

    curve = [[2 * v_eq * i / (n - 1), ph_at(2 * v_eq * i / (n - 1))] for i in range(n)]
    eq_ph = ph_at(v_eq)
    indicator = "phenolphthalein (8.2-10)" if eq_ph > 8 else ("methyl orange (3.1-4.4)" if eq_ph < 6 else
                                                              "bromothymol blue (6.0-7.6) or either")
    result = {"equivalence volume (mL)": v_eq, "pH at equivalence": eq_ph, "curve": curve, "suitable indicator": indicator}
    if weak:
        result["half-equivalence pH"] = ph_at(v_eq / 2)
    return tidy(result, 5)


@chemistry_operation("high", "Equilibrium", 'solubility_product("AgCl")')
def solubility_product(salt, ksp=None, cations=None, anions=None, common_ion=0.0, common="anion"):
    """
    Solubility from the solubility product: for MₘXₙ, Ksp = (m s)ᵐ (n s)ⁿ, so s = (Ksp / mᵐnⁿ)^(1/(m+n)) mol/L; with a
    common ion already present the solubility drops (solved exactly).

    Inputs:
        salt (str):                The salt's formula (AgCl, BaSO4, CaF2, PbI2, Mg(OH)2, Ag2CrO4 ...).
        ksp (float | None):        Your own Ksp (with cations and anions).
        cations, anions (int|None): Ions per formula unit.
        common_ion (float):        mol/L of a common ion already in solution.
        common (str):              "anion" or "cation" - which ion is common.

    Returns:
        dict: {"Ksp", "molar solubility (mol/L)", "solubility (g/L)", "with the common ion (mol/L)"}.
    """
    from scipy.optimize import brentq
    if ksp is not None:
        k = positive(ksp, "ksp")
        m = integer(cations, "cations", minimum=1, maximum=5) if cations else 1
        nn = integer(anions, "anions", minimum=1, maximum=5) if anions else 1
    else:
        key = text(salt, "salt").replace(" ", "")
        if key not in KSP:
            raise ToolboxError(f"No Ksp for '{salt}'. Known: {', '.join(KSP)} - or give ksp, cations and anions.")
        k, m, nn = KSP[key]
    s = (k / (m ** m * nn ** nn)) ** (1 / (m + nn))
    mass = None
    try:
        mass = formula_mass(parse_formula(salt).counts)
    except ToolboxError:
        pass
    result = {"Ksp": k, "molar solubility (mol/L)": s, "solubility (g/L)": s * mass if mass else None}
    c = positive(common_ion, "common_ion", allow_zero=True)
    if c:
        which = pick(("anion", "cation"), common, "common")
        f = lambda x: (m * x + (c if which == "cation" else 0)) ** m * (nn * x + (c if which == "anion" else 0)) ** nn - k  # noqa: E731
        result["with the common ion (mol/L)"] = brentq(f, 0, s * 1.0000001 + 1e-300, xtol=1e-30, rtol=1e-12)
    return tidy(result, 6)


# ---------------------------------------------------------------------------- electrochemistry

def _couple(name):
    """
    A standard electrode from the table.

    Inputs:
        name (str): "Zn", "zinc", "Cu", "Cl2", "MnO4", "Fe3+/Fe2+" ...

    Returns:
        tuple[str, tuple]: (key, (E°, n, half-equation)).
    """
    word = text(name, "electrode").strip()
    key = COUPLE_ALIASES.get(word.lower(), word)
    if key in POTENTIALS:
        return key, POTENTIALS[key]
    for k in POTENTIALS:
        if k.lower() == key.lower():
            return k, POTENTIALS[k]
    raise ToolboxError(f"No standard potential for '{name}'. Known: {', '.join(POTENTIALS)}.")


@chemistry_operation("high", "Redox and electrochemistry", 'cell_potential("Zn", "Cu")')
def cell_potential(electrode_1, electrode_2):
    """
    A galvanic cell from two standard electrodes: the one with the higher reduction potential is the cathode
    (reduction), the other the anode; E°cell = E°cathode - E°anode, ΔG° = -nFE° and K = e^(nFE°/RT). Daniell cell
    (Zn | Cu): 1.10 V.

    Inputs:
        electrode_1, electrode_2 (str): Electrodes such as "Zn", "Cu", "Ag", "Cl2", "MnO4", "Fe3+/Fe2+", "H2".

    Returns:
        dict: {"cathode", "anode", "E° cell (V)", "electrons", "ΔG° (kJ/mol)", "K", "cell notation"}.
    """
    k1, (e1, n1, h1) = _couple(electrode_1)
    k2, (e2, n2, h2) = _couple(electrode_2)
    if k1 == k2:
        raise ToolboxError("Choose two different electrodes.")
    (kc, ec, nc, hc), (ka, ea, na, ha) = sorted([(k1, e1, n1, h1), (k2, e2, n2, h2)], key=lambda x: -x[1])
    n = nc * na // math.gcd(nc, na)
    ecell = ec - ea
    exponent = n * F * ecell / (R * 298.15)
    return tidy({"cathode": f"{kc}: {hc} (E° = {ec:+.2f} V)", "anode": f"{ka}: reverse of {ha} (E° = {ea:+.2f} V)",
                 "E° cell (V)": ecell, "electrons": n, "ΔG° (kJ/mol)": -n * F * ecell / 1000,
                 "K": math.exp(exponent) if exponent < 700 else f"e^{exponent:.5g}", "cell notation": f"{ka} | {ka} ions || {kc} ions | {kc}"}, 6)


@chemistry_operation("high", "Redox and electrochemistry", 'nernst_equation(1.10, 2, 0.01)')
def nernst_equation(standard_potential, electrons, quotient, temperature=298.15):
    """
    The Nernst equation E = E° - (RT/nF) ln Q (at 25 °C: E° - (0.05916/n) log Q): the cell voltage away from
    standard concentrations; E = 0 when Q = K (a flat battery).

    Inputs:
        standard_potential (float): E°, V.
        electrons (int):            n.
        quotient (float):           Q (e.g. [Zn²⁺]/[Cu²⁺] for the Daniell cell).
        temperature (float):        K.

    Returns:
        dict: {"E (V)", "change from E° (V)"}.
    """
    e0 = number(standard_potential, "standard_potential")
    n = integer(electrons, "electrons", minimum=1, maximum=50)
    q = positive(quotient, "quotient")
    e = e0 - R * positive(temperature, "temperature") / (n * F) * math.log(q)
    return tidy({"E (V)": e, "change from E° (V)": e - e0}, 6)


@chemistry_operation("high", "Redox and electrochemistry", 'electrolysis(2.0, 3600, ion="Cu2+")')
def electrolysis(current, time, ion=None, electrons=None, molar_mass=None):
    """
    Faraday's laws of electrolysis: charge Q = I t, moles of electrons Q / F, and the mass deposited
    m = (Q / nF) × M (copper from Cu²⁺: 1.19 g per amp-hour).

    Inputs:
        current (float):           I, A.
        time (float):              t, s.
        ion (str | None):          The ion discharged, e.g. "Cu2+", "Ag+", "Al3+" (gives n and M).
        electrons (int | None):    n, electrons per atom (without ion).
        molar_mass (float | None): g/mol (without ion).

    Returns:
        dict: {"charge (C)", "moles of electrons", "moles deposited", "mass deposited (g)"}.
    """
    i, t = positive(current, "current"), positive(time, "time")
    q = i * t
    if ion is not None:
        parsed = parse_formula(ion)
        if len(parsed.counts) != 1 or parsed.charge == 0:
            raise ToolboxError("Give a simple ion such as Cu2+ or Cl-.")
        (sym, count), = parsed.counts.items()
        n = abs(parsed.charge) / count
        m = formula_mass({sym: 1})
    else:
        if electrons is None or molar_mass is None:
            raise ToolboxError("Give the ion, or the electrons per atom and the molar mass.")
        n, m = integer(electrons, "electrons", minimum=1, maximum=10), positive(molar_mass, "molar_mass")
    moles_e = q / F
    return tidy({"charge (C)": q, "moles of electrons": moles_e, "moles deposited": moles_e / n,
                 "mass deposited (g)": moles_e / n * m}, 6)


# ---------------------------------------------------------------------------- kinetics

@chemistry_operation("high", "Kinetics and surfaces", 'integrated_rate_law(1, 0.05, 1.0, time=20)')
def integrated_rate_law(order, rate_constant, initial, time=None, final=None):
    """
    Integrated rate laws: zero order [A] = [A]₀ - kt, first order [A] = [A]₀ e^(-kt), second order
    1/[A] = 1/[A]₀ + kt; with the half-life of each. Give the time (for the concentration) or the final
    concentration (for the time).

    Inputs:
        order (int):            0, 1 or 2.
        rate_constant (float):  k.
        initial (float):        [A]₀, mol/L.
        time (float | None):    t.
        final (float | None):   [A] wanted.

    Returns:
        dict: {"concentration", "time", "half-life", "fraction left"}.
    """
    n = integer(order, "order", minimum=0, maximum=2)
    k, a0 = positive(rate_constant, "rate_constant"), positive(initial, "initial")
    if (time is None) == (final is None):
        raise ToolboxError("Give the time or the final concentration (one of them).")
    half = {0: a0 / (2 * k), 1: math.log(2) / k, 2: 1 / (k * a0)}[n]
    if time is not None:
        t = positive(time, "time", allow_zero=True)
        a = {0: max(a0 - k * t, 0.0), 1: a0 * math.exp(-k * t), 2: 1 / (1 / a0 + k * t)}[n]
    else:
        a = positive(final, "final")
        if a > a0:
            raise ToolboxError("The final concentration must be below the initial one.")
        t = {0: (a0 - a) / k, 1: math.log(a0 / a) / k, 2: (1 / a - 1 / a0) / k}[n]
    return tidy({"concentration": a, "time": t, "half-life": half, "fraction left": a / a0}, 7)


@chemistry_operation("high", "Kinetics and surfaces", 'rate_law_from_data([[0.1, 0.1, 2e-3], [0.2, 0.1, 4e-3], '
                                                      '[0.1, 0.2, 8e-3]])')
def rate_law_from_data(experiments):
    """
    The method of initial rates: fit rate = k [A]ᵃ [B]ᵇ ... to experiments (least squares on the logarithms),
    giving each order (rounded when it is close to a whole or half number) and k.

    Inputs:
        experiments (list[list[float]]): Each row: the initial concentrations, then the measured rate, e.g.
                                         [[0.1, 0.1, 2e-3], [0.2, 0.1, 4e-3], [0.1, 0.2, 8e-3]].

    Returns:
        dict: {"orders", "orders (exact fit)", "overall order", "rate constant k", "rate law"}.
    """
    import numpy as np
    if not isinstance(experiments, (list, tuple)) or len(experiments) < 2:
        raise ToolboxError("Give at least two experiments, each [concentrations..., rate].")
    rows = [number_list(r, "experiment", minimum=2, maximum=10) for r in experiments]
    width = len(rows[0])
    if any(len(r) != width for r in rows) or any(v <= 0 for r in rows for v in r):
        raise ToolboxError("Every experiment needs the same number of positive values.")
    species = width - 1
    if len(rows) < species + 1:
        raise ToolboxError(f"With {species} reactants you need at least {species + 1} experiments.")
    A = np.array([[1.0] + [math.log(v) for v in r[:-1]] for r in rows])
    y = np.array([math.log(r[-1]) for r in rows])
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    exact = coef[1:].tolist()
    rounded = [round(o * 2) / 2 if abs(o * 2 - round(o * 2)) < 0.15 else o for o in exact]
    # refit k with the rounded orders
    k = math.exp(np.mean([math.log(r[-1]) - sum(o * math.log(c) for o, c in zip(rounded, r[:-1])) for r in rows]))
    names = [f"[{chr(65 + i)}]" for i in range(species)]
    law = "rate = k " + " ".join(f"{n}^{o:g}" if o not in (0, 1) else n for n, o in zip(names, rounded) if o != 0)
    return tidy({"orders": rounded, "orders (exact fit)": exact, "overall order": sum(rounded), "rate constant k": k,
                 "rate law": law}, 6)


@chemistry_operation("high", "Kinetics and surfaces", 'arrhenius(rate_1=1e-3, temperature_1=300, rate_2=4e-3, '
                                                      'temperature_2=320)')
def arrhenius(activation_energy=None, rate_1=None, temperature_1=None, rate_2=None, temperature_2=None,
              pre_exponential=None, temperature=None):
    """
    The Arrhenius equation k = A e^(-Ea/RT): from rate constants at two temperatures, the activation energy
    Ea = R ln(k₂/k₁) / (1/T₁ - 1/T₂); or from Ea and one (k, T) the rate constant at another temperature; or from
    A and Ea, k at a temperature. A 10 °C rise often doubles the rate (Ea ≈ 50 kJ/mol near room temperature).

    Inputs:
        activation_energy (float | None): Ea, kJ/mol.
        rate_1, temperature_1 (float | None): k₁ at T₁ (K).
        rate_2, temperature_2 (float | None): k₂ at T₂ (K).
        pre_exponential (float | None):  A.
        temperature (float | None):      T for k = A e^(-Ea/RT).

    Returns:
        dict: {"activation energy (kJ/mol)", "rate constant", "pre-exponential factor", "ratio k2/k1"}.
    """
    if rate_1 is not None and rate_2 is not None and temperature_1 is not None and temperature_2 is not None:
        k1, k2 = positive(rate_1, "rate_1"), positive(rate_2, "rate_2")
        t1, t2 = positive(temperature_1, "temperature_1"), positive(temperature_2, "temperature_2")
        if t1 == t2:
            raise ToolboxError("The two temperatures must differ.")
        ea = R * math.log(k2 / k1) / (1 / t1 - 1 / t2)
        return tidy({"activation energy (kJ/mol)": ea / 1000, "pre-exponential factor": k1 * math.exp(ea / (R * t1)),
                     "ratio k2/k1": k2 / k1}, 6)
    if activation_energy is None:
        raise ToolboxError("Give two (k, T) pairs, or the activation energy with one (k, T) or with A.")
    ea = number(activation_energy, "activation_energy") * 1000
    if pre_exponential is not None and temperature is not None:
        k = positive(pre_exponential, "pre_exponential") * math.exp(-ea / (R * positive(temperature, "temperature")))
        return tidy({"activation energy (kJ/mol)": ea / 1000, "rate constant": k}, 6)
    if rate_1 is not None and temperature_1 is not None and temperature_2 is not None:
        k1, t1, t2 = positive(rate_1, "rate_1"), positive(temperature_1, "temperature_1"), positive(temperature_2, "temperature_2")
        k2 = k1 * math.exp(-ea / R * (1 / t2 - 1 / t1))
        return tidy({"activation energy (kJ/mol)": ea / 1000, "rate constant": k2, "ratio k2/k1": k2 / k1}, 6)
    raise ToolboxError("With the activation energy give either A and T, or k₁, T₁ and T₂.")


@chemistry_operation("high", "Kinetics and surfaces", 'langmuir_isotherm(0.5, 2.0)')
def langmuir_isotherm(equilibrium_constant, pressure, freundlich_n=None):
    """
    Adsorption on a surface: the Langmuir isotherm θ = KP / (1 + KP) (fraction of sites covered, reaching 1 at high
    pressure); optionally the empirical Freundlich form x/m = K P^(1/n).

    Inputs:
        equilibrium_constant (float): K (per pressure unit).
        pressure (float):             P.
        freundlich_n (float | None):  n for the Freundlich isotherm.

    Returns:
        dict: {"coverage (Langmuir)", "Freundlich x/m"}.
    """
    k, p = positive(equilibrium_constant, "equilibrium_constant"), positive(pressure, "pressure", allow_zero=True)
    result = {"coverage (Langmuir)": k * p / (1 + k * p)}
    if freundlich_n is not None:
        result["Freundlich x/m"] = k * p ** (1 / positive(freundlich_n, "freundlich_n"))
    return tidy(result, 6)


# ---------------------------------------------------------------------------- vapour pressure

@chemistry_operation("university", "Physical", 'antoine_vapour_pressure("water", 25)')
def antoine_vapour_pressure(substance, temperature):
    """
    Vapour pressure of a liquid from the Antoine equation log₁₀ p = A - B/(C + T) (p in mmHg, T in °C); the liquid
    boils where p reaches the surrounding pressure (760 mmHg at sea level).

    Inputs:
        substance (str):     water, ethanol, methanol, acetone, benzene, toluene, chloroform, hexane.
        temperature (float): °C.

    Returns:
        dict: {"vapour pressure (mmHg)", "vapour pressure (kPa)", "normal boiling point (°C)", "in the fitted range"}.
    """
    key = text(substance, "substance").lower()
    if key not in ANTOINE:
        raise ToolboxError(f"No Antoine constants for '{substance}'. Known: {', '.join(ANTOINE)}.")
    a, b, c, lo, hi = ANTOINE[key]
    t = number(temperature, "temperature")
    p = 10 ** (a - b / (c + t))
    return tidy({"vapour pressure (mmHg)": p, "vapour pressure (kPa)": p * 0.133322387415,
                 "normal boiling point (°C)": b / (a - math.log10(760)) - c, "in the fitted range": lo <= t <= hi}, 6)


@chemistry_operation("university", "Physical", 'clausius_clapeyron(101.325, 373.15, 40.7, temperature_2=363.15)')
def clausius_clapeyron(pressure_1, temperature_1, enthalpy, temperature_2=None, pressure_2=None):
    """
    The Clausius-Clapeyron equation ln(p₂/p₁) = -(ΔH_vap/R)(1/T₂ - 1/T₁): vapour pressure at another temperature, or
    the boiling point at another pressure (water boils near 70 °C on Everest).

    Inputs:
        pressure_1 (float):   p₁ (any unit).
        temperature_1 (float): T₁, K.
        enthalpy (float):     ΔH_vap, kJ/mol.
        temperature_2 (float | None): T₂, K.
        pressure_2 (float | None):    p₂ (same unit).

    Returns:
        dict: {"pressure_2", "temperature_2 (K)", "temperature_2 (°C)"}.
    """
    p1, t1, dh = positive(pressure_1, "pressure_1"), positive(temperature_1, "temperature_1"), positive(enthalpy, "enthalpy") * 1000
    if (temperature_2 is None) == (pressure_2 is None):
        raise ToolboxError("Give the second temperature or the second pressure (one of them).")
    if temperature_2 is not None:
        t2 = positive(temperature_2, "temperature_2")
        p2 = p1 * math.exp(-dh / R * (1 / t2 - 1 / t1))
    else:
        p2 = positive(pressure_2, "pressure_2")
        t2 = 1 / (1 / t1 - R * math.log(p2 / p1) / dh)
    return tidy({"pressure_2": p2, "temperature_2 (K)": t2, "temperature_2 (°C)": t2 - 273.15}, 6)
