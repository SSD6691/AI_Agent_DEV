"""
toolbox/chemistry/analytical.py

Analytical chemistry and spectroscopy (the "Practical work" and "Separation" groups of the school roadmap, and
"Analytical" and "Spectroscopy" at university).

    titration_result(equation, titrant, titrant_concentration, titrant_volume, analyte, analyte_volume)
                                          analyte concentration from a titration and the reaction's mole ratio
    beer_lambert(absorbance, absorptivity, path_length, concentration)   A = εlc, with transmittance
    calibration_curve(concentrations, signals, unknown, blank_sd)        straight-line calibration, R², LOD, LOQ
    chromatography_metrics(retention_1, retention_2, width_1, width_2, dead_time)   resolution, plates, k, α
    rf_value(spot_distance, solvent_distance)                            Rf in paper or thin-layer chromatography
    gravimetric_analysis(precipitate_mass, precipitate, analyte, sample_mass)        % analyte
    q_test(values, confidence)                                          Dixon's Q test for an outlier
    ir_absorption(group)                                                 infrared band of a functional group
    nmr_chemical_shift(environment, nucleus)                             ¹H and ¹³C shift ranges
    nmr_splitting(neighbours)                                            the n + 1 rule and Pascal's triangle
    isotope_pattern(formula)                                             mass-spectrum isotope peaks (M, M+1, M+2 ...)
    water_hardness(calcium, magnesium)                                   hardness as CaCO₃ and its class

Spectroscopic ranges: standard textbook tables (Pavia, Silverstein); Q-test critical values: Rorabacher (1991).
"""

import math
import re

from ..errors import ToolboxError
from ._base import chemistry_operation, integer, number, number_list, positive, solve_missing, text, tidy
from .equations import _amounts, _find
from .formula import formula_mass, parse_formula, pretty_text

Q_CRITICAL = {90: [0.941, 0.765, 0.642, 0.560, 0.507, 0.468, 0.437, 0.412],
              95: [0.970, 0.829, 0.710, 0.625, 0.568, 0.526, 0.493, 0.466],
              99: [0.994, 0.926, 0.821, 0.740, 0.680, 0.634, 0.598, 0.568]}

IR_BANDS = {
    "O-H (alcohol)": "3200-3550 cm⁻¹, strong and broad (hydrogen bonded)",
    "O-H (carboxylic acid)": "2500-3300 cm⁻¹, very broad, overlapping C-H",
    "N-H (amine)": "3300-3500 cm⁻¹, medium (two peaks for NH₂, one for NH)",
    "C-H (alkane)": "2850-2960 cm⁻¹, strong", "C-H (alkene)": "3010-3100 cm⁻¹, medium",
    "C-H (alkyne)": "about 3300 cm⁻¹, strong and sharp", "C-H (aldehyde)": "2720 and 2820 cm⁻¹ (a doublet)",
    "C≡N (nitrile)": "2210-2260 cm⁻¹, medium", "C≡C (alkyne)": "2100-2260 cm⁻¹, weak",
    "C=O (ketone)": "about 1715 cm⁻¹, strong", "C=O (aldehyde)": "about 1725 cm⁻¹, strong",
    "C=O (carboxylic acid)": "1700-1725 cm⁻¹, strong", "C=O (ester)": "1735-1750 cm⁻¹, strong",
    "C=O (amide)": "1630-1690 cm⁻¹, strong", "C=O (acid chloride)": "about 1800 cm⁻¹, strong",
    "C=C (alkene)": "1620-1680 cm⁻¹, variable", "C=C (aromatic)": "about 1600 and 1500 cm⁻¹",
    "C-O (alcohol, ether, ester)": "1000-1300 cm⁻¹, strong", "N-O (nitro)": "about 1550 and 1350 cm⁻¹, strong",
    "C-Cl": "600-800 cm⁻¹", "C-Br": "500-600 cm⁻¹",
}
IR_WORDS = {"alcohol": "O-H (alcohol)", "hydroxyl": "O-H (alcohol)", "carboxylic acid": "O-H (carboxylic acid)",
            "acid": "C=O (carboxylic acid)", "amine": "N-H (amine)", "alkane": "C-H (alkane)", "alkene": "C=C (alkene)",
            "alkyne": "C≡C (alkyne)", "nitrile": "C≡N (nitrile)", "ketone": "C=O (ketone)", "aldehyde": "C=O (aldehyde)",
            "ester": "C=O (ester)", "amide": "C=O (amide)", "aromatic": "C=C (aromatic)", "ether": "C-O (alcohol, ether, ester)",
            "nitro": "N-O (nitro)", "carbonyl": "C=O (ketone)"}

