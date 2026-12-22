"""
tests/test_chemistry.py

Tests for the chemistry calculators (toolbox/chemistry, stages 1-4 of the study roadmap), each against textbook
values worked out by hand:
  - the periodic table: places, categories, configurations (incl. Cr, Cu, Pt and ions such as Fe³⁺), trends,
    isotopes, particles in atoms and ions
  - the formula reader: brackets, hydrates, charges (Fe3+ vs NH4+ vs SO42-), states, and clear errors
  - molar mass, the mole, empirical and molecular formulas, combustion analysis
  - balancing (incl. KMnO4 + HCl and redox in acid and base), electrons transferred, stoichiometry, limiting
    reagent, atom economy, oxidation numbers, nuclear decay
  - school chemistry: materials, states, dissolving, separation, changes, recycling, pH, neutralisation,
    reactivity, fuels, ion tests
  - physical chemistry: solutions, colligative properties, real gases, thermochemistry, Hess's law, Gibbs energy,
    ICE tables, Le Chatelier, pH of weak acids and bases, buffers, titration curves, Ksp, cells, Nernst,
    electrolysis, rate laws, Arrhenius, vapour pressure
  - structure: bond types, VSEPR shapes and point groups, MO diagrams, crystal field, 18-electron rule, Hückel,
    Woodward-Hoffmann, aromaticity
  - organic and biochemistry: homologous series, isomers, DBE, SMILES (aspirin, caffeine ...), amino acids,
    peptides, DNA, enzyme kinetics, polymers
  - analytical chemistry: titrations, Beer-Lambert, calibration, chromatography, gravimetry, the Q test, IR and
    NMR, isotope patterns, water hardness
  - the registry: subject "chemistry", topics are roadmap groups of the right stage, whole-sentence summaries,
    no name clashes, the roadmap counts the calculators

Everything runs offline.

How to run (from any folder):  python tests/test_chemistry.py
It prints "FAILURES: 0" when everything passes.
"""


def _find_project_root():
    """
    Find the project folder (the one that contains assistant_5.py), so the tests run from anywhere.

    Inputs:
        None (starts from this file's folder and walks up).

    Returns:
        str: The project folder.

    Raises:
        SystemExit: If assistant_5.py cannot be found above this file.
    """
    from pathlib import Path as _Path
    for folder in _Path(__file__).resolve().parents:
        if (folder / "assistant_5.py").is_file():
            return str(folder)
    raise SystemExit("Could not find assistant_5.py above " + str(_Path(__file__).resolve()))


PROJECT_ROOT = _find_project_root()

import math
import os
import sys

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
import toolbox.chemistry                                  # noqa: F401  (registers the chemistry calculators)
from toolbox import ToolboxError
from toolbox.chemistry.formula import parse_formula
from toolbox.maths import _core, catalog
from toolbox.subjects import LEVEL_TO_STAGE, roadmap

fails = 0


def check(label, got, expected):
    """
    Compare a result with the expected value; print and count a failure when they differ.

    Inputs:
        label (str):       What is checked.
        got (object):      The actual value.
        expected (object): The expected value.

    Returns:
        None.
    """
    global fails
    if got == expected:
        print(f"ok   {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {got!r}, expected {expected!r}")


def close(label, got, expected, rel=1e-4, abs_tol=0.0):
    """
    Check that a number is close to the expected value.

    Inputs:
        label (str):      What is checked.
        got (float):      The actual number.
        expected (float): The expected number.
        rel (float):      Relative tolerance (default 1e-4).
        abs_tol (float):  Absolute tolerance.

    Returns:
        None.
    """
    try:
        ok = math.isclose(float(got), float(expected), rel_tol=rel, abs_tol=abs_tol)
    except (TypeError, ValueError):
        ok = False
    check(label, True if ok else got, True if ok else expected)


def raises(label, function, *args, **kwargs):
    """
    Check that a call raises ToolboxError.

    Inputs:
        label (str):         What is checked.
        function (callable): The call.
        *args, **kwargs:     Its inputs.

    Returns:
        None.
    """
    try:
        function(*args, **kwargs)
    except ToolboxError:
        check(label, "raised", "raised")
        return
    except Exception as error:                      # the wrong error type is a failure too
        check(label, type(error).__name__, "ToolboxError")
        return
    check(label, "no error", "ToolboxError")


def op(name, *args, **kwargs):
    """
    Call a registered operation by name.

    Inputs:
        name (str):       The operation.
        *args, **kwargs:  Its inputs.

    Returns:
        object: Its result.
    """
    return _core.REGISTRY[name]["function"](*args, **kwargs)