NMR_1H = {"alkyl (R-CH3)": "0.9-1.0 ppm", "alkyl CH2": "1.2-1.4 ppm", "next to C=O (CH3-CO)": "2.0-2.6 ppm",
          "benzylic (Ar-CH3)": "2.2-2.5 ppm", "next to N (CH-N)": "2.3-3.0 ppm", "next to halogen (CH-X)": "3.0-4.5 ppm",
          "next to O (CH-O, alcohol or ether)": "3.3-4.0 ppm", "ester (CH-O-CO)": "3.7-4.1 ppm",
          "alkene (=C-H)": "4.5-6.5 ppm", "aromatic (Ar-H)": "6.5-8.5 ppm", "aldehyde (CHO)": "9.5-10 ppm",
          "carboxylic acid (COOH)": "10-13 ppm (broad)", "alcohol (O-H)": "1-5 ppm (broad, moves with concentration)",
          "amine (N-H)": "0.5-5 ppm (broad)", "alkyne (≡C-H)": "2.0-3.0 ppm"}
NMR_13C = {"alkyl": "10-40 ppm", "next to N or halogen": "30-65 ppm", "next to O (C-O)": "50-90 ppm",
           "alkyne": "65-90 ppm", "alkene": "100-150 ppm", "aromatic": "110-160 ppm", "nitrile": "115-125 ppm",
           "ester and acid C=O": "160-185 ppm", "amide C=O": "160-180 ppm", "aldehyde C=O": "190-205 ppm",
           "ketone C=O": "195-220 ppm"}


@chemistry_operation("high", "Practical work", 'titration_result("NaOH + H2SO4 -> Na2SO4 + H2O", "NaOH", 0.1, 25.0, '
                                               '"H2SO4", 20.0)')
def titration_result(equation, titrant, titrant_concentration, titrant_volume, analyte, analyte_volume):
    """
    Work out an unknown concentration from a titration: moles of titrant = c × V, the balanced equation's mole
    ratio gives the moles of analyte, divided by its volume.

    Inputs:
        equation (str):                The reaction (balanced for you).
        titrant (str):                 The substance in the burette.
        titrant_concentration (float): mol/L.
        titrant_volume (float):        mL used (the mean titre).
        analyte (str):                 The substance in the flask.
        analyte_volume (float):        mL in the flask.

    Returns:
        dict: {"balanced", "moles of titrant", "mole ratio", "moles of analyte", "analyte concentration (mol/L)",
        "analyte concentration (g/L)"}.
    """
    species, coefs, masses, _, balanced = _amounts(equation)
    i, j = _find(species, titrant), _find(species, analyte)
    moles_t = positive(titrant_concentration, "titrant_concentration") * positive(titrant_volume, "titrant_volume") / 1000
    ratio = coefs[j] / coefs[i]
    moles_a = moles_t * ratio
    c = moles_a / (positive(analyte_volume, "analyte_volume") / 1000)
    return tidy({"balanced": balanced, "moles of titrant": moles_t, "mole ratio": f"{coefs[j]} : {coefs[i]} (analyte : titrant)",
                 "moles of analyte": moles_a, "analyte concentration (mol/L)": c, "analyte concentration (g/L)": c * masses[j]}, 6)


@chemistry_operation("high", "Practical work", 'beer_lambert(absorptivity=6220, path_length=1, concentration=1e-4)')
def beer_lambert(absorbance=None, absorptivity=None, path_length=None, concentration=None):
    """
    The Beer-Lambert law A = ε l c (absorbance = molar absorptivity × path length × concentration); give any three
    and get the fourth, with the transmittance T = 10^(-A). NADH at 340 nm: ε = 6220 L mol⁻¹ cm⁻¹.

    Inputs:
        absorbance (float | None):    A.
        absorptivity (float | None):  ε, L mol⁻¹ cm⁻¹.
        path_length (float | None):   l, cm.
        concentration (float | None): c, mol/L.

    Returns:
        dict: {"solved_for", "absorbance", "absorptivity (L/(mol cm))", "path_length (cm)", "concentration (mol/L)",
        "transmittance (%)"}.
    """
    result = solve_missing({"absorbance": absorbance, "absorptivity": absorptivity, "path_length": path_length,
                            "concentration": concentration},
                           lambda s: s["absorbance"] - s["absorptivity"] * s["path_length"] * s["concentration"],
                           {"absorbance": "", "absorptivity": "L/(mol cm)", "path_length": "cm", "concentration": "mol/L"})
    result["transmittance (%)"] = tidy(10 ** -result["absorbance"] * 100)
    if result["absorbance"] > 1.5:
        result["note"] = "above about 1.5 the reading is unreliable - dilute the sample"
    return result


@chemistry_operation("university", "Analytical", 'calibration_curve([0, 1, 2, 4, 8], [0.01, 0.105, 0.198, 0.41, 0.80], '
                                                  'unknown=0.3, blank_sd=0.004)')
def calibration_curve(concentrations, signals, unknown=None, blank_sd=None):
    """
    A straight-line calibration (least squares): slope, intercept, R², the concentration of an unknown from its
    signal (with its standard error), and with the blank's standard deviation the limits of detection (3σ/slope)
    and quantification (10σ/slope).

    Inputs:
        concentrations (list[float]): Standards' concentrations (at least 3).
        signals (list[float]):        Their measured signals.
        unknown (float | None):       The unknown's signal.
        blank_sd (float | None):      Standard deviation of blank readings.

    Returns:
        dict: {"slope", "intercept", "R squared", "unknown concentration", "unknown standard error", "LOD", "LOQ"}.
    """
    x, y = number_list(concentrations, "concentrations", minimum=3), number_list(signals, "signals", minimum=3)
    if len(x) != len(y):
        raise ToolboxError("Give one signal per standard.")
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    if sxx == 0:
        raise ToolboxError("The standards must have different concentrations.")
    slope = sum((a - mx) * (b - my) for a, b in zip(x, y)) / sxx
    intercept = my - slope * mx
    residuals = [b - (slope * a + intercept) for a, b in zip(x, y)]
    ss_res = sum(r * r for r in residuals)
    ss_tot = sum((b - my) ** 2 for b in y)
    sy = math.sqrt(ss_res / (n - 2)) if n > 2 else 0.0
    result = {"slope": slope, "intercept": intercept, "R squared": 1 - ss_res / ss_tot if ss_tot else 1.0,
              "standard error of the fit": sy}
    if slope == 0:
        raise ToolboxError("The signal does not change with concentration.")
    if unknown is not None:
        u = number(unknown, "unknown")
        xu = (u - intercept) / slope
        result["unknown concentration"] = xu
        result["unknown standard error"] = sy / abs(slope) * math.sqrt(1 + 1 / n + (u - my) ** 2 / (slope ** 2 * sxx))
        if not min(x) <= xu <= max(x):
            result["note"] = "the unknown lies outside the standards - extrapolation is risky"
    if blank_sd is not None:
        s = positive(blank_sd, "blank_sd")
        result.update({"LOD": 3 * s / abs(slope), "LOQ": 10 * s / abs(slope)})
    return tidy(result, 6)