def main():
    """
    Run every check in this file.

    Inputs:
        None.

    Returns:
        int: The number of failed checks.
    """
    global fails
    try:
        # ------------------------------------------------------------- the periodic table
        fe = op("element_info", "iron")
        check("iron: Z 26, period 4, group 8, d block", (fe["atomic number"], fe["period"], fe["group"], fe["block"]), (26, 4, 8, "d"))
        check("iron's configuration", fe["short configuration"], "[Ar] 3d⁶ 4s²")
        close("iron's atomic weight", fe["atomic weight (g/mol)"], 55.845)
        check("chromium is an exception", op("element_info", "Cr")["short configuration"], "[Ar] 3d⁵ 4s¹")
        check("copper is an exception", op("element_info", "Cu")["short configuration"], "[Ar] 3d¹⁰ 4s¹")
        check("platinum", op("element_info", "Pt")["short configuration"], "[Xe] 4f¹⁴ 5d⁹ 6s¹")
        check("lookup by number and by name agree", op("element_info", 79)["name"], op("element_info", "gold")["name"])
        check("American spelling works", op("element_info", "aluminum")["symbol"], "Al")
        check("categories", [op("element_info", e)["category"] for e in ("Na", "Ca", "Cl", "Ar", "Si", "Fe", "Pb", "Nd", "U", "O")],
              ["alkali metal", "alkaline earth metal", "halogen", "noble gas", "metalloid", "transition metal",
               "post-transition metal", "lanthanide", "actinide", "nonmetal"])
        check("states at 25 °C", [op("element_info", e)["state at 25 °C"] for e in ("Br", "Hg", "O", "Na")],
              ["liquid", "liquid", "gas", "solid"])
        check("electronegativity of fluorine", op("element_info", "F")["electronegativity (Pauling)"], 3.98)
        check("first ionisation energy of helium", op("element_info", "He")["first ionisation energy (eV)"], 24.587)
        check("oganesson is a noble gas in period 7", (op("element_info", 118)["category"], op("element_info", 118)["period"]),
              ("noble gas", 7))
        raises("unknown element", op, "element_info", "kryptonite")
        raises("atomic number too big", op, "element_info", 119)
        check("chlorine-37: 17 p, 20 n", (lambda r: (r["protons"], r["neutrons"], r["electrons"]))(op("atom_particles", "Cl", 37)),
              (17, 20, 17))
        check("Na⁺ has 10 electrons", op("atom_particles", "Na", charge=1)["electrons"], 10)
        check("group 17", [e["symbol"] for e in op("elements_in", group=17)["elements"]], ["F", "Cl", "Br", "I", "At", "Ts"])
        check("7 noble gases", op("elements_in", category_name="noble gases")["count"], 7)
        check("8 elements in period 2", op("elements_in", period=2)["count"], 8)
        check("28 f-block elements", op("elements_in", block="f")["count"], 28)
        fe3 = op("electron_configuration", "Fe", 3)
        check("Fe³⁺ loses 4s first: [Ar] 3d⁵, 5 unpaired", (fe3["short configuration"], fe3["unpaired electrons"]), ("[Ar] 3d⁵", 5))
        check("oxygen has 2 unpaired electrons", op("electron_configuration", "O")["unpaired electrons"], 2)
        check("Cl⁻ is [Ar]", op("electron_configuration", "Cl", -1)["short configuration"], "[Ar]")
        check("nitrogen boxes follow Hund's rule", op("electron_configuration", "N")["orbital boxes"]["2p"], "[↑] [↑] [↑]")
        trend = op("periodic_trends", ["Na", "Mg", "Al", "Si", "P", "S", "Cl"])
        check("electronegativity rises across period 3", trend["order by electronegativity"], ["Cl", "S", "P", "Si", "Al", "Mg", "Na"])
        check("sodium is the largest", trend["largest"], "Na")
        close("chlorine's average mass", op("average_atomic_mass", [[34.96885, 75.76], [36.96590, 24.24]])["average mass (u)"], 35.4527)
        check("chlorine's isotopes", [i["mass number"] for i in op("isotopes_of", "Cl")["isotopes"]], [35, 37])

        # ------------------------------------------------------------- formulas
        check("Ca(OH)2", dict(parse_formula("Ca(OH)2").counts), {"Ca": 1, "O": 2, "H": 2})
        check("K4[Fe(CN)6]", dict(parse_formula("K4[Fe(CN)6]").counts), {"K": 4, "Fe": 1, "C": 6, "N": 6})
        check("CuSO4.5H2O", dict(parse_formula("CuSO4.5H2O").counts), {"Cu": 1, "S": 1, "O": 9, "H": 10})
        check("CuSO4·5H2O the same", parse_formula("CuSO4·5H2O").counts, parse_formula("CuSO4.5H2O").counts)
        check("Fe3+ is Fe³⁺", (dict(parse_formula("Fe3+").counts), parse_formula("Fe3+").charge), ({"Fe": 1}, 3))
        check("NH4+ is ammonium", (dict(parse_formula("NH4+").counts), parse_formula("NH4+").charge), ({"N": 1, "H": 4}, 1))
        check("SO42- is sulfate", (dict(parse_formula("SO42-").counts), parse_formula("SO42-").charge), ({"S": 1, "O": 4}, -2))
        check("SO4^2- is sulfate", parse_formula("SO4^2-").charge, -2)
        check("O2- is the oxide ion", (dict(parse_formula("O2-").counts), parse_formula("O2-").charge), ({"O": 1}, -2))
        check("CO is carbon monoxide, Co is cobalt", (dict(parse_formula("CO").counts), dict(parse_formula("Co").counts)),
              ({"C": 1, "O": 1}, {"Co": 1}))
        check("a state is kept", parse_formula("H2O(l)").state, "l")
        check("the electron", (dict(parse_formula("e-").counts), parse_formula("e-").charge), ({}, -1))
        raises("unknown element", parse_formula, "Xy2")
        raises("unbalanced bracket", parse_formula, "Ca(OH")
        raises("lower-case formula", parse_formula, "h2o")
        close("water 18.015", op("molar_mass", "H2O")["molar mass (g/mol)"], 18.015)
        close("glucose 180.156", op("molar_mass", "C6H12O6")["molar mass (g/mol)"], 180.156)
        close("blue vitriol 249.68", op("molar_mass", "CuSO4.5H2O")["molar mass (g/mol)"], 249.677)
        check("shown as typed", op("molar_mass", "Al2(SO4)3")["formula"], "Al₂(SO₄)₃")
        close("water is 11.19% hydrogen", op("molar_mass", "H2O")["composition"][0]["percent"], 11.19, 1e-3)
        moles = op("mole_conversions", "CO2", mass=11)
        close("11 g of CO2 is 0.25 mol", moles["moles (mol)"], 0.25, 1e-3)
        close("…1.5 × 10²³ molecules", moles["particles"], 1.505e23, 1e-3)
        close("1 mol of gas at STP 22.711 L", op("mole_conversions", "N2", moles=1)["gas volume (L)"], 22.711)
        glu = op("empirical_formula", {"C": 40.0, "H": 6.71, "O": 53.3}, molar_mass=180.16)
        check("glucose: CH2O and C6H12O6", (glu["empirical formula"], glu["molecular formula"]), ("CH₂O", "C₆H₁₂O₆"))
        check("iron(III) oxide from percentages", op("empirical_formula", {"Fe": 69.94, "O": 30.06})["empirical formula"], "Fe₂O₃")
        check("combustion analysis", op("combustion_analysis", 0.2, 0.293, 0.12, 180.16)["molecular formula"], "C₆H₁₂O₆")

        # ------------------------------------------------------------- equations
        check("rusting", op("balance_equation", "Fe + O2 -> Fe2O3")["balanced"], "4 Fe + 3 O₂ → 2 Fe₂O₃")
        check("propane burns", op("balance_equation", "C3H8 + O2 -> CO2 + H2O")["balanced"], "C₃H₈ + 5 O₂ → 3 CO₂ + 4 H₂O")
        check("permanganate and HCl", op("balance_equation", "KMnO4 + HCl -> KCl + MnCl2 + H2O + Cl2")["balanced"],
              "2 KMnO₄ + 16 HCl → 2 KCl + 2 MnCl₂ + 8 H₂O + 5 Cl₂")
        check("ions balance charge", op("balance_equation", "Cu + Ag+ -> Cu2+ + Ag")["balanced"], "Cu + 2 Ag⁺ → Cu²⁺ + 2 Ag")
        check("given coefficients are re-balanced", op("balance_equation", "2 H2 + O2 -> 2 H2O")["balanced"], "2 H₂ + O₂ → 2 H₂O")
        check("mass is conserved", op("balance_equation", "Ca(OH)2 + H3PO4 -> Ca3(PO4)2 + H2O")["mass conserved"], True)
        raises("impossible equation", op, "balance_equation", "H2 + O2 -> NaCl")
        raises("no arrow", op, "balance_equation", "H2 O2 H2O")
        raises("two independent reactions", op, "balance_equation", "H2 + O2 -> H2O + H2O2")
        redox = op("balance_redox", "MnO4- + Fe2+ -> Mn2+ + Fe3+", "acidic")
        check("permanganate and iron(II)", (redox["balanced"], redox["electrons transferred"]),
              ("MnO₄⁻ + 5 Fe²⁺ + 8 H⁺ → Mn²⁺ + 5 Fe³⁺ + 4 H₂O", 5))
        check("dichromate and iodide", op("balance_redox", "Cr2O7^2- + I- -> Cr3+ + I2", "acidic")["balanced"],
              "Cr₂O₇²⁻ + 6 I⁻ + 14 H⁺ → 2 Cr³⁺ + 3 I₂ + 7 H₂O")
        check("permanganate in base", op("balance_redox", "MnO4- + I- -> MnO2 + I2", "basic")["balanced"],
              "2 MnO₄⁻ + 6 I⁻ + 4 H₂O → 2 MnO₂ + 3 I₂ + 8 OH⁻")
        check("copper and nitric acid", op("balance_redox", "Cu + NO3- -> Cu2+ + NO", "acidic")["balanced"],
              "3 Cu + 2 NO₃⁻ + 8 H⁺ → 3 Cu²⁺ + 2 NO + 4 H₂O")
        amounts = op("reaction_amounts", "C3H8 + O2 -> CO2 + H2O", "C3H8", mass=44.097)
        close("1 mol propane needs 5 mol O2", amounts["amounts"][1]["moles (mol)"], 5.0, 1e-4)
        lim = op("limiting_reagent", "N2 + H2 -> NH3", {"N2": 28, "H2": 10}, actual_yield=20)
        check("nitrogen limits the Haber process here", lim["limiting reagent"], "N₂")
        close("theoretical NH3 ≈ 34 g", lim["theoretical yield"][0]["mass (g)"], 34.04, 1e-3)
        close("percentage yield", lim["percentage yield"], 20 / lim["theoretical yield"][0]["mass (g)"] * 100)
        check("addition has 100% atom economy", op("atom_economy", "C2H4 + H2O -> C2H5OH", "C2H5OH")["atom economy (%)"], 100.0)
        close("lime from limestone: 56% atom economy", op("atom_economy", "CaCO3 -> CaO + CO2", "CaO")["atom economy (%)"], 56.03, 1e-3)
        ox = {f: op("oxidation_numbers", f)["oxidation numbers"] for f in
              ("KMnO4", "Cr2O7^2-", "H2O2", "NaH", "Fe3O4", "OF2", "ClO3-", "CH4", "C6H12O6", "LiAlH4", "NH4+", "O2")}
        check("Mn in permanganate +7", ox["KMnO4"]["Mn"], 7)
        check("Cr in dichromate +6", ox["Cr2O7^2-"]["Cr"], 6)
        check("peroxide O -1", ox["H2O2"]["O"], -1)
        check("hydride H -1", (ox["NaH"]["H"], ox["LiAlH4"]["H"]), (-1, -1))
        check("Fe3O4 averages 8/3", ox["Fe3O4"]["Fe"], "8/3")
        check("O in OF2 is +2", ox["OF2"]["O"], 2)
        check("Cl in chlorate +5, C in methane -4, glucose 0, N in ammonium -3, O2 zero",
              (ox["ClO3-"]["Cl"], ox["CH4"]["C"], ox["C6H12O6"]["C"], ox["NH4+"]["N"], ox["O2"]["O"]), (5, -4, 0, -3, 0))
        check("uranium-238 alpha decay", op("nuclear_decay", "U-238", "alpha")["daughter"], "Th-234")
        check("carbon-14 beta decay", op("nuclear_decay", "C-14", "beta-")["daughter"], "N-14")
        check("potassium-40 electron capture", op("nuclear_decay", "40K", "ec")["daughter"], "Ar-40")
        raises("unknown decay mode", op, "nuclear_decay", "U-238", "teleport")

        # ------------------------------------------------------------- school chemistry
        check("plastic is waterproof", "waterproof" in op("material_properties", "plastic")["properties"], True)
        check("water at 25 °C", op("state_of_matter", "water", 25)["state"], "liquid")
        check("dry ice below -78.5 °C", op("state_of_matter", "carbon dioxide", -100)["state"], "solid (dry ice)")
        check("mercury freezes at -38.8 °C", op("state_of_matter", "mercury", -50)["state"], "solid")
        salt = op("will_it_dissolve", "salt", 50, 100)
        check("only 35.9 g of salt dissolves in 100 mL", (salt["dissolved (g)"], salt["saturated"]), (35.9, True))
        check("sand does not dissolve", op("will_it_dissolve", "sand", 10)["soluble"], False)
        check("filter sand from water", op("separation_method", "sand and water")["method"], "filtration")
        check("chromatography for ink", op("separation_method", "the dyes in ink")["method"], "chromatography")
        check("distil ethanol from water", op("separation_method", "ethanol and water")["method"], "fractional distillation")
        check("rusting is chemical and irreversible", (lambda r: (r["kind"], r["reversible"]))(op("classify_change", "rusting")),
              ("chemical", False))
        check("melting is reversible", op("classify_change", "melting")["reversible"], True)
        check("resin code 1 is PET", op("recycling_code", 1)["plastic"].startswith("PET"), True)
        acid = op("ph_scale", 3)
        check("pH 3: acidic, litmus red, universal orange", (acid["nature"], acid["indicator colours"]["litmus"],
                                                             acid["indicator colours"]["universal indicator"]), ("acidic", "red", "orange"))
        check("pH 12: phenolphthalein pink", op("ph_scale", 12)["indicator colours"]["phenolphthalein"], "pink")
        neutral = op("neutralisation", "H2SO4", "NaOH")
        check("sulfuric acid and sodium hydroxide", (neutral["salt"], neutral["equation"]),
              ("sodium sulfate", "H₂SO₄ + 2 NaOH → Na₂SO₄ + 2 H₂O"))
        check("acid and carbonate give CO2", op("neutralisation", "hydrochloric acid", "calcium carbonate")["equation"],
              "2 HCl + CaCO₃ → CaCl₂ + H₂O + CO₂")
        check("calcium phosphate", op("neutralisation", "H3PO4", "Ca(OH)2")["salt formula"], "Ca3(PO4)2")
        check("zinc displaces copper", op("reactivity_series", "Zn", "Cu")["displaces other"], True)
        check("copper does not displace zinc", op("reactivity_series", "copper", "zinc")["displaces other"], False)
        check("copper does not react with dilute acid", op("reactivity_series", "Cu")["reacts with dilute acid"], False)
        check("methane 55.5 MJ/kg", op("fuel_energy", "methane")["energy (MJ)"], 55.5)
        check("hydrogen burns without CO2", op("fuel_energy", "hydrogen")["CO2 (kg)"], 0.0)
        check("copper(II) flame blue-green", "blue-green" in op("ion_test", "Cu2+")["test"], True)
        check("sulfate test", "BaCl2" in op("ion_test", "sulfate")["test"], True)
        check("hydrogen pops", "pop" in op("ion_test", "hydrogen")["test"], True)

        # ------------------------------------------------------------- physical chemistry
        close("5.85 g NaCl in 0.5 L is 0.2 M", op("solution_concentration", formula="NaCl", mass=5.85, volume=0.5)
              ["concentration (mol/L)"], 0.2002, 1e-3)
        check("dilute 50 mL of 2 M to 0.5 M", op("dilution", c1=2.0, v1=0.05, c2=0.5)["v2"], 0.2)
        raises("dilution cannot concentrate", op, "dilution", c1=0.5, v1=1, c2=2.0)
        check("1 mol NaCl per kg is 1 molal", op("concentration_units", "NaCl", 58.44, 1000)["molality (mol/kg)"], 1.0)
        coll = op("colligative_properties", 0.5, 1.0, vant_hoff=2, volume=1.0)
        check("0.5 mol NaCl in 1 kg water", (coll["new boiling point (°C)"], coll["new freezing point (°C)"]), (100.512, -1.86))
        close("osmotic pressure i c R T", coll["osmotic pressure (atm)"], 2 * 0.5 * 0.082057366 * 298.15)
        check("molar mass from freezing point", op("molar_mass_from_freezing_point", 2.0, 0.1, 0.62)["molar mass (g/mol)"], 60.0)
        check("Raoult's law", op("raoults_law", 0.4, 95.1, 28.4)["total pressure"], 55.08)
        check("CO2 at 0.5 L is far from ideal", op("van_der_waals", "CO2", 1, 0.5, 300)["compressibility Z"] < 0.85, True)
        methane = op("thermochemistry", "CH4 + O2 -> CO2 + H2O(l)")
        check("methane combustion ΔH° = -890.4 kJ/mol", round(methane["ΔH° (kJ/mol)"], 1), -890.4)
        haber = op("thermochemistry", "N2 + H2 -> NH3")
        check("Haber: ΔH° -92.2, ΔG° -32.9", (round(haber["ΔH° (kJ/mol)"], 1), round(haber["ΔG° at 298 K (kJ/mol)"], 1)), (-92.2, -32.9))
        close("Haber: stops being favourable near 464 K", haber["crossover temperature (K)"], 464.0, 1e-3)
        lime = op("thermochemistry", "CaCO3 -> CaO + CO2")
        check("limestone decomposes only when hot", (lime["spontaneous at T"], round(lime["crossover temperature (K)"])), (False, 1110))
        hess = op("hess_law", "C + 2 H2 -> CH4", [["C + O2 -> CO2", -393.5], ["H2 + 0.5 O2 -> H2O", -285.8],
                                                  ["CH4 + 2 O2 -> CO2 + 2 H2O", -890.3]])
        close("Hess: ΔfH(CH4) = -74.8", hess["ΔH (kJ/mol)"], -74.8, 1e-6)
        check("Hess multiples", [m["times"] for m in hess["multiples"]], [1.0, 2.0, -1.0])
        check("Haber is favoured at low temperature", op("gibbs_energy", -92.2, -198.7, 298)["favoured at"], "low temperatures")
        n2o4 = op("equilibrium_ice", "N2O4 -> NO2", {"N2O4": 0.1, "NO2": 0}, 4.6e-3)
        close("N2O4 ⇌ 2NO2: K reproduced", n2o4["K check"], 4.6e-3)
        close("[NO2] = 0.0203", n2o4["equilibrium"]["NO₂"], 0.02033, 1e-3)
        hi = op("equilibrium_ice", "H2 + I2 -> HI", {"H2": 1, "I2": 1, "HI": 0}, 50)
        close("H2 + I2 with K = 50: x = 0.78", hi["extent x"], 0.7795, 1e-3)
        close("solids drop out of K", op("equilibrium_ice", "CaCO3(s) -> CaO(s) + CO2(g)", {"CO2": 0}, 0.25)["equilibrium"]["CO₂(g)"], 0.25)
        check("Q < K goes forward", op("reaction_quotient", "N2 + H2 -> NH3", {"N2": 1, "H2": 3, "NH3": 0.5}, 6.0e-2)["direction"],
              "forward (Q < K)")
        haber_eq = "N2(g) + 3 H2(g) -> 2 NH3(g)"
        check("pressure up: fewer gas moles", op("le_chatelier", haber_eq, "increase pressure")["shift"], "right (forward)")
        check("heat an exothermic reaction: backward", op("le_chatelier", haber_eq, "increase temperature", enthalpy=-92)["shift"],
              "left (backward)")
        check("remove ammonia: forward", op("le_chatelier", haber_eq, "remove NH3")["shift"], "right (forward)")
        check("a catalyst does not shift", op("le_chatelier", haber_eq, "add catalyst")["shift"], "none")
        close("0.1 M acetic acid pH 2.88", op("ph_solution", "weak acid", 0.1, constant="acetic")["pH"], 2.881, 1e-3)
        check("0.01 M HCl pH 2", op("ph_solution", "strong acid", 0.01)["pH"], 2.0)
        close("1e-8 M HCl is pH 6.98, not 8", op("ph_solution", "strong acid", 1e-8)["pH"], 6.978, 1e-3)
        close("0.1 M ammonia pH 11.12", op("ph_solution", "weak base", 0.1, constant="ammonia")["pH"], 11.125, 1e-3)
        close("equal buffer: pH = pKa", op("buffer_ph", 0.1, 0.1, constant="acetic")["pH"], 4.757, 1e-3)
        close("buffer resists added acid", op("buffer_ph", 0.1, 0.1, pka=4.76, added_strong_acid=0.01)["pH"], 4.673, 1e-3)
        tit = op("titration_curve", 0.1, 25, 0.1, "weak acid", constant="acetic")
        check("acetic acid titration", (tit["equivalence volume (mL)"], round(tit["pH at equivalence"], 2),
                                        tit["suitable indicator"].split()[0]), (25.0, 8.73, "phenolphthalein"))
        close("half-equivalence pH = pKa", tit["half-equivalence pH"], 4.757, 1e-3)
        close("strong acid with strong base: pH 7", op("titration_curve", 0.1, 25, 0.1, "strong acid")["pH at equivalence"], 7.0, 1e-6)
        check("ammonia with HCl: methyl orange", op("titration_curve", 0.1, 25, 0.1, "weak base", constant="ammonia")
              ["suitable indicator"].startswith("methyl orange"), True)
        close("AgCl solubility √Ksp", op("solubility_product", "AgCl")["molar solubility (mol/L)"], math.sqrt(1.77e-10))
        close("CaF2 solubility (Ksp/4)^(1/3)", op("solubility_product", "CaF2")["molar solubility (mol/L)"], (3.45e-11 / 4) ** (1 / 3))
        close("common-ion effect", op("solubility_product", "AgCl", common_ion=0.1)["with the common ion (mol/L)"], 1.77e-9, 1e-3)
        daniell = op("cell_potential", "Zn", "Cu")
        check("Daniell cell 1.10 V, copper cathode", (round(daniell["E° cell (V)"], 2), daniell["cathode"].startswith("Cu")), (1.1, True))
        close("Daniell ΔG° = -212 kJ", daniell["ΔG° (kJ/mol)"], -212.27, 1e-3)
        close("Nernst: Q = 0.01 raises E by 0.059 V", op("nernst_equation", 1.10, 2, 0.01)["E (V)"], 1.159159, 1e-4)
        close("2 A for an hour plates 2.37 g of copper", op("electrolysis", 2.0, 3600, ion="Cu2+")["mass deposited (g)"], 2.371, 1e-3)
        close("first order after one lifetime: 1/e", op("integrated_rate_law", 1, 0.05, 1.0, time=20)["fraction left"], math.exp(-1))
        check("second-order time to a quarter", op("integrated_rate_law", 2, 0.5, 1.0, final=0.25)["time"], 6.0)
        law = op("rate_law_from_data", [[0.1, 0.1, 2e-3], [0.2, 0.1, 4e-3], [0.1, 0.2, 8e-3]])
        check("method of initial rates", (law["orders"], round(law["rate constant k"], 6)), ([1.0, 2.0], 2.0))
        close("Arrhenius: k ×4 from 300 to 320 K means Ea ≈ 55 kJ", op("arrhenius", rate_1=1e-3, temperature_1=300, rate_2=4e-3,
                                                                       temperature_2=320)["activation energy (kJ/mol)"], 55.33, 1e-3)
        check("Langmuir half covered at KP = 1", op("langmuir_isotherm", 0.5, 2.0)["coverage (Langmuir)"], 0.5)
        close("water's vapour pressure at 25 °C ≈ 23.7 mmHg", op("antoine_vapour_pressure", "water", 25)["vapour pressure (mmHg)"], 23.69, 1e-3)
        close("water boils near 71 °C on Everest", op("clausius_clapeyron", 101.325, 373.15, 40.7, pressure_2=33.7)
              ["temperature_2 (°C)"], 71.1, 2e-3)

        # ------------------------------------------------------------- structure and bonding
        check("NaCl is ionic", op("bond_type", "Na", "Cl")["bond"], "ionic")
        check("HCl is polar covalent", op("bond_type", "H", "Cl")["bond"], "polar covalent")
        check("C-H is non-polar", op("bond_type", "C", "H")["bond"], "non-polar covalent")
        check("Cu-Zn is metallic", op("bond_type", "Cu", "Zn")["bond"], "metallic")
        shapes = {f: op("vsepr_shape", f) for f in ("CH4", "NH3", "H2O", "CO2", "BF3", "SF4", "SF6", "XeF4", "ClF3", "I3^-", "NO3-",
                                                    "SO4^2-", "CH2O", "PCl5", "SO2", "XeF2", "O3", "IF7")}
        check("VSEPR shapes", [shapes[f]["shape"] for f in shapes],
              ["tetrahedral", "trigonal pyramidal", "bent", "linear", "trigonal planar", "seesaw", "octahedral", "square planar",
               "T-shaped", "linear", "trigonal planar", "tetrahedral", "trigonal planar", "trigonal bipyramidal", "bent", "linear",
               "bent", "pentagonal bipyramidal"])
        check("hybridisation", [shapes[f]["hybridisation"] for f in ("CO2", "BF3", "CH4", "PCl5", "SF6")], ["sp", "sp²", "sp³", "sp³d", "sp³d²"])
        check("point groups", [shapes[f]["point group"] for f in ("CH4", "NH3", "H2O", "BF3", "XeF4", "SF6")],
              ["Td", "C3v", "C2v", "D3h", "D4h", "Oh"])
        check("polarity", [shapes[f]["polar"] for f in ("CH4", "NH3", "H2O", "CO2", "SF4", "XeF4")], [False, True, True, False, True, False])
        check("water hydrogen-bonds", shapes["H2O"]["intermolecular forces"][0], "hydrogen bonding")
        raises("triiodide needs I3^-", op, "vsepr_shape", "I3-")
        raises("oxyacids are refused", op, "vsepr_shape", "H2SO4")
        mo = {s: op("molecular_orbital_diagram", s) for s in ("H2", "H2+", "He2", "B2", "C2", "N2", "O2", "O2-", "O2^2-", "F2", "NO", "CO")}
        check("bond orders", [mo[s]["bond order"] for s in mo], [1.0, 0.5, 0.0, 1.0, 2.0, 3.0, 2.0, 1.5, 1.0, 1.0, 2.5, 3.0])
        check("O2 and B2 are paramagnetic, N2 is not", (mo["O2"]["magnetism"], mo["B2"]["magnetism"], mo["N2"]["magnetism"]),
              ("paramagnetic", "paramagnetic", "diamagnetic"))
        check("He2 does not exist", mo["He2"]["exists"], False)
        cn = op("crystal_field", "Fe", 2, ligand="CN-")
        check("[Fe(CN)6]4-: low-spin d6, diamagnetic, CFSE -2.4", (cn["configuration"], cn["unpaired electrons"], cn["CFSE (Δ units)"]),
              ("t₂g⁶ e_g⁰", 0, -2.4))
        aqua = op("crystal_field", "Fe", 2, ligand="H2O")
        check("[Fe(H2O)6]2+: high spin, 4.90 BM", (aqua["unpaired electrons"], round(aqua["spin-only moment (BM)"], 2)), (4, 4.9))
        check("[Co(NH3)6]3+ is low spin", op("crystal_field", "Co", 3, ligand="NH3")["unpaired electrons"], 0)
        check("Mn2+ high-spin d5 has zero CFSE", op("crystal_field", "Mn", 2, ligand="H2O")["CFSE (Δ units)"], 0.0)
        check("tetrahedral Ni2+ has 2 unpaired", op("crystal_field", "Ni", 2, "tetrahedral", ligand="Cl-")["unpaired electrons"], 2)
        check("18 electrons: Fe(CO)5, ferrocene, Ni(CO)4, [Co(NH3)6]3+",
              [op("eighteen_electron_rule", m, l, q)["electron count"] for m, l, q in
               (("Fe", {"CO": 5}, 0), ("Fe", {"Cp": 2}, 0), ("Ni", {"CO": 4}, 0), ("Co", {"NH3": 6}, 3))], [18, 18, 18, 18])
        check("cisplatin is a 16-electron complex", op("eighteen_electron_rule", "Pt", {"Cl": 2, "NH3": 2})["electron count"], 16)
        benzene = op("huckel_pi_system", 6, cyclic=True)
        check("benzene: delocalisation 2β, aromatic", (benzene["delocalisation energy (β)"], benzene["aromatic"].split()[0]),
              (2.0, "aromatic"))
        check("cyclobutadiene is antiaromatic", op("huckel_pi_system", 4, cyclic=True)["aromatic"].split()[0], "antiaromatic")
        close("butadiene delocalisation 0.472β", op("huckel_pi_system", 4)["delocalisation energy (β)"], 0.4721, 1e-3)
        check("cyclopentadienyl anion is aromatic", op("huckel_pi_system", 5, cyclic=True, charge=-1)["aromatic"].split()[0], "aromatic")
        check("Diels-Alder is thermally allowed", op("woodward_hoffmann", "cycloaddition", 6, "thermal")["suprafacial-suprafacial allowed"], True)
        check("[2+2] needs light", op("woodward_hoffmann", "cycloaddition", 4, "thermal")["suprafacial-suprafacial allowed"], False)
        check("butadiene closes conrotatory on heating", op("woodward_hoffmann", "electrocyclic", 4, "thermal")["mode"], "conrotatory")
        check("hexatriene closes conrotatory in light", op("woodward_hoffmann", "electrocyclic", 6, "photochemical")["mode"], "conrotatory")
        check("Hückel's rule", [op("aromaticity", n)["verdict"] for n in (2, 4, 6, 8, 10)],
              ["aromatic", "antiaromatic", "aromatic", "antiaromatic", "aromatic"])

        # ------------------------------------------------------------- organic and biochemistry
        check("names in a series", [op("homologous_series", f, 4)["name"] for f in
                                    ("alkane", "alkene", "alkyne", "alcohol", "aldehyde", "ketone", "carboxylic acid", "amine")],
              ["butane", "but-1-ene", "but-1-yne", "butan-1-ol", "butanal", "butanone", "butanoic acid", "butan-1-amine"])
        check("propan-1-ol formula", op("homologous_series", "alcohol", 3)["molecular formula"], "C₃H₈O")
        check("pentan-2-one", op("homologous_series", "ketone", 5)["name"], "pentan-2-one")
        raises("no one-carbon ketone", op, "homologous_series", "ketone", 1)
        check("alkane isomers", [op("alkane_isomers", n)["structural isomers"] for n in (4, 5, 6, 10)], [2, 3, 5, 75])
        check("benzene DBE 4, acetic acid 1", (op("degree_of_unsaturation", "C6H6")["degree of unsaturation"],
                                               op("degree_of_unsaturation", "C2H4O2")["degree of unsaturation"]), (4.0, 1.0))
        check("Tollens' for aldehydes", "silver mirror" in op("functional_group_test", "aldehyde")["test"], True)
        aspirin = op("smiles_formula", "CC(=O)Oc1ccccc1C(=O)O")
        check("aspirin from SMILES", (aspirin["formula"], round(aspirin["molar mass (g/mol)"], 2), aspirin["functional groups"]),
              ("C₉H₈O₄", 180.16, ["aromatic ring", "carboxylic acid", "ester"]))
        caffeine = op("smiles_formula", "CN1C=NC2=C1C(=O)N(C(=O)N2C)C")
        check("caffeine from SMILES", (caffeine["formula"], caffeine["rings"]), ("C₈H₁₀N₄O₂", 2))
        smiles_cases = {"CCO": ("C₂H₆O", ["alcohol"]), "c1ccccc1": ("C₆H₆", ["aromatic ring"]), "CC(=O)OCC": ("C₄H₈O₂", ["ester"]),
                        "CC#N": ("C₂H₃N", ["nitrile"]), "c1ccncc1": ("C₅H₅N", ["aromatic ring"]), "CC(C)=O": ("C₃H₆O", ["ketone"]),
                        "c1cc[nH]c1": ("C₄H₅N", ["aromatic ring"]), "CC(=O)N": ("C₂H₅NO", ["amide"]), "COC": ("C₂H₆O", ["ether"]),
                        "c1ccc(O)cc1": ("C₆H₆O", ["aromatic ring", "phenol"]), "CC(=O)Cl": ("C₂H₃ClO", ["acyl halide"])}
        for smiles, (formula, groups) in smiles_cases.items():
            got = op("smiles_formula", smiles)
            check(f"SMILES {smiles}", (got["formula"], got["functional groups"]), (formula, groups))
        raises("unclosed ring", op, "smiles_formula", "C1CC")
        raises("unbalanced branch", op, "smiles_formula", "C(C")
        trp = op("amino_acid_info", "Trp")
        check("tryptophan", (trp["one-letter"], trp["formula"], trp["codons"]), ("W", "C₁₁H₁₂N₂O₂", ["UGG"]))
        pep = op("peptide_properties", "GAVLK")
        close("GAVLK mass", pep["molar mass (g/mol)"], 486.61, 1e-4)
        check("lysine makes it basic", round(pep["isoelectric point"], 1), 10.1)
        check("an acidic peptide", op("peptide_properties", "DDEE")["isoelectric point"] < 3.5, True)
        dna = op("dna_tools", "ATGGCCATTGTAATGGGCCGCTGA")
        check("DNA translation", (dna["protein"], dna["reverse complement"][:6], round(dna["GC content (%)"], 2)),
              ("MAIVMGR", "TCAGCG", 54.17))
        raises("not DNA", op, "dna_tools", "ATGXYZ")
        close("[S] = Km gives half Vmax", op("michaelis_menten", 10, 2, 2)["fraction of Vmax"], 0.5)
        check("competitive inhibition doubles apparent Km", op("michaelis_menten", 10, 2, 2, inhibitor=1, ki=1)["apparent Km"], 4.0)
        fit = op("enzyme_kinetics_fit", [0.5, 1, 2, 4, 8], [2.0, 3.333, 5.0, 6.667, 8.0])
        check("fitting Vmax = 10, Km = 2", (round(fit["Vmax"], 2), round(fit["Km"], 2)), (10.0, 2.0))
        poly = op("polymer_molar_masses", [[10, 10000], [20, 20000], [10, 50000]])
        check("Mn, Mw, dispersity", (poly["Mn (g/mol)"], poly["Mw (g/mol)"], poly["dispersity"]), (25000.0, 34000.0, 1.36))

        # ------------------------------------------------------------- analytical chemistry
        tr = op("titration_result", "NaOH + H2SO4 -> Na2SO4 + H2O", "NaOH", 0.1, 25.0, "H2SO4", 20.0)
        check("titration with a 2:1 ratio", tr["analyte concentration (mol/L)"], 0.0625)
        close("NADH absorbance", op("beer_lambert", absorptivity=6220, path_length=1, concentration=1e-4)["absorbance"], 0.622)
        cal = op("calibration_curve", [0, 1, 2, 4, 8], [0.01, 0.105, 0.198, 0.41, 0.80], unknown=0.3, blank_sd=0.004)
        check("calibration", (round(cal["slope"], 4), round(cal["unknown concentration"], 2), round(cal["LOD"], 3)), (0.0993, 2.95, 0.121))
        check("resolution above 1.5", op("chromatography_metrics", 5.2, 5.8, 0.25, 0.27, dead_time=1.0)["baseline separated"], True)
        check("Rf", op("rf_value", 3.2, 8.0)["Rf"], 0.4)
        raises("a spot past the front", op, "rf_value", 9, 8)
        close("chloride as AgCl: factor 0.2474", op("gravimetric_analysis", 0.4512, "AgCl", "Cl", 0.5)["gravimetric factor"], 0.24735, 1e-3)
        close("iron as Fe2O3: factor 0.6994", op("gravimetric_analysis", 0.3, "Fe2O3", "Fe", 1.0)["gravimetric factor"], 0.69943, 1e-3)
        check("the Q test rejects 11.5", op("q_test", [10.1, 10.2, 10.0, 10.1, 11.5])["reject"], True)
        check("a ketone absorbs at 1715 cm⁻¹", "1715" in op("ir_absorption", "ketone")["absorption"], True)
        check("aldehyde proton near 10 ppm", op("nmr_chemical_shift", "aldehyde")["matches"], {"aldehyde (CHO)": "9.5-10 ppm"})
        check("ethyl CH2: quartet 1:3:3:1", (op("nmr_splitting", 3)["name"], op("nmr_splitting", 3)["intensities"]), ("quartet", [1, 3, 3, 1]))
        check("two sets with different J", op("nmr_splitting", [3, 2])["if couplings differ"], "quartet of triplets")
        dcm = op("isotope_pattern", "CH2Cl2")
        check("CH2Cl2: M+2 about 64% of M", round(dcm["peaks"][2]["relative intensity (%)"]), 64)
        brom = op("isotope_pattern", "CH3Br")
        check("CH3Br: M and M+2 nearly equal", 95 < brom["peaks"][2]["relative intensity (%)"] < 100, True)
        check("very hard water", op("water_hardness", 80, 20)["class"], "very hard")

        # ------------------------------------------------------------- the registry
        chem = {name: e for name, e in _core.REGISTRY.items() if e["subject"] == "chemistry"}
        check("about 85 chemistry calculators", len(chem) >= 80, True)
        check("each has a docstring with Inputs and Returns",
              [n for n, e in chem.items() if "Inputs:" not in (e["function"].__doc__ or "") or "Returns:" not in (e["function"].__doc__ or "")], [])
        check("summaries are sentences", [n for n, e in chem.items() if len(e["summary"]) < 20], [])
        by_stage = {(s["stage"], g["name"]) for s in roadmap.subject("chemistry")["stages"] for g in s["groups"]}
        check("each topic is a group of the calculator's own stage",
              [n for n, e in chem.items() if (LEVEL_TO_STAGE[e["level"]], e["topic"]) not in by_stage], [])
        check("all six stages have calculators (5-6 in tests/test_chemistry_advanced.py)",
              {LEVEL_TO_STAGE[e["level"]] for e in chem.values()},
              {"primary", "middle", "high", "university", "masters", "phd"})
        check("search in chemistry", catalog.find_operations("balance equation", subject="chemistry")[0]["name"], "balance_equation")
        check("maths stays separate", "molar_mass" in {o["name"] for o in catalog.list_operations()}, False)
        check("the roadmap counts chemistry calculators", len(roadmap.calculators("chemistry", "high")) >= 45, True)
    except Exception as error:                        # an unexpected crash counts as a failure
        import traceback
        traceback.print_exc()
        fails += 1
        print(f"FAIL unexpected error: {type(error).__name__}: {error}")
    print(f"FAILURES: {fails}")
    return fails


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