@chemistry_operation("university", "Analytical", 'chromatography_metrics(5.2, 5.8, 0.25, 0.27, dead_time=1.0)')
def chromatography_metrics(retention_1, retention_2, width_1, width_2, dead_time=None):
    """
    How well a column separates two peaks: resolution Rs = 2(t₂ - t₁)/(w₁ + w₂) (baseline separation at 1.5),
    plate number N = 16 (t/w)², and with the dead time the retention factors k = (t - t₀)/t₀ and selectivity α = k₂/k₁.

    Inputs:
        retention_1, retention_2 (float): Retention times (any unit).
        width_1, width_2 (float):         Peak widths at the base (same unit).
        dead_time (float | None):         t₀, time of an unretained compound.

    Returns:
        dict: {"resolution", "baseline separated", "plates (peak 1)", "plates (peak 2)", "retention factors", "selectivity"}.
    """
    t1, t2 = positive(retention_1, "retention_1"), positive(retention_2, "retention_2")
    w1, w2 = positive(width_1, "width_1"), positive(width_2, "width_2")
    if t2 < t1:
        t1, t2, w1, w2 = t2, t1, w2, w1
    rs = 2 * (t2 - t1) / (w1 + w2)
    result = {"resolution": rs, "baseline separated": rs >= 1.5, "plates (peak 1)": 16 * (t1 / w1) ** 2,
              "plates (peak 2)": 16 * (t2 / w2) ** 2}
    if dead_time is not None:
        t0 = positive(dead_time, "dead_time")
        if t0 >= t1:
            raise ToolboxError("The dead time must be shorter than the retention times.")
        k1, k2 = (t1 - t0) / t0, (t2 - t0) / t0
        result.update({"retention factors": [k1, k2], "selectivity": k2 / k1})
    return tidy(result, 6)


@chemistry_operation("middle", "Separation", 'rf_value(3.2, 8.0)')
def rf_value(spot_distance, solvent_distance):
    """
    The retention factor in paper or thin-layer chromatography: Rf = distance moved by the spot / distance moved by
    the solvent front (always between 0 and 1; the same substance gives the same Rf in the same solvent).

    Inputs:
        spot_distance (float):    From the start line to the centre of the spot.
        solvent_distance (float): From the start line to the solvent front (same unit).

    Returns:
        dict: {"Rf", "meaning"}.
    """
    d, s = positive(spot_distance, "spot_distance", allow_zero=True), positive(solvent_distance, "solvent_distance")
    if d > s:
        raise ToolboxError("A spot cannot move further than the solvent front.")
    rf = d / s
    meaning = "stays near the start: strongly attracted to the paper or plate" if rf < 0.2 else (
        "moves with the solvent: very soluble in the solvent" if rf > 0.8 else "in between")
    return tidy({"Rf": rf, "meaning": meaning}, 4)


@chemistry_operation("university", "Analytical", 'gravimetric_analysis(0.4512, "AgCl", "Cl", 0.5000)')
def gravimetric_analysis(precipitate_mass, precipitate, analyte, sample_mass):
    """
    Gravimetric analysis: the analyte's mass = precipitate mass × gravimetric factor, the factor being
    (atoms of the key element in the precipitate / in the analyte) × M(analyte) / M(precipitate); then the
    percentage of the sample. Chloride weighed as AgCl, sulfate as BaSO₄, iron as Fe₂O₃.

    Inputs:
        precipitate_mass (float): g of dried precipitate.
        precipitate (str):        Its formula, e.g. "AgCl", "BaSO4", "Fe2O3".
        analyte (str):            What you want, e.g. "Cl", "SO4", "Fe", "FeSO4".
        sample_mass (float):      g of sample taken.

    Returns:
        dict: {"gravimetric factor", "analyte mass (g)", "analyte (%)", "key element"}.
    """
    pm, sm = positive(precipitate_mass, "precipitate_mass"), positive(sample_mass, "sample_mass")
    p, a = parse_formula(precipitate).counts, parse_formula(analyte).counts
    shared = [el for el in a if el in p and el not in ("O", "H")] or [el for el in a if el in p]
    if not shared:
        raise ToolboxError("The analyte and the precipitate share no element.")
    key = shared[0]
    factor = (p[key] / a[key]) * formula_mass(a) / formula_mass(p)
    mass = pm * factor
    return tidy({"key element": key, "gravimetric factor": factor, "analyte mass (g)": mass, "analyte (%)": mass / sm * 100}, 6)


@chemistry_operation("university", "Analytical", 'q_test([10.1, 10.2, 10.0, 10.1, 11.5])')
def q_test(values, confidence=95):
    """
    Dixon's Q test for one suspect value at either end: Q = gap / range; if Q is above the critical value
    (3-10 values, 90/95/99% confidence) the value may be rejected as an outlier.

    Inputs:
        values (list[float]): 3-10 measurements.
        confidence (int):     90, 95 or 99.

    Returns:
        dict: {"suspect value", "Q", "Q critical", "reject", "mean without it"}.
    """
    xs = sorted(number_list(values, "values", minimum=3, maximum=10))
    level = integer(confidence, "confidence")
    if level not in Q_CRITICAL:
        raise ToolboxError("'confidence' must be 90, 95 or 99.")
    spread = xs[-1] - xs[0]
    if spread == 0:
        return {"suspect value": None, "Q": 0.0, "Q critical": Q_CRITICAL[level][len(xs) - 3], "reject": False}
    q_low, q_high = (xs[1] - xs[0]) / spread, (xs[-1] - xs[-2]) / spread
    suspect, q = (xs[-1], q_high) if q_high >= q_low else (xs[0], q_low)
    critical = Q_CRITICAL[level][len(xs) - 3]
    kept = list(xs)
    kept.remove(suspect)
    return tidy({"suspect value": suspect, "Q": q, "Q critical": critical, "reject": q > critical,
                 "mean without it": sum(kept) / len(kept), "mean with it": sum(xs) / len(xs)}, 6)


@chemistry_operation("university", "Spectroscopy", 'ir_absorption("ketone")')
def ir_absorption(group):
    """
    Where a functional group absorbs in an infrared spectrum (wavenumber range and look of the band) - C=O near
    1700 cm⁻¹ and the broad O-H near 3300 cm⁻¹ are the ones to spot first.

    Inputs:
        group (str): A functional group (alcohol, carboxylic acid, amine, ketone, aldehyde, ester, amide, nitrile,
                     alkene, alkyne, aromatic, ether, nitro) or a bond label such as "C=O (ester)".

    Returns:
        dict: {"bond", "absorption"} (for "carboxylic acid" both of its bands).
    """
    word = text(group, "group").strip()
    if word in IR_BANDS:
        return {"bond": word, "absorption": IR_BANDS[word]}
    key = word.lower()
    if key == "carboxylic acid":
        return {"bond": "O-H and C=O (carboxylic acid)",
                "absorption": f"{IR_BANDS['O-H (carboxylic acid)']}; {IR_BANDS['C=O (carboxylic acid)']}"}
    if key in IR_WORDS:
        label = IR_WORDS[key]
        return {"bond": label, "absorption": IR_BANDS[label]}
    raise ToolboxError(f"Unknown group '{group}'. Known: {', '.join(IR_WORDS)}.")


@chemistry_operation("university", "Spectroscopy", 'nmr_chemical_shift("aldehyde")')
def nmr_chemical_shift(environment, nucleus="1H"):
    """
    Typical NMR chemical shifts (ppm from TMS) of a hydrogen or carbon environment - electronegative neighbours and
    π systems move signals downfield (to higher ppm). Without a match, the whole table is returned.

    Inputs:
        environment (str): Words such as "aldehyde", "aromatic", "next to O", "alkyl", "ketone".
        nucleus (str):     "1H" (default) or "13C".

    Returns:
        dict: {"nucleus", "matches": {environment: range}}.
    """
    table = NMR_13C if str(nucleus).replace(" ", "").lower() in ("13c", "c13", "c") else NMR_1H
    word = text(environment, "environment").lower()
    matches = {k: v for k, v in table.items() if word in k.lower()}
    return {"nucleus": "13C" if table is NMR_13C else "1H", "matches": matches or table}


@chemistry_operation("university", "Spectroscopy", 'nmr_splitting([3, 2])')
def nmr_splitting(neighbours):
    """
    ¹H NMR splitting by the n + 1 rule: n equivalent neighbouring H atoms split a signal into n + 1 lines with
    Pascal's-triangle intensities (ethyl group: CH₃ a triplet 1:2:1, CH₂ a quartet 1:3:3:1). Several sets of
    neighbours with similar coupling constants combine as (n₁ + n₂ + ...) + 1.

    Inputs:
        neighbours (int | list[int]): H atoms on the adjacent carbons (one set or several).

    Returns:
        dict: {"lines", "name", "intensities", "if couplings differ"}.
    """
    sets = [neighbours] if isinstance(neighbours, int) else list(neighbours) if isinstance(neighbours, (list, tuple)) else None
    if not sets:
        raise ToolboxError("Give the number of neighbouring H atoms, or a list of sets.")
    sets = [integer(n, "neighbours", minimum=0, maximum=12) for n in sets]
    total = sum(sets)
    names = {1: "singlet", 2: "doublet", 3: "triplet", 4: "quartet", 5: "quintet", 6: "sextet", 7: "septet"}
    lines = total + 1
    return {"lines": lines, "name": names.get(lines, f"{lines}-line multiplet"),
            "intensities": [math.comb(total, k) for k in range(total + 1)],
            "if couplings differ": " of ".join(names.get(n + 1, f"{n + 1}-line") + ("s" if k else "")
                                              for k, n in enumerate(sets)) if len(sets) > 1 else None}


@chemistry_operation("university", "Spectroscopy", 'isotope_pattern("CH2Cl2")')
def isotope_pattern(formula, threshold=0.1):
    """
    The isotope peaks of a molecule's ion in a mass spectrum (nominal masses M, M+1, M+2 ...), from the natural
    isotope abundances: one Cl gives M : M+2 ≈ 3 : 1, one Br about 1 : 1, and each carbon adds about 1.1% to M+1.
    Exact convolution of every element's isotopes.

    Inputs:
        formula (str):     The molecule, e.g. "CH3Br", "CH2Cl2", "C6H6".
        threshold (float): Hide peaks below this % of the biggest (default 0.1).

    Returns:
        dict: {"peaks": [{"m/z", "relative intensity (%)"}], "monoisotopic mass", "base peak"}.
    """
    from .elements import _periodictable
    pt = _periodictable()
    if pt is None:
        raise ToolboxError("Isotope patterns need the 'periodictable' package.")
    counts = parse_formula(formula).counts
    if sum(counts.values()) > 300:
        raise ToolboxError("At most 300 atoms.")
    cutoff = positive(threshold, "threshold", allow_zero=True)
    dist = {0: 1.0}
    mono = 0.0
    for el, n in counts.items():
        isotopes = [(int(i.isotope), float(i.abundance) / 100, float(i.mass)) for i in getattr(pt, el) if i.abundance]
        if not isotopes:
            raise ToolboxError(f"{el} has no stable isotopes.")
        lightest = min(isotopes)
        mono += lightest[2] * n
        for _ in range(n):
            new = {}
            for mass, p in dist.items():
                for a, ab, _m in isotopes:
                    new[mass + a] = new.get(mass + a, 0) + p * ab
            dist = {m: p for m, p in new.items() if p > 1e-12}
    top = max(dist.values())
    peaks = [{"m/z": m, "relative intensity (%)": p / top * 100} for m, p in sorted(dist.items()) if p / top * 100 >= cutoff]
    base = max(dist, key=dist.get)
    return tidy({"formula": pretty_text(formula), "peaks": peaks, "monoisotopic mass": mono, "base peak": base}, 6)


@chemistry_operation("high", "Applied", 'water_hardness(80, 20)')
def water_hardness(calcium, magnesium=0.0):
    """
    Water hardness expressed as mg/L of CaCO₃: 2.497 × [Ca] + 4.118 × [Mg] (mg/L), and its class (USGS: soft
    below 60, moderately hard 60-120, hard 120-180, very hard above 180).

    Inputs:
        calcium (float):   Ca²⁺, mg/L.
        magnesium (float): Mg²⁺, mg/L.

    Returns:
        dict: {"hardness (mg/L CaCO3)", "class", "German degrees (°dH)"}.
    """
    ca, mg = positive(calcium, "calcium", allow_zero=True), positive(magnesium, "magnesium", allow_zero=True)
    caco3 = formula_mass({"Ca": 1, "C": 1, "O": 3})
    hardness = ca * caco3 / formula_mass({"Ca": 1}) + mg * caco3 / formula_mass({"Mg": 1})
    cls = "soft" if hardness < 60 else ("moderately hard" if hardness < 120 else ("hard" if hardness < 180 else "very hard"))
    return tidy({"hardness (mg/L CaCO3)": hardness, "class": cls, "German degrees (°dH)": hardness / 17.848}, 5)
